"""Rules for a worklist definition."""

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


def validate_schedule(doc):
	if doc.frequency == Frequency.WEEKLY and not any(cint(doc.get(day)) for day in WEEKDAYS):
		frappe.throw(_("Please choose at least one day of the week."))
	if doc.frequency == Frequency.MONTHLY and not 1 <= cint(doc.day_of_month) <= 31:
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
			worklist.one_time_date,
			worklist.voice_note,
			worklist.is_active,
			worklist.stop_reason,
		)
		.orderby(worklist.title)
		.run(as_dict=True)
	)
	start, _end = week_range(today())
	week = []
	for offset in range(7):
		day = add_days(start, offset)
		week.append({"key": WEEKDAYS[day.weekday()], "date": str(day)})
	return {"today": today(), "week": week, "worklists": rows}


def details(name) -> dict:
	permissions.require(permissions.can_edit_worklists())
	doc = frappe.get_doc(WORKLIST, name)
	return {
		"name": doc.name,
		**{field: doc.get(field) for field in FORM_FIELDS},
		"is_active": doc.is_active,
		"stop_reason": doc.stop_reason,
		"pending": frappe.db.count(TASK, {"worklist": name, "status": TaskStatus.PENDING}),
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
	if draft.frequency == Frequency.MONTHLY and not 1 <= cint(draft.day_of_month) <= 31:
		return []
	return scheduling.next_dates(draft)
