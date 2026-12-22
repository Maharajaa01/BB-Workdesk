"""Voice note upload."""

import frappe
from frappe import _

from bb_workdesk.services import voice


@frappe.whitelist(methods=["POST"])
def upload_voice():
	file = frappe.request.files.get("file")
	if not file:
		frappe.throw(_("No voice note was received. Please record it again."))
	# never read more than the limit into memory
	return voice.save_recording(file.stream.read(voice.max_bytes() + 1))
