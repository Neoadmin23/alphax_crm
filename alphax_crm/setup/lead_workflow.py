"""Lead Approval -CRM: the simplified workflow (0.52.3).

5 states, 10 transitions (was 6 states, 17 transitions):

    Draft --Submit for Approval--> Pending Approval --Approve--> Approved
      |                               |                            |
      +--Approve (manager)----------->+                            +--Reopen for Correction--> Returned for Correction
                                      +--Return for Correction--> Returned for Correction --Resubmit for Approval--> Pending Approval
    Cancel Lead (Sales Manager) from Draft, Pending Approval, Returned for Correction or Approved --> Cancelled

* Every way into Pending Approval or Approved passes the data-quality gate (score >= 95). Before, the
  Sales User "Direct Approval" row skipped it.
* One name per action. Before, "Direct Approval" meant "send for approval" for a Sales User and
  "approve" for a Sales Manager.
* No meaningless rows (Draft -> Reopen for Correction, Draft -> Approve twice).
* Cancellation is one manager action. The request / confirm / keep round trip and the Pending
  Cancellation state are gone. A salesperson who wants a Lead closed asks the manager (comment or assign).

apply_simplified() rewrites the existing workflow in place. Leads waiting in "Pending Cancellation" are
moved to "Pending Approval" with a timeline note, so the manager decides there (Approve or Cancel Lead).
"""

from __future__ import annotations

import frappe
from frappe import _

NAME = "Lead Approval -CRM"
INITIATOR = "CRM Initiator"
MANAGER = "Sales Manager"
DQ = "doc.alphax_dq_score >= 95"
RETIRED_STATE = "Pending Cancellation"

# (state, doc_status, allow_edit)
STATES = [
	("Draft", "0", INITIATOR),
	("Pending Approval", "0", MANAGER),
	("Returned for Correction", "0", "All"),
	("Approved", "0", "All"),
	("Cancelled", "0", MANAGER),
]

# (from, action, to, allowed, condition)
TRANSITIONS = [
	("Draft", "Submit for Approval", "Pending Approval", INITIATOR, DQ),
	("Draft", "Approve", "Approved", MANAGER, DQ),
	("Pending Approval", "Approve", "Approved", MANAGER, ""),
	("Pending Approval", "Return for Correction", "Returned for Correction", MANAGER, ""),
	("Returned for Correction", "Resubmit for Approval", "Pending Approval", INITIATOR, DQ),
	("Approved", "Reopen for Correction", "Returned for Correction", INITIATOR, ""),
	("Draft", "Cancel Lead", "Cancelled", MANAGER, ""),
	("Pending Approval", "Cancel Lead", "Cancelled", MANAGER, ""),
	("Returned for Correction", "Cancel Lead", "Cancelled", MANAGER, ""),
	("Approved", "Cancel Lead", "Cancelled", MANAGER, ""),
]


def definition() -> dict:
	"""The workflow as a Workflow document dict (also what the shipped JSON file holds)."""
	return {
		"doctype": "Workflow",
		"name": NAME,
		"workflow_name": NAME,
		"document_type": "Lead",
		"is_active": 1,
		"override_status": 0,
		"send_email_alert": 0,
		"workflow_state_field": "workflow_state",
		"states": [{"state": s, "doc_status": ds, "allow_edit": role, "send_email": 1, "is_optional_state": 0,
			"avoid_status_override": 0} for s, ds, role in STATES],
		"transitions": [{"state": a, "action": act, "next_state": b, "allowed": role, "condition": cond or "",
			"allow_self_approval": 1, "send_email_to_creator": 0} for a, act, b, role, cond in TRANSITIONS],
	}


def review(wf=None) -> list[str]:
	"""Problems in the current Lead workflow (empty = matches the simplified one or has none of them)."""
	wf = wf or (frappe.get_doc("Workflow", NAME) if frappe.db.exists("Workflow", NAME) else None)
	if not wf:
		return []
	issues = []
	by_state_action = {}
	for t in wf.transitions:
		by_state_action.setdefault((t.state, t.action), set()).add(t.next_state)
	for (state, action), targets in by_state_action.items():
		if len(targets) > 1:
			issues.append(_('"{0}" from {1} leads to different states ({2}) depending on the role').format(
				action, state, ", ".join(sorted(targets))))
	for t in wf.transitions:
		if t.next_state in ("Pending Approval", "Approved") and t.state in ("Draft", "Returned for Correction") \
				and "alphax_dq_score" not in (t.condition or ""):
			issues.append(_('{0} → {1} ("{2}", {3}) skips the data-quality check').format(t.state, t.next_state, t.action, t.allowed))
		if t.state == "Draft" and t.action == "Reopen for Correction":
			issues.append(_("Draft → Reopen for Correction: a draft has nothing to reopen"))
	pairs = {}
	for t in wf.transitions:
		pairs.setdefault((t.state, t.next_state, t.allowed), []).append(t.action)
	for (a, b, role), acts in pairs.items():
		if len(acts) > 1:
			issues.append(_("{0} → {1} for {2} appears {3} times ({4})").format(a, b, role, len(acts), ", ".join(acts)))
	if len(wf.transitions) > len(TRANSITIONS) + 2:
		issues.append(_("{0} transitions; the simplified workflow does the same job with {1}").format(len(wf.transitions), len(TRANSITIONS)))
	return issues


def _ensure_masters():
	for s, _ds, _r in STATES:
		if not frappe.db.exists("Workflow State", s):
			frappe.get_doc({"doctype": "Workflow State", "workflow_state_name": s,
				"style": "Danger" if s == "Cancelled" else "Success" if s == "Approved" else "Primary"}).insert(ignore_permissions=True)
	for _a, act, _b, _r, _c in TRANSITIONS:
		if not frappe.db.exists("Workflow Action Master", act):
			frappe.get_doc({"doctype": "Workflow Action Master", "workflow_action_name": act}).insert(ignore_permissions=True)
	for role in (INITIATOR, MANAGER):
		if not frappe.db.exists("Role", role):
			frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(ignore_permissions=True)


def _move_retired_leads(field):
	moved = frappe.get_all("Lead", filters={field: RETIRED_STATE}, pluck="name")
	for lead in moved:
		frappe.db.set_value("Lead", lead, field, "Pending Approval", update_modified=False)
		frappe.get_doc({"doctype": "Comment", "comment_type": "Info", "reference_doctype": "Lead", "reference_name": lead,
			"content": _('AlphaX: Lead workflow simplified. This Lead was waiting in "Pending Cancellation" and is now in '
				'"Pending Approval": the Sales Manager can Approve it or Cancel Lead.')}).insert(ignore_permissions=True)
	return moved


def users_losing_submit():
	"""Enabled users who could send a Lead for approval only through the old Sales User row."""
	sales = set(frappe.get_all("Has Role", filters={"role": "Sales User", "parenttype": "User"}, pluck="parent"))
	ok = set(frappe.get_all("Has Role", filters={"role": ["in", [INITIATOR, MANAGER, "System Manager"]],
		"parenttype": "User"}, pluck="parent"))
	left = sorted(u for u in sales - ok if u not in ("Administrator", "Guest"))
	return frappe.get_all("User", filters={"name": ["in", left], "enabled": 1}, pluck="name") if left else []


@frappe.whitelist(methods=["POST"])
def apply_simplified():
	"""Rewrite Lead Approval -CRM to the simplified definition (System Manager)."""
	frappe.only_for("System Manager")
	_ensure_masters()
	d = definition()
	if frappe.db.exists("Workflow", NAME):
		wf = frappe.get_doc("Workflow", NAME)
	else:
		wf = frappe.new_doc("Workflow")
		wf.workflow_name = NAME
	field = wf.get("workflow_state_field") or d["workflow_state_field"]
	moved = _move_retired_leads(field) if frappe.get_meta("Lead").has_field(field) else []
	for k in ("document_type", "is_active", "override_status", "send_email_alert"):
		wf.set(k, d[k])
	wf.workflow_state_field = field
	wf.set("states", d["states"])
	wf.set("transitions", d["transitions"])
	wf.flags.ignore_permissions = True
	wf.save() if not wf.is_new() else wf.insert()
	frappe.clear_cache(doctype="Lead")
	return {"workflow": wf.name, "states": len(wf.states), "transitions": len(wf.transitions),
		"moved_from_pending_cancellation": moved, "users_without_submit": users_losing_submit()}
