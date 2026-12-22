// AlphaX Follow-up Schedule — normally created and edited from the Lead (Follow-ups panel), in a dialog.
frappe.ui.form.on("AlphaX Follow-up Schedule", {
    refresh(frm) {
        if (frm.is_new()) {
            frm.set_intro(__("Schedule follow-ups from the Lead (or Opportunity / PreLead): Follow-up ▸ Schedule Follow-up."), "blue");
            return;
        }
        frm.add_custom_button(__("Edit"), () => window.alphax_open_scheduler({ name: frm.doc.name, on_close: () => frm.reload_doc() })).addClass("btn-primary");
        if (frm.doc.meeting_link) frm.add_custom_button(__("Join"), () => window.open(frm.doc.meeting_link, "_blank", "noopener"));
        if (frm.doc.status === "Scheduled") {
            frm.add_custom_button(__("Log Outcome"), () => window.alphax_log_outcome(
                { doctype: frm.doc.reference_doctype, name: frm.doc.reference_name }, frm.doc.name, frm.doc.platform,
                frm.doc.subject, () => frm.reload_doc()));
        }
        if (window.alphax_meeting_minutes) {
            frm.add_custom_button(__("Minutes & Action Items"), () => window.alphax_meeting_minutes(frm.doc.name, () => frm.reload_doc()));
            frm.add_custom_button(__("Briefing"), () => window.alphax_meeting_brief(frm.doc.name));
        }
        if (frm.doc.lead) frm.add_custom_button(__("Open Lead"), () => frappe.set_route("Form", "Lead", frm.doc.lead));
        if (frm.doc.reference_doctype !== "Lead") {
            frm.add_custom_button(__("Open {0}", [__(frm.doc.reference_doctype)]), () =>
                frappe.set_route("Form", frm.doc.reference_doctype, frm.doc.reference_name));
        }
        frm.add_custom_button(__("Reminders"), () => frappe.set_route("List", "AlphaX Follow-up Reminder", { schedule: frm.doc.name }));
        // Meeting record: what actually happened
        const happened = frm.doc.actual_start || (frm.doc.start_datetime && moment(frm.doc.start_datetime).isBefore(moment()));
        if (happened) frm.add_custom_button(__("Meeting Record"), () => window.alphax_meeting_record(frm.doc.name, () => frm.reload_doc()), __("Meeting"));
        if (happened && frm.doc.online_meeting_id) {
            frm.add_custom_button(__("Fetch from {0}", [__(frm.doc.online_meeting_platform || frm.doc.platform)]), () =>
                frappe.call({ method: "alphax_crm.crm.meeting_capture.fetch_now", args: { name: frm.doc.name }, freeze: true })
                    .then(() => frm.reload_doc()), __("Meeting"));
        }
        if (frm.doc.transcript) {
            frm.add_custom_button(__("Summarise with AI"), () =>
                frappe.call({ method: "alphax_crm.crm.meeting_capture.summarise", args: { name: frm.doc.name }, freeze: true,
                    freeze_message: __("Summarising the transcript…") }).then(() => frm.reload_doc()), __("Meeting"));
        }
        if (frm.doc.capture_status) {
            const c = { "Captured": "green", "Partly captured": "orange", "Entered by hand": "blue", "Failed": "red" }[frm.doc.capture_status] || "gray";
            frm.dashboard.set_headline(`<span class="indicator ${c}">${__("Meeting record")}: ${__(frm.doc.capture_status)}</span>`
                + (frm.doc.actual_minutes ? ` · ${frm.doc.actual_minutes} ${__("min")}` : "")
                + (frm.doc.participants_joined ? ` · ${frm.doc.participants_joined} ${__("joined")}` : ""));
        }
    },
});
