// AlphaX Management Cockpit: on target? will we hit the quarter? where does it come from? how healthy is the work?
frappe.pages["alphax-management"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Management Cockpit"), single_column: true });
    const $body = $(`<div class="ax-mgmt"></div>`).appendTo(page.main);
    const esc = frappe.utils.escape_html;
    const state = { kind: "month", from_date: null, to_date: null, data: null };
    const money = (v) => format_currency(v || 0, state.data.currency, 0);
    const pc = (v) => (v == null ? "—" : `${v}%`);
    const delta = (now, before) => {
        if (before == null || !before) return "";
        const d = Math.round((100 * (now - before)) / Math.abs(before));
        return `<span style="color:var(--${d >= 0 ? "green" : "red"}-600);font-size:12px"> ${d >= 0 ? "▲" : "▼"} ${Math.abs(d)}%</span>`;
    };

    const f_kind = page.add_field({ fieldname: "kind", label: __("Period"), fieldtype: "Select", default: "month",
        options: [{ value: "month", label: __("This month") }, { value: "quarter", label: __("This quarter") }, { value: "year", label: __("Year to date") },
                  { value: "last_month", label: __("Last month") }, { value: "custom", label: __("Custom") }],
        change() { state.kind = this.get_value(); toggle(); if (state.kind !== "custom") load(); } });
    const f_from = page.add_field({ fieldname: "from_date", label: __("From"), fieldtype: "Date", change() { state.from_date = this.get_value(); if (state.to_date) load(); } });
    const f_to = page.add_field({ fieldname: "to_date", label: __("To"), fieldtype: "Date", change() { state.to_date = this.get_value(); if (state.from_date) load(); } });
    const toggle = () => { f_from.$wrapper.toggle(state.kind === "custom"); f_to.$wrapper.toggle(state.kind === "custom"); };
    toggle();
    page.set_primary_action(__("Refresh"), () => load(), "refresh");
    page.add_inner_button(__("AI summary"), () => ai_summary());
    page.add_inner_button(__("Email me this report"), () => frappe.call({ method: "alphax_crm.crm.management.send_pack_now",
        args: args(), freeze: true }).then((r) => frappe.show_alert({ message: __("Sent to {0}", [r.message]), indicator: "green" })));
    page.add_inner_button(__("Team Cockpit"), () => frappe.set_route("alphax-team"));
    page.add_inner_button(__("Targets"), () => frappe.set_route("List", "AlphaX Sales Target"));

    $(`<style>
        .ax-mgmt{padding:8px 0 40px}
        .ax-mgmt .ax-sum{display:grid;grid-template-columns:repeat(auto-fill,minmax(170px,1fr));gap:10px;margin-bottom:14px}
        .ax-mgmt .ax-tile{border:1px solid var(--border-color);border-radius:10px;padding:10px 14px;background:var(--card-bg)}
        .ax-mgmt .ax-tile b{font-size:18px;display:block}
        .ax-mgmt .ax-grid{display:grid;grid-template-columns:1fr 1fr;gap:14px}
        .ax-mgmt .ax-sec{border:1px solid var(--border-color);border-radius:10px;margin-bottom:14px;background:var(--card-bg);overflow:auto}
        .ax-mgmt .ax-sec h5{margin:0;padding:10px 14px;border-bottom:1px solid var(--border-color)}
        .ax-mgmt .ax-pad{padding:10px 14px}
        .ax-mgmt table{width:100%;border-collapse:collapse}
        .ax-mgmt th,.ax-mgmt td{padding:6px 10px;border-bottom:1px solid var(--border-color);white-space:nowrap;text-align:left}
        .ax-mgmt td.num,.ax-mgmt th.num{text-align:right}
        @media(max-width:900px){.ax-mgmt .ax-grid{grid-template-columns:1fr}}
    </style>`).appendTo($body.parent());

    const args = () => ({ kind: state.kind, from_date: state.from_date, to_date: state.to_date });
    const sec = (title, inner) => `<div class="ax-sec"><h5>${title}</h5>${inner}</div>`;
    const table = (head, rows) => rows.length ? `<table><tr>${head.map(([h, num]) => `<th class="${num ? "num" : ""}">${h}</th>`).join("")}</tr>${rows.join("")}</table>`
        : `<div class="ax-pad text-muted">${__("No data for this period.")}</div>`;

    function render() {
        const d = state.data, t = d.team, p = d.previous, f = d.forecast;
        const tiles = [
            [__("Won value"), money(t.won_value) + delta(t.won_value, p.won_value)],
            [__("Target"), t.target_value ? money(t.target_value) : `<span class="text-muted">${__("not set")}</span>`],
            [__("Attainment"), pc(t.attainment)],
            [__("Deals won / lost"), `${t.won_count} / ${t.lost_count}`],
            [__("Win rate"), pc(t.win_rate)],
            [__("Average deal"), t.avg_deal ? money(t.avg_deal) : "—"],
            [__("Sales cycle (days)"), t.cycle_days == null ? "—" : t.cycle_days],
            [__("New leads"), t.new_leads + delta(t.new_leads, p.new_leads)],
            [__("Open pipeline"), money(d.pipeline.value)],
            [__("Weighted pipeline"), money(d.pipeline.weighted)],
            [__("At high risk"), `${d.risk.high_count} · ${money(d.risk.high_value)}`],
            [__("Median email reply"), d.response.median_hours == null ? "—" : `${d.response.median_hours} h`],
        ].map(([l, v]) => `<div class="ax-tile"><b>${v}</b>${l}</div>`).join("");
        const outlook = `<div class="ax-pad"><table>
            <tr><td>${__("Won this quarter")}</td><td class="num">${money(f.won)}</td></tr>
            <tr><td>${__("Commit (weighted)")}</td><td class="num">${money(f.categories.Commit)}</td></tr>
            <tr><td>${__("Best case (weighted)")}</td><td class="num">${money(f.categories["Best case"])}</td></tr>
            <tr><td>${__("Pipeline (weighted)")}</td><td class="num">${money(f.categories.Pipeline)}</td></tr>
            <tr><td><b>${__("Projection")}</b></td><td class="num"><b>${money(f.projection)}</b></td></tr>
            <tr><td>${__("Quarter target")}</td><td class="num">${f.target ? money(f.target) : "—"}</td></tr>
            <tr><td>${__("Projected attainment")}</td><td class="num">${pc(f.projected_attainment)}</td></tr>
            <tr><td>${__("Coverage of remaining target")}</td><td class="num">${f.coverage ? f.coverage + "x" : "—"}</td></tr></table>
            <p class="text-muted small" style="margin-top:6px">${__("Healthy coverage is usually 3x or more of what is still to win.")}</p></div>`;
        const people = (d.people || []).map((r) => `<tr><td>${esc(r.full_name)}</td><td class="num">${money(r.won_value)}</td><td class="num">${r.target_value ? money(r.target_value) : "—"}</td>
            <td class="num">${pc(r.attainment)}</td><td class="num">${r.won_count}/${r.lost_count}</td><td class="num">${pc(r.win_rate)}</td>
            <td class="num">${r.avg_deal ? money(r.avg_deal) : "—"}</td><td class="num">${r.cycle_days == null ? "—" : r.cycle_days}</td><td class="num">${r.new_leads}</td>
            <td class="num">${money(r.pipeline_weighted)}</td><td class="num">${r.response_h == null ? "—" : r.response_h}</td></tr>`);
        const srcs = (d.sources || []).slice(0, 12).map((s) => `<tr><td>${esc(s.source)}</td><td class="num">${s.leads}</td><td class="num">${s.won}</td>
            <td class="num">${money(s.won_value)}</td><td class="num">${pc(s.win_rate)}</td></tr>`);
        const loss = (d.loss_reasons || []).map((r) => `<tr><td>${esc(r.reason)}</td><td class="num">${r.count}</td></tr>`);
        const top = (d.top_deals || []).map((x) => `<tr><td><a href="/app/lead/${encodeURIComponent(x.name)}">${esc(x.title || x.name)}</a></td><td>${esc(x.owner)}</td>
            <td>${esc(x.stage)}</td><td class="num">${money(x.value)}</td><td>${x.close ? frappe.datetime.str_to_user(x.close) : "—"}</td>
            <td>${x.risk && x.risk !== "Low" ? `<span class="indicator-pill ${x.risk === "High" ? "red" : "orange"}">${esc(x.risk)}</span>` : ""}</td></tr>`);
        const stages = (d.pipeline.stages || []).map((s) => `<tr><td>${esc(s.stage)}</td><td class="num">${s.count}</td><td class="num">${money(s.value)}</td><td class="num">${money(s.weighted)}</td></tr>`);
        $body.html(`<p class="text-muted">${frappe.datetime.str_to_user(d.start)} – ${frappe.datetime.str_to_user(d.end)} · ${__("compared with")} ${frappe.datetime.str_to_user(d.previous.start)} – ${frappe.datetime.str_to_user(d.previous.end)}</p>
            <div class="ax-sum">${tiles}</div>
            <div id="ax-ai"></div>
            <div class="ax-grid">
              ${sec(__("Won value vs target, last 12 months"), `<div class="ax-pad" id="ax-trend"></div>`)}
              ${sec(__("This quarter"), outlook)}
            </div>
            ${sec(__("By salesperson"), table([[__("Salesperson")], [__("Won"), 1], [__("Target"), 1], [__("Attainment"), 1], [__("Won/Lost"), 1], [__("Win rate"), 1],
                [__("Avg deal"), 1], [__("Cycle days"), 1], [__("New leads"), 1], [__("Weighted pipeline"), 1], [__("Reply h"), 1]], people))}
            <div class="ax-grid">
              ${sec(__("Open pipeline by stage"), table([[__("Stage")], [__("Deals"), 1], [__("Value"), 1], [__("Weighted"), 1]], stages))}
              ${sec(__("Leads entering each stage in the period"), `<div class="ax-pad" id="ax-funnel"></div>`)}
            </div>
            <div class="ax-grid">
              ${sec(__("Sources"), table([[__("Source")], [__("Leads"), 1], [__("Won"), 1], [__("Won value"), 1], [__("Win rate"), 1]], srcs))}
              ${sec(__("Why we lost"), table([[__("Reason")], [__("Deals"), 1]], loss))}
            </div>
            ${sec(__("Biggest open deals"), table([[__("Lead")], [__("Owner")], [__("Stage")], [__("Value"), 1], [__("Expected close")], [__("Risk")]], top))}`);
        try {
            new frappe.Chart("#ax-trend", { type: "axis-mixed", height: 240, colors: ["#2563eb", "#f59e0b"],
                data: { labels: d.trend.map((x) => x.label), datasets: [
                    { name: __("Won"), chartType: "bar", values: d.trend.map((x) => x.won_value) },
                    { name: __("Target"), chartType: "line", values: d.trend.map((x) => x.target) }] } });
            new frappe.Chart("#ax-funnel", { type: "bar", height: 240, colors: ["#10b981"],
                data: { labels: d.stages.map((s) => __(s.stage)), datasets: [{ name: __("Leads"), values: d.stages.map((s) => s.entered) }] } });
        } catch (e) { console.warn("AlphaX charts", e); }
    }

    function ai_summary() {
        $body.find("#ax-ai").html(`<div class="ax-sec"><div class="ax-pad text-muted">${__("Writing the summary…")}</div></div>`);
        frappe.call({ method: "alphax_crm.crm.management.summary", args: args() })
            .then((r) => $body.find("#ax-ai").html(`<div class="ax-sec"><h5>${__("AI summary")}</h5><div class="ax-pad">${r.message || ""}</div></div>`))
            .catch(() => $body.find("#ax-ai").empty());
    }
    function load() {
        $body.html(`<p class="text-muted">${__("Loading…")}</p>`);
        frappe.call({ method: "alphax_crm.crm.management.cockpit", args: args() }).then((r) => { state.data = r.message; render(); });
    }
    load();
};
