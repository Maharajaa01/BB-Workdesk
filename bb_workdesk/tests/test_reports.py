from io import BytesIO
from unittest.mock import MagicMock, patch

import frappe
from frappe.utils import add_days, getdate, now_datetime, today

from bb_workdesk.api import mistakes as mistake_api
from bb_workdesk.api import reports as api
from bb_workdesk.api.session import get_boot
from bb_workdesk.constants import MISTAKE, SETTINGS, TASK, WORKLIST
from bb_workdesk.services import push, reports, reviews
from bb_workdesk.tests.helpers import WorkdeskTestCase, as_user, email, emp, mistake, task, worklist

PEOPLE = {"asha": (), "bala": (), "checker": (), "hr": ("HR Manager",), "manager": ("Workdesk Manager",)}
WEEK = "2026-03-02"  # Monday to Sunday 8 March
ALL = ("pending", "weekly-mistakes", "monthly-mistakes", "no-mistakes", "silent-checkers", "no-voice")


class ReportCase(WorkdeskTestCase):
	people = PEOPLE

	def rows(self, key, day=None, employee=None, who="hr"):
		with as_user(who):
			return api.run_report(key, day, employee)["rows"]

	def find(self, name, *args, **kwargs):
		return next((row for row in self.rows(*args, **kwargs) if row["employee_name"] == name), None)

	def made(self, status, day="2026-03-04", employee="asha", by="checker"):
		doc = mistake(employee, by, mistake_date=day)
		frappe.db.set_value(MISTAKE, doc.name, "status", status)
		return doc

	def finished(self, employee="asha", checker="checker", at="2026-03-04 15:00:00", **values):
		day = at[:10]
		values = {"scheduled_date": day, "due_date": day, **values}
		return task(employee, checker, status="Completed", completed_on=at, **values)


class TestReports(ReportCase):
	def test_pending_is_right_for_past_days(self):
		late = task("asha", title="Late", scheduled_date="2026-03-02", due_date="2026-03-02")
		frappe.db.set_value(TASK, late.name, {"status": "Completed", "completed_on": "2026-03-04 23:59:00"})
		gone = task("asha", title="Gone", scheduled_date="2026-03-02", due_date="2026-03-02")
		frappe.db.set_value(TASK, gone.name, {"status": "Cancelled", "closed_on": "2026-03-03 09:00:00"})
		titles = lambda day: {row["title"] for row in self.rows("pending", day, emp("asha"))}
		self.assertEqual(titles("2026-03-01"), set())
		self.assertEqual(titles("2026-03-02"), {"Late", "Gone"})
		self.assertEqual(titles("2026-03-03"), {"Late"})
		self.assertEqual(titles("2026-03-04"), set())
		self.assertEqual(self.find("asha", "pending", "2026-03-03", emp("asha"))["days"], 1)

	def test_mistakes_never_count_dismissed_or_unanswered(self):
		for status in ("Accepted", "Upheld", "Dismissed", "Pending Response", "Escalated"):
			self.made(status)
		self.made("Accepted", by="manager")
		self.made("Accepted", day="2026-03-20", by="manager")
		self.made("Dismissed", employee="bala")
		week = self.find("asha", "weekly-mistakes", "2026-03-05")
		self.assertEqual([week[k] for k in ("confirmed", "waiting", "deciding")], [3, 1, 1])
		month = self.find("asha", "monthly-mistakes", "2026-03-31")
		self.assertEqual([month[k] for k in ("confirmed", "waiting", "deciding")], [4, 1, 1])
		self.assertEqual(month["found_by"], "checker (2), manager (2)")
		self.assertIsNone(self.find("bala", "monthly-mistakes", "2026-03-31"))
		with as_user("hr"):
			self.assertEqual(api.run_report("monthly-mistakes", "2026-03-31", emp("asha"))["total"]["value"], 4)

	def test_no_mistakes_and_silent_checkers(self):
		self.finished(at="2026-03-08 22:00:00")  # Sunday night still belongs to the week
		self.finished("bala", check_status="Correct")
		self.assertEqual(self.find("asha", "no-mistakes", WEEK)["result"], "Not reviewed yet")
		row = self.find("checker", "silent-checkers", WEEK)
		self.assertEqual((row["tasks"], row["checked"]), (2, 1))
		reviews.create_for_week(WEEK)
		with as_user("manager"):
			for name, remarks in (("asha", ""), ("checker", "Missed the register")):
				reviews.submit(frappe.db.get_value("WD Weekly Review", {"employee": emp(name)}), False, remarks)
		self.made("Accepted")  # the missed mistake is recorded later
		self.made("Dismissed", employee="bala", by="manager")
		self.assertEqual(self.find("asha", "no-mistakes", WEEK)["result"], "Not correct")
		self.assertEqual(self.find("checker", "silent-checkers", WEEK)["remarks"], "Missed the register")
		self.assertIsNotNone(self.find("bala", "no-mistakes", WEEK))  # dismissed does not count
		self.made("Pending Response", employee="bala")
		self.assertIsNone(self.find("bala", "no-mistakes", WEEK))

	def test_people_who_left_stay_in_past_weeks(self):
		self.finished()
		frappe.db.set_value("Employee", emp("asha"), "status", "Left")
		self.assertIsNotNone(self.find("asha", "no-mistakes", WEEK))

	def test_worklists_without_voice(self):
		missing, ended = worklist("asha"), worklist("asha", title="Ended")
		frappe.db.set_value(WORKLIST, ended.name, "end_date", add_days(today(), -1))
		has = worklist("asha", title="Has voice")
		frappe.db.set_value(WORKLIST, has.name, "voice_note", "/private/files/x.m4a")
		self.assertEqual([r["link"] for r in self.rows("no-voice", None, emp("asha"))], [f"/worklists/{missing.name}"])

	def test_staff_get_only_their_own_numbers(self):
		self.made("Accepted")
		self.made("Accepted", employee="bala")
		task("bala", title="Private to bala")
		with as_user("asha"):
			self.assertEqual([r["key"] for r in api.list_reports()], list(ALL[:3]))
			for key in ALL[:3]:
				rows = api.run_report(key, "2026-03-05", emp("bala"))["rows"]
				self.assertLessEqual({r["employee_name"] for r in rows}, {"asha"})
			self.assertNotIn("bala", frappe.as_json(api.run_report("pending", None, emp("bala"))))
			for key in ALL[3:]:
				for call in (api.run_report, api.export_report):
					with self.subTest(key), self.assertRaises(frappe.PermissionError):
						call(key)
		with as_user("hr"):
			self.assertEqual([r["key"] for r in api.list_reports()], list(ALL))
			with self.assertRaises(frappe.DoesNotExistError):
				api.run_report("run")

	def test_excel(self):
		from openpyxl import load_workbook

		task("asha", title="=1+1", scheduled_date="2026-03-02", due_date="2026-03-02")
		with as_user("hr"):
			for key in ALL:
				name, content = reports.excel(key, "2026-03-03", emp("asha"))
				self.assertTrue(name.endswith(".xlsx"))
				sheet = load_workbook(BytesIO(content)).active
				self.assertEqual(sheet["A1"].value, reports.titles()[key])
				if key == "pending":
					self.assertEqual((sheet["A6"].value, sheet["B6"].value, sheet["B6"].data_type), ("asha", "=1+1", "s"))
					self.assertEqual(getdate(sheet["D6"].value), getdate("2026-03-02"))
			api.export_report("pending")
			self.assertEqual(frappe.response["type"], "binary")
		for key in ("filename", "filecontent", "type"):
			frappe.response.pop(key, None)


class TestPush(ReportCase):
	CONFIG = frappe._dict(app_id="app", api_key="secret")

	def test_each_step_alerts_the_right_phone(self):
		sent = []
		settings = frappe.get_doc(SETTINGS)
		settings.update({"default_manager": email("manager"), "default_senior_manager": None})
		settings.flags.ignore_links = True
		settings.save(ignore_permissions=True)
		self.addCleanup(frappe.clear_document_cache, SETTINGS, SETTINGS)
		with patch.object(push, "send", lambda user, body, link, key: sent.append((user, link))):
			t = task("asha", "checker", status="Completed", completed_on=now_datetime())
			with as_user("checker"):
				name = mistake_api.record_mistake(task=t.name, description="Names missing")["name"]
			with as_user("asha"):
				mistake_api.deny(name, "I was on leave")
			with as_user("manager"):
				mistake_api.decide(name, 1)
		self.assertEqual(
			sent,
			[
				(email("asha"), "/workdesk/mistakes"),
				(email("manager"), "/workdesk/decide"),
				(email("asha"), "/workdesk/mistakes"),
				(email("checker"), "/workdesk/mistakes"),
			],
		)

	def test_what_is_sent(self):
		answer = MagicMock(status_code=200)
		answer.json.return_value = {"id": "", "errors": ["All included players are not subscribed"]}
		with (
			patch.object(push, "get_config", lambda: self.CONFIG),
			patch.object(push.requests, "post", return_value=answer) as post,
			patch.object(frappe, "log_error") as log,
		):
			push.deliver(email("asha"), "Please reply", "/workdesk/mistakes", "WDM-1:x")
			push.deliver(email("asha"), "Please reply", "/workdesk/mistakes", "WDM-1:x")
			first, second = (call.kwargs["json"] for call in post.call_args_list)
			self.assertEqual(first["include_aliases"], {"external_id": [email("asha")]})
			self.assertTrue(first["web_url"].endswith("/workdesk/mistakes"))
			self.assertEqual(first["idempotency_key"], second["idempotency_key"])
			log.assert_not_called()
			answer.status_code = 400
			answer.json.return_value = {"errors": ["bad key"]}
			push.deliver(email("asha"), "Please reply", "/workdesk/mistakes", "WDM-1:x")
			log.assert_called_once()
			self.assertNotIn("secret", str(log.call_args))

	def test_switch_and_no_key_in_the_app(self):
		with as_user("asha"):
			self.assertNotIn("api_key", frappe.as_json(get_boot()))
			with patch.object(push, "cint", lambda value: 0):
				self.assertIsNone(get_boot()["push"])
				self.assertIsNone(push.get_config())
