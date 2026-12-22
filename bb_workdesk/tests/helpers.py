"""Test people and records. Rows go straight into the database, so no User or Employee hooks from
other apps run (devices, onboarding, welcome emails), and they vanish on rollback."""

import os
import unittest
from contextlib import contextmanager

import frappe
from frappe.utils import today

from bb_workdesk.constants import MISTAKE, REVIEW, TASK, WORKLIST, ReviewType

RUN = os.getpid()  # test classes run side by side, so each run uses its own names
DOMAIN = f"run{RUN}.workdesk.test"
NO_HOLIDAYS = f"WDTEST{RUN}-NONE"


def email(key):
	return f"{key}@{DOMAIN}"


def emp(key):
	return f"WDTEST{RUN}-{key.upper()}"


def make_person(key, *roles, status="Active"):
	user = frappe.get_doc(
		{
			"doctype": "User",
			"name": email(key),
			"email": email(key),
			"first_name": key,
			"full_name": key,
			"enabled": 1,
			"user_type": "System User",
			"roles": [{"role": r} for r in ("Employee", *roles)],
		}
	)
	user.db_insert()
	for i, row in enumerate(user.roles, 1):
		row.update({"parent": user.name, "parenttype": "User", "parentfield": "roles", "idx": i})
		row.db_insert()
	company = frappe.db.get_value("Company", {}, "name")
	frappe.get_doc(
		{
			"doctype": "Employee",
			"name": emp(key),
			"employee": emp(key),
			"first_name": key,
			"employee_name": key,
			"user_id": user.name,
			"status": status,
			"company": company,
			"holiday_list": NO_HOLIDAYS,
		}
	).db_insert()
	# ERPNext adds this for every login; it must not hide other people's work from checkers
	frappe.get_doc(
		{
			"doctype": "User Permission",
			"name": f"wdtest-{RUN}-{key}",
			"user": user.name,
			"allow": "Employee",
			"for_value": emp(key),
			"apply_to_all_doctypes": 1,
		}
	).db_insert()
	clear_caches(user.name)


def clear_caches(*users):
	frappe.local.wd_context = {}
	for user in users:
		frappe.clear_cache(user=user)


@contextmanager
def as_user(key):
	previous = frappe.session.user
	frappe.set_user(key if key in ("Administrator", "Guest") else email(key))
	frappe.local.wd_context = {}
	try:
		yield
	finally:
		frappe.set_user(previous)
		frappe.local.wd_context = {}


def insert(doctype, **values):
	return frappe.get_doc({"doctype": doctype, **values}).insert(ignore_permissions=True)


def worklist(employee, checker=None, **values):
	values = {"title": "Attendance register", "frequency": "Daily", **values}
	return insert(WORKLIST, employee=emp(employee), checker=checker and emp(checker), **values)


def todays_task(wl):
	"""The task that saving a worklist creates."""
	return frappe.get_doc(TASK, {"worklist": wl.name, "scheduled_date": today()})


def holiday_list(name, start, end, *days):
	"""Rows only, so no hooks from other apps run."""
	if not name.startswith("WDTEST"):
		name = f"WDTEST{RUN}-{name}"
	frappe.get_doc(
		{"doctype": "Holiday List", "name": name, "holiday_list_name": name, "from_date": start, "to_date": end}
	).db_insert()
	for i, day in enumerate(days, 1):
		frappe.get_doc(
			{
				"doctype": "Holiday",
				"name": f"{name}-{i}",
				"parent": name,
				"parenttype": "Holiday List",
				"parentfield": "holidays",
				"idx": i,
				"holiday_date": day,
				"description": "Holiday",
			}
		).db_insert()
	return name


def task(employee, checker=None, wl=None, **values):
	values = {"title": "Attendance register", "scheduled_date": today(), "due_date": today(), **values}
	return insert(TASK, employee=emp(employee), checker=checker and emp(checker), worklist=wl, **values)


def mistake(employee, by, **values):
	values = {"description": "Two names missing", "mistake_date": today(), **values}
	return insert(MISTAKE, employee=emp(employee), identified_by=emp(by), **values)


def review(employee):
	return insert(
		REVIEW, employee=emp(employee), review_type=ReviewType.EMPLOYEE, week_start=today(), week_end=today()
	)


def voice_file(owner, doc=None, fieldname="voice_note"):
	"""A File row only; nothing is written to disk."""
	name = frappe.generate_hash(length=12)
	file = frappe.get_doc(
		{
			"doctype": "File",
			"name": name,
			"file_name": f"{name}.webm",
			"file_url": f"/private/files/wdtest-{name}.webm",
			"is_private": 1,
			"attached_to_doctype": doc and doc.doctype,
			"attached_to_name": doc and doc.name,
			"attached_to_field": doc and fieldname,
		}
	)
	file.db_insert()
	frappe.db.set_value("File", name, "owner", email(owner), update_modified=False)
	return frappe.get_doc("File", name)


class WorkdeskTestCase(unittest.TestCase):
	people: dict = {}

	@classmethod
	def setUpClass(cls):
		cls.addClassCleanup(cls._undo)
		frappe.set_user("Administrator")
		# an empty list that covers every test date, so real holidays cannot affect the results
		holiday_list(NO_HOLIDAYS, "2020-01-01", "2035-12-31")
		for key, roles in cls.people.items():
			make_person(key, *roles)

	@classmethod
	def _undo(cls):
		frappe.set_user("Administrator")
		frappe.db.rollback()
		clear_caches(*(email(key) for key in cls.people))

	def setUp(self):
		frappe.db.savepoint("wd_test")
		frappe.local.message_log = []

	def tearDown(self):
		frappe.set_user("Administrator")
		frappe.db.rollback(save_point="wd_test")
		frappe.local.wd_context = {}
