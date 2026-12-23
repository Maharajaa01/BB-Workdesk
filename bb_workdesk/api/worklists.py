"""Worklist calls used by the app. Permission checks are in the service functions."""

import frappe
from frappe.utils import cint

from bb_workdesk.services import tasks, worklists


@frappe.whitelist(methods=["GET"])
def list_worklists():
	return worklists.listing()


@frappe.whitelist(methods=["GET"])
def get_worklist(name: str):
	return worklists.details(name)


@frappe.whitelist(methods=["POST"])
def save_worklist(values: dict | str, name: str | None = None):
	return {"name": worklists.save(frappe.parse_json(values), name).name}


@frappe.whitelist(methods=["POST"])
def preview_dates(values: dict | str):
	return worklists.preview(frappe.parse_json(values))


@frappe.whitelist(methods=["POST"])
def choose_date(name: str, day: str):
	return {"day": worklists.choose_date(name, day)}


@frappe.whitelist(methods=["POST"])
def stop_worklist(name: str, reason: str, cancel_pending: bool | int | str = False):
	return {"cancelled": tasks.stop_worklist(name, reason, bool(cint(cancel_pending)))}


@frappe.whitelist(methods=["POST"])
def restart_worklist(name: str):
	return {"name": worklists.restart(name).name}
