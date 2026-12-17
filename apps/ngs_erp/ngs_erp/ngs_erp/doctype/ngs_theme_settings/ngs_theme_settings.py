import re

import frappe
from frappe import _
from frappe.model.document import Document

from ngs_erp.access import require_super_admin, require_unlocked

DEFAULTS = {
    "brand_name": "NGS ERP",
    "logo": "/assets/ngs_erp/images/ngs-logo.png",
    "login_logo": "/assets/ngs_erp/images/ngs-logo.png",
    "primary_color": "#0b68e4",
    "sidebar_color": "#0b2744",
}
HEX_COLOUR = re.compile(r"#[0-9a-fA-F]{6}")


class NGSThemeSettings(Document):
    def validate(self):
        require_super_admin()
        require_unlocked()
        self.brand_name = (self.brand_name or "").strip()
        for field in ("primary_color", "sidebar_color"):
            if not HEX_COLOUR.fullmatch(self.get(field) or ""):
                frappe.throw(_("{0} must be a colour such as #0b68e4.").format(self.meta.get_label(field)))

    def on_update(self):
        frappe.db.set_single_value("Website Settings", {
            "app_name": self.brand_name,
            "app_logo": self.login_logo or self.logo,
        })
        frappe.db.set_single_value("Navbar Settings", "app_logo", self.logo)
        frappe.clear_cache()
