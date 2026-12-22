"""The weekly cross-check: people with no mistakes, and checkers who noted none."""

import frappe
from frappe import _
from frappe.utils import add_days, date_diff, getdate, now_datetime, today

from bb_workdesk import permissions
from bb_workdesk.constants import (
	MISTAKE,
	REVIEW,
	SETTINGS,
	TASK,
	CheckStatus,
	MistakeStatus,
	ReviewResult,
	ReviewType,
	TaskStatus,
)
from bb_workdesk.services import team
from bb_workdesk.services.tasks import week_range

MAX_CATCH_UP_WEEKS = 8


# ------------------------------------------------------------------ creating them
def run_daily():
	"""Runs every night and does something only when a week has just ended (or was missed)."""
	last_week = getdate(week_range(add_days(today(), -7))[0])
	done = frappe.db.get_single_value(SETTINGS, "reviews_created_for")
	start = last_week
	if done:
		missed = min(date_diff(last_week, done) // 7, MAX_CATCH_UP_WEEKS)
		if missed < 1:
			return
		start = getdate(add_days(last_week, -7 * (missed - 1)))
	while start <= last_week:
		create_for_week(start)
		frappe.db.set_single_value(SETTINGS, "reviews_created_for", start)
		frappe.db.commit()  # a finished week stays done if a later one fails
		start = getdate(add_days(start, 7))


def create_for_week(start) -> int:
	start = getdate(start)
	end = getdate(add_days(start, 6))
	created = 0
	for review_type, employees in (
		(ReviewType.EMPLOYEE, clean_employees(start, end)),
		(ReviewType.CHECKER, silent_checkers(start, end)),
	):
		have = set(
			frappe.get_all(REVIEW, {"week_start": start, "review_type": review_type}, pluck="employee")
		)
		for employee in sorted(employees - have):
			# system work: nobody's role may create reviews directly
			frappe.get_doc(
				{
					"doctype": REVIEW,
					"week_start": start,
					"week_end": end,
					"review_type": review_type,
					"employee": employee,
				}
			).insert(ignore_permissions=True)
			created += 1
	return created


def clean_employees(start, end, active_only=True) -> set:
	"""Had work due that week, and no mistake that still stands."""
	had_work = set(
		frappe.get_all(
			TASK,
			{
				"due_date": ["between", [start, end]],
				"status": ["in", [TaskStatus.PENDING, TaskStatus.COMPLETED]],
			},
			pluck="employee",
			distinct=True,
		)
	)
	people = _active(had_work) if active_only else had_work
	return people - _people_in_mistakes("employee", start, end, count_dismissed=False)


def silent_checkers(start, end, active_only=True) -> set:
	"""Had finished work to check that week, and recorded nothing."""
	had_checks = set(
		frappe.get_all(
			TASK,
			{
				"completed_on": ["between", [start, end]],
				"status": TaskStatus.COMPLETED,
				"checker": ["is", "set"],
			},
			pluck="checker",
			distinct=True,
		)
	)
	people = _active(had_checks) if active_only else had_checks
	return people - _people_in_mistakes("identified_by", start, end, count_dismissed=True)


def _active(employees) -> set:
	return set(
		frappe.get_all("Employee", {"name": ["in", list(employees) or [""]], "status": "Active"}, pluck="name")
	)


def _people_in_mistakes(field, start, end, count_dismissed) -> set:
	"""A mistake belongs to a week by its own date or by its task's due date, because Friday's work
	is often checked on Monday."""
	mistake, task = frappe.qb.DocType(MISTAKE), frappe.qb.DocType(TASK)
	query = (
		frappe.qb.from_(mistake)
		.left_join(task)
		.on(task.name == mistake.task)
		.select(mistake[field])
		.distinct()
		.where(mistake.mistake_date[start:end] | task.due_date[start:end])
	)
	if not count_dismissed:
		query = query.where(mistake.status != MistakeStatus.DISMISSED)
	return {row[0] for row in query.run()}


# ------------------------------------------------------------------ screens
def listing(week_start=None) -> dict:
	permissions.require(permissions.get_context().sees_all)
	weeks = frappe.get_all(
		REVIEW, fields=["week_start", "week_end"], distinct=True, order_by="week_start desc", limit=26
	)
	if not weeks:
		return {"weeks": [], "week_start": None, "reviews": []}
	chosen = getdate(week_start) if week_start else _week_to_show(weeks)
	review, person = frappe.qb.DocType(REVIEW), frappe.qb.DocType("Employee")
	rows = (
		frappe.qb.from_(review)
		.left_join(person)
		.on(person.name == review.employee)
		.select(review.name, review.review_type, review.employee, person.employee_name, review.result)
		.where(review.week_start == chosen)
		.orderby(person.employee_name)
		.run(as_dict=True)
	)
	rows.sort(key=lambda row: row.result != ReviewResult.PENDING)
	return {"weeks": weeks, "week_start": chosen, "reviews": rows}


def _week_to_show(weeks):
	"""The oldest week that still has something to review, or the newest week."""
	oldest = frappe.get_all(
		REVIEW, {"result": ReviewResult.PENDING}, pluck="week_start", order_by="week_start asc", limit=1
	)
	listed = {row.week_start for row in weeks}
	return oldest[0] if oldest and oldest[0] in listed else weeks[0].week_start


def details(name) -> dict:
	permissions.require(permissions.get_context().sees_all)
	doc = frappe.get_doc(REVIEW, name)
	is_checker = doc.review_type == ReviewType.CHECKER
	if is_checker:
		tasks = team.tasks(
			lambda task: (task.checker == doc.employee)
			& (task.status == TaskStatus.COMPLETED)
			& (task.completed_on >= doc.week_start)
			& (task.completed_on < add_days(doc.week_end, 1))
		)
	else:
		tasks = team.tasks(
			lambda task: (task.employee == doc.employee)
			& task.due_date[doc.week_start : doc.week_end]
			& (task.status != TaskStatus.REMOVED)
		)
	return {
		"name": doc.name,
		"week_start": doc.week_start,
		"week_end": doc.week_end,
		"is_checker": is_checker,
		"employee": doc.employee,
		"employee_name": frappe.db.get_value("Employee", doc.employee, "employee_name"),
		"result": doc.result,
		"remarks": doc.remarks,
		"voice_note": doc.voice_note,
		"reviewer_name": doc.reviewed_by and frappe.utils.get_fullname(doc.reviewed_by),
		"reviewed_on": doc.reviewed_on,
		"tasks": tasks,
		"unchecked": sum(task.check_status == CheckStatus.NOT_CHECKED for task in tasks) if is_checker else 0,
		"can_review": can_review(doc),
	}


def can_review(doc) -> bool:
	return permissions.can_review_week() and permissions.get_context().employee != doc.employee


def submit(name, correct: bool, remarks=None, voice_note=None):
	doc = frappe.get_doc(REVIEW, name, for_update=True)
	permissions.require(can_review(doc))
	if doc.result != ReviewResult.PENDING:
		frappe.throw(_("This has already been reviewed."))
	doc.result = ReviewResult.CORRECT if correct else ReviewResult.NOT_CORRECT
	doc.remarks = (remarks or "").strip()
	doc.voice_note = voice_note or None
	doc.reviewed_by = frappe.session.user
	doc.reviewed_on = now_datetime()
	# only a manager, and never about themselves, reaches this line
	doc.save(ignore_permissions=True)
	return doc
