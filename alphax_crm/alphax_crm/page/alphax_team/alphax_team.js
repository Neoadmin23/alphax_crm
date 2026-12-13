// AlphaX Team Cockpit: the supervisor's morning view of the sales team.
frappe.pages["alphax-team"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __("Team Cockpit"), single_column: true });
    const $body = $(`<div class="ax-team"></div>`).appendTo(page.main);
    const esc = frappe.utils.escape_html;
    const state = { data: null, mine: 0 };
    const route = (dt, dn) => `/app/${frappe.router.slug(dt)}/${encodeURIComponent(dn)}`;
    const money = (v) => format_currency(v || 0, state.data.currency, 0);
    const n = (v) => (v == null ? "—" : v);

    page.set_primary_action(__("Refresh"), () => load(), "refresh");
    page.add_field({ fieldname: "mine", label: __("My direct reports only"), fieldtype: "Check", change() { state.mine = this.get_value() ? 1 : 0; load(); } });
    page.add_inner_button(__("Management Cockpit"), () => frappe.set_route("alphax-management"));
    page.add_inner_button(__("Targets"), () => frappe.set_route("List", "AlphaX Sales Target"));
    page.add_inner_button(__("Playbooks"), () => frappe.set_route("List", "AlphaX Stage Playbook"));

    $(`<style>
        .ax-team{padding:8px 0 40px}
        .ax-team .ax-sum{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
        .ax-team .ax-tile{border:1px solid var(--border-color);border-radius:10px;padding:10px 14px;min-width:130px;background:var(--card-bg)}
        .ax-team .ax-tile b{font-size:18px;display:block}
        .ax-team .ax-sec{border:1px solid var(--border-color);border-radius:10px;margin-bottom:14px;background:var(--card-bg);overflow:auto}
        .ax-team .ax-sec h5{margin:0;padding:10px 14px;border-bottom:1px solid var(--border-color)}
        .ax-team table{width:100%;border-collapse:collapse}
        .ax-team th,.ax-team td{padding:7px 10px;border-bottom:1px solid var(--border-color);white-space:nowrap;text-align:left}
        .ax-team td.num,.ax-team th.num{text-align:right}
        .ax-team .bad{color:var(--red-600);font-weight:600}
        .ax-team .ax-empty{padding:12px 14px;color:var(--text-muted)}
        .ax-team .bar{height:6px;background:var(--gray-200);border-radius:3px;min-width:70px}
        .ax-team .bar>div{height:6px;border-radius:3px;background:var(--green-500)}
    </style>`).appendTo($body.parent());

    const sec = (title, inner, count) => `<div class="ax-sec"><h5>${title}${count != null ? ` <span class="text-muted">(${count})</span>` : ""}</h5>${inner}</div>`;
    const bad = (v) => (v ? `<span class="bad">${v}</span>` : "0");

    function render() {
        const d = state.data, t = d.totals || {};
        const att = t.target_mtd ? Math.round((100 * t.won_mtd) / t.target_mtd) : null;
        const tiles = [
            [__("Open deals"), t.open], [__("Weighted pipeline"), money(t.weighted)], [__("Won this month"), money(t.won_mtd)],
            [__("Attainment MTD"), att == null ? "—" : att + "%"], [__("High-risk deals"), t.high_risk],
            [__("Overdue tasks"), t.overdue_tasks], [__("Unanswered emails"), t.waiting_emails], [__("Approvals waiting"), (d.approvals || []).length],
        ].map(([l, v]) => `<div class="ax-tile"><b>${v == null ? 0 : v}</b>${l}</div>`).join("");
        const people = (d.rows || []).map((r) => {
            const pct = r.attainment == null ? null : Math.round(r.attainment);
            return `<tr><td><a href="#" data-person="${esc(r.user)}">${esc(r.full_name)}</a></td>
                <td class="num">${r.open}</td><td class="num">${money(r.pipeline)}</td><td class="num">${money(r.weighted)}</td>
                <td class="num">${money(r.won_mtd)}</td><td>${pct == null ? `<span class="text-muted">${__("no target")}</span>` : `<div class="bar" title="${pct}%"><div style="width:${Math.min(100, pct)}%"></div></div> ${pct}%`}</td>
                <td class="num">${r.followups || 0}</td><td class="num">${r.emails || 0}</td><td class="num">${r.meetings || 0}</td>
                <td class="num">${bad(r.overdue_tasks)}</td><td class="num">${bad(r.missing_minutes)}</td><td class="num">${bad(r.late_actions)}</td>
                <td class="num">${bad(r.high_risk)}</td><td class="num">${bad(r.waiting_emails)}</td><td class="num">${n(r.median_reply_h)}</td>
                <td><button class="btn btn-xs btn-default" data-nudge="${esc(r.user)}">${__("Nudge")}</button></td></tr>`;
        }).join("");
        const ptable = `<table><tr><th>${__("Salesperson")}</th><th class="num">${__("Open")}</th><th class="num">${__("Pipeline")}</th><th class="num">${__("Weighted")}</th>
            <th class="num">${__("Won MTD")}</th><th>${__("vs target")}</th><th class="num">${__("Follow-ups 7d")}</th><th class="num">${__("Emails 7d")}</th>
            <th class="num">${__("Meetings 7d")}</th><th class="num">${__("Overdue tasks")}</th><th class="num">${__("No minutes")}</th><th class="num">${__("Late actions")}</th>
            <th class="num">${__("High risk")}</th><th class="num">${__("Waiting emails")}</th><th class="num">${__("Median reply h")}</th><th></th></tr>${people}</table>`;
        const risky = (d.risky || []).map((x) => `<tr><td><a href="${route("Lead", x.name)}">${esc(x.title || x.name)}</a></td><td>${esc(x.owner_name)}</td>
            <td>${esc(x.stage)}</td><td class="num">${money(x.value)}</td><td><span class="indicator-pill ${x.level === "High" ? "red" : "orange"}">${esc(x.level)} ${x.score || ""}</span></td>
            <td style="white-space:normal">${esc((x.reasons || "").split("\n").join(" · "))}</td>
            <td><button class="btn btn-xs btn-default" data-coach="${esc(x.name)}">${__("Coach")}</button>
                <button class="btn btn-xs btn-default" data-reassign="Lead|${esc(x.name)}">${__("Reassign")}</button></td></tr>`).join("");
        const approvals = (d.approvals || []).map((a) => `<tr><td>${__(a.doctype)}</td><td><a href="${route(a.doctype, a.name)}">${esc(a.title || a.name)}</a></td>
            <td>${esc(a.state || "")}</td><td>${esc(frappe.user.full_name(a.owner) || a.owner || "")}</td><td>${frappe.datetime.comment_when(a.since)}</td>
            <td class="num">${a.value ? money(a.value) : ""}</td></tr>`).join("");
        const waiting = (d.waiting || []).map((w) => `<tr><td><a href="${route(w.reference_doctype, w.reference_name)}">${esc(w.reference_name)}</a></td>
            <td>${esc(w.subject || "")}</td><td>${esc(w.sender || "")}</td><td>${esc(w.owner_name || "")}</td><td class="num bad">${Math.round(w.hours)} h</td></tr>`).join("");
        const unassigned = (d.unassigned || []).map((u) => `<tr><td><a href="${route(u.doctype, u.name)}">${esc(u.title || u.name)}</a></td><td>${__(u.doctype)}</td>
            <td>${esc(u.source || "")}</td><td>${frappe.datetime.comment_when(u.created)}</td>
            <td><button class="btn btn-xs btn-primary" data-reassign="${esc(u.doctype)}|${esc(u.name)}">${__("Assign")}</button></td></tr>`).join("");
        const tbl = (head, rows, empty) => rows ? `<table><tr>${head.map((h) => `<th>${h}</th>`).join("")}</tr>${rows}</table>` : `<div class="ax-empty">${empty}</div>`;
        $body.html(`<div class="ax-sum">${tiles}</div>
            ${sec(__("Team"), ptable, (d.rows || []).length)}
            ${sec(__("Deals at risk"), tbl([__("Lead"), __("Owner"), __("Stage"), __("Value"), __("Risk"), __("Why"), ""], risky, __("No deals at risk.")), (d.risky || []).length)}
            ${sec(__("Approvals waiting"), tbl([__("Type"), __("Record"), __("State"), __("Owner"), __("Since"), __("Value")], approvals, __("Nothing waiting for approval.")), (d.approvals || []).length)}
            ${sec(__("Client emails waiting for a reply"), tbl([__("Record"), __("Subject"), __("From"), __("Owner"), __("Waiting")], waiting, __("All client emails answered in time.")), (d.waiting || []).length)}
            ${sec(__("Unassigned leads"), tbl([__("Lead"), __("Type"), __("Source"), __("Created"), ""], unassigned, __("Every lead has an owner.")), (d.unassigned || []).length)}`);
        $body.find("[data-person]").on("click", function (e) { e.preventDefault(); frappe.set_route("List", "Lead", { lead_owner: $(this).data("person") }); });
        $body.find("[data-nudge]").on("click", function () { nudge($(this).data("nudge")); });
        $body.find("[data-coach]").on("click", function () { coach($(this).data("coach")); });
        $body.find("[data-reassign]").on("click", function () { const [dt, dn] = String($(this).data("reassign")).split("|"); reassign(dt, dn); });
    }

    function nudge(user) {
        frappe.prompt([{ fieldname: "message", fieldtype: "Small Text", label: __("Message"), reqd: 1 }],
            (v) => frappe.call({ method: "alphax_crm.crm.team.nudge", args: { user, message: v.message } })
                .then(() => frappe.show_alert({ message: __("Sent"), indicator: "green" })), __("Nudge {0}", [frappe.user.full_name(user)]), __("Send"));
    }
    function coach(lead) {
        frappe.prompt([
            { fieldname: "note", fieldtype: "Small Text", label: __("Coaching note"), reqd: 1, description: __("Shown on the Lead's timeline; the owner is notified.") },
            { fieldname: "todo", fieldtype: "Check", label: __("Also give the owner a ToDo") },
            { fieldname: "due_date", fieldtype: "Date", label: __("ToDo due"), depends_on: "todo" },
        ], (v) => frappe.call({ method: "alphax_crm.crm.team.coach", args: { lead, note: v.note, todo: v.todo ? 1 : 0, due_date: v.due_date } })
            .then(() => frappe.show_alert({ message: __("Coaching note added"), indicator: "green" })), __("Coach on {0}", [lead]), __("Save"));
    }
    function reassign(doctype, name) {
        frappe.prompt([
            { fieldname: "user", fieldtype: "Select", label: __("New owner"), reqd: 1,
              options: (state.data.users || []).map((u) => ({ label: u.full_name, value: u.user })) },
            { fieldname: "note", fieldtype: "Data", label: __("Note") },
        ], (v) => frappe.call({ method: "alphax_crm.crm.team.reassign", args: { doctype, name, user: v.user, note: v.note } }).then(load),
        __("Reassign {0}", [name]), __("Reassign"));
    }
    function load() {
        $body.html(`<p class="text-muted">${__("Loading…")}</p>`);
        frappe.call({ method: "alphax_crm.crm.team.team", args: { mine_only: state.mine } }).then((r) => { state.data = r.message || {}; render(); });
    }
    load();
};
