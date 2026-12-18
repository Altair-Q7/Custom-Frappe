"""Server-side enforcement of the site's NGS module entitlements.

The site's organisation (NGS Desk Settings → Site Organisation) decides which
switchable modules are granted. Every other switchable module is blocked:

* single documents: the ``has_permission`` hook denies them,
* lists, link search and reports: the ``permission_query_conditions`` hook
  returns no rows,
* direct API, form, report and page requests: ``guard_request`` refuses them,
* navigation: the ``NGS Client Entitlements`` Module Profile hides them.

The Administrator user bypasses Frappe's permission checks and is kept by NGS.
After handover the blocked list is frozen in the site config.
"""

import re
from urllib.parse import unquote

import frappe
from frappe import _

from ngs_erp.policy import blocked_modules, entitlement_catalogue

CACHE_KEY = "ngs_erp:blocked_modules"
MODULE_PROFILE = "NGS Client Entitlements"
# DocTypes whose records belong to the module named in their own `module` field.
MODULE_FIELD_DOCTYPES = frozenset({
    "Report", "Page", "Workspace", "Dashboard", "Dashboard Chart", "Number Card",
    "Print Format", "Module Onboarding",
})
# Whitelisted methods that open a DocType, report or page by name.
DOCTYPE_METHODS = frozenset({
    "frappe.desk.form.load.getdoctype",
    "frappe.desk.form.load.getdoc",
    "frappe.desk.reportview.get",
    "frappe.desk.reportview.get_list",
    "frappe.desk.reportview.get_count",
    "frappe.desk.reportview.export_query",
    "frappe.client.get",
    "frappe.client.get_list",
    "frappe.client.get_count",
    "frappe.client.get_value",
    "frappe.client.insert",
    "frappe.client.save",
    "frappe.client.set_value",
    "frappe.client.delete",
})
REPORT_METHODS = frozenset({
    "frappe.desk.query_report.run",
    "frappe.desk.query_report.get_script",
    "frappe.desk.query_report.export_query",
})
PAGE_METHODS = frozenset({"frappe.desk.desk_page.getpage"})
RESOURCE_PATH = re.compile(r"^/api/(?:resource|v2/document|v2/doctype)/([^/]+)")
METHOD_PATH = re.compile(r"^/api/(?:v2/)?method/([^/]+)")


# Settings and catalogue -------------------------------------------------------

def is_locked() -> bool:
    return bool(frappe.conf.get("ngs_entitlements_locked"))


def site_organisation() -> str | None:
    try:
        return frappe.db.get_single_value("NGS Desk Settings", "site_organisation") or None
    except frappe.DoesNotExistError:
        # The app's DocTypes are not synced yet (during installation).
        return None


def entitlement_apps() -> list[str]:
    """Installed NGS custom apps whose modules are switchable."""
    return [
        app for app in frappe.get_installed_apps()
        if any(frappe.get_hooks("ngs_entitlement_app", app_name=app))
    ]


def catalogue() -> frozenset[str]:
    custom_apps = entitlement_apps()
    installed = set(frappe.get_installed_apps())
    modules_by_app = {app: frappe.get_module_list(app) for app in ("erpnext", *custom_apps) if app in installed}
    return entitlement_catalogue(modules_by_app, custom_apps)


def _compute_blocked() -> list[str]:
    if is_locked():
        return sorted(frappe.conf.get("ngs_blocked_modules") or [])
    organisation = site_organisation()
    if not organisation:
        return []
    active = frappe.db.get_value("NGS Organisation", organisation, "active")
    if active is None:
        return []
    enabled = frappe.get_all(
        "NGS Module Entitlement",
        filters={"parent": organisation, "parenttype": "NGS Organisation", "enabled": 1},
        pluck="module_key",
    )
    return sorted(blocked_modules(catalogue(), enabled, active=bool(active)))


def get_blocked_modules() -> frozenset[str]:
    if (cached := getattr(frappe.local, "ngs_blocked_modules", None)) is not None:
        return cached
    blocked = frozenset(frappe.cache.get_value(CACHE_KEY, generator=_compute_blocked) or ())
    frappe.local.ngs_blocked_modules = blocked
    return blocked


def _delete_cached() -> None:
    frappe.cache.delete_value(CACHE_KEY)
    frappe.local.ngs_blocked_modules = None


def clear_cache() -> None:
    _delete_cached()
    # A value rebuilt inside this transaction may be stale (concurrent request)
    # or never committed (rollback), so drop it again once the outcome is final.
    frappe.db.after_commit.add(_delete_cached)
    frappe.db.after_rollback.add(_delete_cached)


# Module lookup ----------------------------------------------------------------

def doctype_module(doctype: str) -> str | None:
    try:
        return frappe.get_meta(doctype).module
    except frappe.DoesNotExistError:
        return None


def is_doctype_blocked(doctype: str | None) -> bool:
    blocked = get_blocked_modules()
    return bool(blocked and doctype and doctype_module(doctype) in blocked)


def document_module(doc) -> str | None:
    if doc.doctype in MODULE_FIELD_DOCTYPES and doc.get("module"):
        return doc.get("module")
    if doc.get("parenttype") and frappe.get_meta(doc.doctype).istable:
        return doctype_module(doc.parenttype)
    return doctype_module(doc.doctype)


def bypasses_entitlements(user: str | None = None) -> bool:
    return (user or frappe.session.user) == "Administrator"


# Permission hooks -------------------------------------------------------------

def has_permission(doc, ptype=None, user=None, debug=False, **kwargs):
    """Deny any document that belongs to a blocked module."""
    if bypasses_entitlements(user) or not get_blocked_modules():
        return True
    return document_module(doc) not in get_blocked_modules()


def query_conditions(user=None, doctype=None, **kwargs) -> str:
    """Return no rows of a blocked DocType, nor blocked reports and pages."""
    blocked = get_blocked_modules()
    if bypasses_entitlements(user) or not blocked or not doctype:
        return ""
    if doctype_module(doctype) in blocked:
        return "1=0"
    if doctype in MODULE_FIELD_DOCTYPES:
        modules = ", ".join(frappe.db.escape(module) for module in sorted(blocked))
        return f"ifnull(`tab{doctype}`.`module`, '') not in ({modules})"
    return ""


def _deny(what: str) -> None:
    frappe.throw(
        _("{0} is not part of your subscription.").format(_(what)),
        frappe.PermissionError,
        title=_("Module not enabled"),
    )


def guard_request() -> None:
    """Refuse direct requests for blocked DocTypes, reports and pages."""
    request = getattr(frappe.local, "request", None)
    if not request or bypasses_entitlements() or not get_blocked_modules():
        return
    path = request.path or ""
    if match := RESOURCE_PATH.match(path):
        doctype = unquote(match.group(1))
        if is_doctype_blocked(doctype):
            _deny(doctype)
        return
    match = METHOD_PATH.match(path)
    method = match.group(1) if match else frappe.form_dict.get("cmd")
    if not method:
        return
    form = frappe.form_dict
    if method in DOCTYPE_METHODS:
        doctype = form.get("doctype") or (frappe.parse_json(form.get("doc") or "{}") or {}).get("doctype")
        if is_doctype_blocked(doctype):
            _deny(doctype)
    elif method in REPORT_METHODS and form.get("report_name"):
        report = frappe.db.get_value("Report", form.report_name, ["module", "ref_doctype"], as_dict=True)
        if report and (report.module in get_blocked_modules() or is_doctype_blocked(report.ref_doctype)):
            _deny(form.report_name)
    elif method in PAGE_METHODS and form.get("name"):
        if frappe.db.get_value("Page", form.name, "module") in get_blocked_modules():
            _deny(form.name)


# Navigation hiding ------------------------------------------------------------

def blocked_module_defs() -> list[str]:
    blocked = get_blocked_modules()
    return sorted(m for m in blocked if frappe.db.exists("Module Def", m))


def apply_module_profile(user) -> None:
    """Give every desk user, except Administrator, the entitlement profile."""
    if user.name == "Administrator" or user.user_type != "System User":
        return
    if not frappe.db.exists("Module Profile", MODULE_PROFILE):
        return
    user.module_profile = MODULE_PROFILE
    user.set("block_modules", [{"module": module} for module in blocked_module_defs()])


def sync_module_profile() -> None:
    """Mirror the blocked modules into the Module Profile and every desk user."""
    clear_cache()
    modules = blocked_module_defs()
    # The profile is written directly: Module Profile.on_update locks the record
    # and queues its own user update, which would refuse a second change made
    # before the queue runs. The users are updated below instead.
    changed = True
    if frappe.db.exists("Module Profile", MODULE_PROFILE):
        profile = frappe.get_doc("Module Profile", MODULE_PROFILE)
        changed = sorted(row.module for row in profile.block_modules) != modules
        if changed:
            profile.set("block_modules", [{"module": module} for module in modules])
            profile.update_child_table("block_modules")
    else:
        profile = frappe.new_doc("Module Profile")
        profile.name = profile.module_profile_name = MODULE_PROFILE
        profile.set("block_modules", [{"module": module} for module in modules])
        profile.db_insert()
        for row in profile.block_modules:
            row.db_insert()
    profile.clear_cache()

    filters = {"user_type": "System User", "name": ("not in", ("Administrator", "Guest"))}
    if not changed:
        # Users saved since the last change already carry the profile (User validate hook).
        filters["module_profile"] = ("!=", MODULE_PROFILE)
    users = frappe.get_all("User", filters=filters, pluck="name")
    for name in users:
        user = frappe.get_doc("User", name)
        current = sorted(row.module for row in user.block_modules)
        if user.module_profile != MODULE_PROFILE or current != modules:
            user.flags.ngs_entitlement_sync = True
            user.save(ignore_permissions=True)
