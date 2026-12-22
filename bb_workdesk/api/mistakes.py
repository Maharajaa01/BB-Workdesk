"""Checking and mistake calls used by the app. Permission checks are in the service functions."""

import frappe
from frappe.utils import cint

from bb_workdesk.services import mistakes


def _result(doc):
	return {"name": doc.name, "status": doc.status, "escalation_reason": doc.escalation_reason}


@frappe.whitelist(methods=["GET"])
def to_answer():
	return mistakes.waiting_for_me()


@frappe.whitelist(methods=["GET"])
def my_mistakes():
	return mistakes.against_me()


@frappe.whitelist(methods=["GET"])
def to_check():
	return mistakes.to_check()


@frappe.whitelist(methods=["GET"])
def escalations():
	return mistakes.escalated()


@frappe.whitelist(methods=["GET"])
def counts():
	return mistakes.counts()


@frappe.whitelist(methods=["POST"])
def mark_correct(task: str):
	return {"name": mistakes.mark_correct(task).name}


@frappe.whitelist(methods=["POST"])
def record_mistake(
	employee: str | None = None,
	task: str | None = None,
	description: str | None = None,
	voice_note: str | None = None,
	mistake_date: str | None = None,
):
	return _result(mistakes.record(employee, task, description, voice_note, mistake_date))


@frappe.whitelist(methods=["POST"])
def accept(name: str):
	return _result(mistakes.accept(name))


@frappe.whitelist(methods=["POST"])
def deny(name: str, reason: str | None = None, voice_note: str | None = None):
	return _result(mistakes.deny(name, reason, voice_note))


@frappe.whitelist(methods=["POST"])
def decide(name: str, uphold: bool | int | str, note: str | None = None, voice_note: str | None = None):
	return _result(mistakes.decide(name, bool(cint(uphold)), note, voice_note))
