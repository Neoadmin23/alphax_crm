// AlphaX My Day: today's meetings with briefings, minutes still to write, CRM tasks, action items and new leads.
frappe.pages["alphax-my-day"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({ parent: wrapper, title: __("My Day"), single_column: true });
    const $body = $(`<div class="ax-myday"></div>`).appendTo(page.main);
    const state = { plan: null };
    const esc = frappe.utils.escape_html;
    const route = (dt, dn) => `/app/${frappe.router.slug(dt)}/${encodeURIComponent(dn)}`;
    const time = (v) => frappe.datetime.str_to_user(v).split(" ")[1] || "";
    const date = (v) => (v ? frappe.datetime.str_to_user(v).split(" ")[0] : "");

    page.set_primary_action(__("Refresh"), () => load(), "refresh");
    page.add_inner_button(__("Quick Capture"), () => window.alphax_quick_capture && window.alphax_quick_capture());
    page.add_inner_button(__("Calendar"), () => frappe.set_route("List", "AlphaX Follow-up Schedule", "Calendar"));

    $(`<style>
        .ax-myday{padding:8px 0 40px}
        .ax-myday .ax-sum{display:flex;gap:10px;flex-wrap:wrap;margin-bottom:14px}
        .ax-myday .ax-tile{border:1px solid var(--border-color);border-radius:10px;padding:10px 14px;min-width:120px;background:var(--card-bg)}
        .ax-myday .ax-tile b{font-size:20px;display:block}
        .ax-myday .ax-sec{border:1px solid var(--border-color);border-radius:10px;margin-bottom:14px;background:var(--card-bg)}
        .ax-myday .ax-sec h5{margin:0;padding:10px 14px;border-bottom:1px solid var(--border-color)}
        .ax-myday .ax-row{display:flex;align-items:center;gap:10px;padding:9px 14px;border-bottom:1px solid var(--border-color)}
        .ax-myday .ax-row:last-child{border-bottom:0}
        .ax-myday .ax-row .ax-main{flex:1;min-width:0}
        .ax-myday .ax-row .ax-when{width:92px;color:var(--text-muted)}
        .ax-myday .ax-late{color:var(--red-600);font-weight:600}
        .ax-myday .ax-empty{padding:12px 14px;color:var(--text-muted)}
    </style>`).appendTo($body.parent());

    function section(title, rows, emptyText) {
        return `<div class="ax-sec"><h5>${title} <span class="text-muted">(${rows.length})</span></h5>${rows.length ? rows.join("") : `<div class="ax-empty">${emptyText}</div>`}</div>`;
    }

    function render() {
        const p = state.plan;
        const c = p.counts || {};
        const tiles = [
            [__("Meetings"), c.meetings], [__("Minutes to write"), c.missing_minutes], [__("Tasks"), c.tasks],
            [__("Overdue"), p.overdue], [__("Emails waiting"), c.waiting_emails], [__("New leads"), c.new_leads],
        ].map(([l, v]) => `<div class="ax-tile"><b>${v || 0}</b>${l}</div>`).join("");
        const meetings = (p.meetings || []).map((m) => `<div class="ax-row">
            <div class="ax-when">${m.all_day ? __("All day") : esc(time(m.start)) + "–" + esc(time(m.end))}</div>
            <div class="ax-main"><a href="${route("AlphaX Follow-up Schedule", m.schedule)}">${esc(m.subject || "")}</a>
              <div class="text-muted small">${esc(m.platform || "")} · <a href="${route(m.reference_doctype, m.reference_name)}">${esc(m.title || "")}</a>${m.booked_online ? " · " + __("booked online") : ""}</div></div>
            ${m.meeting_link && !m.past ? `<a class="btn btn-xs btn-primary" target="_blank" href="${esc(m.meeting_link)}">${__("Join")}</a>` : ""}
            <button class="btn btn-xs btn-default" data-brief="${esc(m.schedule)}">${__("Briefing")}</button>
            <button class="btn btn-xs btn-default" data-minutes="${esc(m.schedule)}">${__("Minutes")}</button></div>`);
        const missing = (p.missing_minutes || []).map((m) => `<div class="ax-row"><div class="ax-when">${esc(date(m.ended))}</div>
            <div class="ax-main">${esc(m.subject || "")}<div class="text-muted small"><a href="${route(m.reference_doctype, m.reference_name)}">${esc(m.title || "")}</a></div></div>
            <button class="btn btn-xs btn-primary" data-minutes="${esc(m.schedule)}">${__("Write minutes")}</button></div>`);
        const tasks = (p.tasks || []).map((t) => `<div class="ax-row"><div class="ax-when ${t.overdue_days ? "ax-late" : ""}">${t.overdue_days ? __("{0}d late", [t.overdue_days]) : __("Today")}</div>
            <div class="ax-main">${esc(t.task)} · <a href="${route(t.reference_doctype, t.reference_name)}">${esc(t.title || "")}</a><div class="text-muted small">${esc(t.stage || "")}</div></div></div>`);
        const action = (a, ours) => {
            const late = a.due_date && a.due_date < frappe.datetime.get_today();
            return `<div class="ax-row"><div class="ax-when ${late ? "ax-late" : ""}">${a.due_date ? esc(date(a.due_date)) : "—"}</div>
            <div class="ax-main">${esc(a.action || "")}<div class="text-muted small">${ours ? "" : esc(a.client_person || __("Client")) + " · "}<a href="${route(a.reference_doctype, a.reference_name)}">${esc(a.title || "")}</a> · ${esc(a.subject || "")}</div></div>
            <button class="btn btn-xs btn-default" data-done="${esc(a.name)}">${__("Done")}</button></div>`;
        };
        const emails = (p.waiting_emails || []).map((w) => `<div class="ax-row"><div class="ax-when ${w.hours >= 4 ? "ax-late" : ""}">${w.hours} h</div>
            <div class="ax-main"><a href="${route(w.reference_doctype, w.reference_name)}">${esc(w.subject || w.sender || "")}</a>
              <div class="text-muted small">${esc(w.sender || "")} · ${esc(w.title || "")}</div></div>
            <button class="btn btn-xs btn-default" data-noreply="${esc(w.name)}">${__("No reply needed")}</button></div>`);
        const checklist = (p.checklist || []).map((c) => `<div class="ax-row"><div class="ax-when ${c.overdue_days ? "ax-late" : ""}">${c.overdue_days ? __("{0}d late", [c.overdue_days]) : __("Today")}</div>
            <div class="ax-main">${esc(c.item || "")} · <a href="${route("Lead", c.lead)}">${esc(c.lead_name || c.lead)}</a><div class="text-muted small">${esc(c.stage || "")}</div></div></div>`);
        const leads = (p.new_leads || []).map((n) => `<div class="ax-row"><div class="ax-when">${esc(date(n.created))}</div>
            <div class="ax-main"><a href="${route(n.doctype, n.name)}">${esc(n.title || "")}</a><div class="text-muted small">${esc(n.source || "")} · ${__(n.doctype)}</div></div></div>`);
        $body.html(`<div class="ax-sum">${tiles}</div>
            ${p.booking_url ? `<p class="text-muted">${__("Your booking link")}: <a href="${esc(p.booking_url)}" target="_blank">${esc(p.booking_url)}</a> <a href="#" class="ax-copy">${__("Copy")}</a></p>`
                : `<p class="text-muted"><a href="#" class="ax-setup-booking">${__("Create your booking link")}</a> — ${__("let clients pick a free time with you")}</p>`}
            ${section(__("Today's meetings"), meetings, __("No meetings today."))}
            ${section(__("Minutes still to write"), missing, __("All meetings have minutes."))}
            ${section(__("Client emails waiting for your reply"), emails, __("No client is waiting for you."))}
            ${section(__("CRM tasks due"), tasks, __("Nothing due. Well done."))}
            ${section(__("Checklist items due"), checklist, __("No checklist items due."))}
            ${section(__("Actions you owe"), (p.our_actions || []).map((a) => action(a, true)), __("No open actions."))}
            ${section(__("What clients promised"), (p.client_actions || []).map((a) => action(a, false)), __("Nothing due from clients."))}
            ${section(__("New leads to contact"), leads, __("No new leads waiting."))}`);
        $body.find("[data-brief]").on("click", function () { window.alphax_meeting_brief($(this).data("brief")); });
        $body.find("[data-minutes]").on("click", function () { window.alphax_meeting_minutes($(this).data("minutes"), load); });
        $body.find("[data-noreply]").on("click", function () {
            frappe.call({ method: "alphax_crm.crm.reply_watch.no_reply_needed", args: { name: $(this).data("noreply") } }).then(load);
        });
        $body.find("[data-done]").on("click", function () {
            frappe.call({ method: "alphax_crm.crm.minutes.set_action_status", args: { name: $(this).data("done"), status: "Done" } }).then(load);
        });
        $body.find(".ax-copy").on("click", (e) => { e.preventDefault(); frappe.utils.copy_to_clipboard(p.booking_url); });
        $body.find(".ax-setup-booking").on("click", (e) => {
            e.preventDefault();
            frappe.call({ method: "alphax_crm.crm.booking.setup_my_page" }).then((r) => frappe.set_route("Form", "AlphaX Booking Page", r.message));
        });
    }

    function load() {
        $body.html(`<p class="text-muted">${__("Loading…")}</p>`);
        frappe.call({ method: "alphax_crm.crm.my_day.my_day" }).then((r) => { state.plan = r.message || {}; render(); });
    }
    load();
};
