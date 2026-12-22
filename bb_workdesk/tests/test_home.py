import os

import frappe
from frappe.utils import add_days, get_first_day, getdate, now_datetime, today

from bb_workdesk.api.session import get_boot
from bb_workdesk.api.tasks import mark_done, my_work, undo_done
from bb_workdesk.constants import MISTAKE, TASK, WORKLIST
from bb_workdesk.services import tasks, voice
from bb_workdesk.tests.helpers import WorkdeskTestCase, as_user, emp, mistake, task, todays_task, worklist

PEOPLE = {"asha": (), "bala": (), "checker": (), "manager": ("Workdesk Manager",)}


class TestHome(WorkdeskTestCase):
	people = PEOPLE

	def test_work_is_sorted_into_tabs_and_carried(self):
		yesterday = add_days(today(), -1)
		wl = worklist("asha", "checker", instructions="Use the blue book")
		late = task("asha", wl=wl.name, frequency="Daily", scheduled_date=yesterday, due_date=yesterday)
		weekly = task("asha", title="Lab check", frequency="Weekly")
		monthly = task("asha", title="Stock count", frequency="Monthly")
		once = task("asha", title="Notice board", frequency="One Time")
		later = task("asha", title="Return keys", frequency="Weekly", due_date=add_days(today(), 1))
		other = task("bala", frequency="Daily")
		with as_user("asha"):
			work = my_work()
		# on the last day of a week, tomorrow's work belongs to the next week
		shown_later = {later.name} if tasks.week_range(today())[1] >= getdate(later.due_date) else set()
		names = {tab: {row.name for row in work[tab]} for tab in ("daily", "weekly", "monthly")}
		self.assertEqual(names["daily"], {todays_task(wl).name, once.name})
		self.assertEqual((names["weekly"], names["monthly"]), ({weekly.name, *shown_later}, {monthly.name}))
		self.assertEqual([t.name for g in work["carried"] for t in g.tasks], [late.name])
		self.assertEqual(work["carried"][0].tasks[0].days_pending, 1)
		self.assertEqual(work["carried"][0].tasks[0].instructions, "Use the blue book")
		self.assertEqual(work["pending_count"], 5)  # work due later is not pending yet
		self.assertNotIn(other.name, frappe.as_json(work))

	def test_only_confirmed_mistakes_are_counted(self):
		for status in ("Pending Response", "Accepted", "Escalated", "Upheld", "Dismissed"):
			frappe.db.set_value(MISTAKE, mistake("asha", "checker").name, "status", status)
		old = mistake("asha", "checker", mistake_date=add_days(get_first_day(today()), -1))
		frappe.db.set_value(MISTAKE, old.name, "status", "Accepted")
		with as_user("asha"):
			self.assertEqual(my_work()["mistakes_this_month"], 2)

	def test_done_and_undo(self):
		t = task("asha", "checker", frequency="Daily")
		with as_user("asha"):
			mark_done(t.name)
			first = frappe.db.get_value(TASK, t.name, "completed_on")
			mark_done(t.name)  # a second tap changes nothing
			self.assertEqual(frappe.db.get_value(TASK, t.name, ["status", "completed_on"]), ("Completed", first))
			self.assertEqual(my_work()["pending_count"], 0)
			undo_done(t.name)
			self.assertEqual(frappe.db.get_value(TASK, t.name, ["status", "completed_on"]), ("Pending", None))

	def test_only_the_owner_can_finish_work(self):
		t = task("asha", "checker")
		for user in ("bala", "checker", "manager"):
			with self.subTest(user), as_user(user):
				for action in (mark_done, undo_done):
					with self.assertRaises(frappe.PermissionError):
						action(t.name)

	def test_undo_is_short_and_never_after_checking(self):
		t = task("asha", "checker")
		with as_user("asha"):
			mark_done(t.name)
			frappe.db.set_value(TASK, t.name, "completed_on", frappe.utils.add_to_date(now_datetime(), minutes=-5))
			with self.assertRaises(frappe.ValidationError):
				undo_done(t.name)
			frappe.db.set_value(TASK, t.name, {"completed_on": now_datetime(), "check_status": "Correct"})
			with self.assertRaises(frappe.ValidationError):
				undo_done(t.name)

	def test_cancelled_work_cannot_be_done(self):
		t = task("asha")
		frappe.db.set_value(TASK, t.name, "status", "Cancelled")
		with as_user("asha"), self.assertRaises(frappe.ValidationError):
			mark_done(t.name)

	def test_week_range(self):
		self.assertEqual(tasks.week_range("2027-01-01"), (getdate("2026-12-28"), getdate("2027-01-03")))

	def test_boot(self):
		worklist("asha", "checker")
		with as_user("asha"):
			boot = get_boot()
			self.assertTrue(boot["has_access"])
			self.assertFalse(boot["is_checker"] or boot["is_manager"] or boot["is_hr"])
		with as_user("checker"):
			self.assertTrue(get_boot()["is_checker"])


class TestRecordings(WorkdeskTestCase):
	people = PEOPLE
	WEBM = b"\x1a\x45\xdf\xa3" + b"0" * 50
	MP4 = b"\x00\x00\x00\x1cftypiso5" + b"0" * 50

	def save(self, content):
		"""Save, and always delete the file from disk again."""
		result = voice.save_recording(content)
		doc = frappe.get_doc("File", {"file_url": result["file_url"]})
		self.addCleanup(lambda path=doc.get_full_path(): os.path.exists(path) and os.remove(path))
		return doc

	def test_android_and_iphone_recordings_are_private(self):
		with as_user("asha"):
			for content, ending in ((self.WEBM, "webm"), (self.MP4, "m4a")):
				doc = self.save(content)
				self.assertTrue(doc.is_private and doc.file_url.startswith("/private/files/"))
				self.assertTrue(doc.file_url.endswith(ending))
		with as_user("bala"):
			self.assertFalse(doc.is_downloadable())

	def test_wrong_or_large_files_are_refused(self):
		with as_user("asha"):
			for content in (b"", b"<html><script>", b"%PDF-1.4", self.WEBM + b"0" * voice.max_bytes()):
				with self.assertRaises(frappe.ValidationError):
					voice.save_recording(content)

	def test_guest_cannot_upload(self):
		with as_user("Guest"), self.assertRaises(frappe.PermissionError):
			voice.save_recording(self.WEBM)

	def test_recording_on_a_worklist_reaches_its_employee(self):
		with as_user("manager"):
			doc = self.save(self.MP4)
			wl = frappe.get_doc(
				{
					"doctype": WORKLIST,
					"title": "Lab keys",
					"employee": emp("asha"),
					"frequency": "Daily",
					"voice_note": doc.file_url,
				}
			).insert()
		doc.reload()
		self.assertEqual(doc.attached_to_name, wl.name)
		with as_user("asha"):
			self.assertTrue(doc.is_downloadable())
		with as_user("bala"):
			self.assertFalse(doc.is_downloadable())
