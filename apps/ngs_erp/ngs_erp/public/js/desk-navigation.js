// Apply the site's NGS Theme Settings (validated colours from the boot session).
$(function () {
    const theme = frappe.boot?.ngs_theme;
    if (!theme?.css || document.getElementById("ngs-theme")) return;
    const style = document.createElement("style");
    style.id = "ngs-theme";
    style.textContent = theme.css;
    document.head.append(style);
});

// A single home link in Frappe's native sidebar for users coming from an ERPNext form or report.
$(document).on("page-change.ngs-erp", function () {
    requestAnimationFrame(() => {
        const band = document.querySelector(".body-sidebar .standard-items-band");
        if (!band || band.querySelector(".ngs-native-home")) return;
        const link = document.createElement("a");
        link.className = "ngs-native-home";
        link.href = "/desk/ngs-home";
        const icon = document.createElement("span");
        icon.setAttribute("aria-hidden", "true");
        icon.innerHTML = frappe.utils.icon("home", "sm");
        const label = document.createElement("span");
        label.textContent = __("NGS Home");
        link.append(icon, label);
        band.prepend(link);
    });
});
