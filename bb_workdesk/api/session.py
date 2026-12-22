"""What the app needs to know when it opens."""

import frappe

from bb_workdesk.constants import SETTINGS
from bb_workdesk.permissions import get_context
from bb_workdesk.services import mistakes, push


@frappe.whitelist(methods=["GET"])
def get_boot():
	ctx = get_context()
	employee = ctx.employee and frappe.db.get_value(
		"Employee", ctx.employee, ["name", "employee_name", "designation", "image"], as_dict=True
	)
	settings = frappe.get_cached_doc(SETTINGS)
	return {
		"user": ctx.user,
		"full_name": (employee and employee.employee_name) or frappe.utils.get_fullname(ctx.user),
		"employee": employee or None,
		"has_access": bool(ctx.employee) or ctx.sees_all,
		"is_checker": mistakes.is_checker(),
		"sees_all": ctx.sees_all,
		"is_hr": ctx.is_hr,
		"is_manager": ctx.is_manager,
		"is_senior": ctx.is_senior,
		"max_voice_seconds": settings.max_voice_seconds,
		"push": push.public_config(),
		# answered one by one before anything else opens
		"to_answer": mistakes.waiting_for_me(),
		"counts": mistakes.counts(),
	}
