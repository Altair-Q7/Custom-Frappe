"""Core ERPNext modules are always available and no longer switchable."""

import frappe

from ngs_erp.policy import CORE_ERPNEXT_MODULES


def execute():
    frappe.db.delete("NGS Module Entitlement", {
        "parenttype": "NGS Organisation",
        "module_key": ("in", sorted(CORE_ERPNEXT_MODULES)),
    })
