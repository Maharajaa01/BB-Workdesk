from unittest.mock import patch

import frappe
from frappe.utils import add_days, get_first_day, getdate, now_datetime, today

from bb_workdesk.api import team as api
from bb_workdesk.api import worklists as wl_api
from bb_workdesk.api.mistakes import record_mistake
from bb_workdesk.constants import MISTAKE, REVIEW, SETTINGS, TASK, WORKLIST
from bb_workdesk.services import reviews
from bb_workdesk.tests.helpers import (
	RUN,
	WorkdeskTestCase,
	as_user,
	email,
	emp,
	holiday_list,
	mistake,
	task,
	worklist,
)

PEOPLE = {
	"asha": (),
	"bala": (),
	"checker": (),
	"hr": ("HR Manager",),
	"manager": ("Workdesk Manager",),
	"senior": ("Workdesk Senior Manager",),
}
WEEK, END = "2026-03-02", "2026-03-08"  # Monday to Sunday


class TestTeam(WorkdeskTestCase):
	people = PEOPLE

	def row(self, name):
		return next(e for e in api.overview()["employees"] if e["name"] == emp(name))

	def test_staff_cannot_open_any_of_it(self):
		wl = worklist("asha", "checker")
		calls = (
			api.people,
			api.overview,
			lambda: api.overview_list("pending"),
			lambda: api.employee_profile(emp("asha")),
			api.weekly_reviews,
			wl_api.list_worklists,
			lambda: wl_api.get_worklist(wl.name),
			lambda: wl_api.save_worklist({"title": "x"}, wl.name),
			lambda: wl_api.preview_dates({}),
			lambda: wl_api.restart_worklist(wl.name),
		)
		for user in ("asha", "checker"):
			for i, call in enumerate(calls):
				with self.subTest(f"{user} {i}"), as_user(user), self.assertRaises(frappe.PermissionError):
					call()

	def test_overview_numbers_match_their_lists(self):
		with as_user("hr"):
			before = api.overview()
		late = task("asha", due_date=add_days(today(), -2))
		task("asha", due_date=add_days(today(), 3))  # not due yet
		done = task("bala", status="Completed", completed_on=now_datetime())
		waiting, escalated = mistake("asha", "checker"), mistake("asha", "checker")
		frappe.db.set_value(MISTAKE, escalated.name, "status", "Escalated")
		with as_user("hr"):
			after = api.overview()
			for key in ("done_today", "pending", "awaiting", "escalated"):
				self.assertEqual(after[key] - before[key], 1, key)
			self.assertEqual((self.row("asha")["pending"], self.row("asha")["awaiting"]), (1, 1))
			for kind, doc in (("pending", late), ("done", done), ("awaiting", waiting), ("escalated", escalated)):
				rows = next(iter(api.overview_list(kind).values()))
				self.assertIn(doc.name, [r.name for r in rows])

	def test_flags_mistakes_that_nobody_can_decide(self):
		from bb_workdesk.services import mistakes

		doc = mistake("asha", "checker")
		frappe.db.set_value(MISTAKE, doc.name, "status", "Escalated")
		with as_user("hr"):
			self.assertEqual(api.overview()["nobody_to_decide"], 0)
			with patch.object(mistakes, "choose_decider", lambda row: None):
				self.assertEqual(api.overview()["nobody_to_decide"], 1)

	def test_profile_numbers(self):
		pending = task("asha", due_date=today())
		task("asha", due_date=today(), status="Completed", completed_on=now_datetime())
		docs = {s: mistake("asha", "checker") for s in ("Accepted", "Upheld", "Escalated", "Dismissed")}
		for status, doc in docs.items():
			frappe.db.set_value(MISTAKE, doc.name, "status", status)
		waiting = mistake("asha", "checker")
		found = mistake("bala", "asha")
		with as_user("manager"):
			for period in ("day", "week", "month"):
				p = api.employee_profile(emp("asha"), period)
				names = lambda key: {row.name for row in p[key]}
				self.assertEqual(names("pending"), {pending.name})
				self.assertEqual(len(p["tasks"]), 2)
				self.assertEqual(names("confirmed"), {docs["Accepted"].name, docs["Upheld"].name})
				self.assertEqual(names("awaiting"), {waiting.name})
				self.assertEqual(names("escalated"), {docs["Escalated"].name})
				self.assertEqual(names("identified"), {found.name})

	def test_profile_of_a_past_month_shows_what_was_pending_then(self):
		month_start = get_first_day(today())
		old_day = add_days(month_start, -5)
		t = task("asha", due_date=old_day, status="Completed", completed_on=now_datetime())
		with as_user("hr"):
			past = api.employee_profile(emp("asha"), "month", str(old_day))
			now = api.employee_profile(emp("asha"), "month")
		self.assertEqual([r.name for r in past["pending"]], [t.name])
		self.assertEqual(now["pending"], [])
		self.assertEqual(getdate(past["next"]), getdate(month_start))
		self.assertGreater(getdate(now["next"]), getdate(today()))

	def test_looking_ahead_shows_planned_work_without_creating_it(self):
		first = get_first_day(add_days(today(), 60))
		days = [add_days(first, n) for n in range(28)]
		holiday_list("AHEAD", first, days[-1], days[7], days[8])  # the 8th and 9th
		frappe.db.set_value("Employee", emp("asha"), "holiday_list", f"WDTEST{RUN}-AHEAD")
		worklist("asha", "checker", title="Every day", start_date=first)
		worklist("asha", title="By date", frequency="Weekly", dates_of_month="8,15", start_date=first)
		worklist("asha", title="Undecided", frequency="Monthly", date_later=1)
		stopped = worklist("asha", title="Stopped", start_date=first)
		frappe.db.set_value(WORKLIST, stopped.name, "is_active", 0)
		before = frappe.db.count(TASK, {"employee": emp("asha")})
		with as_user("hr"):
			month = api.employee_profile(emp("asha"), "month", str(first))
			tenth = api.employee_profile(emp("asha"), "day", str(days[9]))
			far = api.employee_profile(emp("asha"), "month", str(add_days(today(), 400)))
		planned = {row["title"]: row for row in month["planned"]}
		self.assertEqual(set(planned), {"Every day", "By date"})
		self.assertEqual(planned["Every day"]["checker_name"], "checker")
		self.assertNotIn(str(days[7]), planned["Every day"]["dates"])
		self.assertEqual(planned["By date"]["dates"], [str(days[9]), str(days[14])])  # moved past the holidays
		self.assertEqual({row["title"] for row in tenth["planned"]}, {"Every day", "By date"})
		self.assertEqual((month["pending"], month["tasks"], far["next"]), ([], [], None))
		self.assertEqual(frappe.db.count(TASK, {"employee": emp("asha")}), before)


class TestWorklistScreens(WorkdeskTestCase):
	people = PEOPLE

	def test_save_edit_stop_restart(self):
		values = {"title": "Lab keys", "employee": emp("asha"), "checker": emp("checker"), "frequency": "Daily"}
		with as_user("hr"):
			name = wl_api.save_worklist(frappe.as_json({**values, "is_active": 0, "owner": "x"}))["name"]
			self.assertEqual(wl_api.get_worklist(name)["is_active"], 1)  # only the form's own fields count
			wl_api.save_worklist({"title": "Lab and store keys"}, name)
			row = next(w for w in wl_api.list_worklists()["worklists"] if w.name == name)
			self.assertEqual((row.title, row.employee_name, row.checker_name), ("Lab and store keys", "asha", "checker"))
			self.assertEqual(wl_api.get_worklist(name)["pending"], 1)
			wl_api.stop_worklist(name, "Not needed", 1)
			self.assertEqual(wl_api.get_worklist(name)["stop_reason"], "Not needed")
			wl_api.restart_worklist(name)
			self.assertEqual(wl_api.get_worklist(name)["is_active"], 1)

	def test_preview(self):
		with as_user("hr"):
			weekly = wl_api.preview_dates({"frequency": "Weekly", "monday": 1, "employee": emp("asha")})
			self.assertEqual(len(weekly), 4)
			self.assertTrue(all(getdate(d["due"]).weekday() == 0 for d in weekly))
			monthly = wl_api.preview_dates(
				{"frequency": "Monthly", "day_of_month": 31, "start_date": "2027-01-01", "employee": emp("asha")}
			)
			self.assertEqual([d["due"] for d in monthly], ["2027-01-31", "2027-02-28", "2027-03-31", "2027-04-30"])
			self.assertEqual(wl_api.preview_dates({"frequency": "Monthly"}), [])
			self.assertEqual(wl_api.preview_dates({"frequency": "Weekly"}), [])

	def test_week_has_days_and_dates(self):
		with as_user("hr"):
			week = wl_api.list_worklists()["week"]
		self.assertEqual(len(week), 7)
		self.assertIn(today(), [d["date"] for d in week])
		for day in week:
			self.assertEqual(getdate(day["date"]).strftime("%A").lower(), day["key"])


class TestWeeklyReview(WorkdeskTestCase):
	people = PEOPLE

	def finished(self, employee="asha", checker="checker", day="2026-03-04"):
		return task(
			employee, checker, scheduled_date=day, due_date=day, status="Completed", completed_on=f"{day} 15:00:00"
		)

	def made(self):
		reviews.create_for_week(WEEK)
		rows = frappe.get_all(REVIEW, {"week_start": WEEK}, ["employee", "review_type"])
		return {(r.employee, r.review_type.split()[0]) for r in rows}

	def test_people_without_mistakes_and_their_checkers(self):
		self.finished()
		self.assertEqual(self.made(), {(emp("asha"), "Employee"), (emp("checker"), "Checker")})
		self.assertEqual(reviews.create_for_week(WEEK), 0)

	def test_a_mistake_removes_both(self):
		mistake("asha", "checker", task=self.finished().name)  # recorded later, for that week's work
		self.assertEqual(self.made(), set())

	def test_a_dismissed_mistake(self):
		"""The employee is clean again, but the checker did note something."""
		doc = mistake("asha", "checker", mistake_date="2026-03-05", task=self.finished().name)
		frappe.db.set_value(MISTAKE, doc.name, "status", "Dismissed")
		self.assertEqual(self.made(), {(emp("asha"), "Employee")})

	def test_cancelled_work_and_other_weeks_do_not_count(self):
		t = self.finished()
		frappe.db.set_value(TASK, t.name, {"status": "Cancelled", "completed_on": None})
		self.finished("bala", day="2026-03-09")
		self.assertEqual(self.made(), set())

	def test_job_runs_once_a_week_and_catches_up(self):
		with patch.object(reviews, "create_for_week") as create, patch.object(reviews, "today", lambda: "2026-03-25"):
			frappe.db.set_single_value(SETTINGS, "reviews_created_for", "2026-03-02")
			reviews.run_daily()
			self.assertEqual([str(c.args[0]) for c in create.call_args_list], ["2026-03-09", "2026-03-16"])
			reviews.run_daily()
			self.assertEqual(create.call_count, 2)

	def review_of(self, name, kind="Employee"):
		return frappe.db.get_value(REVIEW, {"employee": emp(name), "review_type": ["like", f"{kind}%"]})

	def test_manager_reviews(self):
		t = self.finished()
		self.made()
		employee, checker = self.review_of("asha"), self.review_of("checker", "Checker")
		with as_user("hr"):
			self.assertEqual([r.name for r in api.review_details(employee)["tasks"]], [t.name])
			self.assertFalse(api.review_details(employee)["can_review"])
			with self.assertRaises(frappe.PermissionError):
				api.submit_review(employee, 1)
		with as_user("manager"):
			with self.assertRaises(frappe.ValidationError):
				api.submit_review(checker, 0, "  ")
			frappe.clear_messages()
			api.submit_review(checker, 0, "Register was not opened")
			api.submit_review(employee, 0)
			with self.assertRaises(frappe.ValidationError):
				api.submit_review(employee, 1)
			self.assertEqual(record_mistake(task=t.name, description="Missed names")["status"], "Pending Response")
			missed = api.employee_profile(emp("checker"), "month", "2026-03-20")["missed_checks"]
			self.assertEqual([m.remarks for m in missed], ["Register was not opened"])
		self.assertEqual(frappe.db.get_value(REVIEW, employee, "reviewed_by"), email("manager"))

	def test_nobody_reviews_themselves(self):
		self.finished("manager")
		self.made()
		name = self.review_of("manager")
		with as_user("manager"), self.assertRaises(frappe.PermissionError):
			api.submit_review(name, 1)
		with as_user("senior"):
			api.submit_review(name, 1)
