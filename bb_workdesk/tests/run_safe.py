"""Run this app's tests without changing the site. From the bench folder:

    env/bin/python apps/bb_workdesk/bb_workdesk/tests/run_safe.py <site> [TestClass ...]

`bench run-tests` is not safe on a site with real data: ERPNext's test setup deletes Item Prices,
and the runner switches the scheduler off. This one does neither. Commits, background jobs and
emails are blocked while the tests run, and every test class is rolled back. Record numbers are made
up in memory, so the tests never hold the real number counters that people saving work need.
Without class names, each test class runs in its own process, a few at a time.
"""

import itertools
import os
import subprocess
import sys
import unittest
from concurrent.futures import ThreadPoolExecutor

import frappe
import frappe.model.naming

FOLDER = os.path.dirname(os.path.abspath(__file__))
TOP = os.path.dirname(os.path.dirname(FOLDER))
AT_ONCE = 2  # gentle on a server that is also serving people


def _blocked(*args, **kwargs):
	return None


def _discover(classes=()):
	loader = unittest.TestLoader()
	if classes:
		loader.testNamePatterns = [f"*.{name}.*" for name in classes]
	return loader.discover(FOLDER, "test_*.py", TOP)


def _class_names(suite):
	for item in suite:
		if isinstance(item, unittest.TestSuite):
			yield from _class_names(item)
		else:
			yield type(item).__name__


def run_all(site):
	names = sorted(set(_class_names(_discover())))

	def run(name):
		command = [sys.executable, os.path.abspath(__file__), site, name]
		return subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

	with ThreadPoolExecutor(AT_ONCE) as pool:
		results = list(pool.map(run, names))
	for result in results:
		print(result.stdout)
	failed = [name for name, result in zip(names, results, strict=True) if result.returncode]
	print(f"{len(names)} test classes,", f"FAILED: {', '.join(failed)}" if failed or not names else "all passed")
	return 1 if failed or not names else 0


def main(site, *classes):
	if not classes:
		return run_all(site)
	os.chdir(os.path.join(frappe.utils.get_bench_path(), "sites"))
	frappe.init(site=site)
	frappe.connect()
	frappe.flags.in_test = True
	frappe.flags.mute_emails = True
	frappe.enqueue = _blocked
	frappe.db.commit = _blocked
	numbers = itertools.count(1)
	frappe.model.naming.getseries = lambda key, digits: f"T{os.getpid()}-{next(numbers)}"
	try:
		suite = _discover(classes)
		result = unittest.TextTestRunner(verbosity=2).run(suite)
	finally:
		frappe.db.rollback()
		frappe.destroy()
	return 0 if result.wasSuccessful() and result.testsRun else 1


if __name__ == "__main__":
	sys.exit(main(*sys.argv[1:]))
