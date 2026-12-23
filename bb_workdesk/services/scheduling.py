"""Creates tasks from worklists.

Each worklist remembers the last day it was processed (`created_until`), so the nightly job catches
up on days it missed. Running it twice is safe: a worklist can have only one task per date, which
the database also enforces.
"""

from calendar import monthrange
from datetime import date, datetime, time, timedelta

import frappe
from frappe.utils import cint, getdate, today

from bb_workdesk.constants import TASK, WEEKDAYS, WORKLIST, Frequency, TaskStatus

SCHEDULE_FIELDS = (
	"frequency",
	*WEEKDAYS,
	"day_of_month",
	"dates_of_month",
	"date_later",
	"one_time_date",
	"start_date",
	"end_date",
)
ONE_DAY = timedelta(days=1)
LOOK_AHEAD_DAYS = 400
MOVED_AT_MOST = 31
TRIES = 3


# ------------------------------------------------------------------ which dates
def month_dates(worklist) -> list[int]:
	"""The chosen dates of the month: "8,15,22,29" -> [8, 15, 22, 29]."""
	return [int(day) for day in (worklist.get("dates_of_month") or "").split(",") if day.strip()]


def _is_month_date(day: date, wanted) -> bool:
	"""In shorter months, later dates fall on the last day."""
	last_day = monthrange(day.year, day.month)[1]
	return day.day in {min(number, last_day) for number in wanted}


def falls_on(worklist, day: date) -> bool:
	"""Whether the worklist is planned for this date, before looking at holidays."""
	if worklist.frequency == Frequency.ONE_TIME:
		return bool(worklist.one_time_date) and getdate(worklist.one_time_date) == day
	if worklist.start_date and day < getdate(worklist.start_date):
		return False
	if worklist.end_date and day > getdate(worklist.end_date):
		return False
	if cint(worklist.get("date_later")):
		return False  # HR or a manager chooses each date
	if worklist.frequency == Frequency.DAILY:
		return True
	dates = month_dates(worklist)
	if worklist.frequency == Frequency.WEEKLY:
		if dates:
			return _is_month_date(day, dates)
		return bool(cint(worklist.get(WEEKDAYS[day.weekday()])))
	if worklist.frequency == Frequency.MONTHLY:
		return _is_month_date(day, dates or [cint(worklist.day_of_month)])
	return False


def due_date_for(frequency, employee, day: date, calendar) -> date | None:
	"""The due date for work planned on `day`, or None when it is skipped."""
	if frequency == Frequency.ONE_TIME or not calendar.is_holiday(employee, day):
		return day
	if frequency == Frequency.DAILY:
		return None
	return calendar.next_working_day(employee, day)


class WorkCalendar:
	"""Holiday Lists of many employees, loaded with a fixed number of queries."""

	def __init__(self, employees, start: date, end: date):
		rows = frappe.get_all(
			"Employee",
			filters={"name": ["in", list(set(employees)) or [""]]},
			fields=["name", "status", "company", "holiday_list"],
		)
		self.employees = {row.name: row for row in rows}
		self.defaults = dict(frappe.get_all("Company", fields=["name", "default_holiday_list"], as_list=True))
		names = {row.holiday_list for row in rows} | set(self.defaults.values())
		names = [name for name in names if name] or [""]
		self.ranges = {
			row.name: (getdate(row.from_date), getdate(row.to_date))
			for row in frappe.get_all(
				"Holiday List", filters={"name": ["in", names]}, fields=["name", "from_date", "to_date"]
			)
		}
		self.holidays: dict[str, set] = {}
		for row in frappe.get_all(
			"Holiday",
			filters={
				"parent": ["in", names],
				"parenttype": "Holiday List",
				"holiday_date": ["between", [start, end + timedelta(days=LOOK_AHEAD_DAYS)]],
			},
			fields=["parent", "holiday_date"],
		):
			self.holidays.setdefault(row.parent, set()).add(getdate(row.holiday_date))

	def is_active(self, employee) -> bool:
		row = self.employees.get(employee)
		return bool(row) and row.status == "Active"

	def is_holiday(self, employee, day: date) -> bool:
		"""Uses the employee's list, or the company default when theirs does not cover this date.
		A date no list covers counts as a working day, so work is never silently lost."""
		row = self.employees.get(employee)
		if not row:
			return False
		for name in (row.holiday_list, self.defaults.get(row.company)):
			covered = self.ranges.get(name)
			if covered and covered[0] <= day <= covered[1]:
				return day in self.holidays.get(name, ())
		return False

	def next_working_day(self, employee, day: date) -> date:
		for offset in range(1, LOOK_AHEAD_DAYS):
			later = day + timedelta(days=offset)
			if not self.is_holiday(employee, later):
				return later
		return day


def next_dates(worklist, count=4) -> list[dict]:
	"""The next dates a worklist will fall on, as shown in the form before it is saved."""
	start = max(getdate(today()), getdate(worklist.start_date or today()))
	calendar = WorkCalendar([worklist.employee], start, start + timedelta(days=LOOK_AHEAD_DAYS))
	dates, day = [], start
	last = start + timedelta(days=LOOK_AHEAD_DAYS)
	while len(dates) < count and day <= last:
		if falls_on(worklist, day):
			due = due_date_for(worklist.frequency, worklist.employee, day, calendar)
			if due:
				dates.append({"planned": str(day), "due": str(due), "moved": due != day})
		day += ONE_DAY
	return dates


def planned_work(employee, start: date, end: date) -> list[dict]:
	"""Work that will be created after today and is due from `start` to `end`: each worklist once,
	with its dates. Nothing is saved."""
	tomorrow = getdate(today()) + ONE_DAY
	rows = frappe.get_all(WORKLIST, filters={"employee": employee, "is_active": 1}, fields=["*"], order_by="title")
	# work planned before `start` can move into the period when its own day is a holiday
	first = max(tomorrow, start - timedelta(days=MOVED_AT_MOST))
	if not rows or first > end:
		return []
	calendar = WorkCalendar([employee], first, end)
	if not calendar.is_active(employee):
		return []
	planned = []
	for row in rows:
		dates, day = set(), first
		while day <= end:
			if falls_on(row, day):
				due = due_date_for(row.frequency, employee, day, calendar)
				if due and start <= due <= end:
					dates.add(due)
			day += ONE_DAY
		if dates:
			planned.append(
				{
					"name": row.name,
					"title": row.title,
					"checker": row.checker,
					"frequency": row.frequency,
					"dates": [str(due) for due in sorted(dates)],
				}
			)
	return planned


def add_working_hours(employee, start, hours):
	"""`start` plus so many hours, leaving out whole days that are the employee's days off."""
	calendar = WorkCalendar([employee], getdate(start), getdate(start))
	moment, left = start, timedelta(hours=hours)
	for _day in range(LOOK_AHEAD_DAYS):
		midnight = datetime.combine(getdate(moment) + ONE_DAY, time.min)
		if not calendar.is_holiday(employee, getdate(moment)):
			if left <= midnight - moment:
				return moment + left
			left -= midnight - moment
		moment = midnight
	return start + timedelta(hours=hours)


# ------------------------------------------------------------------ creating tasks
def run_daily():
	"""Scheduler job, just after midnight."""
	create_tasks()


def create_tasks(upto=None, worklists=None) -> int:
	"""Create every missing task up to and including `upto` (default today)."""
	upto = getdate(upto or today())
	filters = {"is_active": 1}
	if worklists is not None:
		filters["name"] = ["in", list(worklists) or [""]]
	rows = frappe.get_all(WORKLIST, filters=filters, fields=["*"])
	if not rows:
		return 0

	starts = {row.name: _first_day(row, upto) for row in rows}
	start = min(starts.values())
	calendar = WorkCalendar([row.employee for row in rows], start, upto)
	existing = {
		(row.worklist, getdate(row.scheduled_date))
		for row in frappe.get_all(
			TASK,
			filters={"worklist": ["in", list(starts)], "scheduled_date": [">=", start]},
			fields=["worklist", "scheduled_date"],
		)
	}

	created = 0
	for row in rows:
		for attempt in range(1, TRIES + 1):
			try:
				created += _create_for(row, starts[row.name], upto, calendar, existing)
				frappe.db.commit()  # keep finished worklists even if a later one fails
				break
			except Exception as error:
				frappe.db.rollback()
				if isinstance(error, frappe.QueryDeadlockError) and attempt < TRIES:
					continue  # someone was saving work at the same moment: try again at once
				# `created_until` was not moved, so the next run tries this worklist again
				frappe.log_error(
					title="Work Desk: tasks not created",
					reference_doctype=WORKLIST,
					reference_name=row.name,
				)
				break
	return created


def create_for_worklist(name) -> int:
	"""Create today's task straight away after a worklist is saved. Runs inside that save, so an
	error stops the save instead of being hidden."""
	row = frappe.db.get_value(WORKLIST, name, "*", as_dict=True)
	if not row or not cint(row.is_active):
		return 0
	upto = getdate(today())
	start = _first_day(row, upto)
	existing = {
		(name, getdate(day))
		for day in frappe.get_all(
			TASK, filters={"worklist": name, "scheduled_date": [">=", start]}, pluck="scheduled_date"
		)
	}
	return _create_for(row, start, upto, WorkCalendar([row.employee], start, upto), existing)


def create_on(row, day: date) -> bool:
	"""Work on a date that somebody chose. False when there is already work on it."""
	return _insert_task(row, day, day)


def _first_day(row, upto: date) -> date:
	return getdate(row.created_until) + ONE_DAY if row.created_until else upto


def _create_for(row, start: date, upto: date, calendar, existing) -> int:
	created, day = 0, start
	active = calendar.is_active(row.employee)
	while active and day <= upto:
		if (row.name, day) not in existing and falls_on(row, day):
			due = due_date_for(row.frequency, row.employee, day, calendar)
			if due and _insert_task(row, day, due):
				created += 1
		day += ONE_DAY
	if start <= upto:
		# a bookkeeping field: no version entry, and no "document changed" clash for open forms
		frappe.db.set_value(WORKLIST, row.name, "created_until", upto, update_modified=False)
	return created


def _insert_task(row, day: date, due: date) -> bool:
	task = frappe.get_doc(
		{
			"doctype": TASK,
			"worklist": row.name,
			"title": row.title,
			"employee": row.employee,
			"checker": row.checker,
			"frequency": row.frequency,
			"scheduled_date": day,
			"due_date": due,
			"status": TaskStatus.PENDING,
		}
	)
	frappe.db.savepoint("wd_new_task")
	try:
		# system work: nobody's role may create tasks directly
		task.insert(ignore_permissions=True)
	except frappe.UniqueValidationError:
		# another run created it a moment ago
		frappe.db.rollback(save_point="wd_new_task")
		frappe.clear_last_message()
		return False
	return True


# ------------------------------------------------------------------ when a worklist is saved
def set_starting_point(doc):
	"""New, restarted or re-planned worklists begin today; past days are never filled in."""
	before = doc.get_doc_before_save()
	restarted = before and cint(doc.is_active) and not cint(before.is_active)
	replanned = before and any(doc.has_value_changed(field) for field in SCHEDULE_FIELDS)
	if not before or restarted or replanned:
		doc.created_until = getdate(today()) - ONE_DAY
	else:
		doc.created_until = frappe.db.get_value(WORKLIST, doc.name, "created_until")
