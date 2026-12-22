"""Worklist calls used by the app. Permission checks are in the service functions."""

import frappe
from frappe.utils import cint

from bb_workdesk.services import tasks


@frappe.whitelist(methods=["POST"])
def stop_worklist(name: str, reason: str, cancel_pending: bool | int | str = False):
	return {"cancelled": tasks.stop_worklist(name, reason, bool(cint(cancel_pending)))}
