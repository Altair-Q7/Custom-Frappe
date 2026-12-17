frappe.ui.form.on("NGS Organisation", {
    setup(frm) {
        const grid = frm.get_field("module_entitlements").grid;
        grid.df.cannot_add_rows = true;
        grid.df.cannot_delete_rows = true;
    },

    refresh(frm) {
        frm.toggle_display("module_management", !frm.is_new());
    },
});
