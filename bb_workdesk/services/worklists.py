"""Rules for a worklist definition."""

import frappe
from frappe import _
from frappe.utils import cint, getdate, today

from bb_workdesk.constants import WEEKDAYS, Frequency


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
