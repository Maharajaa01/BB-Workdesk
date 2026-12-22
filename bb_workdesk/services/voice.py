"""Voice note rules shared by every DocType that has one.

A recording is uploaded first and belongs only to the person who made it. When the record that uses
it is saved, Frappe attaches the file, and from then on only people who can read that record can
play it. Recordings that are never used are deleted after a day.
"""

import secrets

import frappe
from frappe import _
from frappe.utils import add_days, cint, now_datetime

from bb_workdesk import permissions
from bb_workdesk.constants import SETTINGS

FILE_PREFIX = "wd-voice-"
# There is no audio decoder on the server, so length is limited by size. Phones record at up to
# about 24 KB a second; the allowance leaves room for that.
BYTES_PER_SECOND = 32 * 1024


def max_bytes() -> int:
	return (cint(frappe.get_cached_doc(SETTINGS).max_voice_seconds) or 120) * BYTES_PER_SECOND


def sound_type(content: bytes) -> str | None:
	"""File ending from the first bytes; the name and type sent by the browser are not trusted."""
	if content.startswith(b"\x1a\x45\xdf\xa3"):
		return "webm"  # Android Chrome
	if content[4:8] == b"ftyp" and content[8:12] not in (b"heic", b"heix", b"mif1", b"avif"):
		return "m4a"  # iPhone Safari
	if content.startswith(b"OggS"):
		return "ogg"
	return None


def save_recording(content: bytes) -> dict:
	ctx = permissions.get_context()
	permissions.require(bool(ctx.employee) or ctx.sees_all)
	if not content:
		frappe.throw(_("The voice note is empty. Please record it again."))
	if len(content) > max_bytes():
		frappe.throw(_("This voice note is too long. Please record a shorter one."))
	ending = sound_type(content)
	if not ending:
		frappe.throw(_("This is not a voice note we can play."))
	file = frappe.get_doc(
		{
			"doctype": "File",
			"file_name": f"{FILE_PREFIX}{secrets.token_hex(8)}.{ending}",
			"content": content,
			"is_private": 1,
		}
	)
	# checked above; staff roles cannot create files directly
	file.insert(ignore_permissions=True)
	return {"file_url": file.file_url}


def delete_unused_recordings():
	"""Daily job."""
	for name in frappe.get_all(
		"File",
		filters={
			"file_name": ["like", f"{FILE_PREFIX}%"],
			"attached_to_name": ["is", "not set"],
			"creation": ["<", add_days(now_datetime(), -1)],
		},
		pluck="name",
	):
		# system clean-up of recordings nobody used
		frappe.delete_doc("File", name, ignore_permissions=True)


def validate_voice_fields(doc, *fieldnames):
	"""Accept only a private file that this user uploaded, or that is already on this record.

	Saving any file address in an Attach field makes Frappe attach that file to the record, which
	would let someone open another person's private file just by typing in its address.
	"""
	for fieldname in fieldnames:
		url = doc.get(fieldname)
		if not url or not doc.has_value_changed(fieldname):
			continue
		if not url.startswith("/private/files/"):
			frappe.throw(_("Voice notes must be saved as private files."))
		files = frappe.get_all(
			"File",
			filters={"file_url": url},
			fields=["owner", "attached_to_doctype", "attached_to_name"],
		)
		if not any(_may_use(f, doc) for f in files):
			frappe.throw(_("This voice note could not be used. Please record it again."))


def _may_use(file, doc):
	if file.attached_to_name:
		return file.attached_to_doctype == doc.doctype and file.attached_to_name == doc.name
	return file.owner == frappe.session.user
