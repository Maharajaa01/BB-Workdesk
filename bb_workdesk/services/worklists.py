"""Rules for a worklist definition."""

import re

import frappe
from frappe import _
from frappe.utils import add_days, cint, getdate, today

from bb_workdesk import permissions
from bb_workdesk.constants import TASK, WEEKDAYS, WORKLIST, Frequency, TaskStatus
from bb_workdesk.services import scheduling


def validate(doc):
	doc.title = (doc.title or "").strip()
	if not doc.title:
		frappe.throw(_("Please enter a title."))
	doc.start_date = doc.start_date or today()
	validate_people(doc)
	validate_schedule(doc)
	validate_stop(doc)


def validate_stop(doc):
	"""Stopping a worklist always needs a reason, from the app or from Desk."""
	if cint(doc.is_active):
		doc.stop_reason = None
		return
	before = doc.get_doc_before_save()
	if before and cint(before.is_active) and not (doc.stop_reason or "").strip():
		frappe.throw(_("Please give a reason for stopping this worklist."))


def validate_people(doc):
	if doc.checker and doc.checker == doc.employee:
		frappe.throw(_("A person cannot check their own work. Please choose another checker."))
	if not cint(doc.is_active):
		return
	for fieldname in ("employee", "checker"):
		value = doc.get(fieldname)
		if value and doc.has_value_changed(fieldname):
			if frappe.db.get_value("Employee", value, "status") != "Active":
				frappe.throw(_("Please choose an employee who is still working here."))


def clean_dates(value) -> str | None:
	"""Tidy "15, 8, 8" to "8,15"."""
	parts = [part for part in re.split(r"[,\s]+", str(value or "")) if part]
	if any(not part.isascii() or not part.isdigit() or not 1 <= int(part) <= 31 for part in parts):
		frappe.throw(_("Please choose dates of the month from 1 to 31."))
	return ",".join(str(day) for day in sorted({int(part) for part in parts})) or None


def tidy_month_dates(doc):
	"""Only one way of planning is kept, so an old choice can never be used by mistake."""
	if doc.frequency not in (Frequency.WEEKLY, Frequency.MONTHLY):
		doc.date_later = 0
	if cint(doc.date_later) or doc.frequency not in (Frequency.WEEKLY, Frequency.MONTHLY):
		doc.dates_of_month = None
	doc.dates_of_month = clean_dates(doc.dates_of_month)
	if doc.dates_of_month and doc.frequency == Frequency.MONTHLY:
		doc.day_of_month = scheduling.month_dates(doc)[0]
	if cint(doc.date_later):
		doc.day_of_month = 0
	if cint(doc.date_later) or doc.dates_of_month:
		for day in WEEKDAYS:
			setattr(doc, day, 0)  # also used by preview(), where this is not a document


def validate_schedule(doc):
	tidy_month_dates(doc)
	by_day = not cint(doc.date_later) and not doc.dates_of_month
	if doc.frequency == Frequency.WEEKLY and by_day and not any(cint(doc.get(day)) for day in WEEKDAYS):
		frappe.throw(_("Please choose at least one day of the week."))
	if doc.frequency == Frequency.MONTHLY and by_day and not 1 <= cint(doc.day_of_month) <= 31:
		frappe.throw(_("Please choose a date of the month from 1 to 31."))
	if doc.frequency == Frequency.ONE_TIME and not doc.one_time_date:
		frappe.throw(_("Please choose the date for this work."))
	if (
		doc.frequency == Frequency.ONE_TIME
		and doc.has_value_changed("one_time_date")
		and getdate(doc.one_time_date) < getdate(today())
	):
		frappe.throw(_("Please choose today or a later date."))
	if doc.end_date and getdate(doc.end_date) < getdate(doc.start_date):
		frappe.throw(_("The end date cannot be before the start date."))

	# clear what does not belong to the chosen frequency, so it can never be used by mistake
	if doc.frequency != Frequency.WEEKLY:
		for day in WEEKDAYS:
			doc.set(day, 0)
	if doc.frequency != Frequency.MONTHLY:
		doc.day_of_month = 0
	if doc.frequency != Frequency.ONE_TIME:
		doc.one_time_date = None


# ------------------------------------------------------------------ screens for HR and managers
FORM_FIELDS = (
	"title",
	"instructions",
	"employee",
	"checker",
	"frequency",
	*WEEKDAYS,
	"day_of_month",
	"dates_of_month",
	"date_later",
	"one_time_date",
	"start_date",
	"end_date",
	"voice_note",
)


def listing() -> dict:
	from bb_workdesk.services.tasks import week_range

	permissions.require(permissions.can_edit_worklists())
	worklist = frappe.qb.DocType(WORKLIST)
	person, checker = (frappe.qb.DocType("Employee").as_(name) for name in ("person", "checker_person"))
	rows = (
		frappe.qb.from_(worklist)
		.left_join(person)
		.on(person.name == worklist.employee)
		.left_join(checker)
		.on(checker.name == worklist.checker)
		.select(
			worklist.name,
			worklist.title,
			worklist.employee,
			person.employee_name,
			checker.employee_name.as_("checker_name"),
			worklist.frequency,
			*[worklist[day] for day in WEEKDAYS],
			worklist.day_of_month,
			worklist.dates_of_month,
			worklist.date_later,
			worklist.one_time_date,
			worklist.voice_note,
			worklist.is_active,
			worklist.stop_reason,
		)
		.orderby(worklist.title)
		.run(as_dict=True)
	)
	planned = _planned_dates([row.name for row in rows if row.date_later])
	for row in rows:
		row.planned = planned.get(row.name, [])
	start, _end = week_range(today())
	week = []
	for offset in range(7):
		day = add_days(start, offset)
		week.append({"key": WEEKDAYS[day.weekday()], "date": str(day)})
	return {"today": today(), "week": week, "worklists": rows}


def _planned_dates(names) -> dict:
	"""Dates already chosen for work whose date is decided later, and not finished yet."""
	planned: dict = {}
	if names:
		for row in frappe.get_all(
			TASK,
			{"worklist": ["in", names], "status": TaskStatus.PENDING},
			["worklist", "due_date"],
			order_by="due_date",
		):
			planned.setdefault(row.worklist, []).append(row.due_date)
	return planned


def choose_date(name, day) -> str:
	"""Create the work of a "date decided later" worklist on this date."""
	permissions.require(permissions.can_edit_worklists())
	doc = frappe.get_doc(WORKLIST, name, for_update=True)
	doc.check_permission("write")
	if not cint(doc.is_active) or not cint(doc.date_later):
		frappe.throw(_("A date cannot be chosen for this worklist."))
	if not day:
		frappe.throw(_("Please choose a date."))
	day = getdate(day)
	if day < getdate(today()):
		frappe.throw(_("Please choose today or a later date."))
	if day < getdate(doc.start_date) or (doc.end_date and day > getdate(doc.end_date)):
		frappe.throw(_("Please choose a date between the start and end dates of this worklist."))
	if frappe.db.get_value("Employee", doc.employee, "status") != "Active":
		frappe.throw(_("Please choose an employee who is still working here."))
	if not scheduling.create_on(doc, day):
		frappe.throw(_("This work is already planned for that date."))
	return str(day)


def details(name) -> dict:
	permissions.require(permissions.can_edit_worklists())
	doc = frappe.get_doc(WORKLIST, name)
	return {
		"name": doc.name,
		**{field: doc.get(field) for field in FORM_FIELDS},
		"is_active": doc.is_active,
		"stop_reason": doc.stop_reason,
		"pending": frappe.db.count(TASK, {"worklist": name, "status": TaskStatus.PENDING}),
		"planned": _planned_dates([name]).get(name, []) if doc.date_later else [],
	}


def save(values: dict, name=None):
	permissions.require(permissions.can_edit_worklists())
	doc = frappe.get_doc(WORKLIST, name) if name else frappe.new_doc(WORKLIST)
	doc.update({field: values[field] for field in FORM_FIELDS if field in values})
	doc.save()
	return doc


def restart(name):
	permissions.require(permissions.can_edit_worklists())
	doc = frappe.get_doc(WORKLIST, name)
	doc.is_active = 1
	doc.save()
	return doc


def preview(values: dict) -> list[dict]:
	permissions.require(permissions.can_edit_worklists())
	draft = frappe._dict({field: values.get(field) for field in FORM_FIELDS})
	tidy_month_dates(draft)
	if draft.frequency == Frequency.MONTHLY and not 1 <= cint(draft.day_of_month) <= 31:
		return []
	return scheduling.next_dates(draft)
