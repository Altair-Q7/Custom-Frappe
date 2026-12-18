"""NGS roles: NGS Super Admin (NGS staff) and NGS Client Admin (the client)."""

import frappe
from frappe import _

SUPER_ADMIN_ROLE = "NGS Super Admin"
CLIENT_ADMIN_ROLE = "NGS Client Admin"
# Roles only Administrator or an NGS Super Admin may grant. Script Manager can
# write raw-SQL Query Reports, which bypass every permission check.
PROTECTED_ROLES = frozenset({
    "Administrator", "System Manager", "Script Manager", SUPER_ADMIN_ROLE, CLIENT_ADMIN_ROLE,
})
# Users holding these roles can only be changed by Administrator, an NGS Super Admin or themselves.
PROTECTED_TARGET_ROLES = frozenset({"Administrator", "System Manager", SUPER_ADMIN_ROLE})


def ensure_super_admin_role() -> None:
    for role in (SUPER_ADMIN_ROLE, CLIENT_ADMIN_ROLE):
        if not frappe.db.exists("Role", role):
            frappe.get_doc({"doctype": "Role", "role_name": role, "desk_access": 1}).insert(
                ignore_permissions=True
            )


def is_super_admin(user: str | None = None) -> bool:
    user = user or frappe.session.user
    return user == "Administrator" or (
        bool(user) and user != "Guest" and SUPER_ADMIN_ROLE in frappe.get_roles(user)
    )


def require_super_admin() -> None:
    if not is_super_admin():
        frappe.throw(_("NGS Super Admin access is required."), frappe.PermissionError)


def require_unlocked() -> None:
    from ngs_erp.enforcement import is_locked

    if is_locked():
        frappe.throw(
            _("This system has been handed over. Its module entitlements and theme are locked."),
            frappe.PermissionError,
        )


def organisation_has_permission(doc, user=None, **kwargs) -> bool:
    # In Frappe v16 this is an additional restriction on the normal DocType grants.
    return is_super_admin(user)


def organisation_query_conditions(user=None, **kwargs):
    return "" if is_super_admin(user) else "1=0"


def guard_user_changes(user) -> None:
    """Stop a client admin from granting or editing privileged access."""
    actor = frappe.session.user
    if frappe.flags.in_install or frappe.flags.in_migrate or is_super_admin(actor):
        return
    previous = user.get_doc_before_save()
    old_roles = {row.role for row in previous.roles} if previous else set()
    new_roles = {row.role for row in user.roles}
    if user.name != actor and (user.name == "Administrator" or old_roles & PROTECTED_TARGET_ROLES):
        frappe.throw(_("Only NGS can change this user."), frappe.PermissionError)
    if granted := sorted((new_roles - old_roles) & PROTECTED_ROLES):
        frappe.throw(
            _("Only NGS can grant these roles: {0}").format(", ".join(granted)),
            frappe.PermissionError,
        )


def on_user_validate(user, method=None) -> None:
    from ngs_erp.enforcement import apply_module_profile

    if not user.flags.ngs_entitlement_sync:
        guard_user_changes(user)
    apply_module_profile(user)
