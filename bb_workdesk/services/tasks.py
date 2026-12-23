"""Rules for tasks: carry forward, cancel and delete.

Carry forward copies nothing. A pending task keeps its first due date and is simply still pending on
every later day, until it is completed, cancelled or removed.
"""

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.utils import (
	add_days,
	cint,
	date_diff,
	format_date,
	get_first_day,
	get_last_day,
	getdate,
	now_datetime,
	time_diff_in_seconds,
	today,
)

from bb_workdesk import permissions
from bb_workdesk.constants import (
	MISTAKE,
	SETTINGS,
	TASK,
	WEEKDAYS,
	WORKLIST,
	CheckStatus,
	Frequency,
	MistakeStatus,
	TaskStatus,
)

# Completed -> Pending is the short Undo after tapping Done.
TASK_STEPS = {
	TaskStatus.PENDING: (TaskStatus.COMPLETED, TaskStatus.CANCELLED, TaskStatus.REMOVED),
	TaskStatus.COMPLETED: (TaskStatus.PENDING,),
}
CLOSED = (TaskStatus.CANCELLED, TaskStatus.REMOVED)
MAX_BULK = 500
UNDO_SECONDS = 120
CONFIRMED = (MistakeStatus.ACCEPTED, MistakeStatus.UPHELD)


def validate(doc):
	if doc.employee and doc.employee in (doc.checker, doc.checked_by):
		frappe.throw(_("Nobody can check their own work."))
	before = doc.get_doc_before_save()
	if before and before.status != doc.status and doc.status not in TASK_STEPS.get(before.status, ()):
		frappe.throw(_("Work that is {0} cannot be changed to {1}.").format(_(before.status), _(doc.status)))
	if doc.status in CLOSED and not (doc.close_reason or "").strip():
		frappe.throw(_("Please give a reason."))


# ------------------------------------------------------------------ what is pending
def was_pending_on(task, day):
	"""Condition: due by `day`, and not completed or closed by the end of that day. True for past
	days too, whatever has happened to the task since."""
	next_day = add_days(getdate(day), 1)
	return (
		(task.due_date <= getdate(day))
		& (task.completed_on.isnull() | (task.completed_on >= next_day))
		& (task.closed_on.isnull() | (task.closed_on >= next_day))
	)


def pending_on(day, employee=None) -> list[dict]:
	task = frappe.qb.DocType(TASK)
	query = (
		frappe.qb.from_(task)
		.select(task.name, task.worklist, task.title, task.employee, task.frequency, task.due_date)
		.where(was_pending_on(task, day))
		.orderby(task.due_date)
		.orderby(task.name)
	)
	if employee:
		query = query.where(task.employee == employee)
	rows = query.run(as_dict=True)
	for row in rows:
		row.update(pending_label(row.due_date, day))
	return rows


def pending_label(due_date, day=None) -> dict:
	days = date_diff(day or today(), due_date)
	label = ""
	if days == 1:
		label = _("Pending from {0} (1 day)").format(format_date(due_date, "d MMM"))
	elif days > 1:
		label = _("Pending from {0} ({1} days)").format(format_date(due_date, "d MMM"), days)
	return {"days_pending": max(days, 0), "pending_label": label}


def group_repeats(rows) -> list[dict]:
	"""One entry for each worklist, oldest first: "Attendance register: 3 days pending"."""
	groups: dict = {}
	for row in rows:
		key = (row.employee, row.worklist or row.name)
		group = groups.setdefault(
			key, frappe._dict(title=row.title, employee=row.employee, worklist=row.worklist, tasks=[])
		)
		group.tasks.append(row)
	for group in groups.values():
		group.count = len(group.tasks)
		group.oldest_due_date = min(row.due_date for row in group.tasks)
	return sorted(groups.values(), key=lambda g: (g.oldest_due_date, g.title))


# ------------------------------------------------------------------ the employee's own work
def my_work() -> dict:
	"""Everything on the Home screen. Late work is listed once, under `carried`."""
	employee = permissions.get_context().employee
	permissions.require(bool(employee))
	now = getdate(today())
	periods = {
		"daily": (now, now),
		"weekly": week_range(now),
		"monthly": (get_first_day(now), get_last_day(now)),
	}
	first = min(start for start, _end in periods.values())

	task, worklist = frappe.qb.DocType(TASK), frappe.qb.DocType(WORKLIST)
	rows = (
		frappe.qb.from_(task)
		.left_join(worklist)
		.on(worklist.name == task.worklist)
		.select(
			task.name,
			task.title,
			task.worklist,
			task.employee,
			task.frequency,
			task.due_date,
			task.status,
			task.completed_on,
			task.check_status,
			task.no_work,
			worklist.instructions,
			worklist.voice_note,
			worklist.employee.as_("worklist_employee"),
		)
		.where(task.employee == employee)
		.where(
			(task.status == TaskStatus.PENDING)
			| (
				(task.status == TaskStatus.COMPLETED)
				& ((task.due_date >= first) | (task.completed_on >= now))
			)
		)
		.orderby(task.due_date)
		.orderby(task.title)
		.run(as_dict=True)
	)

	carried = []
	tabs = {name: [] for name in periods}
	for row in rows:
		_hide_moved_instructions(row, employee)
		if row.status == TaskStatus.PENDING and row.due_date < now:
			row.update(pending_label(row.due_date, now))
			carried.append(row)
			continue
		name = {Frequency.WEEKLY: "weekly", Frequency.MONTHLY: "monthly"}.get(row.frequency, "daily")
		start, end = periods[name]
		done_today = row.completed_on and getdate(row.completed_on) == now
		if row.status == TaskStatus.PENDING or done_today or start <= row.due_date <= end:
			tabs[name].append(row)
	for items in tabs.values():
		items.sort(key=lambda row: row.status == TaskStatus.COMPLETED)

	return {
		"today": str(now),
		"carried": group_repeats(carried),
		**tabs,
		# the same rule as the manager's screens and reports: due by today and not done
		"pending_count": sum(row.status == TaskStatus.PENDING and row.due_date <= now for row in rows),
		"mistakes_this_month": frappe.db.count(
			MISTAKE,
			{
				"employee": employee,
				"status": ["in", CONFIRMED],
				"mistake_date": ["between", periods["monthly"]],
			},
		),
	}


def _hide_moved_instructions(row, employee):
	"""Once finished work's worklist belongs to someone else, its voice note is theirs."""
	moved = row.pop("worklist_employee") != employee
	if moved and row.status == TaskStatus.COMPLETED and row.check_status != CheckStatus.NOT_CHECKED:
		row.instructions = row.voice_note = None


def week_range(day):
	"""First and last day of the week, using the start day in WD Settings."""
	start_day = (frappe.get_cached_doc(SETTINGS).week_starts_on or "Monday").lower()
	day = getdate(day)
	start = add_days(day, -((day.weekday() - WEEKDAYS.index(start_day)) % 7))
	return start, add_days(start, 6)


def complete(name, note=None, no_work=False):
	"""Finish work. `no_work`: there was nothing to do that day; the checker sees it and can disagree."""
	doc = frappe.get_doc(TASK, name, for_update=True)
	permissions.require(permissions.can_complete_task(doc))
	if doc.status == TaskStatus.COMPLETED:
		return doc  # a second tap, or a retry on a slow connection
	if doc.status != TaskStatus.PENDING:
		frappe.throw(_("This work is no longer pending. Please refresh and try again."))
	doc.status = TaskStatus.COMPLETED
	doc.completed_on = now_datetime()
	doc.no_work = cint(no_work)
	doc.completion_note = (note or "").strip() or None
	# only the person whose work it is reaches this line
	doc.save(ignore_permissions=True)
	return doc


def undo_complete(name):
	doc = frappe.get_doc(TASK, name, for_update=True)
	permissions.require(permissions.can_complete_task(doc))
	if doc.status == TaskStatus.PENDING:
		return doc
	if doc.status != TaskStatus.COMPLETED or doc.check_status != CheckStatus.NOT_CHECKED:
		frappe.throw(_("This work can no longer be changed."))
	if time_diff_in_seconds(now_datetime(), doc.completed_on) > UNDO_SECONDS:
		frappe.throw(_("It is too late to undo this. Please tell your checker or manager."))
	doc.status = TaskStatus.PENDING
	doc.completed_on = None
	doc.no_work = 0
	doc.completion_note = None
	# only the person whose work it is reaches this line
	doc.save(ignore_permissions=True)
	return doc


# ------------------------------------------------------------------ cancel
def cancel(name, reason):
	permissions.require(permissions.can_cancel_work())
	doc = _lock_pending([name])[0]
	_close(doc, TaskStatus.CANCELLED, _clean_reason(reason))
	return doc


def stop_worklist(name, reason, cancel_pending=False) -> int:
	"""Stop a worklist. Returns how many pending tasks were cancelled with it."""
	permissions.require(permissions.can_cancel_work())
	reason = _clean_reason(reason)
	worklist = frappe.get_doc(WORKLIST, name, for_update=True)
	worklist.check_permission("write")
	if not cint(worklist.is_active):
		frappe.throw(_("This worklist is already stopped."))
	worklist.is_active = 0
	worklist.stop_reason = reason
	worklist.save()
	if not cancel_pending:
		return 0
	names = frappe.get_all(TASK, filters={"worklist": name, "status": TaskStatus.PENDING}, pluck="name")
	docs = _lock_pending(names) if names else []
	for doc in docs:
		_close(doc, TaskStatus.CANCELLED, reason)
	return len(docs)


# ------------------------------------------------------------------ carried from last month
def carried_from_last_month(employee=None) -> list[dict]:
	"""Work due before this month that is still pending."""
	permissions.require(permissions.can_remove_work())
	task, person = frappe.qb.DocType(TASK), frappe.qb.DocType("Employee")
	query = (
		frappe.qb.from_(task)
		.left_join(person)
		.on(person.name == task.employee)
		.select(
			task.name,
			task.worklist,
			task.title,
			task.employee,
			person.employee_name,
			task.frequency,
			task.due_date,
		)
		.where(task.status == TaskStatus.PENDING)
		.where(task.due_date < get_first_day(today()))
		.orderby(task.due_date, order=Order.asc)
		.orderby(task.name)
	)
	if employee:
		query = query.where(task.employee == employee)
	rows = query.run(as_dict=True)
	for row in rows:
		row.update(pending_label(row.due_date))
	return rows


def remove(names, reason) -> int:
	"""Delete carried-forward work from normal lists. It stays in the records with who, when and why.
	Either all the chosen tasks are removed or none are."""
	permissions.require(permissions.can_remove_work())
	reason = _clean_reason(reason)
	names = list(dict.fromkeys(names or []))
	if not names:
		frappe.throw(_("Please choose at least one."))
	if len(names) > MAX_BULK:
		frappe.throw(_("Please choose {0} or fewer at a time.").format(MAX_BULK))
	docs = _lock_pending(names)
	if any(getdate(doc.due_date) >= getdate(today()) for doc in docs):
		frappe.throw(_("Only work carried forward from an earlier day can be deleted."))
	for doc in docs:
		_close(doc, TaskStatus.REMOVED, reason)
	return len(docs)


# ------------------------------------------------------------------ helpers
def _clean_reason(reason):
	reason = (reason or "").strip()
	if not reason:
		frappe.throw(_("Please give a reason."))
	return reason


def _lock_pending(names):
	"""Load the tasks and hold them until saved, so two people cannot close the same one."""
	docs = [frappe.get_doc(TASK, name, for_update=True) for name in sorted(names)]
	if any(doc.status != TaskStatus.PENDING for doc in docs):
		frappe.throw(_("This work is no longer pending. Please refresh and try again."))
	return docs


def _close(doc, status, reason):
	doc.status = status
	doc.closed_on = now_datetime()
	doc.closed_by = frappe.session.user
	doc.close_reason = reason
	# the caller has already checked the person's role
	doc.save(ignore_permissions=True)
