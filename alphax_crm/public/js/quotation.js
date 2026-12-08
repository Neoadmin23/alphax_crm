// AlphaX AI on Quotation: draft a polite expiry reminder (a person approves it before sending).
frappe.ui.form.on("Quotation", {
    refresh(frm) {
        if (frm.doc.docstatus !== 1 || !frappe.boot.alphax_ai) return;
        frm.add_custom_button(__("Draft Expiry Reminder"), () => {
            frappe.prompt(
                [{ fieldname: "language", fieldtype: "Select", label: __("Language"), options: "\nEnglish\nArabic", description: __("Leave blank to match the lead’s language.") }],
                (v) => frappe.call({
                    method: "alphax_crm.ai.sales.api_draft_quotation_reminder",
                    args: { quotation: frm.doc.name, language: v.language },
                    freeze: true,
                    freeze_message: __("Writing the reminder…"),
                }).then((r) => r.message && frappe.set_route("Form", "AlphaX Email Draft", r.message)),
                __("Draft Expiry Reminder"),
                __("Draft")
            );
        }, __("AlphaX AI"));
    },
});


// 0.52.2: a quotation can be made only for an approved Lead (checked again on save / approve / submit).
function alphax_quotation_gate(frm) {
    if (frm.doc.docstatus !== 0 || frm.doc.quotation_to !== "Lead" || !frm.doc.party_name) {
        frm.dashboard && frm.dashboard.clear_comment && frm.__ax_gate && frm.dashboard.clear_comment();
        frm.__ax_gate = false;
        return;
    }
    frappe.call({ method: "alphax_crm.crm.process_stages.quotation_gate", args: { lead: frm.doc.party_name } }).then((r) => {
        const g = r.message || {};
        if (g.allowed) { frm.__ax_gate = false; return; }
        frm.__ax_gate = true;
        frm.dashboard.add_comment(__("Lead {0} is not approved (state: {1}). This quotation cannot be saved, approved or submitted until it is.",
            [frappe.utils.escape_html(frm.doc.party_name), frappe.utils.escape_html(g.state || "")]), "red", true);
        if (frm.is_new() && !frm.__ax_gate_told) {
            frm.__ax_gate_told = true;
            frappe.msgprint({ title: g.title, message: g.message, indicator: "red" });
        }
    });
}

frappe.ui.form.on("Quotation", {
    onload_post_render(frm) { try { alphax_quotation_gate(frm); } catch (e) { console.warn("AlphaX quotation gate", e); } },
    party_name(frm) { frm.__ax_gate_told = false; try { alphax_quotation_gate(frm); } catch (e) { console.warn(e); } },
    quotation_to(frm) { try { alphax_quotation_gate(frm); } catch (e) { console.warn(e); } },
});
