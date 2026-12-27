"""Who can see and do what. Every rule here is enforced on the server.

Visibility
----------
* HR, Manager, Senior Manager: every record.
* Employee: their own work, and mistakes recorded against them.
* Checker (any employee set as checker): the work they are set to check, and mistakes they
  recorded or that belong to that work.
* Weekly reviews: HR (view), Manager and Senior Manager only.
* Voice notes follow the record they are attached to.

The `has_permission` hooks can only take access away; the role must also allow it. Employees have
read-only roles on every DocType, so all their changes go through the app's API methods, which
call the `can_*` checks below first.
"""

import frappe
from frappe import _

from bb_workdesk.constants import (
	EMPLOYEE_ROLES,
	HR_ROLES,
	MANAGER_ROLES,
	MISTAKE,
	REVIEW,
	SENIOR_ROLES,
	TASK,
	WD_FILE_PARENTS,
	WORKLIST,
	CheckStatus,
	TaskStatus,
)

READ_TYPES = ("read", "select", "print", "email", "report", "export")
ALL, NOTHING = "", "1=0"


# ------------------------------------------------------------------ who is asking
def get_context(user: str | None = None) -> frappe._dict:
	"""The user's Work Desk capabilities and linked Active employee, worked out once per request."""
	user = user or frappe.session.user
	if not hasattr(frappe.local, "wd_context"):
		frappe.local.wd_context = {}
	cache = frappe.local.wd_context
	if user not in cache:
		roles = set(frappe.get_roles(user))
		is_admin = user == "Administrator"
		is_senior = bool(roles & set(SENIOR_ROLES)) or is_admin
		is_manager = bool(roles & set(MANAGER_ROLES)) or is_senior
		is_hr = bool(roles & set(HR_ROLES)) or is_admin
		cache[user] = frappe._dict(
			user=user,
			employee=get_employee(user),
			is_employee=bool(roles & set(EMPLOYEE_ROLES)),
			is_hr=is_hr,
			is_manager=is_manager,
			is_senior=is_senior,
			sees_all=is_hr or is_manager,
		)
	return cache[user]


def get_employee(user: str) -> str | None:
	if not user or user == "Guest":
		return None
	return frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")


# ------------------------------------------------------------------ list filters
def worklist_query(user=None, doctype=None):
	ctx = get_context(user)
	if ctx.sees_all:
		return ALL
	if not ctx.employee:
		return NOTHING
	me = frappe.db.escape(ctx.employee)
	return f"""(`tabWD Worklist`.employee = {me} or `tabWD Worklist`.checker = {me}
		or `tabWD Worklist`.name in (select worklist from `tabWD Task`
			where (employee = {me} or checker = {me}) and {_open_task_sql()}))"""


def _open_task_sql():
	"""Work still to be done or checked: its people keep access to the instructions and voice
	note even if the worklist has since moved to someone else."""
	pending, completed, unchecked = (
		frappe.db.escape(v) for v in (TaskStatus.PENDING, TaskStatus.COMPLETED, CheckStatus.NOT_CHECKED)
	)
	return f"(status = {pending} or (status = {completed} and check_status = {unchecked}))"


def task_query(user=None, doctype=None):
	ctx = get_context(user)
	if ctx.sees_all:
		return ALL
	if not ctx.employee:
		return NOTHING
	me = frappe.db.escape(ctx.employee)
	return f"(`tabWD Task`.employee = {me} or `tabWD Task`.checker = {me})"


def mistake_query(user=None, doctype=None):
	ctx = get_context(user)
	if ctx.sees_all:
		return ALL
	if not ctx.employee:
		return NOTHING
	me = frappe.db.escape(ctx.employee)
	return f"""(`tabWD Mistake`.employee = {me} or `tabWD Mistake`.identified_by = {me}
		or `tabWD Mistake`.task in (select name from `tabWD Task` where checker = {me}))"""


def review_query(user=None, doctype=None):
	return ALL if get_context(user).sees_all else NOTHING


def file_query(user=None, doctype=None):
	"""Frappe lists every file attached to a DocType the user's role can read. Limit files on
	Work Desk records to the records this user can actually see."""
	if get_context(user).sees_all:
		return ALL
	ours = ", ".join(frappe.db.escape(dt) for dt in WD_FILE_PARENTS)
	parts = [f"ifnull(`tabFile`.attached_to_doctype, '') not in ({ours})"]
	for doctype_, query in ((WORKLIST, worklist_query), (MISTAKE, mistake_query)):
		parts.append(
			f"""(`tabFile`.attached_to_doctype = {frappe.db.escape(doctype_)}
				and `tabFile`.attached_to_name in (select name from `tab{doctype_}` where {query(user)}))"""
		)
	return f"({' or '.join(parts)})"


# ------------------------------------------------------------------ single records
def has_worklist_permission(doc, ptype="read", user=None, **kwargs):
	ctx = get_context(user)
	if ctx.sees_all:
		return True
	if ptype not in READ_TYPES or not ctx.employee:
		return False
	if ctx.employee in (doc.employee, doc.checker):
		return True
	return True if _has_open_task(doc.name, ctx.employee) else False


def _has_open_task(worklist, employee):
	task = frappe.qb.DocType(TASK)
	return bool(
		frappe.qb.from_(task)
		.select(task.name)
		.where(task.worklist == worklist)
		.where((task.employee == employee) | (task.checker == employee))
		.where(
			(task.status == TaskStatus.PENDING)
			| ((task.status == TaskStatus.COMPLETED) & (task.check_status == CheckStatus.NOT_CHECKED))
		)
		.limit(1)
		.run()
	)


def has_task_permission(doc, ptype="read", user=None, **kwargs):
	if ptype not in READ_TYPES:
		return False
	ctx = get_context(user)
	if ctx.sees_all:
		return True
	return True if ctx.employee and ctx.employee in (doc.employee, doc.checker) else False


def has_mistake_permission(doc, ptype="read", user=None, **kwargs):
	if ptype not in READ_TYPES:
		return False
	ctx = get_context(user)
	if ctx.sees_all:
		return True
	if not ctx.employee:
		return False
	if ctx.employee in (doc.employee, doc.identified_by):
		return True
	if doc.task and frappe.db.get_value(TASK, doc.task, "checker") == ctx.employee:
		return True
	return False


def has_review_permission(doc, ptype="read", user=None, **kwargs):
	return True if ptype in READ_TYPES and get_context(user).sees_all else False


# ------------------------------------------------------------------ actions
def can_edit_worklists(user=None) -> bool:
	return get_context(user).sees_all


def can_cancel_work(user=None) -> bool:
	return get_context(user).sees_all


def can_remove_work(user=None) -> bool:
	return get_context(user).is_manager


def can_review_week(user=None) -> bool:
	return get_context(user).is_manager


def can_complete_task(task, user=None) -> bool:
	ctx = get_context(user)
	return bool(ctx.employee) and task.employee == ctx.employee


def can_check_task(task, user=None) -> bool:
	"""The task's checker, HR or a manager, but never the person whose work it is."""
	ctx = get_context(user)
	if not ctx.employee or task.employee == ctx.employee:
		return False
	return ctx.sees_all or task.checker == ctx.employee


def can_record_mistake(employee, task=None, user=None) -> bool:
	"""Without a task, a checker may record a mistake only for someone whose work they check."""
	ctx = get_context(user)
	if not ctx.employee or employee == ctx.employee:
		return False
	if task:
		return task.employee == employee and can_check_task(task, user)
	return ctx.sees_all or bool(
		frappe.db.exists(WORKLIST, {"employee": employee, "checker": ctx.employee, "is_active": 1})
	)


def can_answer_mistake(mistake, user=None) -> bool:
	ctx = get_context(user)
	return bool(ctx.employee) and mistake.employee == ctx.employee


def can_decide_mistake(mistake, user=None) -> bool:
	"""A manager who neither recorded the mistake nor had it recorded against them."""
	ctx = get_context(user)
	if not ctx.is_manager:
		return False
	return ctx.employee is None or ctx.employee not in (mistake.employee, mistake.identified_by)


def require(allowed: bool):
	if not allowed:
		frappe.throw(_("You are not allowed to do this."), frappe.PermissionError)


def check_app_permission():
	"""Shows the Work Desk tile on the apps screen only to HR, managers and linked employees."""
	ctx = get_context()
	return ctx.user != "Guest" and bool(ctx.sees_all or ctx.employee)
