"""Process-controlled Lead Stages (0.46.0).

"Quotation" is set by AlphaX when a quotation for the Lead is submitted (WF-03), and "Lost Quotation"
when a quotation is confirmed Lost (Confirm Lost Quotation / Set as Lost, WF-04/06). Both moves are
written with frappe.db.set_value, so they never pass through Lead.validate. A Lead *save* that moves
the stage into one of them is therefore a manual pick (form dropdown, Lead Status, list quick edit,
Kanban drag, AI "Apply Suggested Stage", REST):

* Quotation      -> allowed only when a quotation is already linked to the Lead (submitted by default).
* Lost Quotation -> never allowed by hand; the user is sent to Confirm Lost Quotation.

Messages come from AlphaX CRM Settings > 4.6 (Arabic and English, both shown). Blank = built-in text.
"""

from __future__ import annotations

import frappe
from frappe import _
from frappe.utils import cint, escape_html

from alphax_crm.crm import automation as auto
from alphax_crm.crm.utils import get_settings, log_error

STAGE = "status"
STATUS = "custom_lead_status"

TITLE_EN = "Stage set by the process"
TITLE_AR = "هذه المرحلة تُحدَّد من خلال الإجراء"

DEFAULTS = {
	"quotation_en": (
		'The Lead Stage "{{ stage }}" is set automatically when a quotation for this Lead is approved or submitted. '
		"No approved or submitted quotation is linked to {{ lead }} yet. Create it from Create → Quotation and get it approved; "
		"the stage will then move on its own."
	),
	"quotation_ar": (
		'تُعيَّن مرحلة "عرض سعر" تلقائياً عند اعتماد أو ترحيل عرض سعر مرتبط بهذا العميل المحتمل. '
		"لا يوجد حتى الآن عرض سعر معتمد مرتبط بـ {{ lead }}. أنشئ عرض السعر من إنشاء ← عرض سعر ثم اعتمده، "
		"وستنتقل المرحلة تلقائياً."
	),
	"lost_quotation_en": (
		'The Lead Stage "{{ stage }}" is set only by the process. Use AlphaX AI → Confirm Lost Quotation on this Lead '
		"(or Set as Lost on the quotation) and choose the lost reason; the stage then moves on its own."
	),
	"lost_quotation_ar": (
		'تُعيَّن مرحلة "عرض سعر مفقود" من خلال الإجراء فقط. استخدم AlphaX AI ← تأكيد عرض السعر المفقود في هذا العميل المحتمل '
		'(أو "تعيين كمفقود" في عرض السعر) واختر سبب الفقد، وعندها تنتقل المرحلة تلقائياً.'
	),
	"lead_not_approved_en": (
		"A quotation can be made only for an approved Lead. {{ lead }} is at \"{{ state }}\" in the Lead approval "
		"workflow. Send it for approval and create the quotation once it is Approved."
	),
	"lead_not_approved_ar": (
		"لا يمكن إنشاء عرض سعر إلا لعميل محتمل معتمد. حالة {{ lead }} في سير عمل اعتماد العملاء المحتملين هي \"{{ state }}\". "
		"أرسله للاعتماد ثم أنشئ عرض السعر بعد اعتماده."
	),
}

# settings fieldname for each message key
FIELDS = {
	"quotation_en": "process_stage_msg_quotation_en",
	"quotation_ar": "process_stage_msg_quotation_ar",
	"lost_quotation_en": "process_stage_msg_lost_quotation_en",
	"lost_quotation_ar": "process_stage_msg_lost_quotation_ar",
	"lead_not_approved_en": "quotation_lead_msg_en",
	"lead_not_approved_ar": "quotation_lead_msg_ar",
}

TITLES = {
	"lead_not_approved": ("Lead not approved yet", "العميل المحتمل غير معتمد بعد"),
}


# ---------------------------------------------------------------------------- helpers
def enabled(settings=None) -> bool:
	settings = settings or get_settings()
	val = settings.get("process_stage_guard_enabled")
	return True if val is None else bool(cint(val))


def _quotation_stage(settings) -> str:
	return "Quotation"


def _lost_quotation_stage(settings) -> str:
	return (settings.get("lost_quotation_stage_value") or "Lost Quotation").strip()


def kind_for_stage(stage, settings=None) -> str | None:
	"""'quotation' / 'lost_quotation' / None for any other stage."""
	settings = settings or get_settings()
	s = (stage or "").strip().lower()
	if not s:
		return None
	if s == _quotation_stage(settings).lower():
		return "quotation"
	if s == _lost_quotation_stage(settings).lower():
		return "lost_quotation"
	return None


def has_linked_quotation(lead, settings=None) -> bool:
	if not lead or not frappe.db.exists("Lead", lead):
		return False
	settings = settings or get_settings()
	accept = (settings.get("process_stage_quotation_accepts") or "Submitted quotation").strip()
	if accept.lower().startswith("draft"):
		return bool(auto.quotations_for_lead(lead, {"docstatus": ["<", 2]}))
	if auto.quotations_for_lead(lead, {"docstatus": 1}):
		return True
	# 0.52.1: a draft approved through the workflow counts too
	from alphax_crm.crm.workflow import quotation_counts, quotation_state_field

	field = quotation_state_field()
	if not field or not frappe.get_meta("Quotation").has_field(field):
		return False
	drafts = auto.quotations_for_lead(lead, {"docstatus": 0}, fields=("name", "docstatus", "status", field))
	return any(quotation_counts(q, settings, field) for q in drafts)


def _render(text, ctx):
	try:
		return frappe.render_template(text, ctx)
	except Exception:
		log_error("process stage message")
		return text


def message(kind, lead=None, stage=None, settings=None, state=None) -> dict:
	"""{'title', 'message' (HTML, both languages), 'en', 'ar'} for one blocked stage."""
	settings = settings or get_settings()
	ctx = {
		"lead": lead or _("this Lead"),
		"lead_name": (frappe.db.get_value("Lead", lead, "lead_name") if lead and frappe.db.exists("Lead", lead) else "") or "",
		"stage": stage or (_quotation_stage(settings) if kind == "quotation" else _lost_quotation_stage(settings)),
		"state": state or _("Draft"),
	}
	ctx = {k: escape_html(str(v)) for k, v in ctx.items()}
	en = _render((settings.get(FIELDS[f"{kind}_en"]) or "").strip() or DEFAULTS[f"{kind}_en"], ctx)
	ar = _render((settings.get(FIELDS[f"{kind}_ar"]) or "").strip() or DEFAULTS[f"{kind}_ar"], ctx)
	ar_block = f'<div dir="rtl" lang="ar" style="text-align:right">{ar}</div>'
	en_block = f'<div dir="ltr" lang="en">{en}</div>'
	arabic_first = (frappe.local.lang or "").lower().startswith("ar")
	blocks = [ar_block, en_block] if arabic_first else [en_block, ar_block]
	t_en, t_ar = TITLES.get(kind, (TITLE_EN, TITLE_AR))
	title = f"{t_ar} / {t_en}" if arabic_first else f"{t_en} / {t_ar}"
	return {"title": title, "message": '<hr style="margin:10px 0">'.join(blocks), "en": en, "ar": ar}


def blocked_kind(lead, stage, settings=None) -> str | None:
	"""Kind of block for moving `lead` into `stage` by hand, or None when allowed."""
	settings = settings or get_settings()
	if not enabled(settings):
		return None
	kind = kind_for_stage(stage, settings)
	if kind == "lost_quotation":
		return kind
	if kind == "quotation" and not has_linked_quotation(lead, settings):
		return kind
	return None


# ---------------------------------------------------------------------------- server guard
def enforce(doc, settings=None):
	"""Lead.validate: refuse a manual move INTO a process-controlled stage."""
	settings = settings or get_settings()
	if doc.flags.get("alphax_system_stage") or not enabled(settings):
		return
	if frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_install or frappe.flags.in_migrate:
		return  # historical data loads and upgrades keep their stored stages
	new = (doc.get(STAGE) or "").strip()
	old = "" if doc.is_new() else (frappe.db.get_value("Lead", doc.name, STAGE) or "").strip()
	if not new or new.lower() == old.lower():
		return  # not entering: Leads already at the stage stay editable
	kind = blocked_kind(None if doc.is_new() else doc.name, new, settings)
	if not kind:
		return
	m = message(kind, None if doc.is_new() else doc.name, new, settings)
	frappe.throw(m["message"], title=m["title"])


# ---------------------------------------------------------------------------- form check
@frappe.whitelist()
def check_stage_selection(lead=None, stage=None, lead_status=None, current_stage=None):
	"""Called by the Lead form when Lead Stage (or Lead Status) changes, so the user is told at once.
	The save is guarded again by enforce()."""
	if lead and not frappe.has_permission("Lead", "read", lead):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	settings = get_settings()
	if not stage and lead_status:
		from alphax_crm.crm.workflow import stage_for_status

		stage = stage_for_status(lead_status, current_stage, settings)
	saved = (frappe.db.get_value("Lead", lead, STAGE) or "") if lead and frappe.db.exists("Lead", lead) else ""
	if not stage or saved.strip().lower() == stage.strip().lower():
		return {"allowed": 1, "stage": stage}
	kind = blocked_kind(lead if saved else None, stage, settings)
	if not kind:
		return {"allowed": 1, "stage": stage}
	return {"allowed": 0, "stage": stage, "kind": kind, **message(kind, lead if saved else None, stage, settings)}


@frappe.whitelist()
def preview_messages():
	"""Settings page preview of both messages as users will see them."""
	frappe.only_for(("System Manager", "Sales Manager"))
	settings = get_settings()
	return {k: message(k, None, None, settings) for k in ("quotation", "lost_quotation", "lead_not_approved")}


# ---------------------------------------------------------------------------- 0.52.2: quotation needs an approved Lead
def gate_enabled(settings=None) -> bool:
	settings = settings or get_settings()
	val = settings.get("quotation_requires_approved_lead")
	return True if val is None else bool(cint(val))


def approved_states(settings=None) -> set:
	settings = settings or get_settings()
	raw = settings.get("quotation_lead_approved_states")
	if raw is None or not str(raw).strip():
		raw = "Approved"
	return {x.strip().lower() for x in str(raw).replace(",", "\n").split("\n") if x.strip()}


def _lead_workflow():
	"""(state field, workflow creation) of the active Lead workflow, or (None, None)."""
	row = frappe.db.get_value("Workflow", {"document_type": "Lead", "is_active": 1},
		["workflow_state_field", "creation"], as_dict=True)
	if not row:
		return None, None
	return row.workflow_state_field or "workflow_state", row.creation


def lead_approval(lead, settings=None) -> tuple[bool, str]:
	"""(may a quotation be made for this Lead, its workflow state). No active Lead workflow -> allowed.
	A blank state counts as Draft, except on Leads created before the workflow existed (legacy)."""
	settings = settings or get_settings()
	if not lead or not gate_enabled(settings):
		return True, ""
	field, wf_created = _lead_workflow()
	if not field or not frappe.get_meta("Lead").has_field(field):
		return True, ""
	row = frappe.db.get_value("Lead", lead, [field, "creation"], as_dict=True)
	if not row:
		return True, ""
	state = (row.get(field) or "").strip()
	if not state:
		if wf_created and row.creation and str(row.creation) < str(wf_created):
			return True, ""
		return False, "Draft"
	return state.lower() in approved_states(settings), state


def gated_lead(q) -> str | None:
	"""The Lead a quotation is being made for: Quotation To = Lead, or an Opportunity from a Lead.
	(A quotation to a Customer is past the Lead stage.)"""
	if q.get("quotation_to") == "Lead" and q.get("party_name"):
		return q.get("party_name")
	if q.get("opportunity"):
		opp = frappe.db.get_value("Opportunity", q.get("opportunity"), ["opportunity_from", "party_name"], as_dict=True)
		if opp and opp.opportunity_from == "Lead":
			return opp.party_name
	return None


def check_quotation(doc, settings=None, force=False):
	"""Quotation validate / before_submit: refuse while the Lead is not approved. Runs when the quotation
	is created, its Lead changes, it moves to a workflow state that counts as issued, or it is submitted."""
	settings = settings or get_settings()
	if not gate_enabled(settings) or frappe.flags.in_import or frappe.flags.in_patch or frappe.flags.in_migrate:
		return
	lead = gated_lead(doc)
	if not lead:
		return
	if not force:
		before = None if doc.is_new() else doc.get_doc_before_save()
		check = before is None or gated_lead(before) != lead
		if not check and cint(doc.get("docstatus")) == 0:
			from alphax_crm.crm.workflow import quotation_counts, quotation_state_field

			field = quotation_state_field()
			if field and (before.get(field) or "") != (doc.get(field) or ""):
				check = quotation_counts(doc, settings, field)
		if not check:
			return
	ok, state = lead_approval(lead, settings)
	if ok:
		return
	m = message("lead_not_approved", lead, None, settings, state=state)
	frappe.throw(m["message"], title=m["title"])


@frappe.whitelist()
def quotation_gate(lead=None):
	"""For the Lead and Quotation forms: may a quotation be made for this Lead now?"""
	if not lead or not frappe.db.exists("Lead", lead):
		return {"allowed": 1}
	if not frappe.has_permission("Lead", "read", lead):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	settings = get_settings()
	ok, state = lead_approval(lead, settings)
	if ok:
		return {"allowed": 1}
	return {"allowed": 0, "state": state, **message("lead_not_approved", lead, None, settings, state=state)}


def quotations_for_unapproved_leads(settings=None, limit=50):
	"""Open quotations (draft or submitted, not Lost) whose Lead is not approved: for the health check."""
	settings = settings or get_settings()
	if not gate_enabled(settings):
		return []
	rows = frappe.get_all("Quotation", filters={"docstatus": ["<", 2], "status": ["not in", ["Lost", "Ordered"]]},
		fields=["name", "quotation_to", "party_name", "opportunity"], order_by="modified desc", limit=2000)
	out = []
	for q in rows:
		lead = gated_lead(q)
		if lead and frappe.db.exists("Lead", lead) and not lead_approval(lead, settings)[0]:
			out.append((q.name, lead))
			if len(out) >= limit:
				break
	return out
