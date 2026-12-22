from frappe.model.document import Document

from alphax_crm.crm import booking


class AlphaXBookingPage(Document):
	def validate(self):
		booking.validate_page(self)
