"""Access to the NGS platform administration records."""

import frappe
from frappe import _

SUPER_ADMIN_ROLE = "NGS Super Admin"


def ensure_super_admin_role() -> None:
    if not frappe.db.exists("Role", SUPER_ADMIN_ROLE):
        frappe.get_doc(
            {"doctype": "Role", "role_name": SUPER_ADMIN_ROLE, "desk_access": 1}
        ).insert(ignore_permissions=True)


def is_super_admin(user: str | None = None) -> bool:
    user = user or frappe.session.user
    return user == "Administrator" or (
        bool(user) and user != "Guest" and SUPER_ADMIN_ROLE in frappe.get_roles(user)
    )


def require_super_admin() -> None:
    if not is_super_admin():
        frappe.throw(_("NGS Super Admin access is required."), frappe.PermissionError)


def organisation_has_permission(doc, user=None) -> bool:
    # In Frappe v16 this is an additional restriction on the normal DocType grants.
    return is_super_admin(user)


def organisation_query_conditions(user=None):
    return "" if is_super_admin(user) else "1=0"
