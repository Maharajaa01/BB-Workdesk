"""Serves the Work Desk app at /workdesk and /workdesk/<anything>.

workdesk.html is made by the frontend build. Signed-out visitors get the same page, and the app
shows its own sign-in screen.
"""

import frappe

no_cache = 1


def get_context(context):
	csrf_token = frappe.sessions.get_csrf_token()
	frappe.db.commit()  # the line above may have saved a new token in the session
	context.no_cache = 1
	context.boot = {"csrf_token": csrf_token, "is_guest": frappe.session.user == "Guest"}
	return context
