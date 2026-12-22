"""Rules for mistakes. Every save goes through `validate`, whatever started it."""

import frappe
from frappe import _

from bb_workdesk.constants import MISTAKE_STEPS, TASK, MistakeStatus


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
