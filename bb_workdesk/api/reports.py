"""Report calls. Permission checks are in the service functions."""

import frappe

from bb_workdesk.services import reports


@frappe.whitelist(methods=["GET"])
def list_reports():
	return reports.available()


@frappe.whitelist(methods=["GET"])
def run_report(key: str, day: str | None = None, employee: str | None = None):
	return reports.for_screen(key, day, employee)


@frappe.whitelist(methods=["GET"])
def export_report(key: str, day: str | None = None, employee: str | None = None):
	name, content = reports.excel(key, day, employee)
	frappe.response["filename"] = name
	frappe.response["filecontent"] = content
	frappe.response["type"] = "binary"
