"""Overview and employee profiles, for HR and managers."""

import frappe
from frappe import _
from frappe.query_builder import Order
from frappe.query_builder.functions import Count
from frappe.utils import add_days, add_months, get_first_day, get_last_day, getdate, today

from bb_workdesk import permissions
from bb_workdesk.constants import (
	MISTAKE,
	REVIEW,
	TASK,
	MistakeStatus,
	ReviewResult,
	ReviewType,
	TaskStatus,
)
from bb_workdesk.services import mistakes, scheduling
from bb_workdesk.services.tasks import CONFIRMED, pending_label, was_pending_on, week_range

LIST_LIMIT = 500
PLAN_AHEAD_DAYS = 365


def tasks(condition, newest_first=False) -> list[dict]:
	"""Tasks with people's names, in one query. The caller checks who may see them."""
	task = frappe.qb.DocType(TASK)
	person, checker = (frappe.qb.DocType("Employee").as_(name) for name in ("person", "checker_person"))
	rows = (
		frappe.qb.from_(task)
		.left_join(person)
		.on(person.name == task.employee)
		.left_join(checker)
		.on(checker.name == task.checker)
		.select(
			task.name,
			task.title,
			task.employee,
			person.employee_name,
			checker.employee_name.as_("checker_name"),
			task.frequency,
			task.due_date,
			task.status,
			task.completed_on,
			task.check_status,
			task.no_work,
			task.close_reason,
		)
		.where(condition(task))
		.orderby(task.due_date, order=Order.desc if newest_first else Order.asc)
		.orderby(person.employee_name)
		.limit(LIST_LIMIT)
		.run(as_dict=True)
	)
	for row in rows:
		if row.status == TaskStatus.PENDING:
			row.update(pending_label(row.due_date))
	return rows


def people() -> list[dict]:
	"""Active staff, for choosing an employee or a checker."""
	permissions.require(permissions.get_context().sees_all)
	staff = frappe.get_all("Employee", {"status": "Active"}, ["name", "employee_name", "designation"])
	# some names were typed with a space in front
	return sorted(staff, key=lambda row: (row.employee_name or "").strip().lower())


# ------------------------------------------------------------------ overview
def overview() -> dict:
	staff = people()
	pending = _count_by_employee(
		TASK, lambda t: (t.status == TaskStatus.PENDING) & (t.due_date <= getdate(today()))
	)
	waiting = _count_by_employee(MISTAKE, lambda m: m.status == MistakeStatus.PENDING)
	return {
		"today": today(),
		"done_today": _count(TASK, _done_today),
		"pending": sum(pending.values()),
		"awaiting": sum(waiting.values()),
		"escalated": _count(MISTAKE, lambda m: m.status == MistakeStatus.ESCALATED),
		"nobody_to_decide": _nobody_to_decide(),
		"employees": [
			{
				"name": row.name,
				"employee_name": row.employee_name,
				"designation": row.designation,
				"pending": pending.get(row.name, 0),
				"awaiting": waiting.get(row.name, 0),
			}
			for row in staff
		],
	}


def _nobody_to_decide() -> int:
	"""Escalated mistakes where every manager is part of the mistake. Looked up again now, because a
	new manager may have joined since."""
	unassigned = frappe.get_all(
		MISTAKE,
		{"status": MistakeStatus.ESCALATED, "escalated_to": ["is", "not set"]},
		["name", "employee", "identified_by"],
	)
	return sum(mistakes.choose_decider(row) is None for row in unassigned)


def _done_today(task):
	return (task.status == TaskStatus.COMPLETED) & (task.completed_on >= getdate(today()))


def _count(doctype, condition) -> int:
	table = frappe.qb.DocType(doctype)
	return frappe.qb.from_(table).select(Count("*")).where(condition(table)).run()[0][0]


def _count_by_employee(doctype, condition) -> dict:
	table = frappe.qb.DocType(doctype)
	query = frappe.qb.from_(table).select(table.employee, Count("*"))
	return dict(query.where(condition(table)).groupby(table.employee).run())


def overview_list(kind) -> dict:
	"""The list behind one of the four numbers on the overview."""
	permissions.require(permissions.get_context().sees_all)
	if kind == "done":
		return {"tasks": tasks(_done_today)}
	if kind == "pending":
		return {"tasks": tasks(lambda t: (t.status == TaskStatus.PENDING) & (t.due_date <= getdate(today())))}
	if kind in ("awaiting", "escalated"):
		status = MistakeStatus.PENDING if kind == "awaiting" else MistakeStatus.ESCALATED
		return {"mistakes": mistakes.query(lambda m: m.status == status, *mistakes.OLDEST)}
	frappe.throw(_("This list does not exist."))


# ------------------------------------------------------------------ one employee
def _planned(employee, start, end) -> list[dict]:
	"""Work still to come, for looking ahead."""
	rows = scheduling.planned_work(employee, start, end)
	checkers = list({row["checker"] for row in rows if row["checker"]})
	names = (
		dict(frappe.get_all("Employee", {"name": ["in", checkers]}, ["name", "employee_name"], as_list=True))
		if checkers
		else {}
	)
	for row in rows:
		row["checker_name"] = names.get(row.pop("checker"))
	return rows


def period_range(period, day):
	day = getdate(day or today())
	if period == "day":
		return day, day
	if period == "week":
		return tuple(getdate(value) for value in week_range(day))
	if period == "month":
		return getdate(get_first_day(day)), getdate(get_last_day(day))
	frappe.throw(_("Please choose day, week or month."))


def profile(employee, period="month", day=None) -> dict:
	permissions.require(permissions.get_context().sees_all)
	person = frappe.db.get_value(
		"Employee", employee, ["name", "employee_name", "designation", "status"], as_dict=True
	)
	if not person:
		frappe.throw(_("This employee was not found."), frappe.DoesNotExistError)
	start, end = period_range(period, day)
	# a past period shows what was pending when it ended
	pending_day = min(end, getdate(today()))

	in_period = mistakes.query(
		lambda m: (m.employee == employee) & m.mistake_date[start:end], *mistakes.NEWEST
	)
	missed_checks = frappe.get_all(
		REVIEW,
		{
			"employee": employee,
			"review_type": ReviewType.CHECKER,
			"result": ReviewResult.NOT_CORRECT,
			"week_start": ["<=", end],
			"week_end": [">=", start],
		},
		["name", "week_start", "week_end", "remarks", "voice_note"],
		order_by="week_start desc",
	)
	return {
		"employee": person,
		"period": period,
		"start": start,
		"end": end,
		"today": today(),
		"previous": add_months(start, -1) if period == "month" else add_days(start, -1),
		"next": add_days(end, 1) if end < add_days(getdate(today()), PLAN_AHEAD_DAYS) else None,
		"planned": _planned(employee, start, end),
		"pending_day": pending_day,
		"pending": [] if start > pending_day else tasks(lambda t: (t.employee == employee) & was_pending_on(t, pending_day)),
		"tasks": tasks(
			lambda t: (t.employee == employee) & t.due_date[start:end] & (t.status != TaskStatus.REMOVED),
			newest_first=True,
		),
		"confirmed": [m for m in in_period if m.status in CONFIRMED],
		"awaiting": [m for m in in_period if m.status == MistakeStatus.PENDING],
		"escalated": [m for m in in_period if m.status == MistakeStatus.ESCALATED],
		"identified": mistakes.query(
			lambda m: (m.identified_by == employee) & m.mistake_date[start:end], *mistakes.NEWEST
		),
		"missed_checks": missed_checks,
		"is_me": permissions.get_context().employee == employee,
	}
