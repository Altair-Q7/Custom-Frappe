function renderNgsThemePreview(frm) {
    const preview = document.createElement("div");
    preview.className = "ngs-theme-preview";
    const pane = document.createElement("div");
    pane.className = "ngs-theme-preview-side";
    const title = document.createElement("strong");
    title.textContent = frm.doc.brand_name || __("Your brand");
    const content = document.createElement("div");
    content.className = "ngs-theme-preview-main";
    const button = document.createElement("span");
    button.className = "ngs-theme-preview-action";
    button.textContent = __("New Sales Order");
    const colour = /^#[0-9a-f]{6}$/i;
    if (colour.test(frm.doc.sidebar_color)) pane.style.backgroundColor = frm.doc.sidebar_color;
    if (colour.test(frm.doc.primary_color)) {
        button.style.backgroundColor = frm.doc.primary_color;
        if (CSS.supports("color", "contrast-color(#ffffff)")) {
            button.style.color = "contrast-color(" + frm.doc.primary_color + ")";
        }
    }
    if (frm.doc.logo) {
        const logo = document.createElement("img");
        logo.alt = "";
        logo.src = frm.doc.logo;
        pane.append(logo);
    }
    pane.append(title);
    content.append(button);
    preview.append(pane, content);
    frm.get_field("theme_preview").$wrapper.empty().append(preview);
}

frappe.ui.form.on("NGS Theme Settings", {
    refresh: renderNgsThemePreview,
    brand_name: renderNgsThemePreview,
    logo: renderNgsThemePreview,
    primary_color: renderNgsThemePreview,
    sidebar_color: renderNgsThemePreview,
});
