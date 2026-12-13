import secrets

import frappe
from frappe import _
from frappe.model.document import Document
from frappe.utils import get_url


class AlphaXIntakeSource(Document):
	def before_insert(self):
		if not self.api_key:
			self.api_key = "axk_" + secrets.token_urlsafe(24)

	def validate(self):
		self.endpoint = get_url("/api/method/alphax_crm.api.lead_intake.submit")
		users = [u.strip() for u in (self.assign_to or "").split("\n") if u.strip()]
		for u in users:
			if not frappe.db.exists("User", u):
				frappe.throw(_("Assign To: {0} is not a user.").format(frappe.utils.escape_html(u)))
		if self.require_signature and not self.get_password("secret", raise_exception=False):
			frappe.throw(_("Set a Signing Secret, or untick Require Signature."))


@frappe.whitelist(methods=["POST"])
def new_key(name):
	frappe.only_for(("System Manager", "Sales Manager"))
	doc = frappe.get_doc("AlphaX Intake Source", name)
	doc.api_key = "axk_" + secrets.token_urlsafe(24)
	doc.save()
	return doc.api_key
