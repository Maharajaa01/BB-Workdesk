from frappe.model.document import Document

from bb_workdesk.services import scheduling, voice, worklists


class WDWorklist(Document):
	def validate(self):
		worklists.validate(self)
		voice.validate_voice_fields(self, "voice_note")
		scheduling.set_starting_point(self)

	def on_update(self):
		scheduling.create_for_worklist(self.name)
