"""Notifications for the mistake flow: in Frappe, and on the phones of people who turned alerts on."""

import frappe

from bb_workdesk.constants import MISTAKE
from bb_workdesk.services import push


def user_of(employee) -> str | None:
	return employee and frappe.db.get_value("Employee", {"name": employee, "status": "Active"}, "user_id")


def send(users, subject, mistake, link):
	"""Tell each person once, but never the person who did it. A failed notification is logged and
	must not stop the work itself."""
	me = frappe.session.user
	for user in dict.fromkeys(u for u in users if u and u != me):
		if not frappe.db.get_value("User", user, "enabled"):
			continue
		frappe.db.savepoint("wd_notify")
		try:
			frappe.get_doc(
				{
					"doctype": "Notification Log",
					"type": "Alert",
					"for_user": user,
					"from_user": me,
					"subject": subject,
					"document_type": MISTAKE,
					"document_name": mistake,
					"link": link,
				}
			).insert(ignore_permissions=True)  # people cannot create notifications for others
			push.send(user, subject, link, key=f"{mistake}:{subject}")
		except Exception:
			frappe.db.rollback(save_point="wd_notify")
			frappe.log_error(title="Work Desk: notification not sent")
