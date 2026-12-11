"""0.52.1: Lead Stage moves to Quotation when the quotation is submitted OR reaches an approval
workflow state that keeps it a draft. python -m unittest tests/test_quotation_stage.py"""
import importlib
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch


class Settings(dict):
	def get(self, k, d=None):
		return dict.get(self, k, d)


class Q(dict):
	def __init__(self, **kw):
		super().__init__(**kw)
		self.name = kw.get("name", "Q1")
		self.flags = {}

	def get(self, k, d=None):
		return dict.get(self, k, d)

	def __getattr__(self, k):
		try:
			return self[k]
		except KeyError:
			raise AttributeError(k)


class QuotationStageTest(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
		cls.frappe = MagicMock()
		cls.frappe._ = lambda m: m
		utils = MagicMock()
		utils.cint.side_effect = lambda n: int(n or 0)
		cls.frappe.utils = utils
		cls.auto, cls.uts = MagicMock(), MagicMock()
		cls.mods = patch.dict(sys.modules, {
			"frappe": cls.frappe, "frappe.utils": utils, "frappe.model": MagicMock(), "frappe.model.workflow": MagicMock(),
			"alphax_crm.crm.automation": cls.auto, "alphax_crm.crm.emails": MagicMock(), "alphax_crm.crm.utils": cls.uts,
		})
		cls.mods.start()
		sys.modules.pop("alphax_crm.crm.workflow", None)
		cls.wf = importlib.import_module("alphax_crm.crm.workflow")
		cls.wf.cint = lambda n: int(n or 0)
		cls.wf._ = lambda m: m

	@classmethod
	def tearDownClass(cls):
		cls.mods.stop()
		sys.modules.pop("alphax_crm.crm.workflow", None)

	def setUp(self):
		self.s = Settings(process_stage_quotation_trigger_states="Approved\nSent to Client")
		self.wf.get_settings = lambda: self.s
		self.moves = []
		self.wf.set_stage_system = lambda lead, stage, reason, ref=None, rule=None, **kw: self.moves.append((lead, stage, ref))
		self.wf.quotation_state_field = lambda: "workflow_state"
		self.frappe.db.exists.return_value = True
		self.frappe.db.get_value.return_value = "Qualified lead"
		self.frappe.db.set_value.reset_mock()
		self.auto.lead_for_quotation.side_effect = lambda q: q.get("party_name")

	def test_counts(self):
		c = self.wf.quotation_counts
		self.assertTrue(c(Q(docstatus=1, status="Open"), self.s, "workflow_state"))
		self.assertFalse(c(Q(docstatus=1, status="Lost"), self.s, "workflow_state"))
		self.assertTrue(c(Q(docstatus=0, workflow_state="Approved"), self.s, "workflow_state"))
		self.assertTrue(c(Q(docstatus=0, workflow_state="sent to client"), self.s, "workflow_state"))
		self.assertFalse(c(Q(docstatus=0, workflow_state="Pending Approval"), self.s, "workflow_state"))
		self.assertFalse(c(Q(docstatus=2, workflow_state="Approved"), self.s, "workflow_state"))
		self.assertFalse(c(Q(docstatus=0, workflow_state="Approved"), Settings(process_stage_quotation_trigger_states=""), "workflow_state"))
		self.assertTrue(c(Q(docstatus=0, workflow_state="Approved"), Settings(), "workflow_state"))  # default Approved

	def test_draft_approved_moves_lead(self):
		self.wf.quotation_on_update(Q(name="SAL-QTN-1", docstatus=0, workflow_state="Approved", quotation_to="Lead",
			party_name="CRM-LEAD-1"))
		self.assertEqual(self.moves, [("CRM-LEAD-1", "Quotation", ("Quotation", "SAL-QTN-1"))])
		self.frappe.db.set_value.assert_not_called()  # draft: nothing of core's to undo

	def test_pending_draft_does_not_move(self):
		self.wf.quotation_on_update(Q(docstatus=0, workflow_state="Pending Approval", party_name="CRM-LEAD-1"))
		self.assertEqual(self.moves, [])

	def test_later_stage_is_kept(self):
		self.frappe.db.get_value.return_value = "Postponed"
		self.wf.quotation_on_update(Q(docstatus=0, workflow_state="Approved", party_name="CRM-LEAD-1"))
		self.assertEqual(self.moves, [])

	def test_submit_still_moves(self):
		q = Q(name="SAL-QTN-2", docstatus=1, status="Open", party_name="CRM-LEAD-2")
		q.flags["alphax_lead_stage"] = "Interested"
		self.assertTrue(self.wf._wf03_move_lead(q, "CRM-LEAD-2", self.s))
		self.assertEqual(self.moves[0][:2], ("CRM-LEAD-2", "Quotation"))

	def test_reconcile(self):
		self.frappe.get_all.return_value = [
			Q(name="A", docstatus=0, status="Draft", workflow_state="Approved", party_name="L1"),
			Q(name="B", docstatus=0, status="Draft", workflow_state="Draft", party_name="L2"),
			Q(name="C", docstatus=1, status="Open", party_name="L3"),
		]
		self.frappe.get_meta.return_value.has_field.return_value = True
		stages = {"L1": "Qualified lead", "L3": "Won"}
		self.frappe.db.get_value.side_effect = lambda dt, n, f: stages.get(n)
		try:
			self.assertEqual(self.wf.reconcile_quotation_stages(), 1)
		finally:
			self.frappe.db.get_value.side_effect = None
		self.assertEqual(self.moves, [("L1", "Quotation", ("Quotation", "A"))])


if __name__ == "__main__":
	unittest.main()
