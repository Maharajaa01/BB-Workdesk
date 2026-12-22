"""Install and migrate setup. Safe to run any number of times; never gives a role to anyone."""

import frappe

from bb_workdesk.constants import ROLE_EMPLOYEE, ROLE_HR, ROLE_MANAGER, ROLE_SENIOR, SETTINGS

ROLES = {ROLE_EMPLOYEE: 0, ROLE_HR: 1, ROLE_MANAGER: 1, ROLE_SENIOR: 1}  # role: desk access
DEFAULTS = {"mistake_response_hours": 24, "max_voice_seconds": 120, "week_starts_on": "Monday", "enable_push": 1}


def before_install():
	create_roles()


def after_install():
	set_defaults()


def after_migrate():
	create_roles()
	set_defaults()


def create_roles():
	for role, desk_access in ROLES.items():
		if not frappe.db.exists("Role", role):
			# setup code, run only by bench
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": desk_access}).insert(
				ignore_permissions=True
			)


def set_defaults():
	"""Fill only settings that were never saved, so changes made by managers are kept."""
	for fieldname, value in DEFAULTS.items():
		if not frappe.db.exists("Singles", {"doctype": SETTINGS, "field": fieldname}):
			frappe.db.set_single_value(SETTINGS, fieldname, value)
