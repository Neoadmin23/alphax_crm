"""Stage playbooks (0.54): what to do in each Lead stage, as a checklist the salesperson ticks off.

* AlphaX Stage Playbook per stage: goal, guidance, checklist items (optional due days, optional "required").
* When a Lead enters a stage its checklist appears on the Lead (also created lazily when the form opens, so
  stages set by the process, e.g. Quotation on approval, get their checklist too).
* Required items: with enforcement on, a salesperson cannot move the Lead to a LATER stage by hand until they are
  ticked. Moving to Postponed or a Lost stage is always allowed, and stage moves made by the process are never blocked.
* Due items show in My Day; managers see checklist progress on the Team Cockpit.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import add_days, cint, escape_html, getdate, now_datetime

from alphax_crm.crm.utils import get_settings, log_error

PLAYBOOK, CHECK = "AlphaX Stage Playbook", "AlphaX Playbook Check"
ALWAYS_ALLOWED = {"postponed", "lost with reason", "lost quotation", "lost"}

DEFAULT_PLAYBOOKS = [
	("Lead", "First contact made and the need understood.", [
		("Call or message within 24 hours", 0, 1, "Speed wins: contact rates drop sharply after the first day."),
		("Confirm the service they need", 0, 2, "Ask what triggered the enquiry and what they use today."),
		("Identify the decision maker", 0, 3, "Owner, CFO, GM? Who signs?"),
	]),
	("Interested", "A meeting is booked with the decision maker.", [
		("Send company profile / credentials", 0, 1, ""),
		("Book a discovery meeting", 1, 3, "Use Send Booking Link so the client picks a time."),
		("Write minutes after the meeting", 0, 4, "Minutes & Action Items on the meeting."),
	]),
	("Qualified lead", "Scope and budget are clear enough to quote.", [
		("Scope documented (services, volume, locations)", 1, 2, ""),
		("Budget or price expectation known", 0, 2, ""),
		("Commercial registration (CR) and VAT number collected", 0, 3, "Needed for the quotation and later the customer record."),
		("Decision timeline confirmed", 0, 3, "When do they want to start? Who else is involved?"),
	]),
	("Quotation", "The client has reviewed the quotation with us.", [
		("Walk the client through the quotation", 0, 2, "A call or meeting, not just an email."),
		("Handle objections and record them", 0, 5, ""),
		("Agree next step and date", 0, 5, "Contract, revised quotation, or decision date."),
	]),
	("Contract Under Signing", "Contract signed by both sides.", [
		("Contract draft sent", 1, 1, ""),
		("Client legal / management review done", 0, 5, ""),
		("Signatory and signing date confirmed", 1, 7, ""),
	]),
]


def enabled(settings=None) -> bool:
	settings = settings or get_settings()
	return bool(cint(settings.get("playbooks_enabled", 1)))


def _playbook(stage):
	if not stage:
		return None
	name = frappe.db.get_value(PLAYBOOK, {"stage": stage, "enabled": 1}, "name")
	return frappe.get_doc(PLAYBOOK, name) if name else None


def ensure_checks(lead, stage=None):
	"""Create the stage's checklist rows on the Lead (once per stage entry)."""
	if not enabled() or not frappe.db.exists("DocType", CHECK):
		return
	stage = stage or frappe.db.get_value("Lead", lead, "status")
	pb = _playbook(stage)
	if not pb:
		return
	have = set(frappe.get_all(CHECK, filters={"lead": lead, "stage": stage}, pluck="item"))
	from alphax_crm.crm import automation as auto

	entered = auto.stage_entry_datetime(lead, stage) or now_datetime()
	for i, row in enumerate(pb.items or []):
		if row.item in have:
			continue
		frappe.get_doc({"doctype": CHECK, "lead": lead, "stage": stage, "item": row.item, "required": cint(row.required),
			"due_date": add_days(getdate(entered), cint(row.due_in_days)) if cint(row.due_in_days) else None,
			"idx_in_playbook": i}).insert(ignore_permissions=True)


def on_lead_update(doc, method=None):
	try:
		if doc.is_new() or doc.has_value_changed("status"):
			ensure_checks(doc.name, doc.status)
	except Exception:
		log_error("playbook checklist")


def open_required(lead, stage):
	return frappe.get_all(CHECK, filters={"lead": lead, "stage": stage, "required": 1, "done": 0}, pluck="item")


def _later(old, new):
	from alphax_crm.crm.workflow import SPEC_FLOW

	flow = [s.lower() for s in SPEC_FLOW]
	o, n = (old or "").lower(), (new or "").lower()
	return o in flow and n in flow and flow.index(n) > flow.index(o)


def validate_lead(doc, method=None):
	"""Block a manual move to a later stage while required checklist items are open."""
	settings = get_settings()
	if doc.is_new() or not enabled(settings) or not cint(settings.get("playbooks_enforce_required", 0)):
		return
	if frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_migrate or doc.flags.get("alphax_system_stage"):
		return
	before = doc.get_doc_before_save()
	old = before.get("status") if before else frappe.db.get_value("Lead", doc.name, "status")
	new = doc.get("status")
	if not old or old == new or (new or "").lower() in ALWAYS_ALLOWED or not _later(old, new):
		return
	missing = open_required(doc.name, old)
	if not missing:
		return
	items = "".join(f"<li>{escape_html(m)}</li>" for m in missing)
	frappe.throw(
		f"<div dir='ltr'>{_('Finish the required checklist of the stage \"{0}\" before moving on:').format(escape_html(old))}<ul>{items}</ul>"
		f"{_('Tick them on the Lead (Playbook panel), or ask a Sales Manager.')}</div><hr style='margin:8px 0'>"
		f"<div dir='rtl' style='text-align:right'>أكمل البنود المطلوبة في مرحلة \"{escape_html(old)}\" قبل الانتقال إلى المرحلة التالية:<ul>{items}</ul></div>",
		title=_("Checklist not finished / قائمة المهام غير مكتملة"))


@frappe.whitelist()
def get_playbook(lead):
	doc = frappe.get_doc("Lead", lead)
	doc.check_permission("read")
	if not enabled():
		return {}
	stage = doc.status
	try:
		ensure_checks(lead, stage)
	except Exception:
		log_error("playbook ensure")
	pb = _playbook(stage)
	if not pb:
		return {"stage": stage}
	helps = {r.item: r.help for r in pb.items or []}
	today = getdate()
	rows = frappe.get_all(CHECK, filters={"lead": lead, "stage": stage}, fields=["name", "item", "required", "done", "done_by",
		"done_on", "due_date", "note"], order_by="idx_in_playbook asc, creation asc")
	for r in rows:
		r.help = helps.get(r.item) or ""
		r.overdue = 1 if (not r.done and r.due_date and getdate(r.due_date) < today) else 0
		r.done_by_name = frappe.utils.get_fullname(r.done_by) if r.done_by else ""
	done = sum(1 for r in rows if r.done)
	return {"stage": stage, "goal": pb.goal or "", "guidance": pb.guidance or "", "items": rows, "done": done, "total": len(rows),
		"can_write": frappe.has_permission("Lead", "write", doc)}


@frappe.whitelist(methods=["POST"])
def set_check(name, done, note=None):
	row = frappe.get_doc(CHECK, name)
	frappe.get_doc("Lead", row.lead).check_permission("write")
	row.done = 1 if cint(done) else 0
	row.done_by = frappe.session.user if row.done else None
	row.done_on = now_datetime() if row.done else None
	if note is not None:
		row.note = str(note)[:1000]
	row.save(ignore_permissions=True)
	return {"done": row.done}


def due_for(user, horizon=None):
	"""Open checklist items due by `horizon` on the user's open Leads (for My Day)."""
	horizon = horizon or getdate()
	return frappe.db.sql(f"""select c.name, c.item, c.due_date, c.lead, c.stage, l.lead_name
		from `tab{CHECK}` c join `tabLead` l on l.name = c.lead
		where c.done = 0 and c.due_date <= %s and c.stage = l.status and (l.lead_owner = %s or (ifnull(l.lead_owner, '') = '' and l.owner = %s))
		order by c.due_date limit 50""", (horizon, user, user), as_dict=True)


def progress_for(leads):
	"""{lead: (done, total)} for the current stage of each Lead."""
	if not leads:
		return {}
	rows = frappe.db.sql(f"""select c.lead, sum(c.done) as done, count(*) as total
		from `tab{CHECK}` c join `tabLead` l on l.name = c.lead and c.stage = l.status
		where c.lead in %s group by c.lead""", (tuple(leads),), as_dict=True)
	return {r.lead: (int(r.done or 0), int(r.total or 0)) for r in rows}


def seed_defaults():
	"""Install/migrate: starter playbooks for the CRM's stages, only when none exist (never overwritten).
	A few exit criteria are marked required; they only block once enforcement is switched on in Settings 4.9."""
	if not frappe.db.exists("DocType", PLAYBOOK) or frappe.db.count(PLAYBOOK):
		return
	for stage, goal, items in DEFAULT_PLAYBOOKS:
		try:
			frappe.get_doc({"doctype": PLAYBOOK, "stage": stage, "enabled": 1, "goal": goal,
				"items": [{"item": i, "required": r, "due_in_days": d, "help": h} for i, r, d, h in items]}).insert(ignore_permissions=True)
		except Exception:
			log_error("seed playbook")
