"""The six reports. The screen and the Excel file are made from the same rows.

HR and managers see everyone. Other staff get only the first three, and only their own numbers.
Only accepted and upheld mistakes are ever added up; mistakes still waiting are in their own columns.
"""

from io import BytesIO

import frappe
from frappe import _
from frappe.query_builder import Case
from frappe.query_builder.functions import Count, Sum
from frappe.utils import add_days, add_months, format_date, get_first_day, get_last_day, getdate, today

from bb_workdesk import permissions
from bb_workdesk.constants import (
	MISTAKE,
	REVIEW,
	TASK,
	WORKLIST,
	CheckStatus,
	Frequency,
	MistakeStatus,
	ReviewResult,
	ReviewType,
	TaskStatus,
)
from bb_workdesk.services import reviews
from bb_workdesk.services.tasks import CONFIRMED, pending_on, week_range

SCREEN_ROWS = 300
OWN = ("pending", "weekly-mistakes", "monthly-mistakes")


def titles() -> dict:
	return {
		"pending": _("Pending work by day"),
		"weekly-mistakes": _("Weekly mistakes"),
		"monthly-mistakes": _("Monthly mistakes"),
		"no-mistakes": _("Employees with no mistakes"),
		"silent-checkers": _("Checkers who noted no mistakes"),
		"no-voice": _("Worklists without a voice note"),
	}


def available() -> list[dict]:
	ctx = permissions.get_context()
	permissions.require(ctx.sees_all or bool(ctx.employee))
	return [{"key": key, "title": title} for key, title in titles().items() if ctx.sees_all or key in OWN]


def run(key, day=None, employee=None) -> dict:
	ctx = permissions.get_context()
	if key not in REPORTS:
		frappe.throw(_("This report does not exist."), frappe.DoesNotExistError)
	if not ctx.sees_all:
		permissions.require(bool(ctx.employee) and key in OWN)
		employee = ctx.employee  # whatever was asked for
	period, build = REPORTS[key]
	if not day:
		# the reviews are about a finished week
		day = add_days(today(), -7) if key in ("no-mistakes", "silent-checkers") else today()
	start, end = _range(period, getdate(day))
	columns, rows, total = build(start, end, employee or None)
	return {
		"key": key,
		"title": titles()[key],
		"period": period,
		"start": start,
		"end": end,
		"today": today(),
		"previous": add_months(start, -1) if period == "month" else add_days(start, -1),
		"next": add_days(end, 1) if end < getdate(today()) else None,
		"employee": employee or None,
		"columns": [{"key": k, "label": label, "type": kind} for k, label, kind in columns],
		"rows": rows,
		"total": total,
	}


def for_screen(key, day=None, employee=None) -> dict:
	report = run(key, day, employee)
	report["row_count"] = len(report["rows"])
	report["rows"] = report["rows"][:SCREEN_ROWS]
	return report


def _range(period, day):
	if period == "week":
		return tuple(getdate(value) for value in week_range(day))
	if period == "month":
		return getdate(get_first_day(day)), getdate(get_last_day(day))
	return day, day


def _names(employees) -> dict:
	employees = list({e for e in employees if e})
	if not employees:
		return {}
	return dict(
		frappe.get_all("Employee", {"name": ["in", employees]}, ["name", "employee_name"], as_list=True)
	)


def _by_name(rows):
	return sorted(rows, key=lambda row: (row["employee_name"] or "").strip().lower())


# ------------------------------------------------------------------ 1. pending on a day
def _pending(start, _end, employee):
	rows = pending_on(start, employee)
	names = _names(row.employee for row in rows)
	out = [
		{
			"employee_name": names.get(row.employee),
			"title": row.title,
			"frequency": _(row.frequency) if row.frequency else "",
			"due_date": row.due_date,
			"days": row.days_pending,
		}
		for row in rows
	]
	columns = [
		("employee_name", _("Employee"), "name"),
		("title", _("Work"), "text"),
		("frequency", _("How often"), "text"),
		("due_date", _("Due"), "date"),
		("days", _("Days pending"), "number"),
	]
	return columns, _by_name(out), {"label": _("Pending work"), "value": len(out)}


# ------------------------------------------------------------------ 2 and 3. mistakes
def _mistake_counts(start, end, employee, *more_fields):
	m = frappe.qb.DocType(MISTAKE)

	def count(*statuses):
		return Sum(Case().when(m.status.isin(statuses), 1).else_(0))

	fields = [m.employee, *[m[field] for field in more_fields]]
	query = (
		frappe.qb.from_(m)
		.select(
			*fields,
			count(*CONFIRMED).as_("confirmed"),
			count(MistakeStatus.PENDING).as_("waiting"),
			count(MistakeStatus.ESCALATED).as_("deciding"),
		)
		.where(m.mistake_date[start:end])
		.where(m.status != MistakeStatus.DISMISSED)
		.groupby(*fields)
	)
	if employee:
		query = query.where(m.employee == employee)
	return query.run(as_dict=True)


COUNT_FIELDS = ("confirmed", "waiting", "deciding")


def _count_columns():
	return [
		("confirmed", _("Confirmed mistakes"), "number"),
		("waiting", _("Waiting for reply"), "number"),
		("deciding", _("Manager to decide"), "number"),
	]


def _profile_link(employee, period, start):
	if permissions.get_context().sees_all:
		return f"/team/{employee}?period={period}&day={start}&show=confirmed"
	return None


def _most_first(rows):
	return sorted(_by_name(rows), key=lambda row: -row["confirmed"])


def _weekly(start, end, employee):
	counts = _mistake_counts(start, end, employee)
	names = _names(row.employee for row in counts)
	rows = [
		{
			"employee_name": names.get(row.employee),
			**{field: int(row[field]) for field in COUNT_FIELDS},
			"link": _profile_link(row.employee, "week", start),
		}
		for row in counts
	]
	columns = [("employee_name", _("Employee"), "name"), *_count_columns()]
	return columns, _most_first(rows), _confirmed_total(rows)


def _monthly(start, end, employee):
	counts = _mistake_counts(start, end, employee, "identified_by")
	names = _names([value for row in counts for value in (row.employee, row.identified_by)])
	people: dict = {}
	for row in counts:
		person = people.setdefault(
			row.employee,
			{
				"employee_name": names.get(row.employee),
				**dict.fromkeys(COUNT_FIELDS, 0),
				"found_by": {},
				"link": _profile_link(row.employee, "month", start),
			},
		)
		for field in COUNT_FIELDS:
			person[field] += int(row[field])
		if row.confirmed:
			person["found_by"][names.get(row.identified_by) or row.identified_by] = int(row.confirmed)
	for person in people.values():
		found = sorted(person["found_by"].items(), key=lambda item: (-item[1], item[0]))
		person["found_by"] = ", ".join(f"{name.strip()} ({count})" for name, count in found)
	rows = list(people.values())
	confirmed, *others = _count_columns()
	columns = [("employee_name", _("Employee"), "name"), confirmed, ("found_by", _("Identified by"), "names"), *others]
	return columns, _most_first(rows), _confirmed_total(rows)


def _confirmed_total(rows):
	return {"label": _("Confirmed mistakes"), "value": sum(row["confirmed"] for row in rows)}


# ------------------------------------------------------------------ 4 and 5. the weekly cross-check
def _reviewed(start, review_type) -> dict:
	rows = frappe.get_all(
		REVIEW, {"week_start": start, "review_type": review_type}, ["employee", "result", "remarks"]
	)
	return {row.employee: row for row in rows}


def _with_result(people, start, review_type, employee, counts):
	"""People who fit the list now, and those a manager marked Not Correct (a missed mistake that was
	recorded later must not hide the review)."""
	reviewed = _reviewed(start, review_type)
	people = set(people) | {e for e, row in reviewed.items() if row.result == ReviewResult.NOT_CORRECT}
	if employee:
		people &= {employee}
	names = _names(people)
	labels = {ReviewResult.CORRECT: _("Correct"), ReviewResult.NOT_CORRECT: _("Not correct")}
	rows = []
	for person in people:
		review = reviewed.get(person) or frappe._dict()
		rows.append(
			{
				"employee_name": names.get(person),
				**counts.get(person, {}),
				"result": labels.get(review.result, _("Not reviewed yet")),
				"remarks": review.remarks or "",
			}
		)
	return _by_name(rows)


def _task_counts(field, condition, **columns) -> dict:
	task = frappe.qb.DocType(TASK)
	fields = [expression(task).as_(name) for name, expression in columns.items()]
	query = frappe.qb.from_(task).select(task[field].as_("person"), *fields)
	rows = query.where(condition(task)).groupby(task[field]).run(as_dict=True)
	return {row.pop("person"): {name: int(row[name]) for name in columns} for row in rows}


def _no_mistakes(start, end, employee):
	counts = _task_counts(
		"employee",
		lambda t: t.due_date[start:end] & t.status.isin([TaskStatus.PENDING, TaskStatus.COMPLETED]),
		tasks=lambda t: Count("*"),
	)
	people = reviews.clean_employees(start, end, active_only=False)
	rows = _with_result(people, start, ReviewType.EMPLOYEE, employee, counts)
	columns = [
		("employee_name", _("Employee"), "name"),
		("tasks", _("Work that week"), "number"),
		("result", _("Review result"), "text"),
		("remarks", _("Remarks"), "text"),
	]
	return columns, rows, {"label": _("Employees"), "value": len(rows)}


def _silent_checkers(start, end, employee):
	counts = _task_counts(
		"checker",
		lambda t: (t.status == TaskStatus.COMPLETED)
		& (t.completed_on >= start)
		& (t.completed_on < add_days(end, 1)),
		tasks=lambda t: Count("*"),
		checked=lambda t: Sum(Case().when(t.check_status != CheckStatus.NOT_CHECKED, 1).else_(0)),
	)
	people = reviews.silent_checkers(start, end, active_only=False)
	rows = _with_result(people, start, ReviewType.CHECKER, employee, counts)
	columns = [
		("employee_name", _("Checker"), "name"),
		("tasks", _("Work to check"), "number"),
		("checked", _("Checked"), "number"),
		("result", _("Review result"), "text"),
		("remarks", _("Remarks"), "text"),
	]
	return columns, rows, {"label": _("Checkers"), "value": len(rows)}


# ------------------------------------------------------------------ 6. no voice note
def _no_voice(day, _end, employee):
	"""Worklists still running on the chosen day."""
	w = frappe.qb.DocType(WORKLIST)
	query = (
		frappe.qb.from_(w)
		.select(w.name, w.title, w.employee, w.frequency)
		.where((w.is_active == 1) & (w.voice_note.isnull() | (w.voice_note == "")))
		.where(w.end_date.isnull() | (w.end_date >= day))
		.where((w.frequency != Frequency.ONE_TIME) | (w.one_time_date >= day))
		.orderby(w.title)
	)
	if employee:
		query = query.where(w.employee == employee)
	found = query.run(as_dict=True)
	names = _names(row.employee for row in found)
	rows = [
		{
			"employee_name": names.get(row.employee),
			"title": row.title,
			"frequency": _(row.frequency),
			"link": f"/worklists/{row.name}",
			"link_label": _("Add voice note"),
		}
		for row in found
	]
	columns = [
		("employee_name", _("Employee"), "name"),
		("title", _("Work"), "text"),
		("frequency", _("How often"), "text"),
	]
	return columns, _by_name(rows), {"label": _("Worklists"), "value": len(rows)}


REPORTS = {
	"pending": ("day", _pending),
	"weekly-mistakes": ("week", _weekly),
	"monthly-mistakes": ("month", _monthly),
	"no-mistakes": ("week", _no_mistakes),
	"silent-checkers": ("week", _silent_checkers),
	"no-voice": ("day", _no_voice),
}


# ------------------------------------------------------------------ Excel
def excel(key, day=None, employee=None) -> tuple[str, bytes]:
	from openpyxl import Workbook
	from openpyxl.styles import Alignment, Font, PatternFill
	from openpyxl.utils import get_column_letter

	report = run(key, day, employee)
	book = Workbook()
	sheet = book.active
	sheet.title = report["title"][:31]

	def write(row, column, value):
		cell = sheet.cell(row=row, column=column)
		cell.value = value
		if isinstance(value, str):
			cell.data_type = "s"  # typed text starting with "=" must never run as a formula
		return cell

	when = format_date(report["start"], "d MMM yyyy")
	if report["period"] != "day":
		when += " - " + format_date(report["end"], "d MMM yyyy")
	who = _names([report["employee"]]).get(report["employee"]) if report["employee"] else _("Everyone")
	write(1, 1, report["title"]).font = Font(bold=True, size=14)
	write(2, 1, f"{when} · {who}")
	write(3, 1, f"{report['total']['label']}: {report['total']['value']}")
	for column, field in enumerate(report["columns"], 1):
		cell = write(5, column, field["label"])
		cell.font = Font(bold=True, color="FFFFFF")
		cell.fill = PatternFill("solid", fgColor="2563EB")
		widest = len(field["label"])
		for index, row in enumerate(report["rows"], 6):
			value = row.get(field["key"])
			cell = write(index, column, value)
			if field["type"] == "date":
				cell.number_format = "dd mmm yyyy"
			elif field["type"] in ("text", "names"):
				cell.alignment = Alignment(wrap_text=True, vertical="top")
			widest = max(widest, len(str(value or "")))
		sheet.column_dimensions[get_column_letter(column)].width = min(widest + 3, 50)
	sheet.freeze_panes = "A6"
	output = BytesIO()
	book.save(output)
	return f"{key}-{report['start']}.xlsx", output.getvalue()
