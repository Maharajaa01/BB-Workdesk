"""Task calls used by the app. Permission checks are in the service functions."""

import frappe
from frappe.utils import cint

from bb_workdesk.services import tasks


@frappe.whitelist(methods=["GET"])
def my_work():
	return tasks.my_work()


@frappe.whitelist(methods=["POST"])
def mark_done(name: str, note: str | None = None, no_work: bool | int | str = False):
	doc = tasks.complete(name, note, cint(no_work))
	return {"name": doc.name, "status": doc.status, "completed_on": doc.completed_on}


@frappe.whitelist(methods=["POST"])
def undo_done(name: str):
	doc = tasks.undo_complete(name)
	return {"name": doc.name, "status": doc.status}


@frappe.whitelist(methods=["POST"])
def cancel_task(name: str, reason: str):
	return {"name": tasks.cancel(name, reason).name}


@frappe.whitelist()
def carried_forward(employee: str | None = None):
	return tasks.group_repeats(tasks.carried_from_last_month(employee))


@frappe.whitelist(methods=["POST"])
def remove_tasks(names: list | str, reason: str):
	return {"removed": tasks.remove(frappe.parse_json(names), reason)}
