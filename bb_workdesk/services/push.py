"""Phone alerts, sent through the OneSignal app that Help Desk already uses on this site.

A phone that has Help Desk alerts turned on gets Work Desk alerts too, because both apps link the
phone to the same Frappe user name. Alerts are sent by a background job after the work is saved, so
a slow or failing OneSignal never stops anyone's work.
"""

import uuid

import frappe
import requests
from frappe.utils import cint, get_url

from bb_workdesk.constants import SETTINGS

API_URL = "https://api.onesignal.com/notifications?c=push"
TIMEOUT = 15
TITLE = "BB Work Desk"
ICON = "/assets/bb_workdesk/frontend/icons/icon-192.png"
# people who never turned alerts on are normal, not an error
NOT_SUBSCRIBED = {"invalid_aliases", "invalid_player_ids", "invalid_external_user_ids"}


def _helpdesk():
	"""Help Desk's own push module, or None when alerts are off or Help Desk is not installed."""
	if not cint(frappe.get_cached_doc(SETTINGS).enable_push) or "bbhelp_desk" not in frappe.get_installed_apps():
		return None
	from bbhelp_desk.services import push

	return push


def public_config() -> dict | None:
	"""What the app needs to turn alerts on for a phone. Never the API key."""
	helpdesk = _helpdesk()
	return helpdesk.public_config() if helpdesk else None


def get_config():
	helpdesk = _helpdesk()
	return helpdesk.get_config() if helpdesk else None


def send(user, body, link, key):
	"""Queue one alert. `key` names the event, so a repeated job cannot alert twice."""
	if get_config():
		frappe.enqueue(
			"bb_workdesk.services.push.deliver",
			queue="short",
			enqueue_after_commit=True,
			user=user,
			body=body,
			link=link,
			key=key,
		)


def deliver(user, body, link, key):
	config = get_config()
	if not config:
		return
	payload = {
		"app_id": config.app_id,
		"target_channel": "push",
		"include_aliases": {"external_id": [user]},
		"headings": {"en": TITLE},
		"contents": {"en": body},
		"web_url": get_url(link),
		"chrome_web_icon": get_url(ICON),
		"firefox_icon": get_url(ICON),
		"idempotency_key": str(uuid.uuid5(uuid.NAMESPACE_URL, f"workdesk:{frappe.local.site}:{key}:{user}")),
	}
	try:
		response = requests.post(
			API_URL, json=payload, headers={"Authorization": f"Key {config.api_key}"}, timeout=TIMEOUT
		)
		data = response.json()
	except (requests.RequestException, ValueError) as error:
		frappe.log_error(title="Work Desk: phone alert failed", message=str(error))
		return
	errors = data.get("errors") if isinstance(data, dict) else data
	if response.status_code >= 400 or (errors and not _nobody_subscribed(errors)):
		frappe.log_error(
			title="Work Desk: phone alert refused", message=f"HTTP {response.status_code}\n{frappe.as_json(errors)}"
		)


def _nobody_subscribed(errors) -> bool:
	if isinstance(errors, dict):
		return set(errors) <= NOT_SUBSCRIBED
	return isinstance(errors, list) and all("not subscribed" in str(error).lower() for error in errors)
