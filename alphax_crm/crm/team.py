"""Team Cockpit (0.54): what a sales supervisor needs every morning, on one screen.

Per salesperson: pipeline and weighted value, high-risk deals, month-to-date won vs target, last 7 days of
activity (follow-ups, emails, meetings), overdue CRM tasks, missing minutes, overdue action items, unanswered
client emails and their median reply time.
Lists: deals at risk, approvals waiting (Leads and Quotations), unanswered client emails, unassigned leads.
Actions: reassign a Lead, nudge a salesperson, add a coaching note (the salesperson is notified).
A weekly team summary goes to the managers on the first working day of the week.
"""

from __future__ import annotations

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, flt, fmt_money, get_url, getdate, now_datetime

from alphax_crm.crm import kpi
from alphax_crm.crm.utils import get_settings, log_error

MANAGER_ROLES = {"Sales Manager", "System Manager"}


def _require_manager():
	if not MANAGER_ROLES & set(frappe.get_roles()):
		frappe.throw(_("The Team Cockpit is for Sales Managers."), frappe.PermissionError)


def team_of(user=None, mine_only=False):
	"""The salespeople a manager sees: direct reports (Employee > Reports To) when asked and present, else everyone."""
	everyone = kpi.salespeople()
	if not mine_only or not frappe.db.exists("DocType", "Employee"):
		return everyone
	me = frappe.db.get_value("Employee", {"user_id": user or frappe.session.user, "status": "Active"}, "name")
	if not me:
		return everyone
	reports = set(filter(None, frappe.get_all("Employee", filters={"reports_to": me, "status": "Active"}, pluck="user_id")))
	return [u for u in everyone if u in reports] or everyone


def _count(sql, args):
	try:
		return frappe.db.sql(sql, args)[0][0] or 0
	except Exception:
		log_error("team count")
		return 0


def activity(users, since):
	out = {u: {"followups": 0, "emails": 0, "meetings": 0} for u in users}
	if not users:
		return out
	for r in frappe.db.sql("""select coalesce(agent, owner) as u, count(*) from `tabAlphaX Follow-up`
			where creation >= %s and summary not like 'AlphaX:%%' group by u""", (since,)):
		if r[0] in out:
			out[r[0]]["followups"] = r[1]
	for r in frappe.db.sql("""select owner, count(*) from `tabCommunication` where communication_type='Communication'
			and communication_medium='Email' and sent_or_received='Sent' and creation >= %s
			and reference_doctype in ('Lead','Opportunity','AlphaX PreLead','Quotation') group by owner""", (since,)):
		if r[0] in out:
			out[r[0]]["emails"] = r[1]
	for r in frappe.db.sql("""select organizer, count(*) from `tabAlphaX Follow-up Schedule` where status != 'Cancelled'
			and end_datetime between %s and %s and platform not in ('Email','WhatsApp') group by organizer""", (since, now_datetime())):
		if r[0] in out:
			out[r[0]]["meetings"] = r[1]
	return out


def overdue_tasks(user):
	from alphax_crm.crm.my_day import as_user, process_tasks

	try:
		with as_user(user):
			return sum(1 for t in process_tasks(user) if t["overdue_days"] > 0)
	except Exception:
		log_error("team overdue tasks")
		return 0


def approvals_waiting():
	out = []
	field = frappe.db.get_value("Workflow", {"document_type": "Lead", "is_active": 1}, "workflow_state_field")
	if field and frappe.get_meta("Lead").has_field(field):
		for r in frappe.get_all("Lead", filters={field: ["like", "Pending%"]}, fields=["name", "lead_name", "lead_owner", field, "modified"],
				order_by="modified asc", limit=50):
			out.append({"doctype": "Lead", "name": r.name, "title": r.lead_name, "state": r.get(field), "owner": r.lead_owner,
				"since": r.modified})
	qfield = frappe.db.get_value("Workflow", {"document_type": "Quotation", "is_active": 1}, "workflow_state_field")
	if qfield and frappe.get_meta("Quotation").has_field(qfield):
		for r in frappe.get_all("Quotation", filters={qfield: ["like", "%Pending%"], "docstatus": 0},
				fields=["name", "customer_name", "owner", qfield, "modified", "base_grand_total"], order_by="modified asc", limit=50):
			out.append({"doctype": "Quotation", "name": r.name, "title": r.customer_name, "state": r.get(qfield), "owner": r.owner,
				"since": r.modified, "value": flt(r.base_grand_total)})
	return out


def get_team(mine_only=False):
	settings = get_settings()
	users = team_of(mine_only=cint(mine_only))
	uset = set(users)
	today = getdate()
	m_start, m_end = kpi.period_bounds("month")
	att = {p["user"]: p for p in kpi.attainment(m_start, m_end, users)["people"]}
	deals = kpi.open_deals(uset)
	act = activity(users, add_days(now_datetime(), -7))
	from alphax_crm.crm import reply_watch

	resp = reply_watch.response_stats(add_days(now_datetime(), -30), now_datetime(), uset)
	reply_hours = flt(settings.get("reply_hours") or 4)
	waiting = frappe.get_all("AlphaX Reply Watch", filters={"status": "Waiting"}, fields=["name", "reference_doctype", "reference_name",
		"owner_user", "sender", "subject", "received_on"], order_by="received_on asc", limit=500)
	for w in waiting:
		w.hours = reply_watch.business_hours(w.received_on, now_datetime()) if w.received_on else 0
	rows = []
	for u in users:
		mine = [d for d in deals if d.owner_user == u]
		a = att.get(u, {})
		rows.append({
			"user": u, "full_name": frappe.utils.get_fullname(u), "open": len(mine), "pipeline": sum(d.value for d in mine),
			"weighted": sum(d.weighted for d in mine), "high_risk": sum(1 for d in mine if d.get("alphax_risk_level") == "High"),
			"won_mtd": a.get("won_value", 0), "target_mtd": a.get("target_value", 0), "attainment": a.get("attainment"),
			**act.get(u, {}), "overdue_tasks": overdue_tasks(u),
			"missing_minutes": _count("""select count(*) from `tabAlphaX Follow-up Schedule` where organizer=%s and repeat='Does not repeat'
				and status in ('Scheduled','Completed') and end_datetime between %s and %s and ifnull(minutes,'')=''
				and ifnull(completed_follow_up,'')='' and platform not in ('Email','WhatsApp')""", (u, add_days(now_datetime(), -7), now_datetime())),
			"late_actions": _count("""select count(*) from `tabAlphaX Meeting Action` where parenttype='AlphaX Follow-up Schedule'
				and side='Us' and status='Open' and owner_user=%s and due_date < %s""", (u, today)),
			"waiting_emails": sum(1 for w in waiting if w.owner_user == u and w.hours >= reply_hours),
			"median_reply_h": (resp.get(u) or {}).get("median_hours"),
		})
	risky = sorted([d for d in deals if d.get("alphax_risk_level") in ("High", "Medium")],
		key=lambda d: (-cint(d.get("alphax_risk_score")), -d.value))[:30]
	unassigned = frappe.get_all("Lead", filters={"status": ["in", ["Lead", "Open"]], "lead_owner": ["is", "not set"]},
		fields=["name", "lead_name", "source", "creation"], order_by="creation desc", limit=30)
	if frappe.db.exists("DocType", "AlphaX PreLead"):
		unassigned += [frappe._dict(r, doctype="AlphaX PreLead", lead_name=r.prospect_name) for r in frappe.get_all("AlphaX PreLead",
			filters={"converted": 0, "prospect_owner": ["is", "not set"]}, fields=["name", "prospect_name", "source", "creation"],
			order_by="creation desc", limit=30)]
	return {"rows": rows, "currency": kpi.company_currency(),
		"totals": {k: sum(flt(r.get(k)) for r in rows) for k in ("open", "pipeline", "weighted", "high_risk", "won_mtd", "target_mtd",
			"followups", "emails", "meetings", "overdue_tasks", "missing_minutes", "late_actions", "waiting_emails")},
		"risky": [{"name": d.name, "title": d.lead_name or d.company_name, "owner": d.owner_user, "owner_name": frappe.utils.get_fullname(d.owner_user),
			"stage": d.status, "value": d.value, "score": d.get("alphax_risk_score"), "level": d.get("alphax_risk_level"),
			"reasons": d.get("alphax_risk_reasons") or ""} for d in risky],
		"approvals": approvals_waiting(),
		"waiting": [dict(w, owner_name=frappe.utils.get_fullname(w.owner_user) if w.owner_user else "") for w in waiting if w.hours >= reply_hours][:50],
		"unassigned": [{"doctype": r.get("doctype") or "Lead", "name": r.name, "title": r.lead_name, "source": r.source, "created": r.creation}
			for r in unassigned],
		"users": [{"user": u, "full_name": frappe.utils.get_fullname(u)} for u in users]}


@frappe.whitelist()
def team(mine_only=0):
	_require_manager()
	return get_team(mine_only)


@frappe.whitelist(methods=["POST"])
def reassign(doctype, name, user, note=None):
	_require_manager()
	if doctype not in ("Lead", "AlphaX PreLead") or not frappe.db.get_value("User", user, "enabled"):
		frappe.throw(_("Choose an active user."))
	field = "lead_owner" if doctype == "Lead" else "prospect_owner"
	doc = frappe.get_doc(doctype, name)
	old = doc.get(field)
	doc.set(field, user)
	doc.flags.ignore_mandatory = True
	doc.save()
	text = _("Reassigned from {0} to {1} by {2}").format(frappe.utils.get_fullname(old) if old else _("nobody"),
		frappe.utils.get_fullname(user), frappe.utils.get_fullname(frappe.session.user)) + (f": {escape_html(note)}" if note else "")
	frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": doctype, "reference_name": name,
		"content": text}).insert(ignore_permissions=True)
	_notify(user, doctype, name, _("{0} assigned {1} to you").format(frappe.utils.get_fullname(frappe.session.user), name))
	if doctype == "Lead":
		for w in frappe.get_all("AlphaX Reply Watch", filters={"reference_doctype": "Lead", "reference_name": name, "status": "Waiting"}, pluck="name"):
			frappe.db.set_value("AlphaX Reply Watch", w, "owner_user", user, update_modified=False)
	return user


def _notify(user, doctype, name, subject):
	frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": doctype,
		"document_name": name, "subject": subject, "from_user": frappe.session.user}).insert(ignore_permissions=True)


@frappe.whitelist(methods=["POST"])
def nudge(user, message, doctype=None, name=None):
	_require_manager()
	message = escape_html(str(message or "").strip()[:500])
	if not message:
		frappe.throw(_("Write a message."))
	_notify(user, doctype, name, _("{0}: {1}").format(frappe.utils.get_fullname(frappe.session.user), message))
	return 1


@frappe.whitelist(methods=["POST"])
def coach(lead, note, todo=0, due_date=None):
	"""Coaching note on a Lead: visible on its timeline, the owner is notified (optionally gets a ToDo)."""
	_require_manager()
	note = str(note or "").strip()[:2000]
	if not note:
		frappe.throw(_("Write the coaching note."))
	owner = frappe.db.get_value("Lead", lead, "lead_owner") or frappe.db.get_value("Lead", lead, "owner")
	frappe.get_doc({"doctype": "Comment", "comment_type": "Comment", "reference_doctype": "Lead", "reference_name": lead,
		"content": f"<b>{_('Coaching')}</b> ({escape_html(frappe.utils.get_fullname(frappe.session.user))}): {escape_html(note)}"}).insert(ignore_permissions=True)
	if owner:
		_notify(owner, "Lead", lead, _("Coaching note from {0}: {1}").format(frappe.utils.get_fullname(frappe.session.user), escape_html(note[:120])))
		if cint(todo):
			frappe.get_doc({"doctype": "ToDo", "allocated_to": owner, "reference_type": "Lead", "reference_name": lead,
				"description": f"{_('Coaching')}: {escape_html(note)}", "date": due_date or add_days(getdate(), 2),
				"assigned_by": frappe.session.user, "priority": "High"}).insert(ignore_permissions=True)
	return 1


# ============================================================================ weekly team email
def weekly_html(data) -> str:
	cur = data["currency"]
	cell = "padding:5px 8px;border:1px solid #e5e7eb"
	head = "".join(f"<th style='{cell};background:#f3f4f6;text-align:left'>{h}</th>" for h in (_("Salesperson"), _("Open"), _("Weighted"),
		_("Won MTD"), _("Target MTD"), _("Follow-ups 7d"), _("Meetings 7d"), _("Overdue tasks"), _("High risk"), _("Waiting emails"), _("Median reply h")))
	body = "".join("<tr>" + "".join(f"<td style='{cell}'>{v}</td>" for v in (escape_html(r["full_name"]), r["open"],
		fmt_money(r["weighted"], currency=cur), fmt_money(r["won_mtd"], currency=cur), fmt_money(r["target_mtd"], currency=cur),
		r.get("followups", 0), r.get("meetings", 0), r["overdue_tasks"], r["high_risk"], r["waiting_emails"],
		r["median_reply_h"] if r["median_reply_h"] is not None else "—")) + "</tr>" for r in data["rows"])
	risky = "".join(f"<li><a href='{get_url('/app/lead/' + d['name'])}'>{escape_html(d['title'] or d['name'])}</a> · "
		f"{escape_html(d['owner_name'])} · {fmt_money(d['value'], currency=cur)} · {escape_html(d['reasons'].replace(chr(10), '; '))}</li>"
		for d in data["risky"][:10])
	return ("<div style='font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#111827'>"
		f"<p>{_('Your team this week.')} <a href='{get_url('/app/alphax-team')}'>{_('Open the Team Cockpit')}</a></p>"
		f"<table style='border-collapse:collapse'>{head}{body}</table>"
		+ (f"<h3>{_('Deals at risk')}</h3><ul>{risky}</ul>" if risky else "")
		+ (f"<p>{_('Approvals waiting')}: {len(data['approvals'])} · {_('Unanswered client emails')}: {len(data['waiting'])} · "
			f"{_('Unassigned leads')}: {len(data['unassigned'])}</p>") + "</div>")


def first_working_day_of_week(today, settings=None) -> bool:
	"""True on the first working day on/after the business week's first day (the first of Settings > business days)."""
	from alphax_crm.crm import automation as auto

	cal = auto.calendar(settings)
	if not auto.is_working_day(today, cal):
		return False
	days = [d.strip() for d in ((settings or get_settings()).get("business_days") or auto.DEFAULT_DAYS).replace(",", "\n").split("\n") if d.strip()]
	first = auto.WEEKDAYS.index(days[0]) if days and days[0] in auto.WEEKDAYS else 6
	start = today - timedelta(days=(today.weekday() - first) % 7)
	d = start
	while d <= today:
		if auto.is_working_day(d, cal):
			return d == today
		d += timedelta(days=1)
	return False


def send_weekly():
	"""Daily 08:15; sends on the first working day of the week only."""
	settings = get_settings()
	if not cint(settings.get("team_weekly_email", 1)):
		return
	today = getdate()
	if not first_working_day_of_week(today, settings):
		return
	managers = [u for u in frappe.get_all("Has Role", filters={"role": "Sales Manager", "parenttype": "User"}, pluck="parent")
		if u not in ("Administrator",) and frappe.db.get_value("User", u, "enabled")]
	if not managers:
		return
	try:
		data = get_team()
	except Exception:
		log_error("weekly team summary")
		return
	if not data["rows"]:
		return
	emails = [e for e in (frappe.db.get_value("User", u, "email") for u in set(managers)) if e]
	frappe.sendmail(recipients=emails, subject=_("Team summary: {0} open deals, {1} at high risk").format(
		int(data["totals"]["open"]), int(data["totals"]["high_risk"])), message=weekly_html(data), now=False)
