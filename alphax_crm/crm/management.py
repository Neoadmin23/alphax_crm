"""Management Cockpit and monthly management pack (0.54).

Answers the questions management asks, for any period (month, quarter, year to date, last month or custom):
  * Are we on target?        won value vs target, attainment by salesperson, change vs the previous period
  * Will we hit the quarter? weighted pipeline closing this quarter, coverage of the remaining target,
                             forecast by category (Commit / Best case / Pipeline) and a projection
  * Where is it coming from? funnel by stage, sources (leads, wins, value, win rate), loss reasons
  * How healthy is the work? win rate, sales cycle, average deal, value at high risk, client email reply time
The monthly pack emails last month's numbers on the first working day of the month, with an optional AI summary.
"""

from __future__ import annotations

from datetime import date, timedelta

import frappe
from frappe import _
from frappe.utils import add_days, cint, date_diff, escape_html, flt, fmt_money, get_url, getdate, now_datetime

from alphax_crm.crm import kpi
from alphax_crm.crm.utils import get_settings, log_error

MANAGEMENT_ROLES = {"Sales Manager", "System Manager"}


def _require():
	roles = set(frappe.get_roles())
	extra = {r.strip() for r in (get_settings().get("management_roles") or "").split("\n") if r.strip()}
	if not (MANAGEMENT_ROLES | extra) & roles:
		frappe.throw(_("The Management Cockpit is for management."), frappe.PermissionError)


def period(kind="month", from_date=None, to_date=None):
	if kind == "custom" and from_date and to_date:
		a, b = getdate(from_date), getdate(to_date)
		if b < a:
			frappe.throw(_("End date must be on or after start date."))
		return a, b
	return kpi.period_bounds(kind if kind in ("month", "quarter", "year", "last_month") else "month")


def previous(start, end):
	length = (end - start).days + 1
	return start - timedelta(days=length), start - timedelta(days=1)


def sources(start, end):
	leads = frappe.get_all("Lead", filters={"creation": ["between", [start, f"{end} 23:59:59"]]}, fields=["name", "source", "status"], limit=100000)
	by = {}
	for l in leads:
		s = by.setdefault(l.source or _("(not set)"), {"source": l.source or _("(not set)"), "leads": 0, "won": 0, "lost": 0, "won_value": 0.0})
		s["leads"] += 1
	closed = kpi.closed_deals(start, end)
	src = {r.name: r.source for r in closed}
	for d in closed:
		s = by.setdefault(src.get(d.name) or _("(not set)"), {"source": src.get(d.name) or _("(not set)"), "leads": 0, "won": 0, "lost": 0, "won_value": 0.0})
		if d.status == kpi.WON:
			s["won"] += 1
			s["won_value"] += d.value
		else:
			s["lost"] += 1
	for s in by.values():
		s["win_rate"] = kpi.pct(s["won"], s["won"] + s["lost"])
	return sorted(by.values(), key=lambda s: (-s["won_value"], -s["leads"]))


def loss_reasons(closed):
	by = {}
	for d in closed:
		if d.status in kpi.LOST:
			r = (d.get("lost_reason") or _("(no reason)")).strip()
			by[r] = by.get(r, 0) + 1
	return sorted(({"reason": k, "count": v} for k, v in by.items()), key=lambda x: -x["count"])


def stage_entries(start, end):
	rows = frappe.db.sql("""select to_value, count(distinct reference_name) from `tabAlphaX Stage Transition Log`
		where reference_doctype='Lead' and field_label='Lead Stage' and changed_on between %s and %s group by to_value""",
		(start, f"{end} 23:59:59"))
	got = {r[0]: r[1] for r in rows}
	return [{"stage": s, "entered": got.get(s, 0)} for s in kpi.OPEN_STAGES + [kpi.WON]]


def forecast(deals, today=None):
	"""This quarter: won so far + weighted open deals expected to close by quarter end (or Commit without a date)."""
	today = getdate(today) if today else getdate()
	q_start, _t = kpi.period_bounds("quarter", today)
	q_end = kpi.quarter_end(today)
	won = sum(d.value for d in kpi.closed_deals(q_start, today) if d.status == kpi.WON)
	inq = [d for d in deals if (d.expected_close and getdate(d.expected_close) <= q_end) or (not d.expected_close and d.category == "Commit")]
	cats = {"Commit": 0.0, "Best case": 0.0, "Pipeline": 0.0}
	for d in inq:
		cats[d.category] += d.weighted
	target_q = kpi.target_for(q_start, q_end)["value"]
	remaining = max(0.0, target_q - won)
	weighted_q = sum(cats.values())
	return {"quarter_start": q_start, "quarter_end": q_end, "won": won, "categories": cats, "weighted": weighted_q,
		"projection": won + weighted_q, "target": target_q, "remaining": remaining,
		"coverage": round(weighted_q / remaining, 2) if remaining else None,
		"projected_attainment": kpi.pct(won + weighted_q, target_q)}


def get_cockpit(kind="month", from_date=None, to_date=None):
	start, end = period(kind, from_date, to_date)
	att = kpi.attainment(start, end)
	p_start, p_end = previous(start, end)
	prev = kpi.attainment(p_start, p_end, users=[])["team"]
	deals = kpi.open_deals()
	pipe = kpi.pipeline_summary(deals)
	from alphax_crm.crm import reply_watch

	resp = reply_watch.response_stats(start, f"{end} 23:59:59")
	all_hours = []
	for u, s in resp.items():
		if s.get("median_hours") is not None:
			all_hours += [s["median_hours"]] * max(1, s.get("answered") or 1)
	high = [d for d in deals if d.get("alphax_risk_level") == "High"]
	top = sorted(deals, key=lambda d: -d.value)[:10]
	people = att["people"]
	for p in people:
		p["response_h"] = (resp.get(p["user"]) or {}).get("median_hours")
		p["pipeline_weighted"] = sum(d.weighted for d in deals if d.owner_user == p["user"])
	return {
		"start": start, "end": end, "previous": {"start": p_start, "end": p_end, **prev}, "currency": kpi.company_currency(),
		"team": att["team"], "people": people, "pipeline": pipe, "forecast": forecast(deals), "trend": kpi.trend(12, end),
		"sources": sources(start, end), "loss_reasons": loss_reasons(att["closed"]), "stages": stage_entries(start, end),
		"risk": {"high_count": len(high), "high_value": sum(d.value for d in high)},
		"response": {"median_hours": kpi.median(all_hours), "waiting": frappe.db.count("AlphaX Reply Watch", {"status": "Waiting"})},
		"top_deals": [{"name": d.name, "title": d.lead_name or d.company_name, "owner": frappe.utils.get_fullname(d.owner_user),
			"stage": d.status, "value": d.value, "weighted": d.weighted, "close": d.expected_close, "risk": d.get("alphax_risk_level")} for d in top],
		"ai": _ai_on(),
	}


@frappe.whitelist()
def cockpit(kind="month", from_date=None, to_date=None):
	_require()
	return get_cockpit(kind, from_date, to_date)


def _ai_on():
	try:
		from alphax_crm.ai import engine

		return engine.is_enabled()
	except Exception:
		return False


def narrative(data, language=None) -> str:
	from alphax_crm.ai import engine

	facts = {k: data[k] for k in ("start", "end", "team", "previous", "forecast", "risk", "response", "loss_reasons") if k in data}
	facts["people"] = [{k: p.get(k) for k in ("full_name", "won_value", "target_value", "attainment", "win_rate", "won_count")} for p in data["people"]]
	facts["sources"] = data["sources"][:8]
	from frappe.utils.html_utils import sanitize_html

	return sanitize_html(engine.complete(
		"You write a short management summary of sales results for a company in Saudi Arabia. Use only the numbers given. "
		"Return HTML: one <p> headline (on/off target, by how much), then <ul> with 4 to 6 points: what drove the result, "
		"who is ahead/behind target, pipeline and quarter outlook (coverage), biggest risk, and one recommended action. "
		"No invented figures. Currency: " + data.get("currency", "") + ". " + engine.language_instruction(language),
		frappe.as_json(facts, indent=None)[:12000], feature="management_summary"))


@frappe.whitelist()
def summary(kind="month", from_date=None, to_date=None, language=None):
	_require()
	if not _ai_on():
		frappe.throw(_("AlphaX AI is not switched on (AlphaX CRM Settings, tab 7)."))
	return narrative(get_cockpit(kind, from_date, to_date), language)


# ============================================================================ monthly pack
def pack_html(d, ai_text=None) -> str:
	cur = d["currency"]
	m = lambda v: fmt_money(flt(v), currency=cur)
	pc = lambda v: "—" if v is None else f"{v}%"
	t, f, prev = d["team"], d["forecast"], d["previous"]
	cell = "padding:5px 8px;border:1px solid #e5e7eb"
	def table(head, rows):
		return ("<table style='border-collapse:collapse;margin:6px 0 14px'>"
			+ "<tr>" + "".join(f"<th style='{cell};background:#f3f4f6;text-align:left'>{h}</th>" for h in head) + "</tr>"
			+ "".join("<tr>" + "".join(f"<td style='{cell}'>{c}</td>" for c in r) + "</tr>" for r in rows) + "</table>")
	kpis = table([_("Measure"), _("This period"), _("Previous period")], [
		[_("Won value"), m(t["won_value"]), m(prev.get("won_value"))],
		[_("Target"), m(t["target_value"]), m(prev.get("target_value"))],
		[_("Attainment"), pc(t["attainment"]), pc(prev.get("attainment"))],
		[_("Deals won / lost"), f"{t['won_count']} / {t['lost_count']}", f"{prev.get('won_count', 0)} / {prev.get('lost_count', 0)}"],
		[_("Win rate"), pc(t["win_rate"]), pc(prev.get("win_rate"))],
		[_("Average deal"), m(t["avg_deal"]) if t["avg_deal"] else "—", m(prev.get("avg_deal")) if prev.get("avg_deal") else "—"],
		[_("Sales cycle (median days)"), t["cycle_days"] or "—", prev.get("cycle_days") or "—"],
		[_("New leads"), t["new_leads"], prev.get("new_leads", 0)],
	])
	people = table([_("Salesperson"), _("Won"), _("Target"), _("Attainment"), _("Win rate"), _("Weighted pipeline"), _("Reply h")], [
		[escape_html(p["full_name"]), m(p["won_value"]), m(p["target_value"]), pc(p["attainment"]), pc(p["win_rate"]),
			m(p.get("pipeline_weighted")), p.get("response_h") if p.get("response_h") is not None else "—"] for p in d["people"]])
	outlook = table([_("Quarter outlook"), _("Value")], [
		[_("Won so far"), m(f["won"])], [_("Commit (weighted)"), m(f["categories"]["Commit"])],
		[_("Best case (weighted)"), m(f["categories"]["Best case"])], [_("Pipeline (weighted)"), m(f["categories"]["Pipeline"])],
		[_("Projection"), m(f["projection"])], [_("Quarter target"), m(f["target"])],
		[_("Projected attainment"), pc(f["projected_attainment"])], [_("Coverage of remaining target"), f"{f['coverage']}x" if f["coverage"] else "—"]])
	src = table([_("Source"), _("Leads"), _("Won"), _("Won value"), _("Win rate")], [
		[escape_html(s["source"]), s["leads"], s["won"], m(s["won_value"]), pc(s["win_rate"])] for s in d["sources"][:10]])
	loss = "".join(f"<li>{escape_html(r['reason'])}: {r['count']}</li>" for r in d["loss_reasons"][:8])
	return ("<div style='font-family:Segoe UI,Arial,sans-serif;font-size:13px;color:#111827'>"
		f"<h2 style='margin:0'>{_('Sales report')} {frappe.utils.format_date(d['start'])} – {frappe.utils.format_date(d['end'])}</h2>"
		+ (f"<div style='margin:10px 0;padding:10px;background:#f8fafc;border-left:3px solid #1d4ed8'>{ai_text}</div>" if ai_text else "")
		+ f"<h3>{_('Results')}</h3>{kpis}<h3>{_('By salesperson')}</h3>{people}<h3>{_('This quarter')}</h3>{outlook}"
		+ f"<h3>{_('Sources')}</h3>{src}" + (f"<h3>{_('Why we lost')}</h3><ul>{loss}</ul>" if loss else "")
		+ f"<p>{_('Deals at high risk')}: {d['risk']['high_count']} ({m(d['risk']['high_value'])}) · "
		+ f"{_('Median reply to client emails')}: {d['response']['median_hours'] if d['response']['median_hours'] is not None else '—'} h</p>"
		+ f"<p><a href='{get_url('/app/alphax-management')}'>{_('Open the Management Cockpit')}</a></p></div>")


def pack_recipients(settings):
	listed = [e.strip() for e in (settings.get("management_pack_recipients") or "").replace(",", "\n").split("\n") if e.strip()]
	if listed:
		return listed
	users = frappe.get_all("Has Role", filters={"role": "Sales Manager", "parenttype": "User"}, pluck="parent")
	return [e for e in (frappe.db.get_value("User", u, "email") for u in set(users) if u != "Administrator"
		and frappe.db.get_value("User", u, "enabled")) if e]


def is_first_working_day_of_month(today=None) -> bool:
	from alphax_crm.crm import automation as auto

	today = getdate(today) if today else getdate()
	cal = auto.calendar()
	if not auto.is_working_day(today, cal):
		return False
	d = date(today.year, today.month, 1)
	while d < today:
		if auto.is_working_day(d, cal):
			return False
		d += timedelta(days=1)
	return True


def send_monthly(force=False):
	"""Daily 08:30: on the first working day of the month, last month's pack to management."""
	settings = get_settings()
	if not cint(settings.get("management_pack_enabled", 1)):
		return
	if not force and not is_first_working_day_of_month():
		return
	to = pack_recipients(settings)
	if not to:
		return
	try:
		d = get_cockpit("last_month")
		ai_text = None
		if cint(settings.get("management_pack_ai", 1)) and _ai_on():
			try:
				ai_text = narrative(d)
			except Exception:
				log_error("management pack ai")
		frappe.sendmail(recipients=to, subject=_("Sales report {0}: {1} won ({2} of target)").format(
			d["start"].strftime("%b %Y"), fmt_money(d["team"]["won_value"], currency=d["currency"]),
			f"{d['team']['attainment']}%" if d["team"]["attainment"] is not None else _("no target")),
			message=pack_html(d, ai_text), now=False)
	except Exception:
		log_error("management pack")


@frappe.whitelist(methods=["POST"])
def send_pack_now(kind="last_month", from_date=None, to_date=None):
	"""Send the pack for the chosen period to me (preview) from the cockpit."""
	_require()
	d = get_cockpit(kind, from_date, to_date)
	ai_text = None
	if _ai_on() and cint(get_settings().get("management_pack_ai", 1)):
		try:
			ai_text = narrative(d)
		except Exception:
			log_error("management pack ai")
	email = frappe.db.get_value("User", frappe.session.user, "email")
	frappe.sendmail(recipients=[email], subject=_("Sales report {0} – {1}").format(d["start"], d["end"]), message=pack_html(d, ai_text), now=True)
	return email
