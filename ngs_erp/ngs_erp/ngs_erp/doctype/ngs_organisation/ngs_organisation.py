import re

import frappe
from frappe import _
from frappe.model.document import Document

from ngs_erp.access import require_super_admin


def installed_module_keys() -> frozenset[str]:
    return frozenset(frappe.get_module_list("erpnext"))


class NGSOrganisation(Document):
    def before_naming(self):
        self.organisation_code = (self.organisation_code or "").strip().upper()

    def validate(self):
        require_super_admin()
        if not re.fullmatch(r"[A-Z][A-Z0-9-]{1,31}", self.organisation_code or ""):
            frappe.throw(_("Use 2–32 uppercase letters, digits or hyphens, starting with a letter."))

        previous = self.get_doc_before_save()
        if previous and self.organisation_code != previous.organisation_code:
            frappe.throw(_("The organisation code is permanent."))
        self.organisation_name = (self.organisation_name or "").strip()

        self.validate_module_entitlements(previous)

    def validate_module_entitlements(self, previous):
        installed = installed_module_keys()
        previous_rows = {
            row.module_key: row.name
            for row in (previous.module_entitlements if previous else ())
        }
        seen = set()
        for row in self.get("module_entitlements", []):
            module = row.module_key
            if module in seen:
                frappe.throw(_("Each ERPNext module can appear only once."))
            seen.add(module)

            if module in previous_rows:
                if row.name != previous_rows[module]:
                    frappe.throw(_("An existing entitlement row cannot be replaced."))
                if module not in installed and row.enabled:
                    frappe.throw(_("A retired ERPNext module cannot be enabled."))
            elif module not in installed:
                frappe.throw(_("Select a module supplied by the installed ERPNext app."))
            elif row.name and frappe.db.exists(row.doctype, row.name):
                frappe.throw(_("An entitlement row cannot be transferred between organisations."))

        if previous_rows.keys() - seen:
            frappe.throw(_("Disable an entitlement instead of removing its row."))

        for module in sorted(installed - seen):
            self.append("module_entitlements", {"module_key": module, "enabled": 0})

    def validate_share(self, docshare):
        frappe.throw(_("Organisation administration records cannot be shared."), frappe.PermissionError)

    def before_rename(self, old, new, merge=False):
        frappe.throw(_("The organisation code is permanent."))

    def on_trash(self):
        frappe.throw(_("Deactivate the organisation to preserve its entitlement history."))
