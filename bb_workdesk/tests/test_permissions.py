import frappe
from frappe.client import delete, get, get_list, insert, set_value
from frappe.utils import add_days, today

from bb_workdesk import permissions as perms
from bb_workdesk.constants import MISTAKE, REVIEW, SETTINGS, TASK, WORKLIST
from bb_workdesk.tests.helpers import (
	WorkdeskTestCase,
	as_user,
	emp,
	mistake,
	review,
	task,
	todays_task,
	voice_file,
	worklist,
)

PEOPLE = {
	"asha": (),
	"bala": (),
	"checker": (),
	"other": (),
	"hr": ("HR Manager",),
	"manager": ("Workdesk Manager",),
	"manager2": ("Helpdesk Manager",),
	"senior": ("Helpdesk Senior Manager",),
}
MANAGEMENT = ("hr", "manager", "manager2", "senior")


def names(doctype, **filters):
	return {d.name for d in get_list(doctype, filters=filters, limit_page_length=0)}


class TestVisibility(WorkdeskTestCase):
	people = PEOPLE

	def setUp(self):
		super().setUp()
		self.wl_asha = worklist("asha", "checker")
		self.wl_bala = worklist("bala", "other")
		self.t_asha = todays_task(self.wl_asha)
		self.t_bala = todays_task(self.wl_bala)
		self.m_asha = mistake("asha", "checker", task=self.t_asha.name)
		self.m_bala = mistake("bala", "other")
		self.review = review("asha")

	def check(self, user, doctype, visible, hidden):
		with as_user(user):
			found = names(doctype)
			for doc in visible:
				self.assertIn(doc.name, found)
				self.assertEqual(get(doctype, doc.name)["name"], doc.name)
			for doc in hidden:
				self.assertNotIn(doc.name, found)
				with self.assertRaises(frappe.PermissionError):
					get(doctype, doc.name)

	def test_employee_sees_only_own(self):
		self.check("asha", WORKLIST, [self.wl_asha], [self.wl_bala])
		self.check("asha", TASK, [self.t_asha], [self.t_bala])
		self.check("asha", MISTAKE, [self.m_asha], [self.m_bala])

	def test_checker_sees_only_assigned(self):
		self.check("checker", WORKLIST, [self.wl_asha], [self.wl_bala])
		self.check("checker", TASK, [self.t_asha], [self.t_bala])
		self.check("checker", MISTAKE, [self.m_asha], [self.m_bala])

	def test_management_sees_all(self):
		for user in MANAGEMENT:
			with self.subTest(user):
				self.check(user, WORKLIST, [self.wl_asha, self.wl_bala], [])
				self.check(user, TASK, [self.t_asha, self.t_bala], [])
				self.check(user, MISTAKE, [self.m_asha, self.m_bala], [])
				self.check(user, REVIEW, [self.review], [])

	def test_employee_cannot_see_reviews_or_settings(self):
		with as_user("asha"):
			for call in (
				lambda: get_list(REVIEW),
				lambda: get(REVIEW, self.review.name),
				lambda: get(SETTINGS, SETTINGS),
			):
				with self.assertRaises(frappe.PermissionError):
					call()

	def test_filters_cannot_widen_a_list(self):
		with as_user("asha"):
			self.assertEqual(names(TASK, employee=emp("bala")), set())
			found = get_list(TASK, or_filters=[["employee", "=", emp("bala")]], limit_page_length=0)
			self.assertEqual(found, [])

	def test_guest_sees_nothing(self):
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			get_list(TASK)

	def test_former_employee_sees_nothing(self):
		frappe.db.set_value("Employee", emp("asha"), "status", "Left")
		self.check("asha", TASK, [], [self.t_asha])

	def test_reassigned_worklist(self):
		"""The old employee keeps the instructions while work is open, then loses them."""
		self.wl_asha.reload()
		self.wl_asha.employee = emp("other")
		self.wl_asha.save(ignore_permissions=True)
		self.check("asha", WORKLIST, [self.wl_asha], [])
		frappe.db.set_value(TASK, self.t_asha.name, "status", "Cancelled")
		self.check("asha", WORKLIST, [], [self.wl_asha])


class TestVoiceFiles(WorkdeskTestCase):
	people = PEOPLE

	def setUp(self):
		super().setUp()
		self.m = mistake("asha", "checker")
		self.file = voice_file("checker", self.m)
		self.r = review("asha")
		self.review_file = voice_file("manager", self.r)

	def can_play(self, user, file):
		with as_user(user):
			listed = file.name in names("File")
			readable = bool(frappe.get_doc("File", file.name).is_downloadable())
			self.assertEqual(listed, readable, f"list and file disagree for {user}")
			return readable

	def test_only_people_on_the_record_can_play(self):
		for user in ("asha", "checker", *MANAGEMENT):
			self.assertTrue(self.can_play(user, self.file), user)
		for user in ("bala", "other"):
			self.assertFalse(self.can_play(user, self.file), user)

	def test_review_audio_is_for_management(self):
		self.assertTrue(self.can_play("hr", self.review_file))
		self.assertFalse(self.can_play("asha", self.review_file))

	def test_cannot_borrow_another_private_file(self):
		wl = worklist("asha")
		with as_user("hr"):
			doc = frappe.get_doc(WORKLIST, wl.name)
			doc.voice_note = self.file.file_url
			with self.assertRaises(frappe.ValidationError):
				doc.save()

	def test_public_voice_note_rejected(self):
		with self.assertRaises(frappe.ValidationError):
			worklist("asha", voice_note="/files/public.webm")

	def test_own_upload_accepted(self):
		wl, file = worklist("asha"), voice_file("hr")
		with as_user("hr"):
			doc = frappe.get_doc(WORKLIST, wl.name)
			doc.voice_note = file.file_url
			doc.save()
		self.assertEqual(frappe.db.get_value("File", file.name, "attached_to_name"), wl.name)


class TestDirectWrites(WorkdeskTestCase):
	people = PEOPLE

	def test_nobody_edits_tasks_or_mistakes_directly(self):
		t, m = task("asha", "checker"), mistake("asha", "checker")
		for user in ("asha", "checker", *MANAGEMENT):
			with self.subTest(user), as_user(user):
				for doctype, name in ((TASK, t.name), (MISTAKE, m.name)):
					with self.assertRaises(frappe.PermissionError):
						set_value(doctype, name, "status", "Cancelled" if doctype == TASK else "Accepted")
					with self.assertRaises(frappe.PermissionError):
						delete(doctype, name)

	def test_who_creates_worklists(self):
		doc = {"doctype": WORKLIST, "title": "Lab keys", "employee": emp("asha"), "frequency": "Daily"}
		for user in ("asha", "checker"):
			with as_user(user), self.assertRaises(frappe.PermissionError):
				insert(dict(doc))
		for user in MANAGEMENT:
			with self.subTest(user), as_user(user):
				self.assertTrue(insert(dict(doc))["name"])


class TestActionRules(WorkdeskTestCase):
	people = PEOPLE

	def allowed(self, rule, *args):
		result = set()
		for user in PEOPLE:
			with as_user(user):
				if rule(*args):
					result.add(user)
		return result

	def test_role_table(self):
		t = task("asha", "checker")
		m = mistake("asha", "checker", task=t.name)
		everyone = set(MANAGEMENT)
		managers = everyone - {"hr"}
		self.assertEqual(self.allowed(perms.can_edit_worklists), everyone)
		self.assertEqual(self.allowed(perms.can_cancel_work), everyone)
		self.assertEqual(self.allowed(perms.can_remove_work), managers)
		self.assertEqual(self.allowed(perms.can_review_week), managers)
		self.assertEqual(self.allowed(perms.can_complete_task, t), {"asha"})
		self.assertEqual(self.allowed(perms.can_check_task, t), everyone | {"checker"})
		self.assertEqual(self.allowed(perms.can_record_mistake, emp("asha"), t), everyone | {"checker"})
		self.assertEqual(self.allowed(perms.can_answer_mistake, m), {"asha"})
		self.assertEqual(self.allowed(perms.can_decide_mistake, m), managers)

	def test_mistake_without_a_task(self):
		worklist("asha", "checker")
		self.assertEqual(
			self.allowed(perms.can_record_mistake, emp("asha")), set(MANAGEMENT) | {"checker"}
		)

	def test_nobody_decides_a_mistake_they_are_in(self):
		self.assertNotIn("manager", self.allowed(perms.can_decide_mistake, mistake("asha", "manager")))
		self.assertNotIn("manager", self.allowed(perms.can_decide_mistake, mistake("manager", "checker")))
		self.assertIn("senior", self.allowed(perms.can_decide_mistake, mistake("manager", "checker")))

	def test_nobody_checks_their_own_work(self):
		self.assertNotIn("manager", self.allowed(perms.can_check_task, task("manager", "checker")))
		for make in (worklist, task):
			with self.assertRaises(frappe.ValidationError):
				make("asha", "asha")
		with self.assertRaises(frappe.ValidationError):
			mistake("asha", "asha")


class TestRecords(WorkdeskTestCase):
	people = PEOPLE

	def test_one_task_per_worklist_and_date(self):
		wl = worklist("asha")
		todays_task(wl)
		task("asha", wl=wl.name, scheduled_date=add_days(today(), 1))
		with self.assertRaises(frappe.UniqueValidationError):
			task("asha", wl=wl.name)

	def test_one_review_per_week_type_and_person(self):
		review("asha")
		with self.assertRaises(frappe.UniqueValidationError):
			review("asha")

	def test_schedule_is_checked(self):
		for values in (
			{"frequency": "Weekly"},
			{"frequency": "Monthly", "day_of_month": 32},
			{"frequency": "Monthly"},
			{"frequency": "One Time"},
			{"end_date": add_days(today(), -1)},
		):
			with self.subTest(values), self.assertRaises(frappe.ValidationError):
				worklist("asha", **values)

	def test_mistake_steps(self):
		"""Every step in the diagram works and every other one is refused."""
		allowed = {
			("Pending Response", "Accepted"),
			("Pending Response", "Escalated"),
			("Escalated", "Upheld"),
			("Escalated", "Dismissed"),
		}
		statuses = ("Pending Response", "Accepted", "Escalated", "Upheld", "Dismissed")
		for old in statuses:
			for new in statuses:
				if old == new:
					continue
				with self.subTest(f"{old} -> {new}"):
					doc = mistake("asha", "checker")
					frappe.db.set_value(MISTAKE, doc.name, "status", old)
					doc.reload()
					doc.status = new
					if (old, new) in allowed:
						doc.save(ignore_permissions=True)
					else:
						with self.assertRaises(frappe.ValidationError):
							doc.save(ignore_permissions=True)

	def test_new_mistake_cannot_start_decided(self):
		with self.assertRaises(frappe.ValidationError):
			mistake("asha", "checker", status="Upheld")

	def test_settings_defaults(self):
		self.assertTrue(frappe.db.get_single_value(SETTINGS, "mistake_response_hours"))
		self.assertTrue(frappe.db.get_single_value(SETTINGS, "max_voice_seconds"))

	def test_changes_are_tracked(self):
		for doctype in (WORKLIST, TASK, MISTAKE, REVIEW):
			self.assertTrue(frappe.get_meta(doctype).track_changes, doctype)
