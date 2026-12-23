from datetime import date
from unittest.mock import patch

import frappe
from frappe.utils import add_days, get_first_day, getdate, today

from bb_workdesk.api.mistakes import to_check
from bb_workdesk.api.tasks import cancel_task, carried_forward, mark_done, my_work, remove_tasks, undo_done
from bb_workdesk.api.worklists import choose_date, get_worklist, list_worklists, stop_worklist
from bb_workdesk.constants import TASK, WORKLIST
from bb_workdesk.services import scheduling, tasks
from bb_workdesk.tests.helpers import WorkdeskTestCase, as_user, email, emp, holiday_list, task, worklist

PEOPLE = {
	"asha": (),
	"bala": (),
	"checker": (),
	"hr": ("HR Manager",),
	"manager": ("Workdesk Manager",),
	"senior": ("Helpdesk Senior Manager",),
}
D = date



class ScheduleCase(WorkdeskTestCase):
	people = PEOPLE

	def plan(self, start, person="asha", **values):
		"""A worklist whose tasks were last created the day before `start`."""
		wl = worklist(person, "checker" if person != "checker" else None, **values)
		for name in frappe.get_all(TASK, {"worklist": wl.name}, pluck="name"):
			frappe.db.delete(TASK, {"name": name})  # by name: locks nothing the other test runs need
		frappe.db.set_value(
			WORKLIST, wl.name, {"start_date": start, "created_until": add_days(start, -1)}, update_modified=False
		)
		return wl.name

	def run_job(self, name, upto):
		return scheduling.create_tasks(upto, [name])

	def dates(self, name, field="scheduled_date"):
		return [getdate(d) for d in frappe.get_all(TASK, {"worklist": name}, pluck=field, order_by="scheduled_date")]


class TestCreation(ScheduleCase):
	def test_twice_makes_no_duplicates_and_missed_days_are_caught_up(self):
		name = self.plan(D(2026, 3, 2))
		self.assertEqual(self.run_job(name, D(2026, 3, 2)), 1)
		self.assertEqual(self.run_job(name, D(2026, 3, 2)), 0)
		self.assertEqual(self.run_job(name, D(2026, 3, 6)), 4)
		self.assertEqual(self.run_job(name, D(2026, 3, 6)), 0)
		self.assertEqual(self.dates(name), [D(2026, 3, d) for d in range(2, 7)])

	def test_a_lost_marker_still_makes_no_duplicates(self):
		name = self.plan(D(2026, 3, 2))
		self.run_job(name, D(2026, 3, 4))
		frappe.db.set_value(WORKLIST, name, "created_until", D(2026, 3, 1))
		self.assertEqual(self.run_job(name, D(2026, 3, 4)), 0)
		row = frappe.db.get_value(WORKLIST, name, "*", as_dict=True)
		self.assertFalse(scheduling._insert_task(row, D(2026, 3, 2), D(2026, 3, 2)))

	def test_a_short_lock_clash_is_retried(self):
		name = self.plan(D(2026, 3, 2))
		real, calls = scheduling._create_for, []

		def clash_once(*args):
			calls.append(1)
			if len(calls) == 1:
				raise frappe.QueryDeadlockError
			return real(*args)

		with patch.object(scheduling, "_create_for", clash_once), patch.object(frappe.db, "rollback"):
			self.assertEqual(self.run_job(name, D(2026, 3, 2)), 1)

	def test_new_worklist_due_today_has_a_task_at_once(self):
		wl = worklist("asha", "checker")
		self.assertEqual(self.dates(wl.name), [getdate(today())])
		row = frappe.get_all(TASK, {"worklist": wl.name}, ["title", "employee", "checker", "status"])[0]
		self.assertEqual(row, {"title": wl.title, "employee": emp("asha"), "checker": emp("checker"), "status": "Pending"})

	def test_hr_can_create_a_worklist_and_its_task(self):
		with as_user("hr"):
			doc = frappe.get_doc(
				{"doctype": WORKLIST, "title": "Lab keys", "employee": emp("asha"), "frequency": "Daily"}
			).insert()
		self.assertEqual(len(self.dates(doc.name)), 1)

	def test_future_start_creates_nothing_yet(self):
		wl = worklist("asha", start_date=add_days(today(), 3))
		self.assertEqual(self.dates(wl.name), [])

	def test_past_start_date_is_not_filled_in(self):
		wl = worklist("asha", start_date=add_days(today(), -10))
		self.assertEqual(self.dates(wl.name), [getdate(today())])

	def test_editing_does_not_rewrite_or_repeat_todays_task(self):
		wl = worklist("asha", "checker")
		wl.reload()
		wl.update({"title": "New title", "employee": emp("bala"), "end_date": add_days(today(), 30)})
		wl.save(ignore_permissions=True)
		self.assertEqual(
			frappe.get_all(TASK, {"worklist": wl.name}, ["title", "employee"]),
			[{"title": "Attendance register", "employee": emp("asha")}],
		)

	def test_restart_does_not_fill_in_the_stopped_days(self):
		name = self.plan(D(2026, 3, 2))
		frappe.db.set_value(WORKLIST, name, "is_active", 0)
		self.assertEqual(self.run_job(name, D(2026, 3, 9)), 0)
		wl = frappe.get_doc(WORKLIST, name)
		wl.is_active = 1
		wl.save(ignore_permissions=True)
		self.assertEqual(self.dates(name), [getdate(today())])

	def test_former_employee_gets_no_new_work(self):
		name = self.plan(D(2026, 3, 2))
		frappe.db.set_value("Employee", emp("asha"), "status", "Left")
		self.assertEqual(self.run_job(name, D(2026, 3, 4)), 0)

	def test_one_time(self):
		day = getdate(add_days(today(), 2))
		wl = worklist("asha", frequency="One Time", one_time_date=day)
		self.assertEqual(self.dates(wl.name), [])
		self.run_job(wl.name, add_days(day, 5))
		self.assertEqual(self.dates(wl.name), [day])
		with self.assertRaises(frappe.ValidationError):
			worklist("asha", frequency="One Time", one_time_date=add_days(today(), -1))


class TestDates(ScheduleCase):
	def test_weekly_days(self):
		name = self.plan(D(2026, 12, 21), frequency="Weekly", monday=1, thursday=1)
		self.run_job(name, D(2027, 1, 4))
		self.assertEqual(
			self.dates(name), [D(2026, 12, 21), D(2026, 12, 24), D(2026, 12, 28), D(2026, 12, 31), D(2027, 1, 4)]
		)

	def test_month_end(self):
		for wanted, expected in (
			(31, [D(2027, 1, 31), D(2027, 2, 28), D(2027, 3, 31), D(2027, 4, 30)]),
			(30, [D(2027, 1, 30), D(2027, 2, 28), D(2027, 3, 30), D(2027, 4, 30)]),
			(29, [D(2027, 1, 29), D(2027, 2, 28), D(2027, 3, 29), D(2027, 4, 29)]),
		):
			with self.subTest(wanted):
				name = self.plan(D(2027, 1, 1), frequency="Monthly", day_of_month=wanted)
				self.run_job(name, D(2027, 4, 30))
				self.assertEqual(self.dates(name), expected)

	def test_leap_year_february(self):
		name = self.plan(D(2028, 2, 1), frequency="Monthly", day_of_month=31)
		self.run_job(name, D(2028, 2, 29))
		self.assertEqual(self.dates(name), [D(2028, 2, 29)])

	def test_end_date(self):
		name = self.plan(D(2026, 3, 2))
		frappe.db.set_value(WORKLIST, name, "end_date", D(2026, 3, 3))
		self.run_job(name, D(2026, 3, 9))
		self.assertEqual(self.dates(name), [D(2026, 3, 2), D(2026, 3, 3)])


class TestHolidays(ScheduleCase):
	def give(self, name, person="asha"):
		frappe.db.set_value("Employee", emp(person), "holiday_list", name)

	def test_daily_is_skipped_and_weekly_monthly_move(self):
		# 14-16 Jan 2027 are holidays (Thu-Sat)
		self.give(holiday_list("PONGAL", "2027-01-01", "2027-12-31", "2027-01-14", "2027-01-15", "2027-01-16"))
		daily = self.plan(D(2027, 1, 13))
		weekly = self.plan(D(2027, 1, 13), frequency="Weekly", thursday=1)
		monthly = self.plan(D(2027, 1, 13), frequency="Monthly", day_of_month=15)
		for name in (daily, weekly, monthly):
			self.run_job(name, D(2027, 1, 17))
		self.assertEqual(self.dates(daily), [D(2027, 1, 13), D(2027, 1, 17)])
		for name, planned in ((weekly, D(2027, 1, 14)), (monthly, D(2027, 1, 15))):
			self.assertEqual(self.dates(name), [planned])
			self.assertEqual(self.dates(name, "due_date"), [D(2027, 1, 17)])

	def test_part_time_staff_get_daily_work_only_on_their_days(self):
		off = [D(2027, 2, d) for d in range(1, 29) if D(2027, 2, d).weekday() != 6]
		self.give(holiday_list("SUNDAYS", "2027-01-01", "2027-12-31", *off))
		name = self.plan(D(2027, 2, 1))
		self.run_job(name, D(2027, 2, 28))
		self.assertEqual(self.dates(name), [D(2027, 2, d) for d in (7, 14, 21, 28)])

	def test_company_default_is_used_when_own_list_is_missing_or_ended(self):
		company = frappe.db.get_value("Employee", emp("asha"), "company")
		default = holiday_list("DEFAULT", "2026-01-01", "2027-12-31", "2027-01-05")
		frappe.db.set_value("Company", company, "default_holiday_list", default)
		for own in (None, holiday_list("OLD", "2026-01-01", "2026-12-31")):
			with self.subTest(own):
				self.give(own)
				name = self.plan(D(2027, 1, 4))
				self.run_job(name, D(2027, 1, 6))
				self.assertEqual(self.dates(name), [D(2027, 1, 4), D(2027, 1, 6)])

	def test_one_time_keeps_its_date(self):
		day = add_days(today(), 1)
		self.give(holiday_list("ONE", "2020-01-01", "2035-12-31", day))
		wl = worklist("asha", frequency="One Time", one_time_date=day)
		self.run_job(wl.name, day)
		self.assertEqual(self.dates(wl.name, "due_date"), [getdate(day)])


class TestCarryForward(ScheduleCase):
	def pending(self, day):
		return [row.name for row in tasks.pending_on(day, emp("asha"))]

	def test_across_month_and_year_without_copies(self):
		t = task("asha", scheduled_date="2026-11-28", due_date="2026-11-28")
		self.assertEqual(self.pending("2026-11-27"), [])
		for day in ("2026-11-28", "2026-12-01", "2027-01-01", "2028-03-01"):
			self.assertEqual(self.pending(day), [t.name])
		self.assertEqual(str(frappe.db.get_value(TASK, t.name, "due_date")), "2026-11-28")

	def test_past_days_stay_correct_after_the_task_closes(self):
		for field in ("completed_on", "closed_on"):
			with self.subTest(field):
				t = task("asha", scheduled_date="2026-12-10", due_date="2026-12-10")
				frappe.db.set_value(TASK, t.name, field, "2026-12-12 23:59:59")
				self.assertIn(t.name, self.pending("2026-12-10"))
				self.assertIn(t.name, self.pending("2026-12-11"))
				self.assertNotIn(t.name, self.pending("2026-12-12"))
				self.assertNotIn(t.name, self.pending("2026-12-13"))

	def test_label(self):
		self.assertEqual(tasks.pending_label("2026-12-12", "2026-12-15")["pending_label"], "Pending from 12 Dec (3 days)")
		self.assertEqual(tasks.pending_label("2026-12-31", "2027-01-01")["pending_label"], "Pending from 31 Dec (1 day)")
		self.assertEqual(tasks.pending_label("2026-12-15", "2026-12-15")["pending_label"], "")

	def test_repeats_are_grouped(self):
		name = self.plan(D(2026, 3, 2))
		self.run_job(name, D(2026, 3, 4))
		groups = tasks.group_repeats(tasks.pending_on(D(2026, 3, 4), emp("asha")))
		self.assertEqual([(g.title, g.count, g.oldest_due_date) for g in groups], [("Attendance register", 3, D(2026, 3, 2))])


class TestCancel(ScheduleCase):
	def test_who_can_cancel(self):
		for user in ("asha", "checker"):
			t = task("asha", "checker")
			with self.subTest(user), as_user(user), self.assertRaises(frappe.PermissionError):
				cancel_task(t.name, "Not needed")
		for user in ("hr", "manager", "senior"):
			t = task("asha", "checker")
			with self.subTest(user), as_user(user):
				cancel_task(t.name, "Not needed")
			t.reload()
			self.assertEqual((t.status, t.close_reason), ("Cancelled", "Not needed"))
			self.assertEqual(t.closed_by, email(user))
			self.assertTrue(t.closed_on)

	def test_reason_and_pending_are_required(self):
		t = task("asha")
		with as_user("hr"):
			with self.assertRaises(frappe.ValidationError):
				cancel_task(t.name, "   ")
			cancel_task(t.name, "Not needed")
			with self.assertRaises(frappe.ValidationError):
				cancel_task(t.name, "Again")

	def test_stop_worklist(self):
		for cancel_pending, left in ((False, "Pending"), (True, "Cancelled")):
			with self.subTest(cancel_pending):
				wl = worklist("asha")
				with as_user("asha"), self.assertRaises(frappe.PermissionError):
					stop_worklist(wl.name, "Closed", cancel_pending)
				with as_user("hr"):
					with self.assertRaises(frappe.ValidationError):
						stop_worklist(wl.name, "", cancel_pending)
					self.assertEqual(stop_worklist(wl.name, "Closed", cancel_pending)["cancelled"], int(cancel_pending))
				self.assertEqual(frappe.db.get_value(TASK, {"worklist": wl.name}, "status"), left)
				self.assertEqual(self.run_job(wl.name, add_days(today(), 3)), 0)

	def test_desk_cannot_stop_without_a_reason(self):
		wl = worklist("asha")
		with as_user("hr"):
			doc = frappe.get_doc(WORKLIST, wl.name)
			doc.is_active = 0
			with self.assertRaises(frappe.ValidationError):
				doc.save()

	def test_every_other_status_change_is_refused(self):
		allowed = {
			("Pending", "Completed"), ("Pending", "Cancelled"), ("Pending", "Removed"), ("Completed", "Pending"),
		}
		statuses = ("Pending", "Completed", "Cancelled", "Removed")
		for old in statuses:
			for new in statuses:
				if old == new:
					continue
				with self.subTest(f"{old} -> {new}"):
					t = task("asha")
					frappe.db.set_value(TASK, t.name, "status", old)
					t.reload()
					t.update({"status": new, "close_reason": "x"})
					if (old, new) in allowed:
						t.save(ignore_permissions=True)
					else:
						with self.assertRaises(frappe.ValidationError):
							t.save(ignore_permissions=True)


class TestRemove(ScheduleCase):
	def old_task(self, **values):
		day = add_days(get_first_day(today()), -5)
		return task("asha", **{"scheduled_date": day, "due_date": day, **values})

	def test_last_month_screen(self):
		old, new = self.old_task(), task("asha")
		with as_user("manager"):
			found = {t.name for g in carried_forward(emp("asha")) for t in g.tasks}
		self.assertIn(old.name, found)
		self.assertNotIn(new.name, found)

	def test_only_managers(self):
		t = self.old_task()
		for user in ("asha", "checker", "hr"):
			with self.subTest(user), as_user(user):
				with self.assertRaises(frappe.PermissionError):
					remove_tasks([t.name], "Old")
				with self.assertRaises(frappe.PermissionError):
					carried_forward()

	def test_bulk_remove_keeps_history(self):
		docs = [self.old_task(), self.old_task()]
		with as_user("senior"):
			frappe.flags.in_test = False  # Frappe keeps no history during tests
			try:
				removed = remove_tasks(frappe.as_json([d.name for d in docs]), "Old term")["removed"]
			finally:
				frappe.flags.in_test = True
			self.assertEqual(removed, 2)
			self.assertEqual(carried_forward(emp("asha")), [])
		for doc in docs:
			doc.reload()
			self.assertEqual((doc.status, doc.close_reason, doc.closed_by), ("Removed", "Old term", email("senior")))
			self.assertTrue(frappe.db.exists("Version", {"ref_doctype": TASK, "docname": doc.name}))
		self.assertEqual(tasks.pending_on(today(), emp("asha")), [])

	def test_all_or_nothing(self):
		old, new = self.old_task(), task("asha")
		with as_user("manager"):
			for names, reason in (([old.name, new.name], "Old"), ([old.name], " "), ([], "Old")):
				with self.assertRaises(frappe.ValidationError):
					remove_tasks(names, reason)
		self.assertEqual(frappe.db.get_value(TASK, old.name, "status"), "Pending")


class TestDatesAndNoWork(ScheduleCase):
	def test_several_dates_of_the_month(self):
		for frequency in ("Weekly", "Monthly"):
			with self.subTest(frequency):
				name = self.plan(D(2027, 1, 1), frequency=frequency, dates_of_month="29, 8 15,22,8", monday=1)
				self.assertEqual(frappe.db.get_value(WORKLIST, name, ["dates_of_month", "monday"]), ("8,15,22,29", 0))
				self.run_job(name, D(2027, 2, 28))
				days = [D(2027, 1, d) for d in (8, 15, 22, 29)] + [D(2027, 2, d) for d in (8, 15, 22, 28)]
				self.assertEqual(self.dates(name), days)

	def test_wrong_dates_are_refused(self):
		for wrong in ("0", "32", "8,x", "-1"):
			with self.subTest(wrong), self.assertRaises(frappe.ValidationError):
				worklist("asha", frequency="Monthly", dates_of_month=wrong)

	def test_changing_the_plan_clears_the_old_one(self):
		wl = worklist("asha", frequency="Weekly", dates_of_month="8,15")
		wl.update({"dates_of_month": "", "friday": 1})
		wl.save(ignore_permissions=True)
		self.assertEqual((wl.dates_of_month, wl.friday), (None, 1))
		wl.update({"frequency": "Daily", "date_later": 1})
		wl.save(ignore_permissions=True)
		self.assertEqual((wl.date_later, wl.friday), (0, 0))

	def test_date_decided_later(self):
		wl = worklist("asha", "checker", frequency="Monthly", date_later=1)
		self.run_job(wl.name, add_days(today(), 40))
		self.assertEqual(self.dates(wl.name), [])
		day = add_days(today(), 3)
		with as_user("asha"), self.assertRaises(frappe.PermissionError):
			choose_date(wl.name, day)
		with as_user("hr"):
			choose_date(wl.name, day)
			for wrong in (day, add_days(today(), -1)):  # planned already, and in the past
				with self.subTest(wrong), self.assertRaises(frappe.ValidationError):
					choose_date(wl.name, wrong)
			row = next(w for w in list_worklists()["worklists"] if w.name == wl.name)
			self.assertEqual([getdate(d) for d in row.planned], [getdate(day)])
			self.assertEqual([getdate(d) for d in get_worklist(wl.name)["planned"]], [getdate(day)])
			with self.assertRaises(frappe.ValidationError):
				choose_date(worklist("asha").name, day)
		self.assertEqual(self.dates(wl.name, "due_date"), [getdate(day)])

	def test_nothing_before_a_later_start(self):
		wl = worklist("asha", frequency="Daily", start_date=add_days(today(), 5))
		self.assertEqual(self.dates(wl.name), [])
		self.run_job(wl.name, add_days(today(), 6))
		self.assertEqual(self.dates(wl.name), [getdate(add_days(today(), n)) for n in (5, 6)])
		later = worklist("asha", frequency="Weekly", date_later=1, start_date=add_days(today(), 5))
		with as_user("hr"), self.assertRaises(frappe.ValidationError):
			choose_date(later.name, today())

	def test_no_work_goes_to_the_checker(self):
		t = task("asha", "checker")
		with as_user("asha"):
			mark_done(t.name, no_work=1)
			self.assertEqual(my_work()["pending_count"], 0)
		with as_user("checker"):
			row = next(r for r in to_check()["tasks"] if r.name == t.name)
			self.assertEqual(row.no_work, 1)
		with as_user("asha"):
			undo_done(t.name)
		self.assertEqual(frappe.db.get_value(TASK, t.name, ["status", "no_work"]), ("Pending", 0))
