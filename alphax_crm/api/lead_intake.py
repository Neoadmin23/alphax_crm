"""Lead intake endpoints for AlphaX CRM.

0.53: both endpoints run through crm/intake.py (duplicate matching and merge, retry-safe request_id,
PreLead or Lead per source, round-robin owner, attachments, readable log in AlphaX Lead Initiation).

Recommended, one key per source (AlphaX Intake Source):

    POST /api/method/alphax_crm.api.lead_intake.submit
    Header:  X-AlphaX-Key: <api key of the source>
             X-AlphaX-Signature: <hex HMAC-SHA256 of the raw body>   (only when the source requires it)
    Body:    {"request_id": "...", "full_name": "...", "company": "...", "email": "...", "mobile": "...",
              "notes": "...", "consent": true, "attachments": [{"filename": "...", "content_base64": "..."}]}

Legacy, one shared token (AlphaX CRM Settings > intake_token), unchanged for existing integrations:

    POST /api/method/alphax_crm.api.lead_intake.capture
    Header:  X-AlphaX-Token: <intake_token>
"""

import hashlib
import hmac
import json

import frappe
from frappe.rate_limiter import rate_limit

from alphax_crm.crm import intake
from alphax_crm.crm.utils import get_settings, log_error


def _payload(kwargs):
	payload = {k: v for k, v in (kwargs or {}).items() if k != "cmd"}
	if frappe.request and frappe.request.data:
		try:
			body = json.loads(frappe.request.data)
			if isinstance(body, dict):
				payload.update(body)
		except Exception:
			pass
	return payload


def _answer(res, http_error=None):
	status = res.get("status")
	ref = res.get("reference") or (None, None)
	if status == "Refused":
		frappe.local.response["http_status_code"] = 422
		return {"ok": False, "status": status, "error": res.get("reason")}
	if status == "Failed":
		frappe.local.response["http_status_code"] = 500
		return {"ok": False, "status": status, "error": "intake_failed"}
	return {"ok": True, "status": status, "doctype": ref[0], "name": ref[1],
		"lead": ref[1] if ref[0] == "Lead" else None}


def _unauthorised(reason="unauthorized"):
	frappe.local.response["http_status_code"] = 401
	return {"ok": False, "error": reason}


@frappe.whitelist(allow_guest=True, methods=["POST"])
@rate_limit(limit=240, seconds=60)
def submit(**kwargs):
	key = frappe.get_request_header("X-AlphaX-Key") or ""
	source = intake.get_source(key)
	if not source:
		return _unauthorised()
	if source.require_signature:
		secret = source.get_password("secret", raise_exception=False) or ""
		sent = (frappe.get_request_header("X-AlphaX-Signature") or "").strip().lower()
		raw = frappe.request.data or b""
		good = hmac.new(secret.encode(), raw, hashlib.sha256).hexdigest()
		if not secret or not sent or not hmac.compare_digest(good, sent):
			return _unauthorised("bad signature")
	try:
		return _answer(intake.process(_payload(kwargs), source=source, channel=source.channel or "API"))
	except Exception:
		log_error("intake submit")
		frappe.local.response["http_status_code"] = 500
		return {"ok": False, "error": "intake_failed"}


@frappe.whitelist(allow_guest=True)
@rate_limit(limit=120, seconds=60)
def capture(**kwargs):
	settings = get_settings()
	token = frappe.get_request_header("X-AlphaX-Token")
	expected = settings.get_password("intake_token", raise_exception=False) if settings.intake_token else None
	if not expected or not token or not hmac.compare_digest(str(token).encode(), str(expected).encode()):
		return _unauthorised()
	payload = _payload(kwargs)
	try:
		res = intake.process(payload, channel=_resolve_channel(payload), create_as="Lead")
	except Exception:
		log_error("intake")
		frappe.local.response["http_status_code"] = 500
		return {"ok": False, "error": "intake_failed"}
	out = _answer(res)
	if out.get("ok") and res.get("status") == "Duplicate":
		out.update(ok=False, error="duplicate")  # the old answer for a repeated request
	return out


def _resolve_channel(payload):
	raw = (payload.get("channel") or payload.get("source") or "").strip().lower()
	if "whatsapp" in raw:
		return "WhatsApp"
	if "meta" in raw or "facebook" in raw or "instagram" in raw:
		return "Meta Ads"
	if "google" in raw:
		return "Google Ads"
	if "website" in raw or "web" in raw or not raw:
		return "Website"
	return "Other"
