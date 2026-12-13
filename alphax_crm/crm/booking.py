"""Booking pages: a salesperson's "pick a time" link (0.53).

A visitor (or a Lead sent a personal link) sees free start times that respect:
  * the salesperson's working hours (page hours, else the CRM business days/hours),
  * minimum notice, the gap between meetings, how far ahead, a daily cap,
  * holidays / non-working days and approved leave,
  * every meeting already in the CRM (AlphaX Follow-up Schedule, including repeats) and Desk Events.

A booking becomes an AlphaX Follow-up Schedule on the Lead (or PreLead): online meeting, invitation,
reminders, Event and the Lead's next follow-up date all follow from the schedule as usual. The visitor gets
a private link to reschedule or cancel.

Guest endpoints are rate-limited, never reveal what the salesperson is busy with (only free times),
and a Lead's personal link carries a signed token, not the Lead's name.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import re
import secrets
from contextlib import contextmanager
from datetime import date, datetime, time, timedelta

import frappe
from frappe import _
from frappe.rate_limiter import rate_limit
from frappe.utils import cint, escape_html, get_datetime, get_url, getdate, now_datetime

from alphax_crm.crm.utils import get_settings, log_error

PAGE = "AlphaX Booking Page"
SCHEDULE = "AlphaX Follow-up Schedule"
WEEKDAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
MAX_DAYS_PER_CALL = 14
SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9\-]{1,60}$")


# ============================================================================ pure slot engine
def _overlaps(a_start, a_end, b_start, b_end) -> bool:
	return a_start < b_end and b_start < a_end


def day_slots(day: date, windows, duration: int, *, step: int = 30, buffer: int = 0, earliest: datetime | None = None,
		busy=(), already_booked: int = 0, max_per_day: int = 0) -> list[datetime]:
	"""Free start times on `day` (all values naive, in the page's time zone).

	windows: [(time_from, time_to)] working windows for that day.
	busy:    [(start, end)] meetings that day; a slot must keep `buffer` minutes clear of each.
	"""
	if max_per_day and already_booked >= max_per_day:
		return []
	dur, gap, stp = timedelta(minutes=duration), timedelta(minutes=max(0, buffer)), timedelta(minutes=max(5, step))
	padded = [(s - gap, e + gap) for s, e in busy]
	out = []
	for t_from, t_to in sorted(windows):
		cur, stop = datetime.combine(day, t_from), datetime.combine(day, t_to)
		while cur + dur <= stop:
			if (earliest is None or cur >= earliest) and not any(_overlaps(cur, cur + dur, s, e) for s, e in padded):
				out.append(cur)
			cur += stp
	return out


def windows_for(cfg, day: date) -> list:
	"""Working windows of `day` from the page config (a dict: hours=[(weekday, from, to)], fallback=(days, start, end))."""
	name = WEEKDAYS[day.weekday()]
	rows = [(f, t) for wd, f, t in cfg.get("hours") or [] if wd == name and f and t and f < t]
	if cfg.get("hours"):
		return rows
	days, start, end = cfg.get("fallback") or (set(range(7)), time(9), time(17))
	return [(start, end)] if day.weekday() in days and start < end else []


def _as_time(v) -> time | None:
	if v is None or v == "":
		return None
	if isinstance(v, time):
		return v
	if isinstance(v, timedelta):
		secs = int(v.total_seconds()) % 86400
		return time(secs // 3600, (secs % 3600) // 60)
	parts = [int(float(x)) for x in str(v).split(":")[:3]]
	while len(parts) < 3:
		parts.append(0)
	return time(*parts)


# ============================================================================ time zones
def _tz(name):
	from zoneinfo import ZoneInfo

	try:
		return ZoneInfo(name)
	except Exception:
		return None


def system_tz() -> str:
	from alphax_crm.crm.schedule import system_tz as stz

	return stz()


def page_tz(page) -> str:
	tz = (page.get("time_zone") or "").strip()
	return tz if tz and _tz(tz) else system_tz()


def to_zone(dt, from_tz, to_tz):
	"""Naive datetime in from_tz -> naive datetime in to_tz."""
	if from_tz == to_tz:
		return get_datetime(dt)
	return get_datetime(dt).replace(tzinfo=_tz(from_tz)).astimezone(_tz(to_tz)).replace(tzinfo=None)


def iso_utc(dt, tz) -> str:
	return get_datetime(dt).replace(tzinfo=_tz(tz)).astimezone(_tz("UTC")).strftime("%Y-%m-%dT%H:%M:%SZ")


def parse_iso(value, tz) -> datetime:
	"""ISO string (with Z / offset, or naive = page zone) -> naive datetime in tz."""
	s = str(value or "").strip().replace("Z", "+00:00")
	dt = datetime.fromisoformat(s)
	if dt.tzinfo is None:
		return dt
	return dt.astimezone(_tz(tz)).replace(tzinfo=None)


# ============================================================================ tokens
def _secret() -> bytes:
	from frappe.utils.password import get_encryption_key

	return (get_encryption_key() + "|alphax-booking").encode()


def _b64(raw: bytes) -> str:
	return base64.urlsafe_b64encode(raw).decode().rstrip("=")


def _unb64(s: str) -> bytes:
	return base64.urlsafe_b64decode(s + "=" * (-len(s) % 4))


def sign_reference(doctype, name, secret: bytes | None = None) -> str:
	body = _b64(json.dumps([doctype, name], separators=(",", ":")).encode())
	mac = hmac.new(secret or _secret(), body.encode(), hashlib.sha256).digest()[:12]
	return f"{body}.{_b64(mac)}"


def read_reference(token, secret: bytes | None = None):
	"""(doctype, name) from a personal-link token, or None when it is not genuine."""
	try:
		body, mac = str(token or "").split(".", 1)
		good = hmac.new(secret or _secret(), body.encode(), hashlib.sha256).digest()[:12]
		if not hmac.compare_digest(_b64(good), mac):
			return None
		dt, name = json.loads(_unb64(body))
		return (dt, name) if dt in ("Lead", "AlphaX PreLead", "Opportunity") else None
	except Exception:
		return None


# ============================================================================ page + busy times
def _get_page(slug):
	slug = (slug or "").strip().lower()
	if not SLUG_RE.match(slug):
		return None
	return frappe.db.get_value(PAGE, slug, "*", as_dict=True)


def _cfg(page):
	hours = [(r.weekday, _as_time(r.from_time), _as_time(r.to_time)) for r in frappe.get_all("AlphaX Booking Hours",
		filters={"parent": page.name, "parenttype": PAGE}, fields=["weekday", "from_time", "to_time"], order_by="idx")]
	from alphax_crm.crm import automation as auto

	cal = auto.calendar()
	return {"hours": hours, "fallback": (cal.days, cal.start, cal.end), "holidays": cal.holidays}


def durations(page) -> list[dict]:
	rows = frappe.get_all("AlphaX Booking Duration", filters={"parent": page.name, "parenttype": PAGE},
		fields=["label", "minutes"], order_by="idx")
	rows = [{"label": r.label, "minutes": cint(r.minutes)} for r in rows if 5 <= cint(r.minutes) <= 480]
	return rows or [{"label": _("Meeting"), "minutes": 30}]


def _user_schedules(user):
	"""Scheduled meetings the user organises or attends (names)."""
	own = set(frappe.get_all(SCHEDULE, filters={"status": "Scheduled", "organizer": user}, pluck="name"))
	att = frappe.get_all("AlphaX Follow-up Attendee", filters={"parenttype": SCHEDULE, "user": user}, pluck="parent")
	if att:
		own |= set(frappe.get_all(SCHEDULE, filters={"status": "Scheduled", "name": ["in", list(set(att))]}, pluck="name"))
	return own


def busy_times(user, start: datetime, end: datetime, *, block_leave=True, external=False) -> list[tuple[datetime, datetime]]:
	"""[(start, end)] in the SYSTEM zone when the user is not free between start and end."""
	from alphax_crm.crm.schedule import occurrences

	out = []
	fields = ["name", "start_datetime", "end_datetime", "repeat", "repeat_every", "repeat_until", "all_day"]
	names = _user_schedules(user)
	if names:
		for s in frappe.get_all(SCHEDULE, filters={"name": ["in", list(names)]}, fields=fields):
			for a, b in occurrences(s, start, end):
				if cint(s.all_day):
					a, b = datetime.combine(a.date(), time(0)), datetime.combine(b.date(), time(23, 59, 59))
				out.append((a, b))
	# Desk events the user owns or takes part in (not ones mirrored from schedules, already counted)
	mirrored = set(filter(None, frappe.get_all(SCHEDULE, filters={"name": ["in", list(names)], "event": ["is", "set"]},
		pluck="event"))) if names else set()
	ev = frappe.get_all("Event", filters={"owner": user, "status": ["not in", ["Cancelled", "Closed"]],
		"starts_on": ["<=", end], "event_type": ["!=", "Public"]},
		fields=["name", "starts_on", "ends_on", "all_day", "repeat_this_event"], limit=500)
	for e in ev:
		if e.name in mirrored or cint(e.repeat_this_event):
			continue  # Desk repeating events: not expanded here (the CRM's own repeats are)
		a = get_datetime(e.starts_on)
		b = get_datetime(e.ends_on) if e.ends_on else a + timedelta(hours=1)
		if cint(e.all_day):
			a, b = datetime.combine(a.date(), time(0)), datetime.combine(b.date(), time(23, 59, 59))
		if b >= start:
			out.append((a, b))
	if block_leave:
		for d in leave_days(user, start.date(), end.date()):
			out.append((datetime.combine(d, time(0)), datetime.combine(d, time(23, 59, 59))))
	if external:
		from alphax_crm.crm.calendar_busy import external_busy

		out += external_busy(user, start, end)
	return out


def leave_days(user, start: date, end: date) -> set:
	"""Approved leave of the user's Employee (HRMS), when HRMS is installed."""
	if not frappe.db.exists("DocType", "Leave Application"):
		return set()
	emp = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "name")
	if not emp:
		return set()
	out = set()
	for la in frappe.get_all("Leave Application", filters={"employee": emp, "status": "Approved", "docstatus": 1,
			"from_date": ["<=", end], "to_date": [">=", start]}, fields=["from_date", "to_date"]):
		d = max(getdate(la.from_date), start)
		while d <= min(getdate(la.to_date), end):
			out.add(d)
			d += timedelta(days=1)
	return out


def _booked_count(page_name, day_start, day_end, host=None):
	filters = {"booking_page": page_name, "status": ["!=", "Cancelled"], "start_datetime": ["between", [day_start, day_end]]}
	if host:
		filters["organizer"] = host
	return frappe.db.count(SCHEDULE, filters)


TEAM_ANY, TEAM_ALL = "Team: next free person", "Team: everyone together"


def hosts(page) -> list[str]:
	"""Whose calendars the page books: the owner, or the active team members."""
	if (page.get("page_type") or "Personal") == "Personal":
		return [page.user]
	rows = frappe.get_all("AlphaX Booking Member", filters={"parent": page.name, "parenttype": PAGE, "active": 1},
		pluck="user", order_by="idx")
	users = [u for u in rows if frappe.db.get_value("User", u, "enabled")]
	return users or [page.user]


def combine(per_user: dict, mode: str) -> dict:
	"""{user: {day: [slot]}} -> {day: [slot]}: any member free (union) or all members free (intersection)."""
	days = set()
	for d in per_user.values():
		days |= set(d)
	out = {}
	for day in sorted(days):
		sets = [set(per_user[u].get(day, [])) for u in per_user]
		chosen = set.intersection(*sets) if mode == TEAM_ALL else set.union(*sets)
		if chosen:
			out[day] = sorted(chosen)
	return out


def _user_slots(page, user, start_day, end_day, minutes, tz, stz, cfg, earliest, exclude_schedule=None):
	sys_start = to_zone(datetime.combine(start_day, time(0)), tz, stz) - timedelta(days=1)
	sys_end = to_zone(datetime.combine(end_day, time(23, 59, 59)), tz, stz) + timedelta(days=1)
	busy_sys = busy_times(user, sys_start, sys_end, block_leave=cint(page.block_leave), external=cint(page.get("check_calendars")))
	if exclude_schedule:
		mine = frappe.db.get_value(SCHEDULE, exclude_schedule, ["start_datetime", "end_datetime"], as_dict=True)
		if mine:
			a0, b0 = get_datetime(mine.start_datetime), get_datetime(mine.end_datetime)
			busy_sys = [b for b in busy_sys if not (b[0] == a0 and b[1] == b0)]
	busy_local = [(to_zone(a, stz, tz), to_zone(b, stz, tz)) for a, b in busy_sys]
	out = {}
	d = start_day
	while d <= end_day:
		if cint(page.skip_holidays) and d in cfg["holidays"]:
			d += timedelta(days=1)
			continue
		wins = windows_for(cfg, d)
		if wins:
			day_busy = [(a, b) for a, b in busy_local if a.date() <= d <= b.date()]
			booked = 0
			if cint(page.max_per_day):
				booked = _booked_count(page.name, to_zone(datetime.combine(d, time(0)), tz, stz),
					to_zone(datetime.combine(d, time(23, 59, 59)), tz, stz), host=user if page.get("page_type") != "Personal" else None)
			slots = day_slots(d, wins, minutes, step=cint(page.slot_step_minutes) or 30, buffer=cint(page.buffer_minutes),
				earliest=earliest, busy=day_busy, already_booked=booked, max_per_day=cint(page.max_per_day))
			if slots:
				out[d.isoformat()] = slots
		d += timedelta(days=1)
	return out


def _window(page, start_day, days):
	tz, stz = page_tz(page), system_tz()
	now_local = to_zone(now_datetime(), stz, tz)
	earliest = now_local + timedelta(hours=max(0, cint(page.minimum_notice_hours)))
	last_day = now_local.date() + timedelta(days=max(1, cint(page.horizon_days) or 21))
	days = max(1, min(MAX_DAYS_PER_CALL, cint(days) or 7))
	start_day = max(start_day, now_local.date())
	end_day = min(start_day + timedelta(days=days - 1), last_day)
	return tz, stz, earliest, start_day, end_day


def slots_by_host(page, start_day, days, minutes, *, exclude_schedule=None, only=None) -> dict:
	"""{user: {iso day: [local datetimes]}} for each host (or just `only`)."""
	tz, stz, earliest, start_day, end_day = _window(page, start_day, days)
	if end_day < start_day:
		return {}
	cfg = _cfg(page)
	return {u: _user_slots(page, u, start_day, end_day, minutes, tz, stz, cfg, earliest, exclude_schedule)
		for u in (only or hosts(page))}


def free_slots(page, start_day: date, days: int, minutes: int, *, exclude_schedule=None, only=None) -> dict:
	"""{iso date: [UTC ISO start, ...]} for the page, computed in the page's zone."""
	tz = page_tz(page)
	per = slots_by_host(page, start_day, days, minutes, exclude_schedule=exclude_schedule, only=only)
	if not per:
		return {}
	merged = combine(per, page.get("page_type") or "Personal")
	return {d: [iso_utc(x, tz) for x in v] for d, v in merged.items()}


def pick_host(page, local_start, minutes, exclude_schedule=None):
	"""The member who takes a booking at local_start: free then, with the fewest upcoming bookings on this page."""
	people = hosts(page)
	if (page.get("page_type") or "Personal") != TEAM_ANY:
		return people[0] if page.get("page_type") == "Personal" else page.user
	day = local_start.date()
	per = slots_by_host(page, day, 1, minutes, exclude_schedule=exclude_schedule)
	free = [u for u in people if local_start in per.get(u, {}).get(day.isoformat(), [])]
	if not free:
		return None
	horizon = now_datetime() + timedelta(days=14)
	load = {u: frappe.db.count(SCHEDULE, {"booking_page": page.name, "organizer": u, "status": "Scheduled",
		"start_datetime": ["between", [now_datetime(), horizon]]}) for u in free}
	return sorted(free, key=lambda u: (load[u], people.index(u)))[0]


# ============================================================================ guest API
@contextmanager
def acting_as(user):
	"""Run a guest request's writes as the page's salesperson (owner, timeline author, permissions)."""
	prev = frappe.session.user
	frappe.set_user(user)
	try:
		yield
	finally:
		frappe.set_user(prev)


def _public_name(user):
	return frappe.db.get_value("User", user, "full_name") or user


def _closed(page):
	msg = (page.off_message or "").strip().replace("{name}", _public_name(page.user))
	return {"accepting": 0, "message": msg or _("{0} is not taking bookings at the moment.").format(_public_name(page.user))}


def _feature_on():
	return cint(get_settings().get("booking_enabled", 1))


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60 * 60)
def page_info(slug, ref=None):
	page = _get_page(slug)
	if not page or not _feature_on():
		frappe.throw(_("This booking link does not exist."), frappe.DoesNotExistError)
	if not cint(page.enabled):
		return _closed(page)
	team = (page.get("page_type") or "Personal") != "Personal"
	name = (page.page_title or _("our team")) if team else _public_name(page.user)
	out = {"accepting": 1, "title": page.page_title or _("Book a meeting with {0}").format(name), "host": name,
		"intro": page.intro or "", "durations": durations(page), "time_zone": page_tz(page),
		"ask_phone": cint(page.ask_phone), "ask_company": cint(page.ask_company), "platform": page.platform}
	r = read_reference(ref) if ref else None
	if r and frappe.db.exists(*r):
		out["prefill"] = _prefill(*r)
	return out


def _prefill(doctype, name):
	if doctype == "Lead":
		v = frappe.db.get_value("Lead", name, ["lead_name", "email_id", "mobile_no", "company_name"], as_dict=True) or {}
		return {"name": v.get("lead_name"), "email": v.get("email_id"), "phone": v.get("mobile_no"), "company": v.get("company_name")}
	if doctype == "AlphaX PreLead":
		v = frappe.db.get_value(doctype, name, ["prospect_name", "email_id", "mobile_no", "company_name"], as_dict=True) or {}
		return {"name": v.get("prospect_name"), "email": v.get("email_id"), "phone": v.get("mobile_no"), "company": v.get("company_name")}
	return {}


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=300, seconds=60 * 60)
def slots(slug, start_date=None, days=7, minutes=None, token=None):
	page = _get_page(slug)
	if not page or not cint(page.enabled) or not _feature_on():
		return {"slots": {}}
	only, exclude = None, None
	if token:  # rescheduling: the same host keeps the meeting; its own time does not block
		doc, p2 = _by_token(token)
		if doc and p2 and p2.name == page.name:
			exclude = doc.name
			if page.get("page_type") != TEAM_ALL:
				only = [doc.organizer]
	allowed = {d["minutes"] for d in durations(page)}
	minutes = cint(minutes) if cint(minutes) in allowed else min(allowed)
	try:
		start = getdate(start_date) if start_date else getdate()
	except Exception:
		start = getdate()
	return {"slots": free_slots(page, start, days, minutes, exclude_schedule=exclude, only=only), "minutes": minutes,
		"time_zone": page_tz(page)}


def _clean(v, n=140):
	return re.sub(r"[\x00-\x1f<>]", " ", str(v or "")).strip()[:n]


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def book(slug, start, minutes, name, email, phone=None, company=None, note=None, ref=None, website=None):
	"""Book a free slot. `website` is a hidden field: filled only by bots."""
	if website:
		return {"ok": 1}  # quietly ignore bots
	page = _get_page(slug)
	if not page or not cint(page.enabled) or not _feature_on():
		frappe.throw(_("This booking link is not accepting bookings."))
	name, email, phone, company = _clean(name), _clean(email, 200).lower(), _clean(phone, 40), _clean(company)
	note = _clean(note, 1000)
	if not name or not frappe.utils.validate_email_address(email):
		frappe.throw(_("Please enter your name and a valid email address."))
	if cint(page.ask_phone) and not phone:
		frappe.throw(_("Please enter your mobile number."))
	allowed = {d["minutes"]: d["label"] for d in durations(page)}
	minutes = cint(minutes)
	if minutes not in allowed:
		frappe.throw(_("Please choose a meeting type."))
	tz = page_tz(page)
	try:
		local_start = parse_iso(start, tz)
	except Exception:
		frappe.throw(_("Please choose a time."))
	if not _still_free(page, local_start, minutes):
		frappe.throw(_("Sorry, that time was just taken. Please pick another."), title=_("Time no longer free"))
	host = pick_host(page, local_start, minutes)
	if not host:
		frappe.throw(_("Sorry, that time was just taken. Please pick another."), title=_("Time no longer free"))
	reference = read_reference(ref) if ref else None
	with acting_as(host):
		if not (reference and frappe.db.exists(*reference)):
			reference = _match_or_create(page, name, email, phone, company, note, host)
		doc = _create_schedule(page, reference, local_start, minutes, allowed[minutes], name, email, phone, company, note, host)
		_notify_owner(page, doc)
		return {"ok": 1, **_public_view(doc, page)}


def _still_free(page, local_start, minutes, exclude=None, only=None):
	day = local_start.date()
	slots_ = free_slots(page, day, 1, minutes, exclude_schedule=exclude, only=only).get(day.isoformat(), [])
	return iso_utc(local_start, page_tz(page)) in slots_


def _match_or_create(page, name, email, phone, company, note, host=None):
	from alphax_crm.crm import intake

	res = intake.process({"full_name": name, "email": email, "mobile": phone, "company": company, "notes": note,
		"request_id": f"booking:{page.name}:{email}:{now_datetime().strftime('%Y%m%d%H%M')}"},
		source=intake.booking_source(page), channel="Booking Page", owner=host or page.user)
	if not res.get("reference"):
		frappe.throw(_("We could not take your booking just now. Please try again."))
	return res["reference"]


def _create_schedule(page, reference, local_start, minutes, label, name, email, phone, company, note, host=None):
	from alphax_crm.crm import schedule as sch

	tz, stz = page_tz(page), system_tz()
	doc = frappe.new_doc(SCHEDULE)
	doc.reference_doctype, doc.reference_name = reference
	doc.subject = _("{0}: {1}").format(label, name + (f" ({company})" if company else ""))[:140]
	doc.platform = page.platform or "Microsoft Teams"
	host = host or page.user
	doc.organizer = host
	doc.time_zone = tz
	doc.start_datetime = to_zone(local_start, tz, stz)
	doc.end_datetime = doc.start_datetime + timedelta(minutes=minutes)
	doc.create_online_meeting = cint(page.create_online_meeting)
	if page.location:
		if page.location.startswith("http"):
			doc.meeting_link = page.location
		else:
			doc.location = page.location
	doc.agenda = escape_html(note or "")
	doc.send_invitation = 1
	team = hosts(page) if page.get("page_type") == TEAM_ALL else [host]
	for u in dict.fromkeys([host] + team):
		doc.append("attendees", {"attendee_type": "Internal", "user": u, "attendance": "Required"})
	doc.append("attendees", {"attendee_type": "External", "email": email, "full_name": name, "attendance": "Required"})
	for r in sch.default_rules():
		doc.append("reminders", r)
	doc.booking_page = page.name
	doc.booked_by_name, doc.booked_by_email, doc.booked_by_phone, doc.booking_note = name, email, phone, note
	doc.booking_token = secrets.token_urlsafe(24)
	doc.flags.ignore_permissions = True
	doc.flags.alphax_booking = True
	doc.insert(ignore_permissions=True)
	return doc


def _notify_owner(page, doc):
	for user in dict.fromkeys([doc.organizer, page.user]):
		try:
			frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": SCHEDULE,
				"document_name": doc.name, "subject": _("New booking: {0} on {1}").format(escape_html(doc.booked_by_name or ""),
					frappe.utils.format_datetime(doc.start_datetime, "dd-MM-yyyy HH:mm"))}).insert(ignore_permissions=True)
		except Exception:
			log_error("booking notification")


def manage_url(doc) -> str:
	return get_url(f"/book?m={doc.booking_token}") if doc.get("booking_token") else ""


def _public_view(doc, page):
	tz = page_tz(page)
	return {"start": iso_utc(to_zone(doc.start_datetime, system_tz(), tz), tz),
		"end": iso_utc(to_zone(doc.end_datetime, system_tz(), tz), tz), "title": doc.subject,
		"host": _public_name(doc.organizer or page.user), "status": doc.status, "meeting_link": doc.get("meeting_link") or "",
		"location": doc.get("location") or "", "manage_url": manage_url(doc),
		"can_change": int(_can_change(doc, page)), "slug": page.name,
		"minutes": int((get_datetime(doc.end_datetime) - get_datetime(doc.start_datetime)).total_seconds() // 60)}


def _by_token(token):
	token = (token or "").strip()
	if len(token) < 20:
		return None, None
	name = frappe.db.get_value(SCHEDULE, {"booking_token": token}, "name")
	if not name:
		return None, None
	doc = frappe.get_doc(SCHEDULE, name)
	page = frappe.db.get_value(PAGE, doc.booking_page, "*", as_dict=True) if doc.booking_page else None
	return doc, page


def _can_change(doc, page) -> bool:
	if not page or not cint(page.allow_reschedule) or doc.status != "Scheduled":
		return False
	return get_datetime(doc.start_datetime) - now_datetime() >= timedelta(hours=max(0, cint(page.change_notice_hours)))


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60 * 60)
def manage_info(token):
	doc, page = _by_token(token)
	if not doc:
		frappe.throw(_("This link is not valid."), frappe.DoesNotExistError)
	return {**_public_view(doc, page), "durations": durations(page) if page else []}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def reschedule(token, start):
	doc, page = _by_token(token)
	if not doc or not _can_change(doc, page):
		frappe.throw(_("This meeting can no longer be changed online. Please reply to the invitation."))
	minutes = int((get_datetime(doc.end_datetime) - get_datetime(doc.start_datetime)).total_seconds() // 60)
	tz = page_tz(page)
	local_start = parse_iso(start, tz)
	only = None if page.get("page_type") == TEAM_ALL else [doc.organizer]  # the same person keeps the meeting
	if not _still_free(page, local_start, minutes, exclude=doc.name, only=only):
		frappe.throw(_("Sorry, that time is not free. Please pick another."))
	with acting_as(doc.organizer or page.user):
		doc.start_datetime = to_zone(local_start, tz, system_tz())
		doc.end_datetime = doc.start_datetime + timedelta(minutes=minutes)
		doc.flags.ignore_permissions = True
		doc.save(ignore_permissions=True)
		_timeline(doc, _("Rescheduled online by {0}").format(doc.booked_by_name or doc.booked_by_email))
		_notify_owner_change(page, doc, _("Booking moved"))
		return _public_view(doc, page)


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=20, seconds=60 * 60)
def cancel(token, reason=None):
	doc, page = _by_token(token)
	if not doc or not _can_change(doc, page):
		frappe.throw(_("This meeting can no longer be cancelled online. Please reply to the invitation."))
	with acting_as(doc.organizer or page.user):
		doc.status = "Cancelled"
		doc.flags.ignore_permissions = True
		doc.save(ignore_permissions=True)
		_timeline(doc, _("Cancelled online by {0}{1}").format(doc.booked_by_name or doc.booked_by_email,
			(": " + _clean(reason, 500)) if reason else ""))
		_notify_owner_change(page, doc, _("Booking cancelled"))
		return _public_view(doc, page)


def _timeline(doc, text):
	try:
		frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": doc.reference_doctype,
			"reference_name": doc.reference_name, "content": escape_html(text)}).insert(ignore_permissions=True)
	except Exception:
		log_error("booking timeline")


def _notify_owner_change(page, doc, title):
	for user in dict.fromkeys([doc.organizer, page.user]):
		try:
			frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": SCHEDULE,
				"document_name": doc.name, "subject": f"{title}: {escape_html(doc.booked_by_name or '')}"}).insert(ignore_permissions=True)
		except Exception:
			log_error("booking notification")


# ============================================================================ desk API
def page_link(slug, ref_token=None) -> str:
	return get_url(f"/book?p={slug}" + (f"&r={ref_token}" if ref_token else ""))


def my_page(user=None):
	user = user or frappe.session.user
	return frappe.db.get_value(PAGE, {"user": user, "enabled": 1}, "name")


@frappe.whitelist()
def booking_link(reference_doctype, reference_name, page=None):
	"""Personal booking link for a Lead / PreLead / Opportunity (the visitor's details are filled in)."""
	frappe.get_doc(reference_doctype, reference_name).check_permission("read")
	page = page or my_page()
	if not page:
		return {"missing": 1, "message": _("You have no booking page yet. Create one in AlphaX Booking Page (one per salesperson).")}
	return {"url": page_link(page, sign_reference(reference_doctype, reference_name)), "page": page}


@frappe.whitelist()
def setup_my_page():
	"""One click: create the current user's booking page with sensible defaults."""
	user = frappe.session.user
	existing = frappe.db.get_value(PAGE, {"user": user}, "name")
	if existing:
		return existing
	base = re.sub(r"[^a-z0-9]+", "-", (frappe.db.get_value("User", user, "full_name") or user.split("@")[0]).lower()).strip("-")[:40] or "meet"
	slug, n = base, 1
	while frappe.db.exists(PAGE, slug):
		n += 1
		slug = f"{base}-{n}"
	doc = frappe.get_doc({"doctype": PAGE, "slug": slug, "user": user, "enabled": 1,
		"durations": [{"label": _("Intro call"), "minutes": 30}, {"label": _("Meeting / demo"), "minutes": 60}]})
	doc.insert()
	return doc.name


def validate_page(doc, method=None):
	doc.slug = re.sub(r"[^a-z0-9\-]+", "-", (doc.slug or "").strip().lower()).strip("-")
	if not SLUG_RE.match(doc.slug or ""):
		frappe.throw(_("Link Name: 2 to 60 letters, numbers or dashes."))
	if doc.time_zone and not _tz(doc.time_zone):
		frappe.throw(_("{0} is not a time zone (example: Asia/Riyadh).").format(escape_html(doc.time_zone)))
	for r in doc.get("hours") or []:
		if _as_time(r.from_time) >= _as_time(r.to_time):
			frappe.throw(_("Working hours row {0}: From must be before To.").format(r.idx))
	if "Sales Manager" not in frappe.get_roles() and "System Manager" not in frappe.get_roles() and doc.user != frappe.session.user:
		frappe.throw(_("You can set up only your own booking page."))
	if (doc.page_type or "Personal") != "Personal":
		if not [m for m in doc.get("members") or [] if m.active and m.user]:
			frappe.throw(_("A team page needs at least one active member."))
		if not set(frappe.get_roles()) & {"Sales Manager", "System Manager"}:
			frappe.throw(_("Only a Sales Manager can set up a team booking page."))
	doc.page_url = page_link(doc.slug)
