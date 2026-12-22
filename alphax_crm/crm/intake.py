"""Lead intake engine (0.53): every inbound lead goes through here.

Used by the intake API (web forms, ads, card-scanner apps, Zapier/Make), booking pages and Quick Capture.

* Recognises returning people. Email (case-insensitive) or mobile (Saudi numbers in any format, others by
  their last 9 digits) finds an existing Lead first, then a PreLead. A match is merged, never duplicated.
* Respects staff edits. A merge only fills fields that are empty; the new message goes on the timeline and
  the owner is told a known contact came back.
* Safe to retry. The same request_id from the same source returns the first result, nothing new is created.
* All or nothing. The record, its files and its log are written together; a failure leaves no half record.
* Readable log. Every request, accepted or refused, is in AlphaX Lead Initiation with the reason in plain words.
"""

from __future__ import annotations

import base64
import json
import re

import frappe
from frappe import _
from frappe.utils import cint, escape_html, now_datetime, strip_html

from alphax_crm.crm.utils import get_settings, log_error

SOURCE = "AlphaX Intake Source"
LOG = "AlphaX Lead Initiation"
PRELEAD = "AlphaX PreLead"
MAX_FILES, MAX_FILE_MB = 5, 5

KEYS = {
	"full_name": ("full_name", "name", "lead_name", "prospect_name", "contact_name"),
	"first_name": ("first_name", "firstname", "given_name"),
	"last_name": ("last_name", "lastname", "family_name", "surname"),
	"company": ("company", "company_name", "organization", "organisation", "business"),
	"job_title": ("job_title", "designation", "title", "position"),
	"website": ("website", "url", "web"),
	"city": ("city", "town"),
	"country": ("country",),
	"notes": ("notes", "message", "comments", "enquiry", "inquiry", "description"),
	"source": ("source", "lead_source"),
	"campaign": ("campaign", "campaign_name", "utm_campaign"),
}
EMAIL_KEYS = ("email", "email_id", "emails", "email_address", "work_email")
PHONE_KEYS = ("mobile", "mobile_no", "mobiles", "phone", "phones", "phone_number", "whatsapp", "whatsapp_no", "tel")


# ============================================================================ pure helpers
def _as_list(v):
	if v is None or v == "":
		return []
	if isinstance(v, (list, tuple)):
		return [x for x in v if x not in (None, "")]
	return [x.strip() for x in re.split(r"[;,\n]", str(v)) if x.strip()]


def norm_email(v) -> str:
	v = str(v or "").strip().lower()
	return v if re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", v) else ""


def norm_phone(v) -> str:
	"""Stored form: +9665XXXXXXXX for Saudi mobiles, else digits with a leading + kept."""
	raw = str(v or "").strip()
	digits = re.sub(r"\D", "", raw)
	if not digits:
		return ""
	d = digits[2:] if digits.startswith("00") else digits
	k = d[3:] if d.startswith("966") else d
	k = k[1:] if k.startswith("0") else k
	if re.match(r"^5\d{8}$", k):
		return "+966" + k
	if len(digits) < 7:
		return ""
	return ("+" + d) if (raw.startswith("+") or digits.startswith("00")) else digits


def phone_key(v) -> str:
	"""Match key: last 9 digits (a Saudi mobile without 0/966; good enough for most countries)."""
	d = re.sub(r"\D", "", str(v or ""))
	return d[-9:] if len(d) >= 7 else ""


def normalise(payload: dict) -> dict:
	"""Inbound payload (any common key names) -> one clean shape."""
	p = {str(k).strip().lower(): v for k, v in (payload or {}).items()}
	out = {}
	for key, names in KEYS.items():
		for n in names:
			if p.get(n) not in (None, ""):
				out[key] = re.sub(r"\s+", " ", strip_html(str(p[n]))).strip()[:140 if key != "notes" else 4000]
				break
	if not out.get("full_name"):
		out["full_name"] = " ".join(x for x in (out.get("first_name"), out.get("last_name")) if x).strip()
	emails, phones = [], []
	for n in EMAIL_KEYS:
		for e in _as_list(p.get(n)):
			e = norm_email(e)
			if e and e not in emails:
				emails.append(e)
	for n in PHONE_KEYS:
		for ph in _as_list(p.get(n)):
			ph = norm_phone(ph)
			if ph and ph not in phones:
				phones.append(ph)
	out["emails"], out["phones"] = emails, phones
	if not out.get("full_name"):
		out["full_name"] = (emails[0].split("@")[0].replace(".", " ").title() if emails else "") or out.get("company") or ""
	out["request_id"] = str(p.get("request_id") or p.get("id") or "").strip()[:140]
	out["consent"] = 1 if str(p.get("consent", "")).lower() in ("1", "true", "yes", "on") else 0
	out["lawful_basis"] = str(p.get("lawful_basis") or "").strip()[:60]
	out["attachments"] = p.get("attachments") if isinstance(p.get("attachments"), list) else []
	return out


def refusal(data) -> str | None:
	"""Plain-words reason this payload cannot become a lead, or None."""
	if not data.get("full_name") and not data.get("company"):
		return _("No name or company was sent.")
	if not data.get("emails") and not data.get("phones"):
		return _("No email or phone number was sent, so nobody could follow it up.")
	return None


# ============================================================================ matching
def find_match(data):
	"""(doctype, name) of the existing record this person already has, Lead first."""
	lead_fields = ("email_id", "mobile_no", "phone", "whatsapp_no")
	meta = frappe.get_meta("Lead")
	for e in data.get("emails") or []:
		hit = frappe.db.get_value("Lead", {"email_id": e}, "name")
		if hit:
			return "Lead", hit
	for ph in data.get("phones") or []:
		key = phone_key(ph)
		if not key:
			continue
		for f in lead_fields:
			if f == "email_id" or not meta.has_field(f):
				continue
			hit = frappe.db.get_value("Lead", {f: ["like", f"%{key}"]}, "name")
			if hit:
				return "Lead", hit
	if not frappe.db.exists("DocType", PRELEAD):
		return None
	for e in data.get("emails") or []:
		row = frappe.db.get_value(PRELEAD, {"email_id": e}, ["name", "lead"], as_dict=True)
		if row:
			return ("Lead", row.lead) if row.lead and frappe.db.exists("Lead", row.lead) else (PRELEAD, row.name)
	for ph in data.get("phones") or []:
		key = phone_key(ph)
		for f in ("mobile_no", "phone"):
			row = key and frappe.db.get_value(PRELEAD, {f: ["like", f"%{key}"]}, ["name", "lead"], as_dict=True)
			if row:
				return ("Lead", row.lead) if row.lead and frappe.db.exists("Lead", row.lead) else (PRELEAD, row.name)
	return None


# ============================================================================ sources + assignment
def get_source(key):
	key = (key or "").strip()
	if not key:
		return None
	name = frappe.db.get_value(SOURCE, {"api_key": key, "enabled": 1}, "name")
	return frappe.get_doc(SOURCE, name) if name else None


def booking_source(page):
	name = frappe.db.get_value(SOURCE, {"channel": "Booking Page", "enabled": 1}, "name")
	return frappe.get_doc(SOURCE, name) if name else None


def pick_owner(source=None, owner=None):
	if owner:
		return owner
	if source:
		users = [u.strip() for u in (source.get("assign_to") or "").split("\n") if u.strip()]
		users = [u for u in users if frappe.db.get_value("User", u, "enabled")]
		if users:
			i = (cint(source.get("last_assigned")) + 1) % len(users)
			frappe.db.set_value(SOURCE, source.name, "last_assigned", i, update_modified=False)
			return users[i]
		if source.get("default_owner"):
			return source.default_owner
	return get_settings().get("intake_default_owner") or None


# ============================================================================ write
def _link_or_none(doctype, value):
	return value if value and frappe.db.exists(doctype, value) else None


def _source_label(source, data):
	return (source.get("lead_source") if source else None) or data.get("source") or get_settings().get("default_source")


def _create(data, source, owner, create_as):
	if create_as == PRELEAD and frappe.db.exists("DocType", PRELEAD):
		meta = frappe.get_meta(PRELEAD)
		doc = frappe.new_doc(PRELEAD)
		doc.prospect_name = data.get("full_name") or data.get("company")
		doc.company_name = data.get("company")
		doc.email_id = (data.get("emails") or [None])[0]
		phones = data.get("phones") or []
		doc.mobile_no = phones[0] if phones else None
		doc.phone = phones[1] if len(phones) > 1 else None
		doc.website = data.get("website")
		src = _source_label(source, data)
		opt = meta.get_field("source").options if meta.has_field("source") else None
		doc.source = _link_or_none(opt, src) if opt else None
		doc.city = _link_or_none(meta.get_field("city").options, data.get("city")) if meta.has_field("city") else None
		doc.job_title = _link_or_none(meta.get_field("job_title").options, data.get("job_title")) if meta.has_field("job_title") else None
		doc.follow_up_notes = data.get("notes")
		if owner:
			doc.prospect_owner = owner
	else:
		meta = frappe.get_meta("Lead")
		doc = frappe.new_doc("Lead")
		doc.lead_name = data.get("full_name") or data.get("company")
		doc.first_name = data.get("first_name") or None
		doc.last_name = data.get("last_name") or None
		doc.company_name = data.get("company")
		doc.email_id = (data.get("emails") or [None])[0]
		phones = data.get("phones") or []
		doc.mobile_no = phones[0] if phones else None
		doc.phone = phones[1] if len(phones) > 1 else None
		doc.website = data.get("website")
		doc.job_title = data.get("job_title")
		src = _source_label(source, data)
		opt = meta.get_field("source").options if meta.has_field("source") else None
		doc.source = _link_or_none(opt, src) if opt else None
		if meta.has_field("campaign_name") and (source and source.get("campaign") or data.get("campaign")):
			doc.campaign_name = _link_or_none("Campaign", (source.get("campaign") if source else None) or data.get("campaign"))
		if owner:
			doc.lead_owner = owner
		if data.get("consent") and meta.has_field("alphax_consent_given"):
			doc.alphax_consent_given = 1
			doc.alphax_consent_datetime = now_datetime()
			if meta.has_field("alphax_consent_source"):
				doc.alphax_consent_source = (source.source_name if source else None) or data.get("source") or "Web Intake"
		if meta.has_field("alphax_lawful_basis"):
			doc.alphax_lawful_basis = data.get("lawful_basis") or "Consent"
		if data.get("notes") and meta.has_field("alphax_inbound_message"):
			doc.alphax_inbound_message = data["notes"]
		doc.flags.ignore_mandatory = True  # site-specific mandatory fields are completed during approval
		doc.flags.alphax_skip_dq = True
	doc.flags.ignore_permissions = True
	doc.insert(ignore_permissions=True)
	return doc


EMPTY_FILL = {
	"Lead": {"company_name": "company", "website": "website", "job_title": "job_title"},
	PRELEAD: {"company_name": "company", "website": "website"},
}


def _merge(ref, data, source):
	"""Fill only empty fields; never overwrite what staff typed. Returns the list of fields filled."""
	doctype, name = ref
	doc = frappe.get_doc(doctype, name)
	filled = []
	for field, key in EMPTY_FILL.get(doctype, {}).items():
		if doc.meta.has_field(field) and not doc.get(field) and data.get(key):
			doc.set(field, data[key])
			filled.append(field)
	email_f, phone_fs = "email_id", ["mobile_no", "phone"]
	if not doc.get(email_f) and data.get("emails"):
		doc.set(email_f, data["emails"][0])
		filled.append(email_f)
	known = {phone_key(doc.get(f)) for f in phone_fs if doc.get(f)}
	for ph in data.get("phones") or []:
		if phone_key(ph) in known:
			continue
		slot = next((f for f in phone_fs if doc.meta.has_field(f) and not doc.get(f)), None)
		if not slot:
			break
		doc.set(slot, ph)
		known.add(phone_key(ph))
		filled.append(slot)
	if filled:
		doc.flags.ignore_permissions = True
		doc.flags.ignore_mandatory = True
		doc.flags.alphax_skip_dq = True
		doc.save(ignore_permissions=True)
	return doc, filled


def _comment(ref, text):
	frappe.get_doc({"doctype": "Comment", "comment_type": "Comment", "reference_doctype": ref[0], "reference_name": ref[1],
		"content": text}).insert(ignore_permissions=True)


def _owner_of(ref):
	if ref[0] == "Lead":
		return frappe.db.get_value("Lead", ref[1], "lead_owner") or frappe.db.get_value("Lead", ref[1], "owner")
	if ref[0] == PRELEAD:
		return frappe.db.get_value(PRELEAD, ref[1], "prospect_owner") or frappe.db.get_value(PRELEAD, ref[1], "owner")
	return None


def _notify(user, ref, subject):
	if not user or user in ("Guest", "Administrator"):
		return
	try:
		frappe.get_doc({"doctype": "Notification Log", "for_user": user, "type": "Alert", "document_type": ref[0],
			"document_name": ref[1], "subject": subject}).insert(ignore_permissions=True)
	except Exception:
		log_error("intake notify")


def _attach(ref, files):
	saved = 0
	for f in (files or [])[:MAX_FILES]:
		try:
			name = re.sub(r"[^\w.\- ]", "_", str(f.get("filename") or "attachment"))[:120]
			content = base64.b64decode(str(f.get("content_base64") or f.get("content") or ""), validate=False)
			if not content or len(content) > MAX_FILE_MB * 1024 * 1024:
				continue
			frappe.get_doc({"doctype": "File", "file_name": name, "attached_to_doctype": ref[0], "attached_to_name": ref[1],
				"is_private": 1, "content": content}).insert(ignore_permissions=True)
			saved += 1
		except Exception:
			log_error("intake attachment")
	return saved


def _log(status, data, raw, channel, source=None, ref=None, reason=None, error=None):
	try:
		meta = frappe.get_meta(LOG)
		row = {"doctype": LOG, "channel": channel if channel in (meta.get_field("channel").options or "").split("\n") else "Other",
			"status": status, "contact_identifier": ((data.get("emails") or []) + (data.get("phones") or []) + [""])[0],
			"consent_given": data.get("consent") or 0, "error": error, "received_at": now_datetime(),
			"raw_payload": json.dumps(_redact(raw), default=str)[:100000]}
		extra = {"intake_source": source.name if source else None, "request_id": data.get("request_id") or None,
			"outcome": reason, "reference_doctype": ref[0] if ref else None, "reference_name": ref[1] if ref else None,
			"lead": ref[1] if ref and ref[0] == "Lead" else None}
		row.update({k: v for k, v in extra.items() if meta.has_field(k)})
		doc = frappe.get_doc(row)
		doc.flags.ignore_permissions = True
		doc.insert(ignore_permissions=True)
		return doc.name
	except Exception:
		log_error("intake log")


def _redact(raw):
	"""Keep the payload readable in the log without storing file contents or secrets."""
	if not isinstance(raw, dict):
		return raw
	out = {}
	for k, v in raw.items():
		lk = str(k).lower()
		if lk in ("attachments",) and isinstance(v, list):
			out[k] = [{"filename": (x or {}).get("filename"), "bytes": len(str((x or {}).get("content_base64") or ""))} for x in v]
		elif any(s in lk for s in ("secret", "token", "password", "key")):
			out[k] = "***"
		else:
			out[k] = v
	return out


def _seen(source, request_id):
	if not request_id or not frappe.get_meta(LOG).has_field("request_id"):
		return None
	filters = {"request_id": request_id, "status": ["in", ["Success", "Updated"]]}
	if source and frappe.get_meta(LOG).has_field("intake_source"):
		filters["intake_source"] = source.name
	row = frappe.db.get_value(LOG, filters, ["reference_doctype", "reference_name", "lead"], as_dict=True)
	if not row:
		return None
	if row.get("reference_doctype") and row.get("reference_name"):
		return row.reference_doctype, row.reference_name
	return ("Lead", row.lead) if row.get("lead") else None


def process(payload: dict, *, source=None, channel="API", owner=None, create_as=None) -> dict:
	"""Turn one inbound payload into a Lead / PreLead (or merge into the existing one)."""
	settings = get_settings()
	data = normalise(payload)
	seen = _seen(source, data["request_id"])
	if seen and frappe.db.exists(*seen):
		_log("Duplicate", data, payload, channel, source, seen, _("Same request_id received before; nothing new created."))
		return {"status": "Duplicate", "reference": seen, "reason": "already received"}
	why = refusal(data)
	if why:
		_log("Refused", data, payload, channel, source, reason=why)
		return {"status": "Refused", "reason": why}
	frappe.db.savepoint("alphax_intake")
	try:
		ref = find_match(data) if cint(settings.get("intake_merge_duplicates", 1)) else None
		label = (source.source_name if source else channel)
		if ref:
			doc, filled = _merge(ref, data, source)
			note = escape_html(data.get("notes") or "")
			_comment(ref, _("New enquiry via {0}.").format(escape_html(label)) + (f"<br>{note}" if note else "")
				+ (("<br>" + _("Filled in: {0}").format(", ".join(filled))) if filled else ""))
			files = _attach(ref, data.get("attachments"))
			_notify(_owner_of(ref), ref, _("Returning contact: {0} got in touch again via {1}").format(
				escape_html(data.get("full_name") or ""), escape_html(label)))
			status, reason = "Updated", _("Matched an existing {0}; filled {1} empty field(s); {2} file(s).").format(
				_(ref[0]), len(filled), files)
		else:
			create_as = create_as or (source.get("create_as") if source else None) or settings.get("intake_create_as") or PRELEAD
			who = pick_owner(source, owner)
			doc = _create(data, source, who, create_as)
			ref = (doc.doctype, doc.name)
			if data.get("notes"):
				_comment(ref, _("Enquiry via {0}:").format(escape_html(label)) + "<br>" + escape_html(data["notes"]))
			files = _attach(ref, data.get("attachments"))
			if who and (not source or cint(source.get("notify_owner", 1))):
				_notify(who, ref, _("New lead for you via {0}: {1}").format(escape_html(label), escape_html(data.get("full_name") or "")))
			status, reason = "Success", _("Created {0}; {1} file(s).").format(_(ref[0]), files)
	except Exception:
		frappe.db.rollback(save_point="alphax_intake")
		log_error("lead intake")
		_log("Failed", data, payload, channel, source, reason=_("Could not save; see Error Log."), error=frappe.get_traceback()[-4000:])
		return {"status": "Failed", "reason": "could not save"}
	if source:
		frappe.db.sql(f"update `tab{SOURCE}` set received_count = ifnull(received_count, 0) + 1 where name = %s", source.name)
	log = _log(status, data, payload, channel, source, ref, reason)
	return {"status": status, "reference": ref, "reason": reason, "log": log}


# ============================================================================ Quick Capture (desk)
URL_RE = re.compile(r"(https?://[^\s,;]+|www\.[^\s,;]+)", re.I)
EMAIL_RE = re.compile(r"[\w.+\-]+@[\w\-]+(\.[\w\-]+)+")
PHONE_RE = re.compile(r"(\+?\d[\d\s\-().]{7,}\d)")


def parse_text(text) -> dict:
	"""Rule-based read of pasted text (email signature, card text, WhatsApp message)."""
	text = str(text or "")
	lines = [x.strip() for x in text.splitlines() if x.strip()]
	emails = [m.group(0).lower() for m in EMAIL_RE.finditer(text)]
	phones = [norm_phone(m.group(0)) for m in PHONE_RE.finditer(text)]
	urls = [u for u in URL_RE.findall(text) if "@" not in u]
	plain = [x for x in lines if not EMAIL_RE.search(x) and not PHONE_RE.search(x) and not URL_RE.search(x)]
	return {"full_name": plain[0][:140] if plain else "", "job_title": plain[1][:140] if len(plain) > 1 else "",
		"company": plain[2][:140] if len(plain) > 2 else "", "email": emails[0] if emails else "",
		"mobile": next((p for p in phones if p), ""), "website": urls[0] if urls else "", "notes": ""}


@frappe.whitelist()
def quick_extract(text):
	"""Pasted text -> lead fields (AI when available, rules otherwise)."""
	if not frappe.has_permission("Lead", "create") and not frappe.has_permission(PRELEAD, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	text = str(text or "")[:6000]
	base = parse_text(text)
	from alphax_crm.ai import engine

	if engine.is_enabled():
		try:
			ai = engine.complete_json(
				"You read contact details from pasted text (business card, email signature, chat message). "
				"Return JSON with keys full_name, job_title, company, email, mobile, website, city, notes. "
				"Use empty strings when unknown. notes = what the person wants, in one sentence. Never invent data.",
				text, feature="quick_capture")
			if isinstance(ai, dict):
				for k in ("full_name", "job_title", "company", "email", "mobile", "website", "city", "notes"):
					if str(ai.get(k) or "").strip():
						base[k] = str(ai[k]).strip()[:4000 if k == "notes" else 140]
				base["mobile"] = norm_phone(base.get("mobile")) or base.get("mobile")
				base["email"] = norm_email(base.get("email")) or base.get("email")
				base["by_ai"] = 1
		except Exception:
			log_error("quick capture ai")
	data = normalise({"full_name": base.get("full_name"), "email": base.get("email"), "mobile": base.get("mobile")})
	match = find_match(data)
	if match:
		base["match"] = {"doctype": match[0], "name": match[1]}
	return base


CARD_SYSTEM = (
	"You read a photo of a business card (front or back; English and/or Arabic). Return JSON with keys full_name, "
	"job_title, company, email, mobile, phone, website, city, notes. Prefer the English spelling when both are printed and "
	"put the Arabic name in notes. Use empty strings when a value is not printed. Never invent data."
)


def _image_b64(file_url):
	import base64 as _b64

	name = frappe.db.get_value("File", {"file_url": file_url}, "name")
	if not name:
		frappe.throw(_("Upload the photo first."))
	f = frappe.get_doc("File", name)
	if f.owner != frappe.session.user and not frappe.has_permission("File", "read", f):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	content = f.get_content()
	if isinstance(content, str):
		content = content.encode()
	if not content or len(content) > 8 * 1024 * 1024:
		frappe.throw(_("The photo must be under 8 MB."))
	if not (content[:3] == b"\xff\xd8\xff" or content[:8] == b"\x89PNG\r\n\x1a\n" or content[8:12] == b"WEBP"):
		frappe.throw(_("Use a JPG, PNG or WEBP photo."))
	return _b64.b64encode(content).decode()


@frappe.whitelist(methods=["POST"])
def quick_extract_image(file_url):
	"""Business-card photo -> lead fields (AlphaX AI with a vision model)."""
	if not frappe.has_permission("Lead", "create") and not frappe.has_permission(PRELEAD, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	from alphax_crm.ai import engine

	if not engine.is_enabled():
		frappe.throw(_("Reading card photos needs AlphaX AI (AlphaX CRM Settings, tab 7) with a model that accepts images."))
	img = _image_b64(file_url)
	try:
		ai = engine.complete_json(CARD_SYSTEM, "Read this business card.", feature="card_scan", images=[img])
	except Exception as e:
		frappe.throw(_("The AI model could not read the photo ({0}). Set a vision model in AlphaX CRM Settings.").format(
			escape_html(str(e)[:200])))
	ai = ai if isinstance(ai, dict) else {}
	out = {k: str(ai.get(k) or "").strip()[:4000 if k == "notes" else 140] for k in
		("full_name", "job_title", "company", "email", "mobile", "website", "city", "notes")}
	if not out["mobile"] and ai.get("phone"):
		out["mobile"] = str(ai["phone"])[:40]
	out["mobile"] = norm_phone(out["mobile"]) or out["mobile"]
	out["email"] = norm_email(out["email"]) or out["email"]
	out["file_url"], out["by_ai"] = file_url, 1
	match = find_match(normalise({"full_name": out["full_name"], "email": out["email"], "mobile": out["mobile"]}))
	if match:
		out["match"] = {"doctype": match[0], "name": match[1]}
	return out


def _attach_existing(ref, file_url):
	"""Attach the uploaded card photo to the record (once)."""
	try:
		name = frappe.db.get_value("File", {"file_url": file_url, "owner": frappe.session.user}, "name")
		if not name:
			return
		f = frappe.get_doc("File", name)
		if not f.attached_to_name:
			f.attached_to_doctype, f.attached_to_name, f.is_private = ref[0], ref[1], 1
			f.save(ignore_permissions=True)
		elif (f.attached_to_doctype, f.attached_to_name) != tuple(ref):
			frappe.get_doc({"doctype": "File", "file_url": f.file_url, "file_name": f.file_name, "is_private": f.is_private,
				"attached_to_doctype": ref[0], "attached_to_name": ref[1]}).insert(ignore_permissions=True)
	except Exception:
		log_error("card photo attach")


@frappe.whitelist(methods=["POST"])
def quick_save(fields, create_as=None):
	fields = frappe._dict(frappe.parse_json(fields) or {})
	target = PRELEAD if (create_as or get_settings().get("intake_create_as") or PRELEAD) == PRELEAD else "Lead"
	if not frappe.has_permission(target, "create"):
		frappe.throw(_("Not permitted"), frappe.PermissionError)
	res = process(dict(fields), channel="Quick Capture", owner=frappe.session.user, create_as=target)
	if res.get("status") == "Refused":
		frappe.throw(res["reason"])
	if res.get("status") == "Failed":
		frappe.throw(_("Could not save. See Error Log."))
	ref = res.get("reference") or (None, None)
	if fields.get("file_url") and ref[0]:
		_attach_existing(ref, fields.file_url)
	return {"status": res["status"], "doctype": ref[0], "name": ref[1], "reason": res.get("reason")}


def purge_logs():
	"""Daily: intake logs older than intake_log_days (default 180)."""
	days = cint(get_settings().get("intake_log_days") or 180)
	if days > 0:
		frappe.db.delete(LOG, {"creation": ["<", frappe.utils.add_days(now_datetime(), -days)]})
