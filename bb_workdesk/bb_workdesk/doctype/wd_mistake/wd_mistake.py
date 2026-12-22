from frappe.model.document import Document

from bb_workdesk.services import mistakes, voice


class WDMistake(Document):
	def validate(self):
		mistakes.validate(self)
		voice.validate_voice_fields(self, "voice_note", "denial_voice_note", "decision_voice_note")
