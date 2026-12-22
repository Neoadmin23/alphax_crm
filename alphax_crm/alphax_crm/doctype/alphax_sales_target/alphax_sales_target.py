import frappe
from frappe import _
from frappe.model.document import Document


class AlphaXSalesTarget(Document):
	def validate(self):
		if not self.year or self.year < 2000 or self.year > 2100:
			frappe.throw(_("Enter the year, e.g. 2027."))
		seen = set()
		for r in self.rows or []:
			key = (r.salesperson or "", r.period)
			if key in seen:
				frappe.throw(_("Row {0}: {1} already has a {2} target in this document.").format(
					r.idx, r.salesperson or _("The team"), r.period))
			seen.add(key)
		if not self.currency:
			from alphax_crm.crm.kpi import company_currency

			self.currency = company_currency()
