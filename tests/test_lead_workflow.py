"""0.52.3 simplified Lead workflow: review() finds the real site's problems; the new one is clean."""
import importlib
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

SITE = {"transitions": [  # Lead Approval -CRM as exported from the live site (08-12-2026)
	("Draft", "Submit for Approval", "Pending Approval", "CRM Initiator", "doc.alphax_dq_score >= 95"),
	("Pending Approval", "Approve", "Approved", "Sales Manager", ""),
	("Pending Approval", "Return for Correction", "Returned for Correction", "Sales Manager", ""),
	("Returned for Correction", "Resubmit for Approval", "Pending Approval", "CRM Initiator", "doc.alphax_dq_score >= 95"),
	("Approved", "Reopen for Correction", "Returned for Correction", "CRM Initiator", ""),
	("Draft", "Approve", "Approved", "Sales Manager", ""),
	("Returned for Correction", "Approve", "Approved", "Sales Manager", ""),
	("Draft", "Direct Approval", "Pending Approval", "Sales User", ""),
	("Draft", "Request Cancellation", "Pending Cancellation", "CRM Initiator", ""),
	("Pending Approval", "Request Cancellation", "Pending Cancellation", "CRM Initiator", ""),
	("Returned for Correction", "Request Cancellation", "Pending Cancellation", "CRM Initiator", ""),
	("Approved", "Request Cancellation", "Pending Cancellation", "CRM Initiator", ""),
	("Pending Cancellation", "Confirm Cancellation", "Cancelled", "Sales Manager", ""),
	("Pending Cancellation", "Keep Lead", "Returned for Correction", "Sales Manager", ""),
	("Draft", "Direct Approval", "Approved", "Sales Manager", ""),
	("Draft", "Reopen for Correction", "Returned for Correction", "Sales Manager", ""),
	("Draft", "Confirm Cancellation", "Cancelled", "Sales Manager", ""),
]}


def wf(rows):
	o = MagicMock()
	o.transitions = [MagicMock(state=a, action=b, next_state=c, allowed=d, condition=e) for a, b, c, d, e in rows]
	return o


class LeadWorkflowTest(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
		f = MagicMock()
		f._ = lambda m: m
		f.whitelist.side_effect = lambda **kw: (lambda fn: fn)
		cls.mods = patch.dict(sys.modules, {"frappe": f})
		cls.mods.start()
		cls.lw = importlib.import_module("alphax_crm.setup.lead_workflow")

	@classmethod
	def tearDownClass(cls):
		cls.mods.stop()

	def test_site_workflow_problems_found(self):
		issues = " | ".join(self.lw.review(wf(SITE["transitions"])))
		self.assertIn('"Direct Approval" from Draft leads to different states', issues)
		self.assertIn("skips the data-quality check", issues)
		self.assertIn("a draft has nothing to reopen", issues)
		self.assertIn("appears 2 times", issues)  # Draft -> Approved for Sales Manager twice
		self.assertIn("17 transitions", issues)

	def test_simplified_is_clean_and_complete(self):
		d = self.lw.definition()
		self.assertEqual(self.lw.review(wf([(t["state"], t["action"], t["next_state"], t["allowed"], t["condition"])
			for t in d["transitions"]])), [])
		states = {s["state"] for s in d["states"]}
		self.assertEqual(len(states), 5)
		for t in d["transitions"]:
			self.assertIn(t["state"], states)
			self.assertIn(t["next_state"], states)
			if t["next_state"] in ("Pending Approval", "Approved") and t["state"] != "Pending Approval":
				self.assertIn("alphax_dq_score", t["condition"])
		reach = {"Draft"}
		for _ in range(5):
			reach |= {t["next_state"] for t in d["transitions"] if t["state"] in reach}
		self.assertEqual(reach, states)  # every state reachable from Draft
		json.dumps(d)


if __name__ == "__main__":
	unittest.main()
