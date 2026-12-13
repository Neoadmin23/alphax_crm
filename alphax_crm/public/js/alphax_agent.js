// AlphaX CRM 0.53: booking links, meeting minutes & action items, meeting briefings, Quick Capture.
(function () {
    const esc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));

    // ------------------------------------------------------------------ booking link
    window.alphax_send_booking_link = function (frm) {
        frappe.call({ method: "alphax_crm.crm.booking.booking_link", args: { reference_doctype: frm.doctype, reference_name: frm.doc.name } })
            .then((r) => {
                const m = r.message || {};
                if (m.missing) {
                    frappe.confirm(__("You have no booking page yet. Create one now with your working hours?"), () =>
                        frappe.call({ method: "alphax_crm.crm.booking.setup_my_page" }).then((x) => frappe.set_route("Form", "AlphaX Booking Page", x.message)));
                    return;
                }
                const d = new frappe.ui.Dialog({
                    title: __("Booking link for {0}", [frm.doc.lead_name || frm.doc.prospect_name || frm.doc.name]),
                    fields: [
                        { fieldtype: "HTML", options: `<p class="text-muted">${__("The client picks a free time with you; their details are already filled in. The meeting lands on this record with the online meeting, invitation and reminders.")}</p>` },
                        { fieldname: "url", fieldtype: "Data", label: __("Link"), default: m.url, read_only: 1 },
                        { fieldname: "message", fieldtype: "Small Text", label: __("Message"),
                          default: __("Hello, please pick a time that suits you for our meeting: {0}", [m.url]) + "\n\n" + "مرحباً، يرجى اختيار الوقت المناسب لاجتماعنا: " + m.url },
                    ],
                    primary_action_label: __("Copy message"),
                    primary_action(v) { frappe.utils.copy_to_clipboard(v.message); d.hide(); },
                    secondary_action_label: __("Email it"),
                    secondary_action() {
                        d.hide();
                        new frappe.views.CommunicationComposer({ doc: frm.doc, frm, recipients: frm.doc.email_id || "",
                            subject: __("Pick a time for our meeting"), message: esc(d.get_value("message")).replace(/\n/g, "<br>") });
                    },
                });
                d.show();
            });
    };

    // ------------------------------------------------------------------ briefing
    window.alphax_meeting_brief = function (name) {
        const d = new frappe.ui.Dialog({ title: __("Meeting briefing"), size: "large",
            fields: [{ fieldname: "html", fieldtype: "HTML" }] });
        const load = (ai) => {
            d.fields_dict.html.$wrapper.html(`<p class="text-muted">${ai ? __("Preparing talking points…") : __("Loading…")}</p>`);
            frappe.call({ method: "alphax_crm.crm.my_day.get_brief", args: { name, ai: ai ? 1 : 0 } })
                .then((r) => d.fields_dict.html.$wrapper.html(r.message || ""));
        };
        d.set_primary_action(__("AI talking points"), () => load(true));
        d.show();
        load(false);
    };

    // ------------------------------------------------------------------ minutes & action items
    window.alphax_meeting_minutes = function (name, after) {
        frappe.call({ method: "alphax_crm.crm.minutes.get_minutes", args: { name } }).then((r) => open_minutes(r.message, after));
    };

    function open_minutes(m, after) {
        const ours = (m.people || []).filter((p) => p.type === "Internal" && p.user).map((p) => p.user);
        const d = new frappe.ui.Dialog({
            title: __("Minutes: {0}", [m.subject || m.name]),
            size: "extra-large",
            fields: [
                { fieldname: "notes", fieldtype: "Small Text", label: __("Quick notes (for AI)"), depends_on: `eval:${m.ai ? 1 : 0}`,
                  description: __("Jot what happened in any language; AI turns it into minutes, decisions and action items for you to check.") },
                { fieldname: "ai_btn", fieldtype: "Button", label: __("Draft with AI"), depends_on: `eval:${m.ai ? 1 : 0}` },
                { fieldname: "minutes", fieldtype: "Text Editor", label: __("Minutes"), default: m.minutes },
                { fieldname: "decisions", fieldtype: "Small Text", label: __("Decisions (one per line)"), default: m.decisions },
                { fieldname: "actions", fieldtype: "Table", label: __("Action items"), cannot_add_rows: false, in_place_edit: true,
                  data: m.actions || [],
                  fields: [
                      { fieldname: "name", fieldtype: "Data", hidden: 1 },
                      { fieldname: "action", fieldtype: "Data", label: __("Action"), in_list_view: 1, columns: 4, reqd: 1 },
                      { fieldname: "side", fieldtype: "Select", label: __("By"), options: "Us\nClient", default: "Us", in_list_view: 1, columns: 1 },
                      { fieldname: "owner_user", fieldtype: "Link", options: "User", label: __("Our owner"), in_list_view: 1, columns: 2 },
                      { fieldname: "client_person", fieldtype: "Data", label: __("Client person"), in_list_view: 1, columns: 1 },
                      { fieldname: "due_date", fieldtype: "Date", label: __("Due"), in_list_view: 1, columns: 1 },
                      { fieldname: "status", fieldtype: "Select", options: "Open\nDone\nDropped", default: "Open", label: __("Status"), in_list_view: 1, columns: 1 },
                  ] },
                { fieldname: "exp_sec", fieldtype: "Section Break", label: __("Expenses"), collapsible: 1, collapsible_depends_on: `eval:${(m.expenses || []).length}` },
                { fieldname: "expenses", fieldtype: "Table", label: __("Expenses"), data: m.expenses || [], in_place_edit: true,
                  fields: [
                      { fieldname: "expense_type", fieldtype: "Select", options: "Travel\nFuel\nFood\nLodging\nParking\nGift\nOther", default: "Travel", label: __("Type"), in_list_view: 1, columns: 2 },
                      { fieldname: "amount", fieldtype: "Currency", label: __("Amount"), in_list_view: 1, columns: 2 },
                      { fieldname: "paid_by", fieldtype: "Link", options: "User", label: __("Paid by"), in_list_view: 1, columns: 2 },
                      { fieldname: "note", fieldtype: "Data", label: __("Note"), in_list_view: 1, columns: 4 },
                  ] },
                { fieldname: "send_sec", fieldtype: "Section Break" },
                { fieldname: "include_client", fieldtype: "Check", label: __("Send to the client too"), default: 1 },
                { fieldname: "sent", fieldtype: "HTML", options: m.minutes_sent_on ? `<p class="text-muted">${__("Last sent {0}", [frappe.datetime.str_to_user(m.minutes_sent_on)])}</p>` : "" },
            ],
            primary_action_label: __("Save & Send"),
            primary_action: (v) => save(v, 1),
            secondary_action_label: __("Save"),
            secondary_action: () => save(d.get_values(true), 0),
        });
        const values = () => {
            const v = d.get_values(true);
            v.actions = (d.fields_dict.actions.grid.get_data() || []).filter((a) => (a.action || "").trim());
            v.expenses = (d.fields_dict.expenses.grid.get_data() || []).filter((e) => flt(e.amount) > 0);
            return v;
        };
        function save(_v, send) {
            const v = values();
            frappe.call({ method: "alphax_crm.crm.minutes.save_minutes", freeze: true,
                args: { name: m.name, data: { minutes: v.minutes, decisions: v.decisions, actions: v.actions, expenses: v.expenses },
                        send, include_client: v.include_client ? 1 : 0 } })
                .then((r) => {
                    d.hide();
                    const out = r.message || {};
                    frappe.show_alert({ message: out.sent_to ? __("Minutes sent to {0}", [out.sent_to.join(", ")]) : __("Minutes saved"), indicator: "green" });
                    after && after();
                });
        }
        d.fields_dict.ai_btn && d.fields_dict.ai_btn.$input && d.fields_dict.ai_btn.$input.on("click", () => {
            frappe.call({ method: "alphax_crm.crm.minutes.ai_draft", args: { name: m.name, notes: d.get_value("notes") },
                freeze: true, freeze_message: __("Drafting minutes…") })
                .then((r) => {
                    const x = r.message || {};
                    if (x.minutes) d.set_value("minutes", x.minutes);
                    if (x.decisions) d.set_value("decisions", x.decisions);
                    if ((x.actions || []).length) {
                        const grid = d.fields_dict.actions;
                        grid.df.data = (grid.get_data() || []).concat(x.actions);
                        grid.grid.refresh();
                    }
                    frappe.show_alert({ message: __("Draft ready: check it before sending."), indicator: "blue" });
                });
        });
        if (ours.length) d.fields_dict.actions.grid.get_field("owner_user").get_query = () => ({ filters: { name: ["in", ours.concat([m.organizer])] } });
        d.show();
    }

    // ------------------------------------------------------------------ Quick Capture
    window.alphax_quick_capture = function (create_as) {
        const d = new frappe.ui.Dialog({
            title: __("Quick Capture"),
            fields: [
                { fieldname: "text", fieldtype: "Small Text", label: __("Paste anything"),
                  description: __("An email signature, business card text, WhatsApp message or enquiry. AlphaX reads the contact details.") },
                { fieldname: "read_btn", fieldtype: "Button", label: __("Read details") },
                { fieldname: "card_photo", fieldtype: "Attach Image", label: __("…or a business-card photo"),
                  description: __("Take or upload a photo of the card; AlphaX AI reads it (needs a model that accepts images). The photo is kept on the record.") },
                { fieldname: "photo_btn", fieldtype: "Button", label: __("Read card photo") },
                { fieldname: "match", fieldtype: "HTML" },
                { fieldname: "sb", fieldtype: "Section Break" },
                { fieldname: "full_name", fieldtype: "Data", label: __("Name") },
                { fieldname: "company", fieldtype: "Data", label: __("Company") },
                { fieldname: "job_title", fieldtype: "Data", label: __("Job title") },
                { fieldname: "cb", fieldtype: "Column Break" },
                { fieldname: "email", fieldtype: "Data", label: __("Email"), options: "Email" },
                { fieldname: "mobile", fieldtype: "Data", label: __("Mobile") },
                { fieldname: "website", fieldtype: "Data", label: __("Website") },
                { fieldname: "sb2", fieldtype: "Section Break" },
                { fieldname: "notes", fieldtype: "Small Text", label: __("What they need") },
                { fieldname: "create_as", fieldtype: "Select", label: __("Create as"), options: "AlphaX PreLead\nLead", default: create_as || "AlphaX PreLead" },
            ],
            primary_action_label: __("Save"),
            primary_action(v) {
                v.file_url = v.card_photo || null;
                frappe.call({ method: "alphax_crm.crm.intake.quick_save", args: { fields: v, create_as: v.create_as }, freeze: true })
                    .then((r) => {
                        const x = r.message || {};
                        d.hide();
                        frappe.show_alert({ message: x.status === "Updated" ? __("Matched an existing record: details added") : __("Created"), indicator: "green" });
                        if (x.doctype && x.name) frappe.set_route("Form", x.doctype, x.name);
                    });
            },
        });
        const fill = (x) => {
            ["full_name", "company", "job_title", "email", "mobile", "website", "notes"].forEach((k) => { if (x[k]) d.set_value(k, x[k]); });
            d.fields_dict.match.$wrapper.html(x.match
                ? `<div class="alert alert-warning">${__("Already in the CRM:")} <a href="/app/${frappe.router.slug(x.match.doctype)}/${encodeURIComponent(x.match.name)}">${esc(x.match.name)}</a>. ${__("Saving adds the new details to it instead of creating a duplicate.")}</div>`
                : "");
        };
        d.fields_dict.photo_btn.$input.on("click", () => {
            const url = d.get_value("card_photo");
            if (!url) { frappe.show_alert({ message: __("Attach the photo first"), indicator: "orange" }); return; }
            frappe.call({ method: "alphax_crm.crm.intake.quick_extract_image", args: { file_url: url }, freeze: true,
                freeze_message: __("Reading the card…") }).then((r) => fill(r.message || {}));
        });
        d.fields_dict.read_btn.$input.on("click", () => {
            const text = d.get_value("text");
            if (!text) return;
            frappe.call({ method: "alphax_crm.crm.intake.quick_extract", args: { text }, freeze: true, freeze_message: __("Reading…") })
                .then((r) => {
                    const x = r.message || {};
                    ["full_name", "company", "job_title", "email", "mobile", "website", "notes"].forEach((k) => { if (x[k]) d.set_value(k, x[k]); });
                    d.fields_dict.match.$wrapper.html(x.match
                        ? `<div class="alert alert-warning">${__("Already in the CRM:")} <a href="/app/${frappe.router.slug(x.match.doctype)}/${encodeURIComponent(x.match.name)}">${esc(x.match.name)}</a>. ${__("Saving adds the new details to it instead of creating a duplicate.")}</div>`
                        : "");
                });
        });
        d.show();
    };
})();

// ------------------------------------------------------------------ 0.54: stage playbook panel on the Lead
window.alphax_render_playbook = function (frm) {
    if (frm.is_new()) return;
    frappe.call({ method: "alphax_crm.crm.playbook.get_playbook", args: { lead: frm.doc.name } }).then((r) => {
        const p = r.message || {};
        frm.dashboard.wrapper.find(".ax-playbook-section").remove();
        if (!p.items || !p.items.length) return;
        const esc = (s) => frappe.utils.escape_html(s == null ? "" : String(s));
        const pct = p.total ? Math.round((100 * p.done) / p.total) : 0;
        const rows = p.items.map((i) => `<div style="display:flex;gap:8px;align-items:flex-start;padding:4px 0">
            <input type="checkbox" data-check="${esc(i.name)}" ${i.done ? "checked" : ""} ${p.can_write ? "" : "disabled"} style="margin-top:3px">
            <div style="flex:1"><span style="${i.done ? "text-decoration:line-through;color:var(--text-muted)" : ""}">${esc(i.item)}</span>
              ${i.required ? `<span class="indicator-pill orange" style="margin-left:6px">${__("Required")}</span>` : ""}
              ${i.overdue ? `<span class="indicator-pill red" style="margin-left:6px">${__("Overdue")}</span>` : ""}
              ${i.due_date && !i.done ? `<span class="text-muted small"> · ${__("due")} ${frappe.datetime.str_to_user(i.due_date)}</span>` : ""}
              ${i.done ? `<span class="text-muted small"> · ${esc(i.done_by_name)}</span>` : ""}
              ${i.help ? `<div class="text-muted small">${esc(i.help)}</div>` : ""}</div></div>`).join("");
        const html = `<div class="ax-playbook" style="padding:6px 0">
            <div style="display:flex;justify-content:space-between;align-items:center">
              <b>${__("Playbook")}: ${esc(p.stage)}</b><span class="text-muted">${p.done}/${p.total}</span></div>
            <div style="height:6px;background:var(--gray-200);border-radius:4px;margin:6px 0"><div style="height:6px;width:${pct}%;background:var(--green-500);border-radius:4px"></div></div>
            ${p.goal ? `<div class="text-muted" style="margin-bottom:6px">${__("Goal")}: ${esc(p.goal)}</div>` : ""}
            ${rows}
            ${p.guidance ? `<details style="margin-top:6px"><summary class="text-muted">${__("How to win this stage")}</summary><div style="margin-top:6px">${p.guidance}</div></details>` : ""}
        </div>`;
        const section = frm.dashboard.add_section(html, __("Playbook"), "ax-playbook-section");
        (section && section.find ? section : frm.dashboard.wrapper).find("[data-check]").on("change", function () {
            frappe.call({ method: "alphax_crm.crm.playbook.set_check", args: { name: $(this).data("check"), done: this.checked ? 1 : 0 } })
                .then(() => window.alphax_render_playbook(frm));
        });
        frm.dashboard.show();
    });
};

// ------------------------------------------------------------------ 0.54: deal risk on the Lead
window.alphax_render_risk = function (frm) {
    if (frm.is_new()) return;
    frappe.call({ method: "alphax_crm.crm.risk.get_risk", args: { lead: frm.doc.name } }).then((r) => {
        const x = r.message || {};
        if (!x.level || x.level === "Low") return;
        const reasons = (x.reasons || []).map((s) => frappe.utils.escape_html(s)).join(" · ");
        frm.dashboard.add_comment(`<b>${__("Deal risk")}: ${__(x.level)} (${x.score})</b> — ${reasons}`, x.level === "High" ? "red" : "orange", true);
    });
};
