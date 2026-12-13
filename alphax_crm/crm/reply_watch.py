"""Reply watch (0.54): no client email waits unanswered.

* A client email received on a Lead / Opportunity / PreLead opens a watch (one per record at a time).
* A reply from us closes it: an email sent from the record, or any follow-up logged on it (call, WhatsApp,
  meeting...). Calendar invitations and other system emails do not count as a reply.
* Counted in business hours (Settings: business days and hours). After N hours the owner is alerted; after M
  hours their manager is told. "No reply needed" closes a watch by hand (e.g. a thank-you email).
* Response time per salesperson feeds the Team and Management cockpits.
"""

from __future__ import annotations

import re

import frappe
from frappe import _
from frappe.utils import cint, escape_html, flt, get_datetime, now_datetime

from alphax_crm.crm.utils import get_settings, log_error

WATCH = "AlphaX Reply Watch"
WATCHED = ("Lead", "Opportunity", "AlphaX PreLead")
OWNER_FIELD = {"Lead": "lead_owner", "Opportunity": "opportunity_owner", "AlphaX PreLead": "prospect_owner"}
AUTOMATED = re.compile(r"(no-?reply|do-?not-?reply|mailer-daemon|postmaster|notifications?@|bounce)", re.I)


def enabled(settings=None):
	return bool(cint((settings or get_settings()).get("reply_watch_enabled", 1)))


def _email_of(sender):
	m = re.search(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+", str(sender or ""))
	return m.group(0).lower() if m else ""


def is_internal(email) -> bool:
	return bool(email) and bool(frappe.db.exists("User", {"email": email, "user_type": "System User"}))


def owner_of(doctype, name):
	field = OWNER_FIELD.get(doctype)
	owner = frappe.db.get_value(doctype, name, field) if field else None
	return owner or frappe.db.get_value(doctype, name, "owner")


def business_hours(start, end):
	from alphax_crm.crm import automation as auto

	cal = frappe._dict(auto.calendar())
	cal.mode = "Business hours only"
	return auto.working_hours_between(start, end, cal)


def _close(doctype, name, when=None, by=None):
	when = when or now_datetime()
	for w in frappe.get_all(WATCH, filters={"reference_doctype": doctype, "reference_name": name, "status": "Waiting"},
			fields=["name", "received_on"]):
		if w.received_on and get_datetime(w.received_on) > get_datetime(when):
			continue
		frappe.db.set_value(WATCH, w.name, {"status": "Answered", "answered_on": when, "answered_by": by,
			"response_hours": business_hours(w.received_on, when) if w.received_on else 0}, update_modified=False)


def on_communication(doc, method=None):
	"""Communication after_insert."""
	try:
		if not enabled() or doc.communication_type != "Communication" or doc.reference_doctype not in WATCHED:
			return
		if doc.communication_medium not in ("Email", None, ""):
			return
		if doc.sent_or_received == "Sent":
			if doc.flags.get("alphax_generated"):
				return
			_close(doc.reference_doctype, doc.reference_name, doc.communication_date or now_datetime(), doc.owner)
			return
		sender = _email_of(doc.sender)
		if not sender or is_internal(sender) or AUTOMATED.search(sender):
			return
		if frappe.db.exists(WATCH, {"reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
				"status": "Waiting"}):
			return  # the oldest unanswered email sets the clock
		frappe.get_doc({"doctype": WATCH, "reference_doctype": doc.reference_doctype, "reference_name": doc.reference_name,
			"owner_user": owner_of(doc.reference_doctype, doc.reference_name), "status": "Waiting", "communication": doc.name,
			"sender": sender, "subject": (doc.subject or "")[:140], "received_on": doc.communication_date or now_datetime()}
			).insert(ignore_permissions=True)
	except Exception:
		log_error("reply watch")


def on_followup(doc, method=None):
	"""AlphaX Follow-up after_insert: a logged call / message / meeting answers the client."""
	try:
		if doc.get("reference_doctype") in WATCHED and doc.get("reference_name") and (doc.get("direction") or "Outgoing") != "Incoming":
			_close(doc.reference_doctype, doc.reference_name, doc.get("follow_up_datetime") or now_datetime(), doc.owner)
	except Exception:
		log_error("reply watch follow-up")


@frappe.whitelist(methods=["POST"])
def no_reply_needed(name):
	w = frappe.get_doc(WATCH, name)
	frappe.get_doc(w.reference_doctype, w.reference_name).check_permission("write")
	w.status, w.answered_on, w.answered_by = "No Reply Needed", now_datetime(), frappe.session.user
	w.save(ignore_permissions=True)
	return w.status


def managers_of(user):
	"""The user's manager (Employee > Reports To), else the Sales Managers (max 5)."""
	try:
		if frappe.db.exists("DocType", "Employee"):
			boss = frappe.db.get_value("Employee", {"user_id": user, "status": "Active"}, "reports_to")
			boss_user = boss and frappe.db.get_value("Employee", boss, "user_id")
			if boss_user:
				return [boss_user]
	except Exception:
		pass
	rows = frappe.get_all("Has Role", filters={"role": "Sales Manager", "parenttype": "User"}, pluck="parent")
	return [u for u in rows if u not in ("Administrator", user) and frappe.db.get_value("User", u, "enabled")][:5]


def _notify(user, w, subject):
	try:
		frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": w.reference_doctype,
			"document_name": w.reference_name, "subject": subject}).insert(ignore_permissions=True)
	except Exception:
		log_error("reply watch notify")


def check_overdue():
	"""Hourly: alert the owner after reply_hours, the manager after escalate_hours (business hours)."""
	settings = get_settings()
	if not enabled(settings):
		return
	first, second = flt(settings.get("reply_hours") or 4), flt(settings.get("reply_escalate_hours") or 8)
	now = now_datetime()
	for w in frappe.get_all(WATCH, filters={"status": "Waiting", "alert_level": ["<", 2]}, fields=["name", "reference_doctype",
			"reference_name", "owner_user", "received_on", "alert_level", "sender", "subject"], limit=1000):
		try:
			hrs = business_hours(w.received_on, now)
			level = cint(w.alert_level)
			if level < 1 and hrs >= first and w.owner_user:
				_notify(w.owner_user, w, _("Client email waiting {0} h for your reply: {1}").format(int(hrs), escape_html(w.subject or w.sender or "")))
				level = 1
			if level < 2 and hrs >= second:
				for m in managers_of(w.owner_user):
					_notify(m, w, _("Unanswered client email ({0} h) for {1}: {2}").format(int(hrs),
						escape_html(frappe.utils.get_fullname(w.owner_user) if w.owner_user else _("no owner")), escape_html(w.subject or "")))
				level = 2
			if level != cint(w.alert_level):
				frappe.db.set_value(WATCH, w.name, "alert_level", level, update_modified=False)
		except Exception:
			log_error("reply watch overdue")


def waiting_for(user):
	rows = frappe.get_all(WATCH, filters={"status": "Waiting", "owner_user": user}, fields=["name", "reference_doctype",
		"reference_name", "sender", "subject", "received_on"], order_by="received_on asc", limit=50)
	now = now_datetime()
	for r in rows:
		r.hours = round(business_hours(r.received_on, now), 1) if r.received_on else 0
	return rows


def response_stats(start, end, users=None):
	"""{user: {"answered": n, "median_hours": x, "waiting": n}} for answers in [start, end]."""
	filters = {"status": "Answered", "answered_on": ["between", [start, end]]}
	rows = frappe.get_all(WATCH, filters=filters, fields=["owner_user", "response_hours"], limit=20000)
	by = {}
	for r in rows:
		if users and r.owner_user not in users:
			continue
		by.setdefault(r.owner_user, []).append(flt(r.response_hours))
	out = {}
	for u, hrs in by.items():
		hrs.sort()
		mid = len(hrs) // 2
		median = hrs[mid] if len(hrs) % 2 else (hrs[mid - 1] + hrs[mid]) / 2
		out[u] = {"answered": len(hrs), "median_hours": round(median, 1)}
	for r in frappe.get_all(WATCH, filters={"status": "Waiting"}, fields=["owner_user"], limit=20000):
		if users and r.owner_user not in users:
			continue
		out.setdefault(r.owner_user, {"answered": 0, "median_hours": None})
		out[r.owner_user]["waiting"] = out[r.owner_user].get("waiting", 0) + 1
	return out
