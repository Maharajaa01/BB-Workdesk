from datetime import datetime

import frappe
from frappe.utils import add_days, add_to_date, now_datetime, today

from bb_workdesk.api import mistakes as api
from bb_workdesk.api.session import get_boot
from bb_workdesk.constants import MISTAKE, SETTINGS, TASK
from bb_workdesk.services import mistakes
from bb_workdesk.services.scheduling import add_working_hours
from bb_workdesk.tests.helpers import (
	WorkdeskTestCase,
	as_user,
	email,
	emp,
	holiday_list,
	mistake,
	task,
	voice_file,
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


class MistakeCase(WorkdeskTestCase):
	people = PEOPLE

	def setUp(self):
		super().setUp()
		settings = frappe.get_doc(SETTINGS)
		settings.update({"default_manager": email("manager"), "default_senior_manager": email("senior")})
		settings.flags.ignore_links = True
		settings.save(ignore_permissions=True)
		self.addCleanup(frappe.clear_document_cache, SETTINGS, SETTINGS)

	def done_task(self, employee="asha", checker="checker"):
		return task(employee, checker, status="Completed", completed_on=now_datetime())

	def recorded(self, by="checker", employee="asha"):
		with as_user(by):
			name = api.record_mistake(task=self.done_task(employee).name, description="Two names missing")["name"]
		return frappe.get_doc(MISTAKE, name)

	def told(self, doc):
		return set(frappe.get_all("Notification Log", {"document_name": doc.name}, pluck="for_user"))

	def status(self, doc):
		return frappe.db.get_value(MISTAKE, doc.name, "status")


class TestChecking(MistakeCase):
	def test_list_has_only_finished_work_for_this_checker(self):
		mine, pending, others = self.done_task(), task("asha", "checker"), self.done_task("asha", "bala")
		with as_user("checker"):
			self.assertEqual([t.name for t in api.to_check()["tasks"]], [mine.name])
			self.assertEqual(api.counts()["to_check"], 1)
			api.mark_correct(mine.name)
			self.assertEqual(api.to_check()["tasks"], [])
			with self.assertRaises(frappe.ValidationError):
				api.mark_correct(pending.name)
			with self.assertRaises(frappe.PermissionError):
				api.mark_correct(others.name)
			with self.assertRaises(frappe.ValidationError):
				api.record_mistake(task=mine.name, description="Too late")
		self.assertEqual(
			frappe.db.get_value(TASK, mine.name, ["check_status", "checked_by"]), ("Correct", emp("checker"))
		)

	def test_record_on_a_task(self):
		doc = self.recorded()
		self.assertEqual((doc.employee, doc.identified_by, doc.status), (emp("asha"), emp("checker"), "Pending Response"))
		self.assertEqual(frappe.db.get_value(TASK, doc.task, "check_status"), "Mistake Found")
		self.assertEqual(self.told(doc), {email("asha")})

	def test_needs_words_or_voice(self):
		t = self.done_task()
		with as_user("checker"):
			with self.assertRaises(frappe.ValidationError):
				api.record_mistake(task=t.name, description="  ")
			doc = api.record_mistake(task=t.name, voice_note=voice_file("checker").file_url)
		self.assertTrue(frappe.db.get_value(MISTAKE, doc["name"], "voice_note"))

	def test_without_a_task(self):
		worklist("asha", "checker")
		with as_user("checker"):
			self.assertEqual([p.name for p in api.to_check()["people"]], [emp("asha")])
			self.assertTrue(api.record_mistake(employee=emp("asha"), description="Late to class"))
			with self.assertRaises(frappe.PermissionError):
				api.record_mistake(employee=emp("bala"), description="Not mine to check")
			with self.assertRaises(frappe.ValidationError):
				api.record_mistake(employee=emp("asha"), description="x", mistake_date=add_days(today(), 1))
		with as_user("bala"), self.assertRaises(frappe.PermissionError):
			api.record_mistake(employee=emp("asha"), description="x")

	def test_management_can_find_a_missed_mistake(self):
		t = self.done_task()
		with as_user("checker"):
			api.mark_correct(t.name)
		with as_user("manager"):
			self.assertEqual(api.record_mistake(task=t.name, description="Missed")["status"], "Pending Response")


class TestReply(MistakeCase):
	def test_shown_when_the_app_opens_until_answered(self):
		first, second = self.recorded(), self.recorded()
		with as_user("asha"):
			waiting = get_boot()["to_answer"]
			self.assertEqual({m.name for m in waiting}, {first.name, second.name})
			self.assertEqual((waiting[0].finder_name, waiting[0].task_title), ("checker", "Attendance register"))
			api.accept(first.name)
			api.deny(second.name, "I was on leave")
			self.assertEqual(get_boot()["to_answer"], [])
		with as_user("checker"):
			self.assertEqual(get_boot()["to_answer"], [])

	def test_accept(self):
		doc = self.recorded()
		with as_user("asha"):
			api.accept(doc.name)
			with self.assertRaises(frappe.ValidationError):
				api.deny(doc.name, "Changed my mind")
		self.assertEqual(self.status(doc), "Accepted")

	def test_deny_needs_a_reason_and_goes_to_the_manager(self):
		doc = self.recorded()
		with as_user("asha"):
			with self.assertRaises(frappe.ValidationError):
				api.deny(doc.name, "  ")
			api.deny(doc.name, voice_note=voice_file("asha").file_url)
		doc.reload()
		self.assertEqual((doc.status, doc.escalation_reason, doc.escalated_to), ("Escalated", "Denied", email("manager")))
		self.assertIn(email("manager"), self.told(doc))

	def test_only_the_employee_can_answer(self):
		doc = self.recorded()
		for user in ("bala", "checker", "hr", "manager", "senior"):
			with self.subTest(user), as_user(user):
				for call in (lambda: api.accept(doc.name), lambda: api.deny(doc.name, "x")):
					with self.assertRaises(frappe.PermissionError):
						call()


class TestEscalation(MistakeCase):
	def test_only_overdue_mistakes_escalate(self):
		late, fresh = self.recorded(), self.recorded()
		frappe.db.set_value(MISTAKE, late.name, "respond_by", add_to_date(now_datetime(), minutes=-1))
		mistakes.escalate_overdue()
		late.reload()
		self.assertEqual((late.status, late.escalation_reason), ("Escalated", "No Response"))
		self.assertIn(email("manager"), self.told(late))
		self.assertEqual(self.status(fresh), "Pending Response")

	def test_late_answer_before_the_job_runs(self):
		doc = self.recorded()
		frappe.db.set_value(MISTAKE, doc.name, "respond_by", add_to_date(now_datetime(), minutes=-1))
		with as_user("asha"):
			self.assertEqual(api.accept(doc.name)["status"], "Escalated")
		self.assertEqual(frappe.db.get_value(MISTAKE, doc.name, "escalation_reason"), "No Response")

	def test_goes_to_the_senior_manager_when_the_manager_is_involved(self):
		for doc in (self.recorded(by="manager"), mistake("manager", "checker")):
			self.assertEqual(mistakes.choose_decider(doc), email("senior"))

	def test_both_involved_goes_to_someone_else(self):
		chosen = mistakes.choose_decider(mistake("manager", "senior"))
		self.assertNotIn(chosen, (email("manager"), email("senior")))

	def test_reply_time(self):
		tuesday = datetime(2027, 2, 2, 15, 0)
		self.assertEqual(add_working_hours(emp("asha"), tuesday, 24), datetime(2027, 2, 3, 15, 0))
		off = [f"2027-02-{d:02}" for d in range(1, 29) if datetime(2027, 2, d).weekday() != 6]
		sundays = holiday_list("SUN", "2027-01-01", "2027-12-31", *off)
		frappe.db.set_value("Employee", emp("asha"), "holiday_list", sundays)
		sunday = datetime(2027, 2, 7, 15, 0)
		self.assertEqual(add_working_hours(emp("asha"), sunday, 24), datetime(2027, 2, 14, 15, 0))
		self.assertEqual(add_working_hours(emp("asha"), tuesday, 10), datetime(2027, 2, 7, 10, 0))


class TestDecision(MistakeCase):
	def denied(self, by="checker"):
		doc = self.recorded(by=by)
		with as_user("asha"):
			api.deny(doc.name, "I was on leave")
		return doc

	def test_uphold_and_dismiss(self):
		for uphold, status in ((1, "Upheld"), (0, "Dismissed")):
			doc = self.denied()
			with as_user("manager"):
				self.assertIn(doc.name, [m.name for m in api.escalations() if m.can_decide])
				api.decide(doc.name, uphold, "Checked the register")
				with self.assertRaises(frappe.ValidationError):
					api.decide(doc.name, 1 - uphold)
			doc.reload()
			self.assertEqual((doc.status, doc.decided_by), (status, email("manager")))
			self.assertTrue({email("asha"), email("checker")} <= self.told(doc))

	def test_dismissed_is_not_counted(self):
		from bb_workdesk.api.tasks import my_work

		for uphold in (0, 1):
			doc = self.denied()
			with as_user("manager"):
				api.decide(doc.name, uphold)
		with as_user("asha"):
			self.assertEqual(my_work()["mistakes_this_month"], 1)

	def test_who_can_decide(self):
		doc = self.denied()
		for user in ("asha", "bala", "checker", "hr"):
			with self.subTest(user), as_user(user), self.assertRaises(frappe.PermissionError):
				api.decide(doc.name, 0)
		for user in ("asha", "hr"):
			with as_user(user), self.assertRaises(frappe.PermissionError):
				api.escalations()

	def test_nobody_decides_a_mistake_they_are_in(self):
		doc = self.denied(by="manager")
		with as_user("manager"):
			self.assertFalse(next(m for m in api.escalations() if m.name == doc.name).can_decide)
			with self.assertRaises(frappe.PermissionError):
				api.decide(doc.name, 1)
		with as_user("senior"):
			self.assertEqual(api.decide(doc.name, 0)["status"], "Dismissed")

	def test_cannot_decide_before_escalation(self):
		doc = self.recorded()
		with as_user("manager"), self.assertRaises(frappe.ValidationError):
			api.decide(doc.name, 1)
