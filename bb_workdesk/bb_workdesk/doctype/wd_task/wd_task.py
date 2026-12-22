import frappe
from frappe.model.document import Document

from bb_workdesk.services import tasks


class WDTask(Document):
	def validate(self):
		tasks.validate(self)


def on_doctype_update():
	frappe.db.add_unique("WD Task", ["worklist", "scheduled_date"], "unique_worklist_date")
