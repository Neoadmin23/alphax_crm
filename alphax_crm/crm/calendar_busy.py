"""Busy times from people's real calendars (Microsoft 365 / Google Workspace), for booking pages (0.54).

Uses the credentials already stored in AlphaX Meeting Connection:
  * Microsoft Teams connection -> Graph calendar/getSchedule (application permission Calendars.Read).
  * Google Meet connection     -> Calendar freeBusy (service account with domain-wide delegation).

Only start/end of busy blocks are read, never subjects or attendees. Results are cached for 5 minutes per
person and window. If a calendar cannot be read, booking carries on with CRM meetings only and the error is
kept for the Health Check (a broken connection must not take booking pages down).
"""

from __future__ import annotations

from datetime import datetime, timedelta

import frappe
from frappe.utils import get_datetime

from alphax_crm.crm.utils import log_error

CACHE_SECONDS = 300
ERR_KEY = "alphax:calendar_busy:last_error"


def _to_system(dt_utc: datetime) -> datetime:
	from alphax_crm.crm.booking import system_tz, to_zone

	return to_zone(dt_utc, "UTC", system_tz())


def _to_utc(dt_sys: datetime) -> datetime:
	from alphax_crm.crm.booking import system_tz, to_zone

	return to_zone(dt_sys, system_tz(), "UTC")


def parse_utc(value: str) -> datetime:
	"""'2026-12-14T07:00:00Z' / '+00:00' / '2026-12-14T07:00:00.0000000' (Graph, already UTC) -> naive UTC."""
	s = str(value or "").strip().replace("Z", "+00:00")
	if "." in s:
		head, tail = s.split(".", 1)
		zone = ""
		for sign in ("+", "-"):
			if sign in tail:
				zone = sign + tail.split(sign, 1)[1]
		s = head + zone
	dt = datetime.fromisoformat(s)
	if dt.tzinfo is not None:
		from datetime import timezone

		dt = dt.astimezone(timezone.utc).replace(tzinfo=None)
	return dt


def graph_items_to_blocks(items) -> list[tuple[datetime, datetime]]:
	out = []
	for it in items or []:
		if (it.get("status") or "").lower() in ("free", "workingelsewhere"):
			continue
		try:
			out.append((parse_utc(it["start"]["dateTime"]), parse_utc(it["end"]["dateTime"])))
		except Exception:
			continue
	return out


def google_busy_to_blocks(busy) -> list[tuple[datetime, datetime]]:
	out = []
	for b in busy or []:
		try:
			out.append((parse_utc(b["start"]), parse_utc(b["end"])))
		except Exception:
			continue
	return out


def _microsoft(conn, email, start_utc, end_utc):
	from alphax_crm.crm import meeting_connect as mc

	token = mc._graph_token(conn)
	body = {"schedules": [email], "startTime": {"dateTime": start_utc.strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": "UTC"},
		"endTime": {"dateTime": end_utc.strftime("%Y-%m-%dT%H:%M:%S"), "timeZone": "UTC"}, "availabilityViewInterval": 30}
	res = mc._http("POST", f"https://graph.microsoft.com/v1.0/users/{email}/calendar/getSchedule", token=token, json=body,
		headers={"Prefer": 'outlook.timezone="UTC"'})
	rows = (res or {}).get("value") or []
	return graph_items_to_blocks(rows[0].get("scheduleItems") if rows else [])


def _google(conn, email, start_utc, end_utc):
	from alphax_crm.crm import meeting_connect as mc

	token = mc._google_token(conn, email)
	body = {"timeMin": start_utc.strftime("%Y-%m-%dT%H:%M:%SZ"), "timeMax": end_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
		"items": [{"id": email}]}
	res = mc._http("POST", "https://www.googleapis.com/calendar/v3/freeBusy", token=token, json=body)
	cal = ((res or {}).get("calendars") or {}).get(email) or {}
	if cal.get("errors"):
		raise Exception(f"Google calendar {email}: {cal['errors'][0].get('reason')}")
	return google_busy_to_blocks(cal.get("busy"))


def external_busy(user, start_sys: datetime, end_sys: datetime) -> list[tuple[datetime, datetime]]:
	"""[(start, end)] in the SYSTEM zone from the user's Microsoft or Google calendar ([] when unavailable)."""
	from alphax_crm.crm import meeting_connect as mc

	email = frappe.db.get_value("User", user, "email")
	if not email:
		return []
	start_utc, end_utc = _to_utc(get_datetime(start_sys)), _to_utc(get_datetime(end_sys))
	key = f"alphax:busy:{email}:{start_utc:%Y%m%d%H}:{end_utc:%Y%m%d%H}"
	cached = frappe.cache().get_value(key)
	if cached is not None:
		return [(get_datetime(a), get_datetime(b)) for a, b in cached]
	blocks = []
	for platform, reader in (("Microsoft Teams", _microsoft), ("Google Meet", _google)):
		conn = mc.connection(platform)
		if not conn:
			continue
		try:
			blocks = [(_to_system(a), _to_system(b)) for a, b in reader(conn, email, start_utc, end_utc)]
			break
		except Exception as e:
			frappe.cache().set_value(ERR_KEY, f"{platform} / {email}: {str(e)[:300]}", expires_in_sec=86400)
			log_error("calendar busy")
	frappe.cache().set_value(key, [(str(a), str(b)) for a, b in blocks], expires_in_sec=CACHE_SECONDS)
	return blocks


def last_error():
	return frappe.cache().get_value(ERR_KEY)
