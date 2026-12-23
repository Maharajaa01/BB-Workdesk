"""The mistake flow.

    Pending Response -> Accepted                        (counts)
    Pending Response -> Escalated -> Upheld             (counts)
                                  -> Dismissed          (does not count)

Every save goes through `validate`, which refuses any other step, whatever started it.
"""

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.utils import cint, get_datetime, getdate, now_datetime, today

from bb_workdesk import permissions
from bb_workdesk.constants import (
	MANAGER_ROLES,
	MISTAKE,
	MISTAKE_STEPS,
	REVIEW,
	SENIOR_ROLES,
	SETTINGS,
	TASK,
	WORKLIST,
	CheckStatus,
	MistakeStatus,
	ReviewResult,
	TaskStatus,
)
from bb_workdesk.services import notify
from bb_workdesk.services.scheduling import add_working_hours

DENIED, NO_RESPONSE = "Denied", "No Response"
LIST_LIMIT = 200


# ------------------------------------------------------------------ rules on every save
def validate(doc):
	if doc.employee == doc.identified_by:
		frappe.throw(_("Nobody can record a mistake against themselves."))
	if not (doc.description or "").strip() and not doc.voice_note:
		frappe.throw(_("Please describe the mistake or add a voice note."))
	if doc.task and doc.has_value_changed("task"):
		if frappe.db.get_value(TASK, doc.task, "employee") != doc.employee:
			frappe.throw(_("This work belongs to a different employee."))
	validate_step(doc)


def validate_step(doc):
	before = doc.get_doc_before_save()
	if not before:
		if doc.status != MistakeStatus.PENDING:
			frappe.throw(_("A new mistake must first wait for the employee's reply."))
		return
	if before.status != doc.status and doc.status not in MISTAKE_STEPS.get(before.status, ()):
		frappe.throw(_("A mistake cannot move from {0} to {1}.").format(_(before.status), _(doc.status)))


# ------------------------------------------------------------------ checking
def mark_correct(task_name):
	task = _lock_for_check(task_name)
	if task.check_status != CheckStatus.NOT_CHECKED:
		frappe.throw(_("This work has already been checked."))
	_set_checked(task, CheckStatus.CORRECT)
	return task


def record(employee=None, task_name=None, description=None, voice_note=None, mistake_date=None):
	"""Record a mistake on a piece of finished work, or on its own for an employee."""
	task = None
	if task_name:
		task = _lock_for_check(task_name)
		employee = task.employee
		# management may still find a mistake that the checker missed
		if task.check_status != CheckStatus.NOT_CHECKED and not permissions.get_context().sees_all:
			frappe.throw(_("This work has already been checked."))
	permissions.require(bool(employee) and permissions.can_record_mistake(employee, task))
	if frappe.db.get_value("Employee", employee, "status") != "Active":
		frappe.throw(_("Please choose an employee who is still working here."))
	mistake_date = getdate(mistake_date or today())
	if mistake_date > getdate(today()):
		frappe.throw(_("The date cannot be in the future."))

	doc = frappe.get_doc(
		{
			"doctype": MISTAKE,
			"employee": employee,
			"identified_by": permissions.get_context().employee,
			"task": task and task.name,
			"mistake_date": mistake_date,
			"description": (description or "").strip(),
			"voice_note": voice_note or None,
			"status": MistakeStatus.PENDING,
			"respond_by": add_working_hours(employee, now_datetime(), _response_hours()),
		}
	)
	# the right to record this was checked above
	doc.insert(ignore_permissions=True)
	if task:
		_set_checked(task, CheckStatus.MISTAKE)
	notify.send(
		[notify.user_of(employee)],
		_("A mistake was recorded. Please accept or deny it."),
		doc.name,
		"/workdesk/mistakes",
	)
	return doc


def _response_hours():
	return cint(frappe.get_cached_doc(SETTINGS).mistake_response_hours) or 24


def _lock_for_check(name):
	task = frappe.get_doc(TASK, name, for_update=True)
	permissions.require(permissions.can_check_task(task))
	if task.status != TaskStatus.COMPLETED:
		frappe.throw(_("This work is not done yet, so it cannot be checked."))
	return task


def _set_checked(task, result):
	task.check_status = result
	task.checked_by = permissions.get_context().employee
	task.checked_on = now_datetime()
	# the caller has checked that this person may check this work
	task.save(ignore_permissions=True)


# ------------------------------------------------------------------ the employee's reply
def accept(name):
	doc = _lock_for_answer(name)
	if _too_late(doc):
		return doc
	doc.status = MistakeStatus.ACCEPTED
	doc.responded_on = now_datetime()
	# only the employee concerned reaches this line
	doc.save(ignore_permissions=True)
	return doc


def deny(name, reason=None, voice_note=None):
	doc = _lock_for_answer(name)
	reason = (reason or "").strip()
	if not reason and not voice_note:
		frappe.throw(_("Please write or record why you do not agree."))
	if _too_late(doc):
		return doc
	doc.denial_reason = reason
	doc.denial_voice_note = voice_note or None
	doc.responded_on = now_datetime()
	_escalate(doc, DENIED)
	return doc


def _lock_for_answer(name):
	doc = frappe.get_doc(MISTAKE, name, for_update=True)
	permissions.require(permissions.can_answer_mistake(doc))
	if doc.status != MistakeStatus.PENDING:
		frappe.throw(_("You have already replied, or the time to reply is over."))
	return doc


def _too_late(doc) -> bool:
	"""The time ran out but the hourly job has not come round yet: do now what it would do."""
	if doc.respond_by and get_datetime(doc.respond_by) < now_datetime():
		_escalate(doc, NO_RESPONSE)
		return True
	return False


# ------------------------------------------------------------------ escalation
def escalate_overdue():
	"""Hourly job."""
	names = frappe.get_all(
		MISTAKE,
		filters={"status": MistakeStatus.PENDING, "respond_by": ["<", now_datetime()]},
		pluck="name",
	)
	for name in names:
		try:
			doc = frappe.get_doc(MISTAKE, name, for_update=True)
			if doc.status == MistakeStatus.PENDING:  # it may have been answered a moment ago
				_escalate(doc, NO_RESPONSE)
			frappe.db.commit()  # release this record before the next one
		except Exception:
			frappe.db.rollback()
			frappe.log_error(
				title="Work Desk: mistake not escalated", reference_doctype=MISTAKE, reference_name=name
			)


def _escalate(doc, reason):
	doc.status = MistakeStatus.ESCALATED
	doc.escalation_reason = reason
	doc.escalated_to = choose_decider(doc)
	# reached only from the employee's own reply or from the hourly job
	doc.save(ignore_permissions=True)
	if reason == DENIED:
		text = _("An employee did not agree with a mistake. Please decide.")
	else:
		text = _("An employee did not reply to a mistake in time. Please decide.")
	notify.send([doc.escalated_to], text, doc.name, "/workdesk/decide")


def choose_decider(doc) -> str | None:
	"""The default manager, then the default senior manager, then any other senior manager or
	manager. Never someone who recorded the mistake or had it recorded against them."""
	settings = frappe.get_cached_doc(SETTINGS)
	for user in (settings.default_manager, settings.default_senior_manager):
		if user and _can_decide(user, doc):
			return user
	for roles in (SENIOR_ROLES, MANAGER_ROLES):
		users = frappe.get_all(
			"Has Role",
			filters={"role": ["in", roles], "parenttype": "User"},
			pluck="parent",
			distinct=True,
			order_by="parent",
		)
		for user in users:
			if user != "Administrator" and permissions.get_employee(user) and _can_decide(user, doc):
				return user
	return None


def _can_decide(user, doc) -> bool:
	return bool(frappe.db.get_value("User", user, "enabled")) and permissions.can_decide_mistake(doc, user)


# ------------------------------------------------------------------ the manager's decision
def decide(name, uphold: bool, note=None, voice_note=None):
	doc = frappe.get_doc(MISTAKE, name, for_update=True)
	permissions.require(permissions.can_decide_mistake(doc))
	if doc.status != MistakeStatus.ESCALATED:
		frappe.throw(_("This mistake is not waiting for a decision."))
	doc.status = MistakeStatus.UPHELD if uphold else MistakeStatus.DISMISSED
	doc.decided_by = frappe.session.user
	doc.decided_on = now_datetime()
	doc.decision_note = (note or "").strip()
	doc.decision_voice_note = voice_note or None
	# only an uninvolved manager reaches this line
	doc.save(ignore_permissions=True)

	people = [notify.user_of(doc.employee), notify.user_of(doc.identified_by)]
	checker = doc.task and frappe.db.get_value(TASK, doc.task, "checker")
	if checker:
		people.append(notify.user_of(checker))
	if uphold:
		text = _("The manager decided: this mistake counts.")
	else:
		text = _("The manager decided: this mistake does not count.")
	notify.send(people, text, doc.name, "/workdesk/mistakes")
	return doc


# ------------------------------------------------------------------ lists
def query(condition, *order):
	"""Mistakes with the names people know, in one query."""
	m, t = frappe.qb.DocType(MISTAKE), frappe.qb.DocType(TASK)
	employee = frappe.qb.DocType("Employee").as_("person")
	finder = frappe.qb.DocType("Employee").as_("finder")
	decider = frappe.qb.DocType("User").as_("decider")
	rows = (
		frappe.qb.from_(m)
		.left_join(t)
		.on(t.name == m.task)
		.left_join(employee)
		.on(employee.name == m.employee)
		.left_join(finder)
		.on(finder.name == m.identified_by)
		.left_join(decider)
		.on(decider.name == m.decided_by)
		.select(
			m.name,
			m.employee,
			m.identified_by,
			m.mistake_date,
			m.description,
			m.voice_note,
			m.status,
			m.respond_by,
			m.responded_on,
			m.denial_reason,
			m.denial_voice_note,
			m.escalation_reason,
			m.decided_on,
			m.decision_note,
			m.decision_voice_note,
			m.creation,
			t.title.as_("task_title"),
			t.due_date.as_("task_date"),
			employee.employee_name,
			finder.employee_name.as_("finder_name"),
			decider.full_name.as_("decider_name"),
		)
		.where(condition(m))
		.limit(LIST_LIMIT)
	)
	for field, direction in order:
		rows = rows.orderby(m[field], order=direction)
	return rows.run(as_dict=True)


NEWEST = (("creation", Order.desc),)
OLDEST = (("creation", Order.asc),)


def waiting_for_me() -> list[dict]:
	me = permissions.get_context().employee
	if not me:
		return []
	return query(lambda m: (m.employee == me) & (m.status == MistakeStatus.PENDING), *OLDEST)


def against_me() -> list[dict]:
	me = permissions.get_context().employee
	permissions.require(bool(me))
	return query(lambda m: m.employee == me, *NEWEST)


def to_check() -> dict:
	me = permissions.get_context().employee
	permissions.require(bool(me))
	task, person, worklist = (frappe.qb.DocType(d) for d in (TASK, "Employee", WORKLIST))
	tasks = (
		frappe.qb.from_(task)
		.left_join(person)
		.on(person.name == task.employee)
		.left_join(worklist)
		.on(worklist.name == task.worklist)
		.select(
			task.name,
			task.title,
			task.employee,
			person.employee_name,
			task.due_date,
			task.completed_on,
			task.completion_note,
			task.no_work,
			worklist.instructions,
			worklist.voice_note,
		)
		.where(task.checker == me)
		.where(task.status == TaskStatus.COMPLETED)
		.where(task.check_status == CheckStatus.NOT_CHECKED)
		.orderby(task.completed_on)
		.limit(LIST_LIMIT)
		.run(as_dict=True)
	)
	people = (
		frappe.qb.from_(worklist)
		.join(person)
		.on(person.name == worklist.employee)
		.select(person.name, person.employee_name)
		.distinct()
		.where((worklist.checker == me) & (worklist.is_active == 1) & (person.status == "Active"))
		.orderby(person.employee_name)
		.run(as_dict=True)
	)
	return {
		"tasks": tasks,
		"people": people,
		"recorded": query(lambda m: m.identified_by == me, *NEWEST),
	}


def escalated() -> list[dict]:
	permissions.require(permissions.get_context().is_manager)
	rows = query(lambda m: m.status == MistakeStatus.ESCALATED, *OLDEST)
	for row in rows:
		row.can_decide = permissions.can_decide_mistake(row)
	return sorted(rows, key=lambda row: not row.can_decide)


def is_checker() -> bool:
	me = permissions.get_context().employee
	return bool(me) and bool(
		frappe.db.exists(WORKLIST, {"checker": me, "is_active": 1})
		or frappe.db.exists(TASK, {"checker": me})
		or frappe.db.exists(MISTAKE, {"identified_by": me})
	)


def counts() -> dict:
	"""Small numbers on the bottom bar."""
	ctx = permissions.get_context()
	return {
		"to_check": ctx.employee
		and frappe.db.count(
			TASK,
			{
				"checker": ctx.employee,
				"status": TaskStatus.COMPLETED,
				"check_status": CheckStatus.NOT_CHECKED,
			},
		)
		or 0,
		"to_decide": sum(row.can_decide for row in escalated()) if ctx.is_manager else 0,
		"to_review": frappe.db.count(REVIEW, {"result": ReviewResult.PENDING, "employee": ["!=", ctx.employee or ""]})
		if ctx.is_manager
		else 0,
	}
