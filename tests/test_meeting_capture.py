"""Meeting capture (0.52): time conversion, transcripts, status rules, and reading Teams / Zoom responses.
No network. python -m unittest tests/test_meeting_capture.py"""
import importlib
import sys
import unittest
from datetime import datetime
from pathlib import Path
from unittest.mock import MagicMock, patch


class D(dict):
	__getattr__ = dict.get

	def __setattr__(self, k, v):
		self[k] = v


class Rec(D):
	"""A schedule document with child tables, enough for store()."""

	def __init__(self, **kw):
		base = dict(attendance=[], artifacts=[], transcript="", capture_status="", capture_note="")
		base.update(kw)
		super().__init__(**base)
		dict.__setitem__(self, "flags", D())
		dict.__setitem__(self, "saved", 0)

	def get(self, k, d=None):
		return dict.get(self, k, d)

	def set(self, k, v):
		self[k] = v

	def append(self, table, row):
		self[table].append(D(row))

	def save(self):
		dict.__setitem__(self, "saved", self.saved + 1)

	def db_set(self, k, v=None, update_modified=True):
		self.update(k if isinstance(k, dict) else {k: v})


class CaptureTest(unittest.TestCase):
	@classmethod
	def setUpClass(cls):
		sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
		f = MagicMock()
		f._ = lambda m, *a: m
		u = f.utils
		u.cint.side_effect = lambda v: int(v or 0)
		u.get_datetime.side_effect = lambda v: v if isinstance(v, datetime) else datetime.fromisoformat(str(v))
		u.now_datetime.return_value = datetime(2026, 11, 30, 12, 0)
		u.escape_html.side_effect = lambda s: s
		u.format_datetime.side_effect = lambda v, f=None: str(v)
		f.get_all.return_value = ["sara@irsaa.com"]
		cls.f = f
		sched = MagicMock()
		sched.system_tz.return_value = "Asia/Riyadh"
		mc = MagicMock()
		mc.GRAPH, mc.ZOOM = "https://graph", "https://zoom"

		class MeetingError(Exception):
			pass
		mc.MeetingError = MeetingError
		cls.mods = patch.dict(sys.modules, {"frappe": f, "frappe.utils": u, "alphax_crm.crm.schedule": sched,
			"alphax_crm.crm.meeting_connect": mc})
		cls.mods.start()
		import alphax_crm.crm as pkg

		pkg.schedule, pkg.meeting_connect = sched, mc
		cls.c = importlib.import_module("alphax_crm.crm.meeting_capture")
		cls.mc = mc

	@classmethod
	def tearDownClass(cls):
		cls.mods.stop()

	def setUp(self):
		self.f.get_doc.reset_mock()

	def test_platform_times_to_riyadh(self):
		self.assertEqual(self.c.to_local("2026-11-30T07:02:11.1234567Z"), datetime(2026, 11, 30, 10, 2, 11, 123456))
		self.assertEqual(self.c.to_local("2026-11-30T07:02:11+00:00"), datetime(2026, 11, 30, 10, 2, 11))
		self.assertIsNone(self.c.to_local("not a time"))
		self.assertIsNone(self.c.to_local(None))

	def test_vtt_to_text(self):
		vtt = "WEBVTT\n\n1\n00:00:01.000 --> 00:00:04.000\n<v Zaid Obeid>We need the quotation by Thursday.</v>\n\n" \
			"2\n00:00:04.000 --> 00:00:06.000\n<v Zaid Obeid>We need the quotation by Thursday.</v>\n\n" \
			"00:00:06.000 --> 00:00:09.000\nRaad: Agreed, Thursday."
		self.assertEqual(self.c.vtt_to_text(vtt), "Zaid Obeid: We need the quotation by Thursday.\nRaad: Agreed, Thursday.")

	def test_store_status_rules(self):
		start, end = datetime(2026, 11, 30, 10, 2), datetime(2026, 11, 30, 10, 47)
		with patch.object(self.c, "timeline_entry") as tl, patch.object(self.c, "update_outcome"):
			d = Rec(name="FUS-1", subject="Review")
			self.assertEqual(self.c.store(d, {}, "Zoom"), "Waiting for the platform")
			self.assertEqual(self.c.store(d, {"start": start, "end": end,
				"attendance": [{"name": "Sara", "email": "SARA@irsaa.com", "joined": start, "left": end},
					{"name": "Zaid", "email": "zaid@samaco.com", "minutes": 40}]}, "Zoom"), "Partly captured")
			self.assertEqual((d.actual_minutes, d.participants_joined), (45, 2))
			self.assertEqual([a.is_internal for a in d.attendance], [1, 0])
			self.assertEqual(d.attendance[0].minutes, 45)
			tl.assert_called_once()  # timeline entry once, when it first becomes captured
			art = {"artifact_type": "Recording", "external_id": "R1", "url": "https://zoom/rec/1", "title": "Zoom recording"}
			self.assertEqual(self.c.store(d, {"artifacts": [art]}, "Zoom"), "Captured")
			self.c.store(d, {"artifacts": [art]}, "Zoom")
			self.assertEqual(len(d.artifacts), 1)  # not duplicated on later checks
			self.assertEqual(tl.call_count, 1)
			self.assertTrue(d.flags.alphax_capture)

	def test_by_hand_never_overrides_platform(self):
		d = Rec(name="FUS-1", capture_status="Captured", actual_start=datetime(2026, 11, 30, 10, 2))
		self.f.db.exists.return_value = True
		self.f.get_doc.return_value = d
		self.c.record_by_hand("FUS-1", "2026-11-30 09:00:00", "2026-11-30 09:30:00")
		self.assertEqual(d.actual_start, datetime(2026, 11, 30, 10, 2))
		d2 = Rec(name="FUS-2", capture_status="")
		self.f.get_doc.return_value = d2
		self.c.record_by_hand("FUS-2", "2026-11-30 09:00:00", "2026-11-30 09:40:00")
		self.assertEqual((d2.actual_minutes, d2.capture_status), (40, "Entered by hand"))

	def test_teams_reading(self):
		conn = D(host_email="sales@irsaa.com", capture_transcript=1, download_recordings=0)
		doc = Rec(name="FUS-1", online_meeting_host="raad@irsaa.com", meeting_link="https://teams.microsoft.com/l/meetup-join/x")
		replies = {
			"https://graph/users/raad@irsaa.com/onlineMeetings?$filter=JoinWebUrl eq 'https://teams.microsoft.com/l/meetup-join/x'": {"value": [{"id": "M1"}]},
			"https://graph/users/raad@irsaa.com/onlineMeetings/M1/attendanceReports": {"value": [{"id": "A1", "meetingStartDateTime": "2026-11-30T07:00:00Z"}]},
			"https://graph/users/raad@irsaa.com/onlineMeetings/M1/attendanceReports/A1?$expand=attendanceRecords": {
				"meetingStartDateTime": "2026-11-30T07:01:00Z", "meetingEndDateTime": "2026-11-30T07:41:00Z",
				"attendanceRecords": [{"emailAddress": "zaid@samaco.com", "identity": {"displayName": "Zaid"}, "totalAttendanceInSeconds": 2340,
					"attendanceIntervals": [{"joinDateTime": "2026-11-30T07:02:00Z", "leaveDateTime": "2026-11-30T07:41:00Z"}]}]},
			"https://graph/users/raad@irsaa.com/onlineMeetings/M1/recordings": {"value": [{"id": "R1", "createdDateTime": "2026-11-30T07:42:00Z"}]},
			"https://graph/users/raad@irsaa.com/onlineMeetings/M1/transcripts": {"value": [{"id": "T1"}]},
		}
		self.mc._graph_token.return_value = "tok"
		self.mc._http.side_effect = lambda m, url, tok=None, **kw: replies[url]
		with patch.object(self.c, "_raw", return_value="WEBVTT\n\n00:00:01.000 --> 00:00:02.000\n<v Zaid>Hello</v>"):
			found = self.c._teams(conn, doc)
		self.assertEqual((found["start"], found["end"]), (datetime(2026, 11, 30, 10, 1), datetime(2026, 11, 30, 10, 41)))
		self.assertEqual(found["attendance"][0]["minutes"], 39)
		self.assertEqual([a["artifact_type"] for a in found["artifacts"]], ["Recording", "Transcript"])
		self.assertEqual(found["transcript"], "Zaid: Hello")

	def test_zoom_not_held_yet(self):
		def http(m, url, tok=None, **kw):
			raise self.mc.MeetingError("HTTP 404: Meeting does not exist")
		self.mc._zoom_token.return_value = "tok"
		self.mc._http.side_effect = http
		found = self.c._zoom(D(), Rec(online_meeting_id="123"))
		self.assertIn("no record", found["note"])

	def test_zoom_double_encodes_uuid_with_slash(self):
		calls = []

		def http(m, url, tok=None, **kw):
			calls.append(url)
			if url.endswith("/past_meetings/123"):
				return {"uuid": "/ab+c==", "start_time": "2026-11-30T07:00:00Z", "end_time": "2026-11-30T07:30:00Z"}
			return {}
		self.mc._http.side_effect = http
		self.c._zoom(D(capture_transcript=1), Rec(online_meeting_id="123"))
		self.assertTrue(any("/report/meetings/%252Fab%252Bc%253D%253D/participants" in u for u in calls))


if __name__ == "__main__":
	unittest.main()
