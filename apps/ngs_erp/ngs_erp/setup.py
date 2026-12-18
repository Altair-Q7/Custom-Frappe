"""Install and migrate steps for the NGS platform."""

import frappe
from frappe.permissions import add_permission, update_permission_property
from frappe.utils import cint

from ngs_erp.access import CLIENT_ADMIN_ROLE, ensure_super_admin_role

# (DocType, permission level, granted permission types) for the client's business admin.
CLIENT_ADMIN_PERMISSIONS = (
    ("User", 0, ("read", "write", "create", "email", "print", "report")),
    ("User", 1, ("read", "write")),
    ("Role", 0, ("read",)),
    ("Role Profile", 0, ("read",)),
    ("Company", 0, ("read", "write", "create")),
    ("Selling Settings", 0, ("read", "write")),
    ("Buying Settings", 0, ("read", "write")),
    ("Stock Settings", 0, ("read", "write")),
    ("Accounts Settings", 0, ("read", "write")),
)


def ensure_client_admin_permissions() -> None:
    for doctype, level, ptypes in CLIENT_ADMIN_PERMISSIONS:
        if not frappe.db.exists("DocType", doctype):
            continue
        rule = {"parent": doctype, "role": CLIENT_ADMIN_ROLE, "permlevel": level, "if_owner": 0}
        if not frappe.db.exists("Custom DocPerm", rule):
            add_permission(doctype, CLIENT_ADMIN_ROLE, level)
        current = frappe.db.get_value("Custom DocPerm", rule, list(ptypes), as_dict=True)
        for ptype in ptypes:
            if not current.get(ptype):
                update_permission_property(doctype, CLIENT_ADMIN_ROLE, level, ptype, 1, validate=False)
    frappe.clear_cache()


def ensure_theme() -> None:
    from ngs_erp.ngs_erp.doctype.ngs_theme_settings.ngs_theme_settings import DEFAULTS

    theme = frappe.get_single("NGS Theme Settings")
    if theme.brand_name:
        return
    website = frappe.get_single("Website Settings")
    values = dict(DEFAULTS)
    if website.app_name and website.app_name != "Frappe":
        values["brand_name"] = website.app_name
    if website.app_logo:
        values["login_logo"] = website.app_logo
    values["logo"] = (
        frappe.db.get_single_value("Navbar Settings", "app_logo")
        or website.app_logo
        or values["logo"]
    )
    theme.update(values)
    theme.flags.ignore_permissions = True
    theme.save()


def after_install() -> None:
    after_migrate()


def after_migrate() -> None:
    ensure_super_admin_role()
    if cint(frappe.conf.get("ngs_enable_client_admin")):
        ensure_client_admin_permissions()
    ensure_theme()
