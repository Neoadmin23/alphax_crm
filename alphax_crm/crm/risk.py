"""Deal risk (0.54): a 0-100 score with plain reasons on every open Lead, refreshed daily and on demand.

Signals a sales manager looks for when reviewing a pipeline:
  * no activity for days                      * stuck in the stage longer than its SLA
  * no next step booked                       * quotation expired or about to expire
  * client promised something and is late     * client email waiting for our reply
  * expected closing date already passed
Level: High >= 60, Medium >= 30, else Low. Shown on the Lead, in My Day, the Team and Management cockpits.
"""

from __future__ import annotations

from datetime import timedelta

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, get_datetime, getdate, now_datetime

from alphax_crm.crm.utils import get_settings, log_error

FIELDS = ("alphax_risk_score", "alphax_risk_level", "alphax_risk_reasons")


def score(s: dict) -> tuple[int, str, list[str]]:
	"""Pure: signals -> (score, level, reasons)."""
	pts, why = 0, []
	idle = s.get("idle_days")
	if idle is not None:
		if idle >= 14:
			pts += 30
			why.append(_("No activity for {0} days").format(idle))
		elif idle >= 7:
			pts += 20
			why.append(_("No activity for {0} days").format(idle))
		elif idle >= 3:
			pts += 8
	sla, age = s.get("stage_sla_days"), s.get("stage_days")
	if sla and age is not None and age > sla:
		pts += 25 if age > 2 * sla else 15
		why.append(_("{0} days in this stage (target {1})").format(age, sla))
	if not s.get("has_next"):
		pts += 15
		why.append(_("No next step booked"))
	left = s.get("quote_days_left")
	if left is not None:
		if left < 0:
			pts += 20
			why.append(_("Quotation expired {0} days ago").format(-left))
		elif left <= 3:
			pts += 10
			why.append(_("Quotation expires in {0} days").format(left))
	late = cint(s.get("client_overdue"))
	if late:
		pts += min(20, 10 * late)
		why.append(_("Client is late on {0} promised item(s)").format(late))
	wait = s.get("waiting_reply_hours")
	if wait is not None:
		if wait >= 8:
			pts += 15
			why.append(_("Client email unanswered for {0} working hours").format(int(wait)))
		elif wait >= 4:
			pts += 8
			why.append(_("Client email unanswered for {0} working hours").format(int(wait)))
	overdue = s.get("close_overdue_days")
	if overdue and overdue > 0:
		pts += 15
		why.append(_("Expected closing date passed {0} days ago").format(overdue))
	pts = min(100, pts)
	level = "High" if pts >= 60 else "Medium" if pts >= 30 else "Low"
	return pts, level, why


def _sla_days():
	try:
		rows = get_settings().get("stage_sla_rules") or []
		return {r.stage: cint(r.days) for r in rows if r.get("stage") and cint(r.get("days"))}
	except Exception:
		return {}


def signals(lead, sla=None) -> dict:
	from alphax_crm.crm import automation as auto
	from alphax_crm.crm.kpi import closing_field

	sla = sla if sla is not None else _sla_days()
	meta = frappe.get_meta("Lead")
	close = closing_field()
	fields = ["name", "status", "creation"] + [f for f in ("alphax_last_activity", "alphax_next_contact_date") if meta.has_field(f)]
	if close:
		fields.append(close)
	row = frappe.db.get_value("Lead", lead, fields, as_dict=True)
	today, now = getdate(), now_datetime()
	last = row.get("alphax_last_activity") or row.creation
	s = {"idle_days": max(0, date_diff(today, last)) if last else None}
	entered = auto.stage_entry_datetime(lead, row.status)
	s["stage_days"] = max(0, date_diff(today, entered)) if entered else None
	s["stage_sla_days"] = sla.get(row.status)
	has_next = bool(row.get("alphax_next_contact_date") and getdate(row.alphax_next_contact_date) >= today)
	if not has_next:
		has_next = bool(frappe.db.exists("AlphaX Follow-up Schedule", {"lead": lead, "status": "Scheduled", "start_datetime": [">=", now]})
			or frappe.db.exists("AlphaX Follow-up", {"lead": lead, "next_follow_up_date": [">=", today]}))
	s["has_next"] = has_next
	try:
		quotes = auto.quotations_for_lead(lead, {"docstatus": 1}, ("name", "status", "valid_till", "transaction_date"))
		live = [q for q in quotes if q.status in ("Open", "Replied", "Expired") and q.valid_till]
		if live:
			latest = sorted(live, key=lambda q: str(q.transaction_date or ""), reverse=True)[0]
			s["quote_days_left"] = date_diff(latest.valid_till, today)
	except Exception:
		pass
	s["client_overdue"] = frappe.db.sql("""select count(*) from `tabAlphaX Meeting Action` a
		join `tabAlphaX Follow-up Schedule` sch on sch.name = a.parent
		where a.parenttype='AlphaX Follow-up Schedule' and a.side='Client' and a.status='Open' and a.due_date < %s
		and sch.reference_doctype='Lead' and sch.reference_name=%s""", (today, lead))[0][0]
	w = frappe.db.get_value("AlphaX Reply Watch", {"reference_doctype": "Lead", "reference_name": lead, "status": "Waiting"},
		"received_on")
	if w:
		from alphax_crm.crm.reply_watch import business_hours

		s["waiting_reply_hours"] = business_hours(w, now)
	if close and row.get(close) and row.status in ("Contract Under Signing", "Quotation", "Postponed"):
		s["close_overdue_days"] = date_diff(today, row.get(close))
	return s


def refresh(lead, sla=None):
	pts, level, why = score(signals(lead, sla))
	frappe.db.set_value("Lead", lead, {"alphax_risk_score": pts, "alphax_risk_level": level,
		"alphax_risk_reasons": "\n".join(why)}, update_modified=False)
	return pts, level, why


def refresh_all():
	"""Daily: every open Lead."""
	if not frappe.get_meta("Lead").has_field("alphax_risk_score"):
		return
	from alphax_crm.crm.kpi import OPEN_STAGES

	sla = _sla_days()
	for lead in frappe.get_all("Lead", filters={"status": ["in", OPEN_STAGES]}, pluck="name", limit=20000):
		try:
			refresh(lead, sla)
		except Exception:
			log_error("deal risk")
	frappe.db.commit()


@frappe.whitelist()
def get_risk(lead):
	frappe.get_doc("Lead", lead).check_permission("read")
	from alphax_crm.crm.kpi import OPEN_STAGES

	if frappe.db.get_value("Lead", lead, "status") not in OPEN_STAGES or not frappe.get_meta("Lead").has_field("alphax_risk_score"):
		return {}
	pts, level, why = refresh(lead)
	return {"score": pts, "level": level, "reasons": why}


CUSTOM_FIELDS = {
	"Lead": [
		{"fieldname": "alphax_risk_score", "label": "Deal Risk", "fieldtype": "Int", "read_only": 1, "no_copy": 1,
			"insert_after": "alphax_idle_days", "in_standard_filter": 0},
		{"fieldname": "alphax_risk_level", "label": "Risk Level", "fieldtype": "Select", "options": "\nLow\nMedium\nHigh",
			"read_only": 1, "no_copy": 1, "insert_after": "alphax_risk_score", "in_standard_filter": 1},
		{"fieldname": "alphax_risk_reasons", "label": "Risk Reasons", "fieldtype": "Small Text", "read_only": 1, "no_copy": 1,
			"insert_after": "alphax_risk_level"},
	]
}


def ensure_fields():
	from frappe.custom.doctype.custom_field.custom_field import create_custom_fields

	meta = frappe.get_meta("Lead")
	missing = {"Lead": [f for f in CUSTOM_FIELDS["Lead"] if not meta.has_field(f["fieldname"])]}
	if missing["Lead"]:
		if not meta.has_field("alphax_idle_days"):
			for f in missing["Lead"]:
				f.pop("insert_after", None)
		create_custom_fields(missing, ignore_validate=True)
