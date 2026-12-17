"""NGS module policy and its Super Admin API."""

import frappe
from frappe import _

from ngs_erp.access import require_super_admin
from ngs_erp.ngs_erp.doctype.ngs_organisation.ngs_organisation import installed_module_keys
from ngs_erp.policy import OrganisationPolicy


def can_access(policy: OrganisationPolicy, *, module: str, feature: str | None = None,
               roles: frozenset[str] = frozenset(), action: str = "read") -> bool:
    return policy.allows(module=module, feature=feature, roles=roles, action=action)


@frappe.whitelist(methods=["GET"])
def get_module_entitlements(organisation: str) -> dict:
    require_super_admin()
    doc = frappe.get_doc("NGS Organisation", organisation)
    doc.check_permission("read")
    installed = installed_module_keys()
    return {
        "organisation": doc.name,
        "active": bool(doc.active),
        "modules": [
            {
                "module": row.module_key,
                "enabled": bool(row.enabled),
                "effective": bool(doc.active and row.enabled and row.module_key in installed),
            }
            for row in doc.module_entitlements
        ],
    }


def require_module_enabled(organisation: str, module: str) -> None:
    """Require a configured module in an NGS administration operation."""
    entitlements = get_module_entitlements(organisation)
    if not any(row["module"] == module and row["effective"] for row in entitlements["modules"]):
        frappe.throw(_("This module is disabled for the organisation."), frappe.PermissionError)

