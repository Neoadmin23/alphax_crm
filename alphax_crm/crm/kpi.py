"""Sales numbers in one place (0.54): deal value, weighted pipeline, forecast categories, targets and attainment,
funnel, win rate, cycle time. Used by My Day, the Team Cockpit, the Management Cockpit and the monthly pack.

The CRM is Lead-centred (Lead Stage: Lead > Interested > Qualified lead > Quotation > Postponed >
Contract Under Signing > Won / Lost), so:
  * Deal value = the Lead's live quotation (company currency): the Ordered one if any, else the latest submitted
    quotation that is not Lost; before any quotation, the expected order value on the Lead's business lines.
  * Won = Lead Stage "Won", dated by Won Or Lost Date; Lost = the Lost stages.
  * Weighted pipeline = value x stage probability (Settings 4.9, editable).
  * Forecast category: Contract Under Signing = Commit, Quotation = Best case, earlier stages = Pipeline.
"""

from __future__ import annotations

from calendar import monthrange
from datetime import date

import frappe
from frappe import _
from frappe.utils import cint, date_diff, flt, getdate

from alphax_crm.crm.utils import get_settings, log_error

OPEN_STAGES = ["Lead", "Interested", "Qualified lead", "Quotation", "Postponed", "Contract Under Signing"]
WON = "Won"
LOST = ("Lost with reason", "Lost Quotation")
DEFAULT_PROB = {"Lead": 5, "Interested": 10, "Qualified lead": 25, "Quotation": 50, "Postponed": 15,
	"Contract Under Signing": 80}
MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
TARGET, TARGET_ROW = "AlphaX Sales Target", "AlphaX Sales Target Row"


# ============================================================================ pure helpers
def parse_probabilities(text) -> dict:
	"""'Quotation: 40' lines -> {stage: pct}; anything unparsable is ignored."""
	out = dict(DEFAULT_PROB)
	for line in str(text or "").splitlines():
		if ":" not in line:
			continue
		stage, pct = line.rsplit(":", 1)
		try:
			out[stage.strip()] = max(0.0, min(100.0, float(pct.strip().rstrip("%"))))
		except ValueError:
			continue
	return out


def category(stage) -> str:
	if stage == "Contract Under Signing":
		return "Commit"
	if stage == "Quotation":
		return "Best case"
	return "Pipeline"


def month_target(rows, year, month) -> tuple[float, float, float]:
	"""(value, won count, new leads) for one month from target rows: the month's row, else quarter / 3, else year / 12."""
	by = {r["period"]: r for r in rows}
	m = MONTHS[month - 1]
	q = f"Q{(month - 1) // 3 + 1}"
	if m in by:
		r, div = by[m], 1
	elif q in by:
		r, div = by[q], 3
	elif "Year" in by:
		r, div = by["Year"], 12
	else:
		return 0.0, 0.0, 0.0
	return flt(r.get("target_value")) / div, flt(r.get("target_won_count")) / div, flt(r.get("target_new_leads")) / div


def months_between(start: date, end: date):
	"""[(year, month, share)] covering start..end; share = fraction of the month inside the range."""
	out = []
	y, m = start.year, start.month
	while (y, m) <= (end.year, end.month):
		days = monthrange(y, m)[1]
		first, last = date(y, m, 1), date(y, m, days)
		a, b = max(first, start), min(last, end)
		out.append((y, m, ((b - a).days + 1) / days))
		y, m = (y + 1, 1) if m == 12 else (y, m + 1)
	return out


def add_months(d: date, n: int) -> date:
	"""First-of-month arithmetic only (callers pass the 1st)."""
	m = d.month - 1 + n
	y = d.year + m // 12
	m = m % 12 + 1
	return date(y, m, min(d.day, monthrange(y, m)[1]))


def pct(a, b):
	return round(100.0 * flt(a) / flt(b), 1) if flt(b) else None


def median(values):
	v = sorted(flt(x) for x in values)
	if not v:
		return None
	mid = len(v) // 2
	return round(v[mid] if len(v) % 2 else (v[mid - 1] + v[mid]) / 2, 1)


# ============================================================================ settings
def probabilities():
	return parse_probabilities(get_settings().get("stage_probabilities"))


def company_currency():
	company = frappe.defaults.get_global_default("company")
	return (frappe.get_cached_value("Company", company, "default_currency") if company else None) or \
		frappe.defaults.get_global_default("currency") or "SAR"


# ============================================================================ values
def deal_value(lead) -> float:
	from alphax_crm.crm import automation as auto

	try:
		quotes = auto.quotations_for_lead(lead, {"docstatus": 1}, ("name", "status", "base_grand_total", "transaction_date", "creation"))
	except Exception:
		quotes = []
	live = [q for q in quotes if q.status not in ("Lost", "Cancelled")]
	ordered = [q for q in live if q.status == "Ordered"]
	pick = sorted(ordered or live, key=lambda q: (str(q.transaction_date or ""), str(q.creation or "")), reverse=True)
	if pick:
		return flt(pick[0].base_grand_total)
	try:
		v = frappe.db.sql("""select sum(expected_order_value) from `tabAlphaX Business Unit`
			where parenttype='Lead' and parent=%s""", (lead,))
		return flt(v[0][0]) if v else 0.0
	except Exception:
		return 0.0


def values_for(leads) -> dict:
	key = "alphax_kpi_values"
	cache = frappe.local.__dict__.setdefault(key, {})
	out = {}
	for lead in leads:
		if lead not in cache:
			cache[lead] = deal_value(lead)
		out[lead] = cache[lead]
	return out


def closing_field():
	from alphax_crm.crm.workflow import CLOSING_FIELDS

	meta = frappe.get_meta("Lead")
	return next((f for f in CLOSING_FIELDS if meta.has_field(f)), None)


def open_deals(users=None) -> list[dict]:
	"""Open Leads with value, probability, weighted value, category, expected close and risk."""
	meta = frappe.get_meta("Lead")
	close = closing_field()
	fields = ["name", "lead_name", "company_name", "lead_owner", "owner", "status", "creation"]
	fields += [f for f in ("alphax_risk_score", "alphax_risk_level", "alphax_risk_reasons", "alphax_idle_days") if meta.has_field(f)]
	if close:
		fields.append(close)
	filters = {"status": ["in", OPEN_STAGES]}
	rows = frappe.get_all("Lead", filters=filters, fields=fields, limit=20000)
	if users is not None:
		rows = [r for r in rows if (r.lead_owner or r.owner) in users]
	probs = probabilities()
	vals = values_for([r.name for r in rows])
	out = []
	for r in rows:
		v = vals.get(r.name, 0.0)
		p = probs.get(r.status, 0)
		out.append(frappe._dict(r, owner_user=r.lead_owner or r.owner, value=v, probability=p, weighted=v * p / 100.0,
			category=category(r.status), expected_close=r.get(close) if close else None))
	return out


def closed_deals(start, end, users=None) -> list[dict]:
	rows = frappe.get_all("Lead", filters={"status": ["in", [WON, *LOST]], "won_or_lost_date": ["between", [start, end]]},
		fields=["name", "lead_name", "company_name", "lead_owner", "owner", "status", "creation", "won_or_lost_date", "source",
			"lost_reason"] if frappe.get_meta("Lead").has_field("lost_reason") else
			["name", "lead_name", "company_name", "lead_owner", "owner", "status", "creation", "won_or_lost_date", "source"], limit=20000)
	if users is not None:
		rows = [r for r in rows if (r.lead_owner or r.owner) in users]
	vals = values_for([r.name for r in rows if r.status == WON])
	for r in rows:
		r.owner_user = r.lead_owner or r.owner
		r.value = vals.get(r.name, 0.0) if r.status == WON else 0.0
		r.cycle_days = date_diff(r.won_or_lost_date, r.creation) if r.won_or_lost_date and r.creation else None
	return rows


# ============================================================================ targets
def target_rows(year, user=None, team=False):
	parents = frappe.get_all(TARGET, filters={"year": year, "docstatus": ["<", 2]}, pluck="name")
	if not parents:
		return []
	rows = frappe.get_all(TARGET_ROW, filters={"parent": ["in", parents], "parenttype": TARGET},
		fields=["salesperson", "period", "target_value", "target_won_count", "target_new_leads"])
	if team:
		mine = [r for r in rows if not r.salesperson]
		return mine
	return [r for r in rows if r.salesperson == user]


def target_for(start, end, user=None) -> dict:
	"""{"value", "won_count", "new_leads"} target for a user (or the team: its own rows, else the sum of salespeople)."""
	start, end = getdate(start), getdate(end)
	total = {"value": 0.0, "won_count": 0.0, "new_leads": 0.0}
	cache = {}
	for y, m, share in months_between(start, end):
		if y not in cache:
			if user:
				cache[y] = {user: target_rows(y, user)}
			else:
				team = target_rows(y, team=True)
				if team:
					cache[y] = {None: team}
				else:
					everyone = {}
					parents = frappe.get_all(TARGET, filters={"year": y}, pluck="name")
					for r in (frappe.get_all(TARGET_ROW, filters={"parent": ["in", parents], "parenttype": TARGET},
							fields=["salesperson", "period", "target_value", "target_won_count", "target_new_leads"]) if parents else []):
						if r.salesperson:
							everyone.setdefault(r.salesperson, []).append(r)
					cache[y] = everyone
		for rows in cache[y].values():
			v, c, n = month_target(rows, y, m)
			total["value"] += v * share
			total["won_count"] += c * share
			total["new_leads"] += n * share
	return {k: round(v, 2) for k, v in total.items()}


def salespeople():
	"""Users who own open or recently closed Leads, or have a target row."""
	users = set(frappe.get_all("Lead", filters={"status": ["in", OPEN_STAGES + [WON]], "lead_owner": ["is", "set"]},
		pluck="lead_owner", distinct=True))
	if frappe.db.exists("DocType", TARGET_ROW):
		users |= set(filter(None, frappe.get_all(TARGET_ROW, pluck="salesperson", distinct=True)))
	return sorted(u for u in users if u and u not in ("Administrator", "Guest") and frappe.db.get_value("User", u, "enabled"))


def attainment(start, end, users=None) -> dict:
	"""Per salesperson and team: won value/count vs target, new leads vs target, win rate, cycle, avg deal."""
	start, end = getdate(start), getdate(end)
	users = users if users is not None else salespeople()
	closed = closed_deals(start, end, set(users) if users else None)
	new = frappe.get_all("Lead", filters={"creation": ["between", [start, f"{end} 23:59:59"]]}, fields=["lead_owner", "owner"], limit=50000)
	per = {}
	for u in users:
		won = [d for d in closed if d.owner_user == u and d.status == WON]
		lost = [d for d in closed if d.owner_user == u and d.status in LOST]
		tgt = target_for(start, end, u)
		won_value = sum(d.value for d in won)
		per[u] = {"user": u, "full_name": frappe.utils.get_fullname(u), "won_value": won_value, "won_count": len(won),
			"lost_count": len(lost), "target_value": tgt["value"], "target_won_count": tgt["won_count"],
			"attainment": pct(won_value, tgt["value"]), "win_rate": pct(len(won), len(won) + len(lost)),
			"avg_deal": round(won_value / len(won), 2) if won else None,
			"cycle_days": median([d.cycle_days for d in won if d.cycle_days is not None]),
			"new_leads": sum(1 for n in new if (n.lead_owner or n.owner) == u), "target_new_leads": tgt["new_leads"]}
	won_all = [d for d in closed if d.status == WON]
	lost_all = [d for d in closed if d.status in LOST]
	team_tgt = target_for(start, end, None)
	team_value = sum(d.value for d in won_all)
	team = {"won_value": team_value, "won_count": len(won_all), "lost_count": len(lost_all), "target_value": team_tgt["value"],
		"attainment": pct(team_value, team_tgt["value"]), "win_rate": pct(len(won_all), len(won_all) + len(lost_all)),
		"avg_deal": round(team_value / len(won_all), 2) if won_all else None,
		"cycle_days": median([d.cycle_days for d in won_all if d.cycle_days is not None]),
		"new_leads": len(new), "target_new_leads": team_tgt["new_leads"]}
	return {"start": start, "end": end, "team": team, "people": sorted(per.values(), key=lambda r: -flt(r["won_value"])),
		"closed": closed}


def trend(months=12, end=None) -> list[dict]:
	"""Month by month: won value vs team target, new leads, won/lost counts (oldest first)."""
	end = getdate(end) if end else getdate()
	first = getdate(add_months(date(end.year, end.month, 1), -(months - 1)))
	closed = closed_deals(first, end)
	new = frappe.get_all("Lead", filters={"creation": [">=", first]}, pluck="creation", limit=100000)
	out = []
	for y, m, _share in months_between(first, end):
		a, b = date(y, m, 1), date(y, m, monthrange(y, m)[1])
		won = [d for d in closed if d.status == WON and a <= getdate(d.won_or_lost_date) <= b]
		lost = [d for d in closed if d.status in LOST and a <= getdate(d.won_or_lost_date) <= b]
		out.append({"label": f"{MONTHS[m - 1]} {str(y)[2:]}", "won_value": round(sum(d.value for d in won), 2),
			"target": target_for(a, b)["value"], "won": len(won), "lost": len(lost),
			"new_leads": sum(1 for c in new if a <= getdate(c) <= b)})
	return out


def pipeline_summary(deals) -> dict:
	by_stage, by_cat = {}, {"Commit": 0.0, "Best case": 0.0, "Pipeline": 0.0}
	for d in deals:
		s = by_stage.setdefault(d.status, {"stage": d.status, "count": 0, "value": 0.0, "weighted": 0.0})
		s["count"] += 1
		s["value"] += d.value
		s["weighted"] += d.weighted
		by_cat[d.category] += d.value
	order = {s: i for i, s in enumerate(OPEN_STAGES)}
	return {"stages": sorted(by_stage.values(), key=lambda s: order.get(s["stage"], 99)), "categories": by_cat,
		"value": sum(d.value for d in deals), "weighted": sum(d.weighted for d in deals), "count": len(deals)}


def period_bounds(kind, today=None):
	"""(start, end) for 'month', 'quarter', 'year' (to date) and 'last_month'."""
	t = getdate(today) if today else getdate()
	if kind == "month":
		return date(t.year, t.month, 1), t
	if kind == "last_month":
		last = getdate(add_months(date(t.year, t.month, 1), -1))
		return last, date(last.year, last.month, monthrange(last.year, last.month)[1])
	if kind == "quarter":
		q0 = 3 * ((t.month - 1) // 3) + 1
		return date(t.year, q0, 1), t
	return date(t.year, 1, 1), t


def quarter_end(today=None):
	t = getdate(today) if today else getdate()
	qm = 3 * ((t.month - 1) // 3) + 3
	return date(t.year, qm, monthrange(t.year, qm)[1])
