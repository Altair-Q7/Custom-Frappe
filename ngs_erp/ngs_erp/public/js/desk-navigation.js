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
