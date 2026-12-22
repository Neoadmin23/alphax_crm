"""0.54: risk score, KPI maths, team booking, calendar parsing, reply watch. python -m unittest tests/test_sales_management.py"""
import importlib
import sys
import unittest
from datetime import date, datetime, time
from pathlib import Path
from unittest.mock import MagicMock, patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
from test_agent_features import _frappe  # noqa: E402


class Base(unittest.TestCase):
	MODS = ()

	@classmethod
	def setUpClass(cls):
		sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
		cls.frappe, utils, rl = _frappe()
		cls.patcher = patch.dict(sys.modules, {"frappe": cls.frappe, "frappe.utils": utils, "frappe.rate_limiter": rl,
			"frappe.utils.password": MagicMock(), "alphax_crm.crm.utils": MagicMock()})
		cls.patcher.start()
		cls.m = {}
		for name in cls.MODS:
			sys.modules.pop(name, None)
			cls.m[name.split(".")[-1]] = importlib.import_module(name)

	@classmethod
	def tearDownClass(cls):
		cls.patcher.stop()
		for name in cls.MODS:
			sys.modules.pop(name, None)


class RiskTest(Base):
	MODS = ("alphax_crm.crm.risk",)

	def test_healthy_deal_is_low(self):
		pts, level, why = self.m["risk"].score({"idle_days": 1, "stage_days": 2, "stage_sla_days": 5, "has_next": True})
		self.assertEqual((pts, level, why), (0, "Low", []))

	def test_neglected_deal_is_high_with_reasons(self):
		pts, level, why = self.m["risk"].score({"idle_days": 15, "stage_days": 12, "stage_sla_days": 5, "has_next": False,
			"quote_days_left": -4, "client_overdue": 1, "waiting_reply_hours": 9, "close_overdue_days": 3})
		self.assertEqual((pts, level), (100, "High"))
		text = " | ".join(why)
		for s in ("No activity for 15 days", "12 days in this stage (target 5)", "No next step booked", "Quotation expired 4 days ago",
				"Client is late on 1", "unanswered for 9", "closing date passed 3"):
			self.assertIn(s, text)

	def test_medium_band(self):
		pts, level, _ = self.m["risk"].score({"idle_days": 7, "has_next": False})
		self.assertEqual((pts, level), (35, "Medium"))


class KpiTest(Base):
	MODS = ("alphax_crm.crm.kpi",)

	def test_probabilities_override(self):
		p = self.m["kpi"].parse_probabilities("Quotation: 40\nContract Under Signing: 90%\nbad line\nX: abc\nLead: 150")
		self.assertEqual((p["Quotation"], p["Contract Under Signing"], p["Interested"], p["Lead"]), (40.0, 90.0, 10, 100.0))

	def test_categories(self):
		k = self.m["kpi"]
		self.assertEqual([k.category(s) for s in ("Contract Under Signing", "Quotation", "Interested")], ["Commit", "Best case", "Pipeline"])

	def test_month_target_precedence(self):
		k = self.m["kpi"]
		rows = [{"period": "Year", "target_value": 1200}, {"period": "Q2", "target_value": 600}, {"period": "May", "target_value": 500}]
		self.assertEqual(k.month_target(rows, 2027, 1)[0], 100)   # year / 12
		self.assertEqual(k.month_target(rows, 2027, 4)[0], 200)   # Q2 / 3
		self.assertEqual(k.month_target(rows, 2027, 5)[0], 500)   # month row wins
		self.assertEqual(k.month_target([], 2027, 5), (0.0, 0.0, 0.0))

	def test_months_between_shares(self):
		k = self.m["kpi"]
		m = k.months_between(date(2027, 1, 16), date(2027, 3, 31))
		self.assertEqual([(y, mo) for y, mo, _ in m], [(2027, 1), (2027, 2), (2027, 3)])
		self.assertAlmostEqual(m[0][2], 16 / 31)
		self.assertEqual((m[1][2], m[2][2]), (1.0, 1.0))

	def test_pct_median(self):
		k = self.m["kpi"]
		self.assertEqual((k.pct(50, 200), k.pct(1, 0)), (25.0, None))
		self.assertEqual((k.median([5, 1, 3]), k.median([4, 1, 3, 2]), k.median([])), (3, 2.5, None))

	def test_period_bounds(self):
		k = self.m["kpi"]
		self.assertEqual(k.period_bounds("quarter", date(2027, 5, 20)), (date(2027, 4, 1), date(2027, 5, 20)))
		self.assertEqual(k.period_bounds("last_month", date(2027, 1, 10)), (date(2026, 12, 1), date(2026, 12, 31)))
		self.assertEqual(k.quarter_end(date(2027, 11, 2)), date(2027, 12, 31))


class TeamBookingTest(Base):
	MODS = ("alphax_crm.crm.booking",)

	def test_combine_any_vs_all(self):
		b = self.m["booking"]
		t9, t10, t11 = (datetime(2026, 12, 14, h) for h in (9, 10, 11))
		per = {"a": {"2026-12-14": [t9, t10]}, "b": {"2026-12-14": [t10, t11]}, "c": {}}
		self.assertEqual(b.combine(per, b.TEAM_ANY), {"2026-12-14": [t9, t10, t11]})
		self.assertEqual(b.combine({k: v for k, v in per.items() if k != "c"}, b.TEAM_ALL), {"2026-12-14": [t10]})
		self.assertEqual(b.combine(per, b.TEAM_ALL), {})  # c has no time that day


class CalendarTest(Base):
	MODS = ("alphax_crm.crm.calendar_busy",)

	def test_parse_and_convert(self):
		c = self.m["calendar_busy"]
		self.assertEqual(c.parse_utc("2026-12-14T07:00:00Z"), datetime(2026, 12, 14, 7))
		self.assertEqual(c.parse_utc("2026-12-14T10:00:00+03:00"), datetime(2026, 12, 14, 7))
		self.assertEqual(c.parse_utc("2026-12-14T07:30:00.0000000"), datetime(2026, 12, 14, 7, 30))
		items = [{"status": "busy", "start": {"dateTime": "2026-12-14T07:00:00.0000000"}, "end": {"dateTime": "2026-12-14T08:00:00.0000000"}},
			{"status": "free", "start": {"dateTime": "2026-12-14T09:00:00"}, "end": {"dateTime": "2026-12-14T10:00:00"}},
			{"status": "oof", "start": {"dateTime": "2026-12-15T00:00:00"}, "end": {"dateTime": "2026-12-16T00:00:00"}}]
		self.assertEqual(len(c.graph_items_to_blocks(items)), 2)
		self.assertEqual(c.google_busy_to_blocks([{"start": "2026-12-14T07:00:00Z", "end": "2026-12-14T07:30:00Z"}, {"bad": 1}]),
			[(datetime(2026, 12, 14, 7), datetime(2026, 12, 14, 7, 30))])


class ReplyWatchTest(Base):
	MODS = ("alphax_crm.crm.reply_watch",)

	def test_sender_rules(self):
		r = self.m["reply_watch"]
		self.assertEqual(r._email_of("Fahad <Fahad@Client.sa>"), "fahad@client.sa")
		for s in ("noreply@x.com", "no-reply@bank.sa", "mailer-daemon@googlemail.com", "notifications@github.com"):
			self.assertTrue(r.AUTOMATED.search(s), s)
		self.assertFalse(r.AUTOMATED.search("fahad@client.sa"))


class VisionTest(unittest.TestCase):
	def test_mime_sniff(self):
		src = (Path(__file__).resolve().parents[1] / "alphax_crm/ai/engine.py").read_text()
		ns = {}
		exec(src[src.index("def _mime"):src.index("def _post")], ns)
		self.assertEqual((ns["_mime"]("iVBORw0KGgo"), ns["_mime"]("/9j/4AAQ"), ns["_mime"]("UklGRhIAAABXRUJQ")),
			("image/png", "image/jpeg", "image/webp"))


if __name__ == "__main__":
	unittest.main()
