"""Meeting minutes, action items and expenses (0.53).

On every AlphaX Follow-up Schedule:
  * Minutes + Decisions (typed, or drafted by AI from the notes / transcript / summary already captured).
  * Action items, ours or the client's, each with an owner and a due date.
      - Ours become ToDos for the owner (on the Lead), and closing the ToDo closes the action, both ways.
      - The client's are tracked: due or overdue commitments remind the Lead owner once a day and show in My Day.
  * Expenses (travel, fuel, food, lodging...) with a total.
  * Send minutes: one email to the attendees (client included unless unticked), logged on the Lead timeline.
"""

from __future__ import annotations

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, flt, format_date, getdate, now_datetime, strip_html

from alphax_crm.crm.utils import get_settings, log_error

SCHEDULE = "AlphaX Follow-up Schedule"
ACTION = "AlphaX Meeting Action"
OPEN = "Open"


# ============================================================================ document hooks
def validate(doc):
	doc.total_expense = sum(flt(r.amount) for r in doc.get("expenses") or [])
	for r in doc.get("actions") or []:
		r.side = r.side or "Us"
		r.status = r.status or OPEN
		if r.side == "Us" and not r.owner_user:
			r.owner_user = doc.organizer or frappe.session.user
	if (doc.get("minutes") or "").strip() and not doc.get("minutes_by"):
		doc.minutes_by = frappe.session.user


def on_update(doc):
	try:
		sync_todos(doc)
	except Exception:
		log_error("meeting actions -> ToDo")


def _todo_description(doc, row):
	return _("{0}<br><span class='text-muted'>Action from meeting: {1}</span>").format(
		escape_html(row.action or ""), escape_html(doc.subject or doc.name))


def sync_todos(doc):
	if not cint(get_settings().get("minutes_actions_to_todo", 1)):
		return
	for row in doc.get("actions") or []:
		if row.side != "Us" or not row.owner_user:
			continue
		if row.todo and frappe.db.exists("ToDo", row.todo):
			status = frappe.db.get_value("ToDo", row.todo, "status")
			want = {"Done": "Closed", "Dropped": "Cancelled"}.get(row.status, "Open")
			updates = {}
			if status != want:
				updates["status"] = want
			if row.due_date:
				updates["date"] = row.due_date
			if updates:
				frappe.db.set_value("ToDo", row.todo, updates)
			continue
		if row.status != OPEN:
			continue
		todo = frappe.get_doc({"doctype": "ToDo", "allocated_to": row.owner_user, "description": _todo_description(doc, row),
			"reference_type": doc.reference_doctype, "reference_name": doc.reference_name, "date": row.due_date,
			"assigned_by": doc.organizer or frappe.session.user, "priority": "Medium"})
		todo.flags.alphax_meeting_action = True
		todo.insert(ignore_permissions=True)
		frappe.db.set_value(ACTION, row.name, "todo", todo.name, update_modified=False)
		row.todo = todo.name


def todo_changed(doc, method=None):
	"""ToDo closed / cancelled / reopened elsewhere -> the meeting action follows."""
	if doc.flags.get("alphax_meeting_action"):
		return
	row = frappe.db.get_value(ACTION, {"todo": doc.name}, ["name", "status"], as_dict=True)
	if not row:
		return
	want = {"Closed": "Done", "Cancelled": "Dropped"}.get(doc.status, OPEN)
	if row.status != want:
		frappe.db.set_value(ACTION, row.name, "status", want, update_modified=False)


# ============================================================================ desk API
def _doc(name, perm="write"):
	doc = frappe.get_doc(SCHEDULE, name)
	doc.check_permission(perm)
	return doc


@frappe.whitelist()
def get_minutes(name):
	doc = _doc(name, "read")
	people = [{"user": a.user, "email": a.email, "name": a.full_name or a.user or a.email, "type": a.attendee_type}
		for a in doc.get("attendees") or []]
	return {"name": doc.name, "subject": doc.subject, "status": doc.status, "minutes": doc.get("minutes") or "",
		"decisions": doc.get("decisions") or "", "minutes_sent_on": doc.get("minutes_sent_on"),
		"actions": [{k: r.get(k) for k in ("name", "action", "side", "owner_user", "client_person", "due_date", "status", "todo")}
			for r in doc.get("actions") or []],
		"expenses": [{k: r.get(k) for k in ("expense_type", "amount", "paid_by", "note")} for r in doc.get("expenses") or []],
		"people": people, "organizer": doc.organizer, "has_source": bool(doc.get("transcript") or doc.get("ai_meeting_summary")
			or doc.get("agenda")), "ai": _ai_on(), "currency": frappe.defaults.get_global_default("currency")}


@frappe.whitelist(methods=["POST"])
def save_minutes(name, data, send=0, include_client=1):
	"""Save minutes, decisions, actions and expenses from the dialog; optionally send them."""
	data = frappe._dict(frappe.parse_json(data) or {})
	doc = _doc(name)
	doc.minutes = data.minutes or ""
	doc.decisions = (data.decisions or "").strip()
	keep = {r.name: r for r in doc.get("actions") or []}
	doc.set("actions", [])
	for a in data.actions or []:
		text = (a.get("action") or "").strip()
		if not text:
			continue
		row = {"action": text[:2000], "side": a.get("side") if a.get("side") in ("Us", "Client") else "Us",
			"owner_user": a.get("owner_user") or None, "client_person": (a.get("client_person") or "")[:140] or None,
			"due_date": a.get("due_date") or None, "status": a.get("status") if a.get("status") in ("Open", "Done", "Dropped") else OPEN}
		old = keep.get(a.get("name"))
		if old and old.todo:
			row["todo"] = old.todo
		doc.append("actions", row)
	doc.set("expenses", [])
	for e in data.expenses or []:
		if flt(e.get("amount")) > 0:
			doc.append("expenses", {"expense_type": e.get("expense_type") or "Other", "amount": flt(e.get("amount")),
				"paid_by": e.get("paid_by") or frappe.session.user, "note": (e.get("note") or "")[:140]})
	# a past, one-off meeting with minutes has happened
	if doc.status == "Scheduled" and (doc.repeat or "Does not repeat") == "Does not repeat" and doc.end_datetime \
			and frappe.utils.get_datetime(doc.end_datetime) <= now_datetime() and strip_html(doc.minutes or "").strip():
		doc.status = "Completed"
		if doc.meta.has_field("completed_on") and not doc.get("completed_on"):
			doc.completed_on = now_datetime()
	doc.flags.alphax_capture = True  # minutes change nothing about the plan: no re-invite, no reminders rebuild
	doc.save()
	out = {"saved": 1, "status": doc.status}
	if cint(send):
		out["sent_to"] = send_minutes(doc.name, include_client)
	return out


def recipients(doc, include_client=True):
	emails = []
	users = [doc.organizer] + [a.user for a in doc.get("attendees") or [] if a.attendee_type == "Internal" and a.user]
	for u in users:
		e = u and frappe.db.get_value("User", u, "email")
		if e and e not in emails:
			emails.append(e)
	if include_client:
		for a in doc.get("attendees") or []:
			if a.attendee_type == "External" and a.email and a.email not in emails:
				emails.append(a.email)
	return emails


def minutes_html(doc) -> str:
	tz = doc.get("time_zone")
	when = frappe.utils.format_datetime(doc.actual_start or doc.start_datetime, "dd-MM-yyyy HH:mm")
	people = ", ".join(escape_html(a.full_name or a.user or a.email or "") for a in doc.get("attendees") or [])
	rows = "".join(
		f"<tr><td style='padding:6px;border:1px solid #e5e7eb'>{escape_html(r.action or '')}</td>"
		f"<td style='padding:6px;border:1px solid #e5e7eb'>{_('Us') if r.side == 'Us' else _('Client')}</td>"
		f"<td style='padding:6px;border:1px solid #e5e7eb'>{escape_html(_owner_label(r))}</td>"
		f"<td style='padding:6px;border:1px solid #e5e7eb'>{format_date(r.due_date) if r.due_date else ''}</td></tr>"
		for r in doc.get("actions") or [] if r.status != "Dropped")
	actions = (f"<h3 style='margin:18px 0 6px'>{_('Action items')}</h3><table style='border-collapse:collapse;width:100%'>"
		f"<tr style='background:#f3f4f6'><th style='padding:6px;border:1px solid #e5e7eb;text-align:left'>{_('Action')}</th>"
		f"<th style='padding:6px;border:1px solid #e5e7eb;text-align:left'>{_('By')}</th>"
		f"<th style='padding:6px;border:1px solid #e5e7eb;text-align:left'>{_('Owner')}</th>"
		f"<th style='padding:6px;border:1px solid #e5e7eb;text-align:left'>{_('Due')}</th></tr>{rows}</table>") if rows else ""
	decisions = "".join(f"<li>{escape_html(x.strip())}</li>" for x in (doc.get("decisions") or "").split("\n") if x.strip())
	decisions_block = (f"<h3 style='margin:18px 0 6px'>{_('Decisions')}</h3><ul>{decisions}</ul>") if decisions else ""
	return (f"<div style='font-family:Segoe UI,Arial,sans-serif;font-size:14px;color:#111827'>"
		f"<h2 style='margin:0 0 4px'>{_('Minutes of meeting')}: {escape_html(doc.subject or '')}</h2>"
		f"<p style='color:#6b7280;margin:0 0 12px'>{when}{(' (' + escape_html(tz) + ')') if tz else ''} · {people}</p>"
		f"{doc.get('minutes') or ''}"
		f"{decisions_block}"
		f"{actions}</div>")


def _owner_label(r):
	if r.side == "Us":
		return frappe.db.get_value("User", r.owner_user, "full_name") or r.owner_user or ""
	return r.client_person or _("Client")


@frappe.whitelist(methods=["POST"])
def send_minutes(name, include_client=1):
	from alphax_crm.crm.schedule import _timeline_email

	doc = _doc(name)
	if not strip_html(doc.get("minutes") or "").strip() and not doc.get("actions"):
		frappe.throw(_("Write the minutes or add action items first."))
	to = recipients(doc, bool(cint(include_client)))
	if not to:
		frappe.throw(_("No attendee has an email address."))
	subject = _("Minutes: {0}").format(doc.subject or doc.name)
	html = minutes_html(doc)
	frappe.sendmail(recipients=to, subject=subject, message=html, reference_doctype=doc.reference_doctype,
		reference_name=doc.reference_name, sender=frappe.db.get_value("User", doc.organizer, "email") if doc.organizer else None,
		now=False)
	_timeline_email(doc, to, subject, html)
	frappe.db.set_value(SCHEDULE, doc.name, {"minutes_sent_on": now_datetime(), "minutes_by": frappe.session.user},
		update_modified=False)
	return to


# ============================================================================ AI draft
def _ai_on():
	try:
		from alphax_crm.ai import engine

		return engine.is_enabled()
	except Exception:
		return False


DRAFT_SYSTEM = (
	"You write minutes of a sales meeting for a B2B company in Saudi Arabia. From the material given, return JSON: "
	'{"minutes_html": "<p>...</p> short paragraphs or <ul> lists: purpose, what was discussed, client needs, objections, '
	'pricing or scope points", "decisions": "one decision per line", "actions": [{"action": "...", "side": "Us" or '
	'"Client", "owner": "email of one of our attendees, or the client person\'s name", "due_in_days": number}]}. '
	"Only use facts in the material. No invented numbers, names or dates. Keep it concise and factual."
)


@frappe.whitelist(methods=["POST"])
def ai_draft(name, notes=None, language=None):
	"""Draft minutes + decisions + action items (returned to the dialog for review, not saved)."""
	from alphax_crm.ai import engine

	doc = _doc(name)
	if not engine.is_enabled():
		frappe.throw(_("AlphaX AI is not switched on (AlphaX CRM Settings)."))
	ours = [a.user for a in doc.get("attendees") or [] if a.attendee_type == "Internal" and a.user]
	material = "\n".join(filter(None, [
		f"Meeting: {doc.subject}",
		f"Regarding: {doc.reference_doctype} {doc.reference_name}",
		f"Our attendees: {', '.join([doc.organizer or ''] + ours)}",
		f"Client attendees: {', '.join(a.full_name or a.email or '' for a in doc.get('attendees') or [] if a.attendee_type == 'External')}",
		f"Agenda: {strip_html(doc.agenda or '')[:3000]}" if doc.get("agenda") else "",
		f"Notes from the salesperson: {str(notes)[:6000]}" if notes else "",
		f"Meeting summary: {strip_html(doc.ai_meeting_summary or '')[:4000]}" if doc.get("ai_meeting_summary") else "",
		f"Transcript (excerpt): {strip_html(doc.transcript or '')[:12000]}" if doc.get("transcript") else "",
	]))
	if not (notes or doc.get("transcript") or doc.get("ai_meeting_summary") or doc.get("agenda")):
		frappe.throw(_("Type a few notes first (or capture the transcript), then ask AI to draft."))
	system = DRAFT_SYSTEM + " " + engine.language_instruction(language)
	out = engine.complete_json(system, material, feature="meeting_minutes", reference=(SCHEDULE, doc.name))
	if not isinstance(out, dict):
		frappe.throw(_("AI did not return minutes. Try again."))
	emails = {frappe.db.get_value("User", u, "email"): u for u in [doc.organizer] + ours if u}
	actions = []
	for a in out.get("actions") or []:
		if not isinstance(a, dict) or not str(a.get("action") or "").strip():
			continue
		side = "Client" if str(a.get("side") or "").lower().startswith("c") else "Us"
		owner = str(a.get("owner") or "").strip()
		days = max(0, min(90, cint(a.get("due_in_days")) or 3))
		actions.append({"action": str(a["action"]).strip()[:2000], "side": side,
			"owner_user": (emails.get(owner) or (owner if owner in ours or owner == doc.organizer else doc.organizer)) if side == "Us" else None,
			"client_person": owner[:140] if side == "Client" else None, "due_date": str(add_days(getdate(), days)), "status": OPEN})
	return {"minutes": str(out.get("minutes_html") or "")[:20000], "decisions": str(out.get("decisions") or "")[:4000],
		"actions": actions}


# ============================================================================ client commitments
def remind_client_commitments():
	"""Daily: client commitments due today or overdue -> one reminder per day to the Lead owner / organizer."""
	today = getdate()
	rows = frappe.db.sql(f"""select a.name, a.action, a.client_person, a.due_date, s.name as schedule, s.subject,
			s.organizer, s.lead_owner, s.reference_doctype, s.reference_name
		from `tab{ACTION}` a join `tab{SCHEDULE}` s on s.name = a.parent
		where a.parenttype = %s and a.side = 'Client' and a.status = 'Open' and a.due_date <= %s
			and (a.reminded_on is null or a.reminded_on < %s) and s.status != 'Cancelled'
		limit 500""", (SCHEDULE, today, today), as_dict=True)
	for r in rows:
		user = r.lead_owner or r.organizer
		if not user:
			continue
		try:
			frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": r.reference_doctype,
				"document_name": r.reference_name, "subject": _("Client commitment {0}: {1} ({2})").format(
					_("overdue") if getdate(r.due_date) < today else _("due today"), escape_html((r.action or "")[:120]),
					escape_html(r.client_person or _("client")))}).insert(ignore_permissions=True)
			frappe.db.set_value(ACTION, r.name, "reminded_on", today, update_modified=False)
		except Exception:
			log_error("client commitment reminder")


def open_actions_for(user, days_ahead=2):
	"""(ours, client) open actions for My Day."""
	horizon = add_days(getdate(), days_ahead)
	ours = frappe.db.sql(f"""select a.name, a.action, a.due_date, a.todo, s.name as schedule, s.subject,
			s.reference_doctype, s.reference_name
		from `tab{ACTION}` a join `tab{SCHEDULE}` s on s.name = a.parent
		where a.parenttype = %s and a.side = 'Us' and a.status = 'Open' and a.owner_user = %s
			and (a.due_date is null or a.due_date <= %s) and s.status != 'Cancelled'
		order by a.due_date is null, a.due_date limit 50""", (SCHEDULE, user, horizon), as_dict=True)
	client = frappe.db.sql(f"""select a.name, a.action, a.client_person, a.due_date, s.name as schedule, s.subject,
			s.reference_doctype, s.reference_name
		from `tab{ACTION}` a join `tab{SCHEDULE}` s on s.name = a.parent
		where a.parenttype = %s and a.side = 'Client' and a.status = 'Open' and a.due_date <= %s
			and (s.lead_owner = %s or s.organizer = %s) and s.status != 'Cancelled'
		order by a.due_date limit 50""", (SCHEDULE, horizon, user, user), as_dict=True)
	return ours, client


@frappe.whitelist(methods=["POST"])
def set_action_status(name, status):
	if status not in ("Open", "Done", "Dropped"):
		frappe.throw(_("Unknown status"))
	parent = frappe.db.get_value(ACTION, name, "parent")
	if not parent:
		frappe.throw(_("Not found"))
	doc = _doc(parent)
	for r in doc.actions:
		if r.name == name:
			r.status = status
	doc.flags.alphax_capture = True
	doc.save()
	return status
