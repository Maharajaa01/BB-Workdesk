"""Calls for the HR and manager screens. Permission checks are in the service functions."""

import frappe
from frappe.utils import cint

from bb_workdesk.services import reviews, team


@frappe.whitelist(methods=["GET"])
def people():
	return team.people()


@frappe.whitelist(methods=["GET"])
def overview():
	return team.overview()


@frappe.whitelist(methods=["GET"])
def overview_list(kind: str):
	return team.overview_list(kind)


@frappe.whitelist(methods=["GET"])
def employee_profile(employee: str, period: str = "month", day: str | None = None):
	return team.profile(employee, period, day)


@frappe.whitelist(methods=["GET"])
def weekly_reviews(week_start: str | None = None):
	return reviews.listing(week_start)


@frappe.whitelist(methods=["GET"])
def review_details(name: str):
	return reviews.details(name)


@frappe.whitelist(methods=["POST"])
def submit_review(name: str, correct: bool | int | str, remarks: str | None = None, voice_note: str | None = None):
	return {"name": reviews.submit(name, bool(cint(correct)), remarks, voice_note).name}
