"""0.53: booking slots + tokens, intake normalisation, minutes, digest. python -m unittest tests/test_agent_features.py"""
import importlib
import sys
import unittest
from datetime import date, datetime, time, timedelta
from pathlib import Path
from unittest.mock import MagicMock, patch


def _frappe():
	f = MagicMock()
	f._ = lambda m: m
	f.whitelist.side_effect = lambda **kw: (lambda fn: fn)
	f._dict = dict
	utils = MagicMock()
	utils.cint.side_effect = lambda n: int(float(n or 0))
	utils.flt.side_effect = lambda n: float(n or 0)
	utils.escape_html.side_effect = lambda s: str(s).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
	utils.strip_html.side_effect = lambda s: __import__("re").sub(r"<[^>]+>", "", str(s or ""))
	utils.get_datetime.side_effect = lambda v: v if isinstance(v, datetime) else datetime.fromisoformat(str(v))
	utils.getdate.side_effect = lambda v=None: (v.date() if isinstance(v, datetime) else v) if v else date(2026, 12, 13)
	utils.format_date.side_effect = lambda v: str(v)
	utils.format_datetime.side_effect = lambda v, fmt=None: str(v)
	utils.add_days.side_effect = lambda d, n: d + timedelta(days=n)
	f.utils = utils
	rl = MagicMock()
	rl.rate_limit.side_effect = lambda **kw: (lambda fn: fn)
	return f, utils, rl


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


class BookingTest(Base):
	MODS = ("alphax_crm.crm.booking",)

	def test_slots_respect_hours_step_and_notice(self):
		b = self.m["booking"]
		d = date(2026, 12, 14)
		s = b.day_slots(d, [(time(9), time(12))], 30, step=30, earliest=datetime(2026, 12, 14, 10, 0))
		self.assertEqual([x.strftime("%H:%M") for x in s], ["10:00", "10:30", "11:00", "11:30"])

	def test_slots_keep_buffer_around_meetings(self):
		b = self.m["booking"]
		d = date(2026, 12, 14)
		busy = [(datetime(2026, 12, 14, 10, 0), datetime(2026, 12, 14, 11, 0))]
		s = b.day_slots(d, [(time(9), time(13))], 30, step=30, buffer=15, busy=busy)
		# 9:00 ok; 9:30-10:00 touches the 15 min gap -> out; 10:00..11:00 busy; 11:00 inside gap -> out; 11:30 ok
		self.assertEqual([x.strftime("%H:%M") for x in s], ["09:00", "11:30", "12:00", "12:30"])

	def test_daily_cap(self):
		b = self.m["booking"]
		self.assertEqual(b.day_slots(date(2026, 12, 14), [(time(9), time(17))], 30, already_booked=6, max_per_day=6), [])

	def test_windows_page_hours_then_fallback(self):
		b = self.m["booking"]
		sun = date(2026, 12, 13)  # Sunday
		cfg = {"hours": [("Sunday", time(9), time(12)), ("Sunday", time(13), time(16)), ("Monday", time(9), time(17))]}
		self.assertEqual(b.windows_for(cfg, sun), [(time(9), time(12)), (time(13), time(16))])
		self.assertEqual(b.windows_for(cfg, date(2026, 12, 18)), [])  # Friday: no hours
		fb = {"hours": [], "fallback": ({6, 0, 1, 2, 3}, time(8), time(17))}  # Sun-Thu
		self.assertEqual(b.windows_for(fb, sun), [(time(8), time(17))])
		self.assertEqual(b.windows_for(fb, date(2026, 12, 18)), [])

	def test_time_parsing_and_zones(self):
		b = self.m["booking"]
		self.assertEqual(b._as_time("09:30:00"), time(9, 30))
		self.assertEqual(b._as_time(timedelta(hours=17)), time(17, 0))
		self.assertEqual(b.iso_utc(datetime(2026, 12, 14, 10, 0), "Asia/Riyadh"), "2026-12-14T07:00:00Z")
		self.assertEqual(b.parse_iso("2026-12-14T07:00:00Z", "Asia/Riyadh"), datetime(2026, 12, 14, 10, 0))
		self.assertEqual(b.to_zone(datetime(2026, 12, 14, 10, 0), "Asia/Riyadh", "Asia/Kolkata"), datetime(2026, 12, 14, 12, 30))

	def test_reference_token_signed(self):
		b = self.m["booking"]
		key = b"k" * 32
		tok = b.sign_reference("Lead", "CRM-LEAD-2026-02508", key)
		self.assertEqual(b.read_reference(tok, key), ("Lead", "CRM-LEAD-2026-02508"))
		self.assertIsNone(b.read_reference(tok, b"other" * 8))
		body, mac = tok.split(".")
		forged = b._b64(b'["Lead","CRM-LEAD-2026-00001"]') + "." + mac
		self.assertIsNone(b.read_reference(forged, key))
		self.assertIsNone(b.read_reference(b.sign_reference("User", "Administrator", key), key))  # only CRM records
		self.assertIsNone(b.read_reference("garbage", key))


class IntakeTest(Base):
	MODS = ("alphax_crm.crm.intake",)

	def test_phone_forms(self):
		i = self.m["intake"]
		for v in ("0551234567", "+966 55 123 4567", "00966551234567", "966551234567", "55-123-4567"):
			self.assertEqual(i.norm_phone(v), "+966551234567", v)
		self.assertEqual(i.norm_phone("+91 98765 43210"), "+919876543210")
		self.assertEqual(i.norm_phone("123"), "")
		self.assertEqual(i.phone_key("0551234567"), i.phone_key("+966551234567"))

	def test_normalise_any_keys(self):
		i = self.m["intake"]
		d = i.normalise({"First_Name": "Fahad", "last_name": "Al-Otaibi", "Emails": "A@B.com; x@y.org", "phone": "0551234567",
			"whatsapp": "+966551234567", "organization": "Al Madina", "message": "<b>Need</b> accounting", "request_id": 42,
			"consent": "yes"})
		self.assertEqual(d["full_name"], "Fahad Al-Otaibi")
		self.assertEqual(d["emails"], ["a@b.com", "x@y.org"])
		self.assertEqual(d["phones"], ["+966551234567"])  # same number twice -> once
		self.assertEqual(d["company"], "Al Madina")
		self.assertEqual(d["notes"], "Need accounting")
		self.assertEqual((d["request_id"], d["consent"]), ("42", 1))

	def test_refusal_reasons(self):
		i = self.m["intake"]
		self.assertIn("No email or phone", i.refusal(i.normalise({"name": "X"})))
		self.assertIn("No name or company", i.refusal({"full_name": "", "company": "", "emails": ["a@b.co"], "phones": []}))
		self.assertIsNone(i.refusal(i.normalise({"email": "a@b.co"})))  # name taken from the email

	def test_redact_secrets_and_files(self):
		i = self.m["intake"]
		r = i._redact({"api_key": "s", "attachments": [{"filename": "a.jpg", "content_base64": "AAAA"}], "name": "x"})
		self.assertEqual(r["api_key"], "***")
		self.assertEqual(r["attachments"], [{"filename": "a.jpg", "bytes": 4}])
		self.assertEqual(r["name"], "x")

	def test_parse_signature(self):
		i = self.m["intake"]
		p = i.parse_text("Fahad Al-Otaibi\nFinance Manager\nAl Madina Trading\nM: 055 123 4567\nfahad@almadina.sa\nwww.almadina.sa")
		self.assertEqual((p["full_name"], p["job_title"], p["company"]), ("Fahad Al-Otaibi", "Finance Manager", "Al Madina Trading"))
		self.assertEqual((p["email"], p["mobile"], p["website"]), ("fahad@almadina.sa", "+966551234567", "www.almadina.sa"))


class Row(dict):
	__getattr__ = dict.get

	def __setattr__(self, k, v):
		self[k] = v


class MinutesTest(Base):
	MODS = ("alphax_crm.crm.minutes",)

	def test_validate_totals_and_owner(self):
		mn = self.m["minutes"]
		self.frappe.session.user = "me@x.com"
		doc = Row(organizer="org@x.com", minutes="<p>ok</p>", minutes_by=None,
			expenses=[Row(amount=100), Row(amount="50.5")], actions=[Row(action="Send proposal"), Row(action="Share CR copy", side="Client")])
		doc.get = lambda k, d=None: dict.get(doc, k, d)
		mn.validate(doc)
		self.assertEqual(doc.total_expense, 150.5)
		self.assertEqual((doc.actions[0].side, doc.actions[0].owner_user, doc.actions[0].status), ("Us", "org@x.com", "Open"))
		self.assertIsNone(doc.actions[1].owner_user)
		self.assertEqual(doc.minutes_by, "me@x.com")

	def test_html_escapes_and_skips_dropped(self):
		mn = self.m["minutes"]
		self.frappe.db.get_value.return_value = "Sara"
		doc = Row(subject="Demo <x>", time_zone="Asia/Riyadh", actual_start=None, start_datetime="2026-12-14 10:00:00",
			minutes="<p>Talked</p>", decisions="Go with plan B\n", attendees=[Row(full_name="Fahad", attendee_type="External")],
			actions=[Row(action="<script>", side="Us", owner_user="s@x.com", status="Open", due_date=None),
				Row(action="old", side="Client", status="Dropped")])
		doc.get = lambda k, d=None: dict.get(doc, k, d)
		html = mn.minutes_html(doc)
		self.assertIn("Demo &lt;x&gt;", html)
		self.assertIn("&lt;script&gt;", html)
		self.assertNotIn(">old<", html)
		self.assertIn("<li>Go with plan B</li>", html)


class DigestTest(Base):
	MODS = ("alphax_crm.crm.my_day",)

	def test_digest_lists_sections(self):
		md = self.m["my_day"]
		md.get_url = lambda p="": "https://site" + p
		plan = {"meetings": [{"start": datetime(2026, 12, 13, 10), "subject": "Demo", "title": "Talal Co"}],
			"missing_minutes": [], "tasks": [{"task": "Make first contact", "reference_doctype": "Lead", "reference_name": "L1",
				"title": "ACME", "overdue_days": 2}], "our_actions": [], "client_actions": [{"action": "Send CR", "title": "ACME"}],
			"new_leads": []}
		html = md.digest_html(plan)
		for s in ("Meetings today", "10:00 Demo", "Make first contact", "2 days late", "Client promised", "Send CR", "/app/alphax-my-day"):
			self.assertIn(s, html)
		self.assertNotIn("Write minutes for", html)


if __name__ == "__main__":
	unittest.main()
