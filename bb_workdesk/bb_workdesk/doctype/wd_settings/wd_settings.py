import frappe
from frappe import _
from frappe.model.document import Document


class WDSettings(Document):
	def validate(self):
		if self.mistake_response_hours < 1:
			frappe.throw(_("Hours to reply must be at least 1."))
		if not 10 <= self.max_voice_seconds <= 600:
			frappe.throw(_("Voice notes can be from 10 to 600 seconds long."))
