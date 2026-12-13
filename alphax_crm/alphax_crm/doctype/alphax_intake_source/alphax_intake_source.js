// AlphaX Intake Source: copy the key, issue a new one, and a ready-to-run test call.
frappe.ui.form.on("AlphaX Intake Source", {
    refresh(frm) {
        if (frm.is_new()) {
            frm.set_intro(__("Save to get the API key for this source."), "blue");
            return;
        }
        frm.add_custom_button(__("Copy API Key"), () => frappe.utils.copy_to_clipboard(frm.doc.api_key));
        frm.add_custom_button(__("New API Key"), () => frappe.confirm(
            __("Issue a new key? The old key stops working immediately; update the website or app that sends leads."),
            () => frappe.call({ method: "alphax_crm.alphax_crm.doctype.alphax_intake_source.alphax_intake_source.new_key",
                args: { name: frm.doc.name } }).then(() => frm.reload_doc())));
        frm.add_custom_button(__("Test Command"), () => {
            const body = JSON.stringify({ request_id: "test-" + Date.now(), full_name: "Test Lead", company: "Test Co",
                email: "test.lead@example.com", mobile: "0551234567", notes: "Sent from the test command" });
            const sig = frm.doc.require_signature ? ` \\\n  -H "X-AlphaX-Signature: <hex HMAC-SHA256 of the body>"` : "";
            const cmd = `curl -X POST "${frm.doc.endpoint}" \\\n  -H "Content-Type: application/json" \\\n  -H "X-AlphaX-Key: ${frm.doc.api_key}"${sig} \\\n  -d '${body}'`;
            frappe.msgprint({ title: __("Test the connection"), wide: true,
                message: `<p>${__("Run this from any computer. A PreLead/Lead named Test Lead appears and the call is logged in AlphaX Lead Initiation.")}</p><pre style="white-space:pre-wrap">${frappe.utils.escape_html(cmd)}</pre>` });
        });
        frm.add_custom_button(__("Intake Log"), () => frappe.set_route("List", "AlphaX Lead Initiation", { intake_source: frm.doc.name }));
    },
});
