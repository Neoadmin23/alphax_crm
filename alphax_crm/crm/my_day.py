"""My Day: the salesperson's plan for today in one place, plus the morning email and meeting briefings (0.53).

What an assistant would line up for a salesperson each morning, in priority order:
  1. Today's meetings, each with a one-click briefing (who, where the deal stands, what was promised, what to ask).
  2. Meetings that happened but have no minutes yet (while memory is fresh).
  3. Overdue and due work from the CRM process (first contact, schedule meeting, quotation follow-ups...).
  4. Action items we owe, and what the client promised us (due or overdue).
  5. New leads given to me in the last 3 days that nobody has contacted.

Morning email (07:30 site time, working days) sends the same plan. Briefings go out automatically N minutes
before each meeting (Settings 4.8), with AI talking points when AlphaX AI is on.
"""

from __future__ import annotations

from contextlib import contextmanager
from datetime import datetime, time, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, flt, format_datetime, fmt_money, get_datetime, get_url, getdate, \
	now_datetime, strip_html

from alphax_crm.crm.utils import get_settings, log_error

SCHEDULE = "AlphaX Follow-up Schedule"
FOLLOWUP = "AlphaX Follow-up"
PRELEAD = "AlphaX PreLead"


@contextmanager
def as_user(user):
	prev = frappe.session.user
	if user and user != prev:
		frappe.set_user(user)
	try:
		yield
	finally:
		if user and user != prev:
			frappe.set_user(prev)


def _url(doctype, name):
	return get_url(f"/app/{frappe.scrub(doctype).replace('_', '-')}/{name}")


def _title(doctype, name):
	from alphax_crm.crm.schedule import reference_title

	try:
		return reference_title(doctype, name)
	except Exception:
		return name


# ============================================================================ sections
def my_schedule_names(user):
	from alphax_crm.crm.booking import _user_schedules

	return _user_schedules(user)


def meetings_on(user, day):
	from alphax_crm.crm.schedule import occurrences

	names = my_schedule_names(user)
	if not names:
		return []
	start, end = datetime.combine(day, time(0)), datetime.combine(day, time(23, 59, 59))
	out = []
	for s in frappe.get_all(SCHEDULE, filters={"name": ["in", list(names)]}, fields=["name", "subject", "platform",
			"start_datetime", "end_datetime", "repeat", "repeat_every", "repeat_until", "all_day", "meeting_link", "location",
			"reference_doctype", "reference_name", "status", "booking_page"]):
		for a, b in occurrences(s, start, end):
			out.append({"schedule": s.name, "subject": s.subject, "platform": s.platform, "start": a, "end": b,
				"all_day": cint(s.all_day), "meeting_link": s.meeting_link, "location": s.location,
				"reference_doctype": s.reference_doctype, "reference_name": s.reference_name,
				"title": _title(s.reference_doctype, s.reference_name), "booked_online": 1 if s.booking_page else 0,
				"past": 1 if b < now_datetime() else 0})
	return sorted(out, key=lambda x: x["start"])


def missing_minutes(user, days=7):
	since = add_days(now_datetime(), -days)
	rows = frappe.get_all(SCHEDULE, filters={"organizer": user, "status": ["in", ["Scheduled", "Completed"]],
		"repeat": "Does not repeat", "end_datetime": ["between", [since, now_datetime()]], "platform": ["not in", ["Email", "WhatsApp"]]},
		fields=["name", "subject", "end_datetime", "reference_doctype", "reference_name", "minutes", "completed_follow_up"],
		order_by="end_datetime desc", limit=20)
	return [{"schedule": r.name, "subject": r.subject, "ended": r.end_datetime, "reference_doctype": r.reference_doctype,
		"reference_name": r.reference_name, "title": _title(r.reference_doctype, r.reference_name)}
		for r in rows if not strip_html(r.minutes or "").strip() and not r.completed_follow_up]


def process_tasks(user):
	"""Overdue + due-today work from the CRM process (the Sales Desk worklist, for this user)."""
	from alphax_crm.crm import automation as auto
	from alphax_crm.crm import sales_desk

	today = getdate()
	settings = get_settings()
	out = []
	for lead in sales_desk.visible_leads(mine=True):
		if auto.is_paused(lead.name):
			continue
		try:
			for task, due, dt, name in sales_desk.lead_tasks(lead, today, settings):
				due = getdate(due)
				if due <= today:
					out.append({"task": _(task), "due": due, "overdue_days": (today - due).days, "lead": lead.name,
						"title": lead.lead_name or lead.name, "stage": lead.status, "reference_doctype": dt, "reference_name": name})
		except Exception:
			log_error("my day tasks")
	return sorted(out, key=lambda x: (-x["overdue_days"], x["title"] or ""))[:60]


def new_leads(user, days=3):
	since = add_days(now_datetime(), -days)
	out = []
	for r in frappe.get_all("Lead", filters={"lead_owner": user, "creation": [">=", since], "status": ["in", ["Lead", "Open"]]},
			fields=["name", "lead_name", "company_name", "source", "creation"], order_by="creation desc", limit=20):
		touched = frappe.db.exists(FOLLOWUP, {"reference_doctype": "Lead", "reference_name": r.name}) or frappe.db.exists(
			"Communication", {"reference_doctype": "Lead", "reference_name": r.name, "sent_or_received": "Sent",
				"communication_type": "Communication"})
		if not touched:
			out.append({"doctype": "Lead", "name": r.name, "title": r.lead_name or r.company_name or r.name,
				"source": r.source, "created": r.creation})
	if frappe.db.exists("DocType", PRELEAD):
		for r in frappe.get_all(PRELEAD, filters={"prospect_owner": user, "creation": [">=", since], "converted": 0},
				fields=["name", "prospect_name", "company_name", "source", "creation", "last_contacted_on"], order_by="creation desc", limit=20):
			if not r.last_contacted_on and not frappe.db.exists(FOLLOWUP, {"reference_doctype": PRELEAD, "reference_name": r.name}):
				out.append({"doctype": PRELEAD, "name": r.name, "title": r.prospect_name or r.company_name or r.name,
					"source": r.source, "created": r.creation})
	return out


def get_plan(user=None) -> dict:
	user = user or frappe.session.user
	from alphax_crm.crm import minutes

	today = getdate()
	plan = {"user": user, "date": today, "meetings": [], "missing_minutes": [], "waiting_emails": [], "tasks": [], "checklist": [],
		"our_actions": [], "client_actions": [], "new_leads": []}
	for key, fn in (("meetings", lambda: meetings_on(user, today)), ("missing_minutes", lambda: missing_minutes(user)),
			("tasks", lambda: process_tasks(user)), ("new_leads", lambda: new_leads(user))):
		try:
			plan[key] = fn()
		except Exception:
			log_error(f"my day {key}")
	try:
		from alphax_crm.crm import reply_watch

		plan["waiting_emails"] = [dict(w, title=_title(w.reference_doctype, w.reference_name)) for w in reply_watch.waiting_for(user)]
	except Exception:
		log_error("my day emails")
	try:
		from alphax_crm.crm import playbook

		plan["checklist"] = [dict(c, overdue_days=(today - getdate(c.due_date)).days) for c in playbook.due_for(user, today)]
	except Exception:
		log_error("my day checklist")
	try:
		ours, client = minutes.open_actions_for(user)
		plan["our_actions"] = [dict(r, title=_title(r.reference_doctype, r.reference_name)) for r in ours]
		plan["client_actions"] = [dict(r, title=_title(r.reference_doctype, r.reference_name)) for r in client]
	except Exception:
		log_error("my day actions")
	plan["counts"] = {k: len(v) for k, v in plan.items() if isinstance(v, list)}
	plan["overdue"] = sum(1 for t in plan["tasks"] if t["overdue_days"] > 0) + sum(
		1 for a in plan["our_actions"] + plan["client_actions"] if a.get("due_date") and getdate(a["due_date"]) < today)
	plan["empty"] = not any(plan["counts"].values())
	return plan


@frappe.whitelist()
def my_day():
	plan = get_plan()
	try:
		from alphax_crm.crm.booking import my_page, page_link

		page = my_page()
		plan["booking_url"] = page_link(page) if page else None
	except Exception:
		plan["booking_url"] = None
	plan["ai"] = _ai_on()
	return plan


# ============================================================================ briefing
def _ai_on():
	try:
		from alphax_crm.ai import engine

		return engine.is_enabled()
	except Exception:
		return False


def brief_data(sched) -> dict:
	dt, name = sched.reference_doctype, sched.reference_name
	data = {"subject": sched.subject, "start": sched.start_datetime, "platform": sched.platform,
		"meeting_link": sched.get("meeting_link"), "agenda": strip_html(sched.get("agenda") or "")[:1500],
		"reference_doctype": dt, "reference_name": name, "title": _title(dt, name),
		"people": [a.full_name or a.email or a.user for a in sched.get("attendees") or []]}
	if dt == "Lead" and frappe.db.exists("Lead", name):
		meta = frappe.get_meta("Lead")
		fields = [f for f in ("lead_name", "company_name", "status", "custom_lead_status", "source", "lead_owner", "mobile_no",
			"email_id", "alphax_lead_score", "territory", "industry") if meta.has_field(f) or f in ("lead_name", "status")]
		data["record"] = frappe.db.get_value("Lead", name, fields, as_dict=True)
	elif dt == PRELEAD and frappe.db.exists(PRELEAD, name):
		data["record"] = frappe.db.get_value(PRELEAD, name, ["prospect_name", "company_name", "mobile_no", "email_id", "source"], as_dict=True)
	data["history"] = frappe.get_all(FOLLOWUP, filters={"reference_doctype": dt, "reference_name": name},
		fields=["follow_up_datetime", "channel", "outcome", "summary", "next_action"], order_by="follow_up_datetime desc", limit=5)
	data["quotations"] = []
	if dt == "Lead":
		from alphax_crm.crm import automation as auto

		try:
			for q in auto.quotations_for_lead(name, {"docstatus": ["<", 2]}, ("name", "status", "grand_total", "currency",
					"valid_till", "docstatus")):
				data["quotations"].append(q)
		except Exception:
			log_error("brief quotations")
	acts = frappe.db.sql("""select a.action, a.side, a.owner_user, a.client_person, a.due_date, s.subject
		from `tabAlphaX Meeting Action` a join `tabAlphaX Follow-up Schedule` s on s.name = a.parent
		where s.reference_doctype = %s and s.reference_name = %s and a.status = 'Open' and s.name != %s
		order by a.due_date limit 20""", (dt, name, sched.name), as_dict=True)
	data["open_actions"] = acts
	last = frappe.get_all(SCHEDULE, filters={"reference_doctype": dt, "reference_name": name, "name": ["!=", sched.name],
		"minutes": ["is", "set"], "start_datetime": ["<", sched.start_datetime]}, fields=["subject", "start_datetime", "minutes",
		"decisions"], order_by="start_datetime desc", limit=1)
	data["last_minutes"] = ({"subject": last[0].subject, "on": last[0].start_datetime,
		"text": strip_html(last[0].minutes or "")[:1200], "decisions": last[0].decisions or ""} if last else None)
	return data


def talking_points(data, language=None) -> str:
	from alphax_crm.ai import engine

	facts = frappe.as_json({k: v for k, v in data.items() if k not in ("meeting_link",)}, indent=None)[:9000]
	from frappe.utils.html_utils import sanitize_html

	return sanitize_html(engine.complete(
		"You prepare a salesperson for a client meeting at a B2B company in Saudi Arabia. From the facts, write 3 to 6 "
		"short bullet points as an HTML <ul>: the goal of this meeting, what was promised and is still open, questions to "
		"ask, and one risk to watch. Only use the facts given; no invented numbers or names. "
		+ engine.language_instruction(language), facts, feature="meeting_brief", reference=(SCHEDULE, data.get("schedule"))))


def brief_html(data, points=None) -> str:
	r = data.get("record") or {}
	cell = "padding:4px 8px;border-bottom:1px solid #f1f5f9"
	facts = "".join(f"<tr><td style='{cell};color:#6b7280'>{escape_html(_(k))}</td><td style='{cell}'>{escape_html(str(v))}</td></tr>"
		for k, v in [("Company", r.get("company_name")), ("Stage", r.get("status")), ("Lead Status", r.get("custom_lead_status")),
			("Source", r.get("source")), ("Score", r.get("alphax_lead_score")), ("Mobile", r.get("mobile_no")),
			("Email", r.get("email_id"))] if v not in (None, ""))
	hist = "".join(f"<li>{format_datetime(h.follow_up_datetime, 'dd-MM-yyyy')} · {escape_html(h.channel or '')} · "
		f"{escape_html(h.outcome or '')} — {escape_html(strip_html(h.summary or '')[:200])}</li>" for h in data.get("history") or [])
	quotes = "".join(f"<li>{escape_html(q.name)} · {escape_html(q.status or '')} · {fmt_money(flt(q.grand_total), currency=q.currency)}"
		f"{(' · ' + _('valid till') + ' ' + frappe.utils.format_date(q.valid_till)) if q.valid_till else ''}</li>" for q in data.get("quotations") or [])
	acts = "".join(f"<li><b>{_('Us') if a.side == 'Us' else _('Client')}</b>: {escape_html(a.action or '')}"
		f"{(' · ' + _('due') + ' ' + frappe.utils.format_date(a.due_date)) if a.due_date else ''}</li>" for a in data.get("open_actions") or [])
	last = data.get("last_minutes")
	sec = lambda title, body: f"<h4 style='margin:14px 0 4px'>{title}</h4>{body}" if body else ""
	return ("<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#111827'>"
		f"<h3 style='margin:0'>{escape_html(data.get('subject') or '')}</h3>"
		f"<p style='color:#6b7280;margin:2px 0 10px'>{format_datetime(data.get('start'), 'dd-MM-yyyy HH:mm')} · "
		f"{escape_html(data.get('platform') or '')} · {escape_html(data.get('title') or '')}</p>"
		+ (f"<p><a href='{escape_html(data['meeting_link'])}'>{_('Join meeting')}</a></p>" if data.get("meeting_link") else "")
		+ sec(_("Talking points (AI)"), points or "")
		+ sec(_("Client"), f"<table style='border-collapse:collapse'>{facts}</table>" if facts else "")
		+ sec(_("Agenda"), escape_html(data.get("agenda") or ""))
		+ sec(_("Open commitments"), f"<ul>{acts}</ul>" if acts else "")
		+ sec(_("Quotations"), f"<ul>{quotes}</ul>" if quotes else "")
		+ sec(_("Recent follow-ups"), f"<ul>{hist}</ul>" if hist else "")
		+ sec(_("Last meeting"), (f"<p><b>{escape_html(last['subject'] or '')}</b> ({format_datetime(last['on'], 'dd-MM-yyyy')})<br>"
			f"{escape_html(last['text'])}</p>") if last else "")
		+ f"<p style='margin-top:14px'><a href='{_url(data['reference_doctype'], data['reference_name'])}'>{_('Open record')}</a></p></div>")


@frappe.whitelist()
def get_brief(name, ai=0, language=None):
	sched = frappe.get_doc(SCHEDULE, name)
	sched.check_permission("read")
	data = brief_data(sched)
	data["schedule"] = sched.name
	points = None
	if cint(ai) and _ai_on():
		try:
			points = talking_points(data, language)
		except Exception as e:
			points = f"<p class='text-muted'>{escape_html(_('AI talking points unavailable: {0}').format(str(e)[:200]))}</p>"
	return brief_html(data, points)


def send_briefs():
	"""Every 5 minutes: briefing to the organizer and our attendees N minutes before each meeting."""
	settings = get_settings()
	if not cint(settings.get("brief_enabled", 1)):
		return
	from alphax_crm.crm.schedule import next_occurrence, recipients

	ahead = max(10, cint(settings.get("brief_minutes_before") or 60))
	now = now_datetime()
	window_end = now + timedelta(minutes=ahead)
	rows = frappe.get_all(SCHEDULE, filters={"status": "Scheduled", "platform": ["not in", ["Email", "WhatsApp"]],
		"start_datetime": ["<=", window_end]}, fields=["name", "repeat", "start_datetime", "brief_sent_on"], limit=500)
	for r in rows:
		try:
			doc = frappe.get_doc(SCHEDULE, r.name)
			occ = next_occurrence(doc, now - timedelta(minutes=1))
			if not occ or not (now <= occ[0] <= window_end):
				continue
			if r.brief_sent_on and get_datetime(r.brief_sent_on) >= occ[0] - timedelta(minutes=ahead + 5):
				continue
			users = recipients(doc, settings)
			emails = [e for e in (frappe.db.get_value("User", u, "email") for u in users) if e]
			if not emails:
				continue
			data = brief_data(doc)
			data["schedule"], data["start"] = doc.name, occ[0]
			points = None
			if cint(settings.get("brief_use_ai", 1)) and _ai_on():
				try:
					points = talking_points(data)
				except Exception:
					log_error("brief talking points")
			frappe.sendmail(recipients=emails, subject=_("Briefing: {0} at {1}").format(doc.subject, format_datetime(occ[0], "HH:mm")),
				message=brief_html(data, points), reference_doctype=SCHEDULE, reference_name=doc.name, now=False)
			frappe.db.set_value(SCHEDULE, doc.name, "brief_sent_on", now, update_modified=False)
		except Exception:
			log_error("meeting briefing")


# ============================================================================ morning email
def digest_html(plan) -> str:
	li = lambda items: "<ul>" + "".join(items) + "</ul>"
	parts = []
	if plan["meetings"]:
		parts.append(f"<h3>{_('Meetings today')}</h3>" + li(
			f"<li>{m['start'].strftime('%H:%M')} {escape_html(m['subject'] or '')} · {escape_html(m['title'] or '')}</li>"
			for m in plan["meetings"]))
	if plan["missing_minutes"]:
		parts.append(f"<h3>{_('Write minutes for')}</h3>" + li(
			f"<li><a href='{_url(SCHEDULE, m['schedule'])}'>{escape_html(m['subject'] or '')}</a></li>" for m in plan["missing_minutes"]))
	if plan.get("waiting_emails"):
		parts.append(f"<h3>{_('Client emails waiting for your reply')}</h3>" + li(
			f"<li><a href='{_url(w['reference_doctype'], w['reference_name'])}'>{escape_html(w['subject'] or w['sender'] or '')}</a>"
			f" · {escape_html(w['title'] or '')} · {w['hours']} h</li>" for w in plan["waiting_emails"]))
	if plan.get("checklist"):
		parts.append(f"<h3>{_('Checklist items due')}</h3>" + li(
			f"<li>{escape_html(c['item'] or '')} · <a href='{_url('Lead', c['lead'])}'>{escape_html(c['lead_name'] or c['lead'])}</a></li>"
			for c in plan["checklist"]))
	if plan["tasks"]:
		parts.append(f"<h3>{_('To do')}</h3>" + li(
			f"<li>{escape_html(t['task'])} · <a href='{_url(t['reference_doctype'], t['reference_name'])}'>{escape_html(t['title'] or '')}</a>"
			f"{(' · <b style=color:#b91c1c>' + _('{0} days late').format(t['overdue_days']) + '</b>') if t['overdue_days'] else ''}</li>"
			for t in plan["tasks"][:25]))
	if plan["our_actions"]:
		parts.append(f"<h3>{_('Actions you owe')}</h3>" + li(
			f"<li>{escape_html(a['action'] or '')} · {escape_html(a['title'] or '')}</li>" for a in plan["our_actions"]))
	if plan["client_actions"]:
		parts.append(f"<h3>{_('Client promised')}</h3>" + li(
			f"<li>{escape_html(a['action'] or '')} · {escape_html(a['title'] or '')}</li>" for a in plan["client_actions"]))
	if plan["new_leads"]:
		parts.append(f"<h3>{_('New leads to contact')}</h3>" + li(
			f"<li><a href='{_url(n['doctype'], n['name'])}'>{escape_html(n['title'] or '')}</a> · {escape_html(n['source'] or '')}</li>"
			for n in plan["new_leads"]))
	return ("<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#111827'>"
		f"<p>{_('Your plan for today.')} <a href='{get_url('/app/alphax-my-day')}'>{_('Open My Day')}</a></p>"
		+ "".join(parts) + "</div>")


def digest_users():
	users = set(frappe.get_all("Lead", filters={"status": ["not in", ["Converted", "Do Not Contact"]], "lead_owner": ["is", "set"]},
		pluck="lead_owner", distinct=True))
	users |= set(frappe.get_all(SCHEDULE, filters={"status": "Scheduled"}, pluck="organizer", distinct=True))
	return [u for u in users if u and u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled")]


def send_morning_digest():
	settings = get_settings()
	if not cint(settings.get("my_day_digest_enabled", 1)):
		return
	from alphax_crm.crm import automation as auto

	if not auto.is_working_day(getdate()):
		return
	for user in digest_users():
		try:
			with as_user(user):
				plan = get_plan(user)
			if plan["empty"]:
				continue
			email = frappe.db.get_value("User", user, "email")
			if not email:
				continue
			c = plan["counts"]
			frappe.sendmail(recipients=[email], subject=_("My Day: {0} meetings, {1} tasks, {2} overdue").format(
				c.get("meetings", 0), c.get("tasks", 0), plan["overdue"]), message=digest_html(plan), now=False)
		except Exception:
			log_error("morning digest")
