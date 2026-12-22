// AlphaX Booking Page: copy / open the link, and a sample of the free times.
frappe.ui.form.on("AlphaX Booking Page", {
    onload(frm) {
        if (frm.is_new() && !frm.doc.user) frm.set_value("user", frappe.session.user);
        if (frm.is_new() && !(frm.doc.durations || []).length) {
            frm.add_child("durations", { label: __("Intro call"), minutes: 30 });
            frm.add_child("durations", { label: __("Meeting / demo"), minutes: 60 });
            frm.refresh_field("durations");
        }
    },
    refresh(frm) {
        if (frm.is_new() || !frm.doc.page_url) return;
        frm.add_custom_button(__("Copy Link"), () => frappe.utils.copy_to_clipboard(frm.doc.page_url));
        frm.add_custom_button(__("Open Page"), () => window.open(frm.doc.page_url, "_blank"));
        frm.set_intro(frm.doc.enabled
            ? __("Share {0}. Visitors only see free times, never what you are busy with.", [`<a href="${frm.doc.page_url}" target="_blank">${frm.doc.page_url}</a>`])
            : __("Not accepting bookings: visitors see your message instead."), frm.doc.enabled ? "blue" : "orange");
    },
});
