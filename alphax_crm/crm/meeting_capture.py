"""Meeting capture: what actually happened in a scheduled follow-up (0.52.0).

For every scheduled follow-up the ERP keeps a *Meeting Record*: real start and end, minutes, who joined (with
join / leave times), recordings, transcript (text kept in the ERP), chat, and an optional AI summary.

Where it comes from
-------------------
* Meetings created through a Meeting Connection are read back from the platform after they end — every hour, for
  up to two days (recordings and transcripts can take a while to appear), or at once with "Fetch now":
    Microsoft Teams  Graph: online meeting by join URL → attendance report, recordings, transcripts
    Zoom             past meeting → participants (report API when available), cloud recordings and transcript
    Google Meet      Meet API: conference record by meeting code → participants, recordings, transcript entries
    Webex            ended meeting instance → participants, recordings, transcript
* Otherwise (or as well) from Log Outcome: the user confirms when it really started and ended.

The outcome follow-up gets the real times and duration, and the record's timeline gets one "Meeting held …" entry.
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import cint, get_datetime, now_datetime

from alphax_crm.crm import meeting_connect as mc

SCHEDULE = "AlphaX Follow-up Schedule"
CAPTURE_WINDOW_HOURS = 48
MAX_ATTEMPTS = 24
DONE = ("Captured", "Nothing on the platform")


# ============================================================================ small helpers
def to_local(value):
	"""ISO time from a platform (UTC, 'Z' or offset, up to 7 decimals) -> naive system-time datetime."""
	if not value:
		return None
	if isinstance(value, datetime):
		return value
	s = str(value).strip().replace("Z", "+00:00")
	s = re.sub(r"(\.\d{6})\d+", r"\1", s)
	try:
		dt = datetime.fromisoformat(s)
	except ValueError:
		return None
	if dt.tzinfo is None:
		dt = dt.replace(tzinfo=timezone.utc)
	from zoneinfo import ZoneInfo

	from alphax_crm.crm.schedule import system_tz

	return dt.astimezone(ZoneInfo(system_tz())).replace(tzinfo=None)


def vtt_to_text(vtt):
	"""WebVTT / SRT -> readable 'Speaker: words' lines (cue numbers and timings removed, repeats merged)."""
	lines, last = [], None
	for raw in (vtt or "").splitlines():
		line = raw.strip()
		if not line or line == "WEBVTT" or line.isdigit() or "-->" in line or line.startswith(("NOTE", "STYLE", "Kind:", "Language:")):
			continue
		line = re.sub(r"<v\s+([^>]+)>", r"\1: ", line)
		line = re.sub(r"</?[^>]+>", "", line).strip()
		if line and line != last:
			lines.append(line)
			last = line
	return "\n".join(lines)


def _minutes(a, b):
	if not a or not b:
		return 0
	return max(0, int(round((get_datetime(b) - get_datetime(a)).total_seconds() / 60)))


def _internal_emails():
	return {e.lower() for e in frappe.get_all("User", filters={"user_type": "System User", "enabled": 1}, pluck="email") if e}


# ============================================================================ storing
def store(doc, found, source):
	"""Merge what was found into the meeting record. found = {start, end, attendance, artifacts, transcript}."""
	changed = False
	if found.get("start") and found.get("end"):
		doc.actual_start, doc.actual_end = found["start"], found["end"]
		doc.actual_minutes = _minutes(found["start"], found["end"])
		changed = True
	if found.get("attendance"):
		internal = _internal_emails()
		doc.set("attendance", [])
		for a in found["attendance"]:
			email = (a.get("email") or "").lower()
			doc.append("attendance", {"participant": (a.get("name") or email or _("Guest"))[:140], "email": email or None,
				"joined_at": a.get("joined"), "left_at": a.get("left"),
				"minutes": a.get("minutes") if a.get("minutes") is not None else _minutes(a.get("joined"), a.get("left")),
				"is_internal": 1 if email and email in internal else 0})
		doc.participants_joined = len({(r.email or r.participant) for r in doc.attendance})
		changed = True
	known = {(r.external_id or r.url or r.title) for r in doc.get("artifacts") or []}
	for art in found.get("artifacts") or []:
		key = art.get("external_id") or art.get("url") or art.get("title")
		if key in known:
			continue
		known.add(key)
		doc.append("artifacts", dict(art, captured_on=now_datetime()))
		changed = True
	if found.get("transcript") and found["transcript"] != (doc.transcript or ""):
		doc.transcript = found["transcript"][:1000000]
		changed = True
	has_media = any(r.artifact_type in ("Recording", "Audio", "Transcript") for r in doc.get("artifacts") or []) or bool(doc.transcript)
	if doc.actual_start and has_media:
		status = "Captured"
	elif doc.actual_start or doc.get("attendance"):
		status = "Partly captured"
	else:
		status = "Waiting for the platform"
	was = doc.capture_status
	doc.capture_status = status
	doc.capture_note = found.get("note") or (_("From {0}").format(_(source)) if changed else doc.capture_note)
	doc.flags.alphax_capture = True
	doc.flags.ignore_permissions = True
	doc.save()
	if status in ("Captured", "Partly captured") and was not in ("Captured", "Partly captured"):
		timeline_entry(doc, source)
	update_outcome(doc)
	return status


def update_outcome(doc):
	"""The outcome follow-up shows the real times and duration (unless someone already typed them)."""
	if not doc.completed_follow_up or not doc.actual_start or not frappe.db.exists("AlphaX Follow-up", doc.completed_follow_up):
		return
	row = frappe.db.get_value("AlphaX Follow-up", doc.completed_follow_up, ["started_on", "ended_on", "duration", "meeting"], as_dict=True) or {}
	values = {"meeting": row.get("meeting") or doc.name}
	if not row.get("started_on"):
		values["started_on"] = doc.actual_start
	if not row.get("ended_on") and doc.actual_end:
		values["ended_on"] = doc.actual_end
	if not cint(row.get("duration")) and doc.actual_minutes:
		values["duration"] = doc.actual_minutes * 60
	frappe.db.set_value("AlphaX Follow-up", doc.completed_follow_up, values, update_modified=False)


def timeline_entry(doc, source):
	"""One 'Meeting held' entry on the Lead / Opportunity / PreLead timeline."""
	from frappe.utils import get_url_to_form

	parts = []
	if doc.actual_start:
		parts.append(_("{0} – {1} ({2} min)").format(frappe.utils.format_datetime(doc.actual_start, "EEE dd MMM yyyy, h:mm a"),
			frappe.utils.format_datetime(doc.actual_end, "h:mm a") if doc.actual_end else "…", doc.actual_minutes or 0))
	if doc.participants_joined:
		names = ", ".join(r.participant for r in (doc.attendance or [])[:8])
		parts.append(_("{0} joined: {1}").format(doc.participants_joined, frappe.utils.escape_html(names)))
	kinds = sorted({r.artifact_type for r in doc.artifacts or []})
	if kinds:
		parts.append(_("Available: {0}").format(", ".join(_(k) for k in kinds)))
	content = (f"<b>{frappe.utils.escape_html(_('Meeting held'))} — {frappe.utils.escape_html(doc.subject)}</b> · {frappe.utils.escape_html(_(doc.platform or ''))}<br>"
		+ "<br>".join(parts) + f'<br><a href="{get_url_to_form(SCHEDULE, doc.name)}">{_("Open the meeting record")}</a>')
	try:
		comm = frappe.get_doc({"doctype": "Communication", "communication_type": "Communication", "communication_medium": "Meeting",
			"sent_or_received": "Sent", "subject": _("Meeting held — {0}").format(doc.subject)[:140], "content": content,
			"reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
			"communication_date": doc.actual_start or now_datetime(), "status": "Linked"})
		comm.flags.alphax_generated = True
		comm.insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(title="AlphaX CRM: meeting timeline entry", message=frappe.get_traceback())


def record_by_hand(schedule, started_on, ended_on):
	"""Log Outcome: the user confirms the real start and end (used when the platform has no data, or as well)."""
	if not schedule or not started_on or not frappe.db.exists(SCHEDULE, schedule):
		return
	doc = frappe.get_doc(SCHEDULE, schedule)
	if doc.capture_status == "Captured":
		return  # the platform's own record wins
	doc.actual_start, doc.actual_end = get_datetime(started_on), get_datetime(ended_on) if ended_on else None
	doc.actual_minutes = _minutes(doc.actual_start, doc.actual_end)
	if not doc.capture_status or doc.capture_status in ("Waiting for the meeting", "Nothing on the platform", "Failed"):
		doc.capture_status = "Entered by hand"
	doc.flags.alphax_capture = True
	doc.flags.ignore_permissions = True
	doc.save()


# ============================================================================ download (optional copy in the ERP)
def _download(conn, doc, url, name, token=None, params=None):
	"""Save a recording / file as a private attachment of the meeting, within the size limit. Returns file_url."""
	if not cint(conn.download_recordings) or not url:
		return None
	import requests

	limit = (cint(conn.max_download_mb) or 200) * 1024 * 1024
	headers = {"Authorization": f"Bearer {token}"} if token else {}
	with requests.get(url, headers=headers, params=params, stream=True, timeout=60, allow_redirects=True) as r:
		if r.status_code != 200:
			return None
		size = cint(r.headers.get("Content-Length"))
		if size and size > limit:
			return None
		chunks, total = [], 0
		for chunk in r.iter_content(1024 * 1024):
			total += len(chunk)
			if total > limit:
				return None
			chunks.append(chunk)
	from frappe.utils.file_manager import save_file

	f = save_file(name, b"".join(chunks), SCHEDULE, doc.name, is_private=1)
	return f.file_url


# ============================================================================ Microsoft Teams
def _teams(conn, doc):
	token = mc._graph_token(conn)
	host = doc.online_meeting_host or conn.host_email
	base = f"{mc.GRAPH}/users/{host}/onlineMeetings"
	found = {"artifacts": []}
	res = mc._http("GET", f"{base}?$filter=JoinWebUrl eq '{doc.meeting_link}'", token)
	meetings = res.get("value") or []
	if not meetings:
		return dict(found, note=_("Teams has no online meeting for this join link yet (check the application access policy)."))
	mid = meetings[0]["id"]
	reports = (mc._http("GET", f"{base}/{mid}/attendanceReports", token).get("value") or [])
	if reports:
		latest = sorted(reports, key=lambda r: r.get("meetingStartDateTime") or "")[-1]
		rep = mc._http("GET", f"{base}/{mid}/attendanceReports/{latest['id']}?$expand=attendanceRecords", token)
		found["start"], found["end"] = to_local(rep.get("meetingStartDateTime")), to_local(rep.get("meetingEndDateTime"))
		found["attendance"] = []
		for a in rep.get("attendanceRecords") or []:
			intervals = a.get("attendanceIntervals") or [{}]
			found["attendance"].append({"name": (a.get("identity") or {}).get("displayName"), "email": a.get("emailAddress"),
				"joined": to_local(intervals[0].get("joinDateTime")), "left": to_local(intervals[-1].get("leaveDateTime")),
				"minutes": round(cint(a.get("totalAttendanceInSeconds")) / 60)})
	for rec in _safe(lambda: mc._http("GET", f"{base}/{mid}/recordings", token).get("value")) or []:
		file_url = _safe(lambda rec=rec: _download(conn, doc, rec.get("recordingContentUrl"), f"{doc.name}-teams-recording.mp4", token))
		found["artifacts"].append({"artifact_type": "Recording", "external_id": rec.get("id"), "file": file_url,
			"title": _("Teams recording · {0}").format(to_local(rec.get("createdDateTime")) or ""),
			"url": _("Saved in the organizer's OneDrive (Recordings) and the meeting chat in Teams.")})
	for t in _safe(lambda: mc._http("GET", f"{base}/{mid}/transcripts", token).get("value")) or []:
		text = ""
		if cint(conn.capture_transcript):
			text = _safe(lambda t=t: _raw(f"{base}/{mid}/transcripts/{t['id']}/content?$format=text/vtt", token)) or ""
			found["transcript"] = vtt_to_text(text) or found.get("transcript")
		found["artifacts"].append({"artifact_type": "Transcript", "external_id": t.get("id"),
			"title": _("Teams transcript"), "url": _("In the meeting chat in Teams (Recap).")})
	return found


def _raw(url, token=None, params=None):
	import requests

	r = requests.get(url, headers={"Authorization": f"Bearer {token}"} if token else {}, params=params, timeout=60)
	if r.status_code != 200:
		raise mc.MeetingError(f"HTTP {r.status_code}")
	return r.text


def _safe(fn):
	"""Optional parts (recordings, transcripts …) may need extra permissions: missing them must not lose the rest."""
	try:
		return fn()
	except Exception as e:  # noqa: BLE001
		frappe.logger("alphax_crm").info(f"meeting capture optional part skipped: {e}")
		return None


# ============================================================================ Zoom
def _zoom(conn, doc):
	token = mc._zoom_token(conn)
	mid = doc.online_meeting_id
	found = {"artifacts": []}
	try:
		past = mc._http("GET", f"{mc.ZOOM}/past_meetings/{mid}", token)
	except mc.MeetingError as e:
		if "HTTP 404" in str(e) or "HTTP 400" in str(e):
			return dict(found, note=_("Zoom has no record of this meeting being held yet."))
		raise
	uuid = past.get("uuid") or mid
	uid = quote(quote(uuid, safe=""), safe="") if ("/" in uuid or uuid.startswith("/")) else quote(uuid, safe="")
	found["start"], found["end"] = to_local(past.get("start_time")), to_local(past.get("end_time"))
	people = _safe(lambda: mc._http("GET", f"{mc.ZOOM}/report/meetings/{uid}/participants?page_size=300", token).get("participants"))
	if people:
		found["attendance"] = [{"name": p.get("name"), "email": p.get("user_email"), "joined": to_local(p.get("join_time")),
			"left": to_local(p.get("leave_time")), "minutes": round(cint(p.get("duration")) / 60)} for p in people]
	else:
		people = _safe(lambda: mc._http("GET", f"{mc.ZOOM}/past_meetings/{uid}/participants?page_size=300", token).get("participants")) or []
		found["attendance"] = [{"name": p.get("name"), "email": p.get("user_email")} for p in people] or None
	rec = _safe(lambda: mc._http("GET", f"{mc.ZOOM}/meetings/{uid}/recordings", token)) or {}
	kinds = {"MP4": "Recording", "M4A": "Audio", "TRANSCRIPT": "Transcript", "CHAT": "Chat", "CC": "Transcript"}
	for f in rec.get("recording_files") or []:
		kind = kinds.get(f.get("file_type"))
		if not kind or f.get("status") not in (None, "completed"):
			continue
		art = {"artifact_type": kind, "external_id": f.get("id"), "url": f.get("play_url") or rec.get("share_url") or f.get("download_url"),
			"title": _("Zoom {0} · {1}").format(_(kind).lower(), f.get("recording_type") or ""), "size_mb": round(cint(f.get("file_size")) / 1048576, 1)}
		if kind == "Transcript" and cint(conn.capture_transcript):
			text = _safe(lambda f=f: _raw(f["download_url"], params={"access_token": token}))
			if text:
				found["transcript"] = vtt_to_text(text)
		if kind in ("Recording", "Audio"):
			art["file"] = _safe(lambda f=f, kind=kind: _download(conn, doc, f.get("download_url"),
				f"{doc.name}-zoom-{kind.lower()}.{(f.get('file_extension') or 'mp4').lower()}", params={"access_token": token}))
		found["artifacts"].append(art)
	return found


# ============================================================================ Google Meet
MEET = "https://meet.googleapis.com/v2"
MEET_SCOPE = "https://www.googleapis.com/auth/meetings.space.readonly"


def _google(conn, doc):
	code = (re.search(r"meet\.google\.com/([a-z0-9-]+)", doc.meeting_link or "") or [None, None])[1]
	found = {"artifacts": []}
	if not code:
		return dict(found, note=_("No Google Meet link on this follow-up."))
	token = mc._google_token(conn, doc.online_meeting_host or conn.host_email, scope=MEET_SCOPE)
	records = mc._http("GET", f'{MEET}/conferenceRecords?filter=space.meeting_code="{code}"', token).get("conferenceRecords") or []
	start_after = get_datetime(doc.start_datetime) - timedelta(hours=2)
	records = [r for r in records if (to_local(r.get("startTime")) or start_after) >= start_after]
	if not records:
		return dict(found, note=_("Google Meet has no record of this meeting being held yet."))
	rec = sorted(records, key=lambda r: r.get("startTime") or "")[-1]
	found["start"], found["end"] = to_local(rec.get("startTime")), to_local(rec.get("endTime"))
	parts = _safe(lambda: mc._http("GET", f"{MEET}/{rec['name']}/participants?pageSize=250", token).get("participants")) or []
	names = {}
	found["attendance"] = []
	for p in parts:
		who = p.get("signedinUser") or p.get("anonymousUser") or p.get("phoneUser") or {}
		names[p.get("name")] = who.get("displayName")
		found["attendance"].append({"name": who.get("displayName"), "joined": to_local(p.get("earliestStartTime")),
			"left": to_local(p.get("latestEndTime"))})
	for r in _safe(lambda: mc._http("GET", f"{MEET}/{rec['name']}/recordings", token).get("recordings")) or []:
		dest = r.get("driveDestination") or {}
		found["artifacts"].append({"artifact_type": "Recording", "external_id": r.get("name"), "url": dest.get("exportUri"),
			"title": _("Google Meet recording (Google Drive)")})
	for t in _safe(lambda: mc._http("GET", f"{MEET}/{rec['name']}/transcripts", token).get("transcripts")) or []:
		found["artifacts"].append({"artifact_type": "Transcript", "external_id": t.get("name"),
			"url": (t.get("docsDestination") or {}).get("exportUri"), "title": _("Google Meet transcript (Google Docs)")})
		if cint(conn.capture_transcript):
			entries = _safe(lambda t=t: mc._http("GET", f"{MEET}/{t['name']}/entries?pageSize=100", token).get("transcriptEntries")) or []
			if entries:
				found["transcript"] = "\n".join(f"{names.get(e.get('participant')) or _('Speaker')}: {e.get('text', '')}" for e in entries)
	return found


# ============================================================================ Webex
def _webex(conn, doc):
	found = {"artifacts": []}
	items = mc._webex(conn, "GET", f"{mc.WEBEX}/meetings?meetingSeriesId={doc.online_meeting_id}&meetingType=meeting&state=ended").get("items") or []
	if not items:
		return dict(found, note=_("Webex has no ended meeting for this follow-up yet."))
	inst = sorted(items, key=lambda m: m.get("start") or "")[-1]
	found["start"], found["end"] = to_local(inst.get("start")), to_local(inst.get("end"))
	people = _safe(lambda: mc._webex(conn, "GET", f"{mc.WEBEX}/meetingParticipants?meetingId={inst['id']}&max=200").get("items")) or []
	found["attendance"] = [{"name": p.get("displayName"), "email": p.get("email"), "joined": to_local(p.get("joinedTime")),
		"left": to_local(p.get("leftTime"))} for p in people] or None
	for r in _safe(lambda: mc._webex(conn, "GET", f"{mc.WEBEX}/recordings?meetingId={inst['id']}").get("items")) or []:
		found["artifacts"].append({"artifact_type": "Recording", "external_id": r.get("id"), "url": r.get("playbackUrl"),
			"title": _("Webex recording · {0}").format(r.get("topic") or ""), "size_mb": round(cint(r.get("sizeBytes")) / 1048576, 1),
			"file": _safe(lambda r=r: _download(conn, doc, r.get("downloadUrl"), f"{doc.name}-webex-recording.mp4", mc._webex_token(conn)))})
	for t in _safe(lambda: mc._webex(conn, "GET", f"{mc.WEBEX}/meetingTranscripts?meetingId={inst['id']}").get("items")) or []:
		found["artifacts"].append({"artifact_type": "Transcript", "external_id": t.get("id"), "url": t.get("txtDownloadLink"),
			"title": _("Webex transcript")})
		if cint(conn.capture_transcript) and t.get("txtDownloadLink"):
			text = _safe(lambda t=t: _raw(t["txtDownloadLink"], mc._webex_token(conn)))
			if text:
				found["transcript"] = vtt_to_text(text) if "-->" in text else text
	return found


FETCHERS = {"Microsoft Teams": _teams, "Zoom": _zoom, "Google Meet": _google, "Webex": _webex}


# ============================================================================ running it
def capture(doc):
	"""Fetch from the platform and store. Returns the new capture status."""
	platform = doc.online_meeting_platform
	conn = mc.connection(platform) if platform else None
	if not conn or not doc.online_meeting_id or not cint(conn.get("capture_after_meeting", 1)):
		return doc.capture_status
	doc.capture_attempts = cint(doc.capture_attempts) + 1
	try:
		found = FETCHERS[platform](conn, doc)
	except mc.MeetingError as e:
		doc.db_set({"capture_attempts": doc.capture_attempts, "capture_status": "Failed",
			"capture_note": f"{now_datetime():%Y-%m-%d %H:%M} · {e}"[:1000]}, update_modified=False)
		return "Failed"
	status = store(doc, found, platform)
	if status == "Waiting for the platform" and (now_datetime() - get_datetime(doc.end_datetime)) > timedelta(hours=CAPTURE_WINDOW_HOURS):
		doc.db_set("capture_status", "Nothing on the platform", update_modified=False)
		status = "Nothing on the platform"
	return status


def capture_pending():
	"""Hourly: meetings created through a connection that ended in the last two days and are not fully captured."""
	now = now_datetime()
	names = frappe.get_all(SCHEDULE, filters={
		"online_meeting_id": ["is", "set"], "repeat": "Does not repeat", "status": ["in", ["Scheduled", "Completed"]],
		"end_datetime": ["between", [now - timedelta(hours=CAPTURE_WINDOW_HOURS), now - timedelta(minutes=10)]],
		"capture_status": ["not in", list(DONE)], "capture_attempts": ["<", MAX_ATTEMPTS]}, pluck="name", limit_page_length=200)
	for name in names:
		try:
			capture(frappe.get_doc(SCHEDULE, name))
			frappe.db.commit()
		except Exception:
			frappe.db.rollback()
			frappe.log_error(title="AlphaX CRM: meeting capture", message=frappe.get_traceback())


def mark_waiting(doc):
	"""on_update of a schedule: a connected meeting starts as 'Waiting for the meeting'."""
	if doc.online_meeting_id and not doc.capture_status and doc.repeat == "Does not repeat":
		doc.db_set("capture_status", "Waiting for the meeting", update_modified=False)


@frappe.whitelist()
def fetch_now(name):
	doc = frappe.get_doc(SCHEDULE, name)
	doc.check_permission("write")
	if not doc.online_meeting_id:
		frappe.throw(_("This follow-up was not created through a Meeting Connection, so there is nothing to fetch. "
			"Use Log Outcome to record when it started and ended."))
	if get_datetime(doc.end_datetime) > now_datetime() and get_datetime(doc.start_datetime) > now_datetime():
		frappe.throw(_("The meeting has not started yet."))
	status = capture(doc)
	doc.reload()
	return {"status": status, "note": doc.capture_note, "minutes": doc.actual_minutes, "joined": doc.participants_joined,
		"artifacts": len(doc.artifacts or [])}


@frappe.whitelist()
def summarise(name):
	"""AI summary of the transcript: what was discussed, decisions, objections, next steps (owners, dates)."""
	doc = frappe.get_doc(SCHEDULE, name)
	doc.check_permission("write")
	if not (doc.transcript or "").strip():
		frappe.throw(_("There is no transcript for this meeting yet."))
	from alphax_crm.ai import engine

	text = engine.complete(
		"You summarise sales meetings for a CRM. Write plain text, no markdown headings, in the transcript's language. "
		"Sections: Summary (3-5 sentences); Decisions; Client concerns; Next steps (who, what, by when). Be factual; "
		"do not invent anything that is not in the transcript.",
		f"Meeting: {doc.subject}\nRegarding: {doc.reference_doctype} {doc.reference_name}\n\nTranscript:\n{doc.transcript[:60000]}",
		feature="meeting_summary", reference=(SCHEDULE, doc.name), max_tokens=900)
	doc.db_set("ai_meeting_summary", text.strip(), update_modified=False)
	return text.strip()


@frappe.whitelist()
def record(name):
	"""What a form / the Lead panel shows about a meeting that has happened."""
	doc = frappe.get_doc(SCHEDULE, name)
	doc.check_permission("read")
	return {
		"name": doc.name, "subject": doc.subject, "platform": doc.platform, "status": doc.status,
		"planned_start": str(doc.start_datetime or ""), "planned_end": str(doc.end_datetime or ""),
		"actual_start": str(doc.actual_start or ""), "actual_end": str(doc.actual_end or ""), "actual_minutes": cint(doc.actual_minutes),
		"joined": cint(doc.participants_joined), "capture_status": doc.capture_status or "", "capture_note": doc.capture_note or "",
		"attendance": [{"participant": a.participant, "email": a.email, "joined_at": str(a.joined_at or ""), "left_at": str(a.left_at or ""),
			"minutes": cint(a.minutes), "is_internal": cint(a.is_internal)} for a in doc.attendance or []],
		"artifacts": [{"type": a.artifact_type, "title": a.title, "url": a.url if (a.url or "").startswith("http") else "",
			"note": a.url if a.url and not a.url.startswith("http") else "", "file": a.file} for a in doc.artifacts or []],
		"has_transcript": bool((doc.transcript or "").strip()), "ai_summary": doc.ai_meeting_summary or "",
		"can_fetch": bool(doc.online_meeting_id) and frappe.has_permission(SCHEDULE, "write", doc),
		"can_write": frappe.has_permission(SCHEDULE, "write", doc),
	}
