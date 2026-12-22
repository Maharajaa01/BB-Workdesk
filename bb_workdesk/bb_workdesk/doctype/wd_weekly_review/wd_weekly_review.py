import frappe
from frappe import _
from frappe.model.document import Document

from bb_workdesk.constants import ReviewResult, ReviewType
from bb_workdesk.services import voice


class WDWeeklyReview(Document):
	def validate(self):
		if (
			self.review_type == ReviewType.CHECKER
			and self.result == ReviewResult.NOT_CORRECT
			and not (self.remarks or "").strip()
		):
			frappe.throw(_("Please write what the checker missed."))
		voice.validate_voice_fields(self, "voice_note")


def on_doctype_update():
	frappe.db.add_unique(
		"WD Weekly Review", ["week_start", "review_type", "employee"], "unique_week_type_employee"
	)
