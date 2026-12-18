"""Hand a client system over: freeze its entitlements and remove NGS Super Admin."""

import frappe
from frappe import _
from frappe.installer import update_site_config

from ngs_erp.access import SUPER_ADMIN_ROLE
from ngs_erp.enforcement import (
    clear_cache, entitlement_apps, get_blocked_modules, is_locked, site_organisation, sync_module_profile,
)


def apps_to_strip() -> list[str]:
    """Installed NGS custom apps with no granted module. Remove them before handover."""
    blocked = get_blocked_modules()
    return [app for app in entitlement_apps() if set(frappe.get_module_list(app)) <= blocked]


def check_ready() -> None:
    if is_locked():
        frappe.throw(_("This site has already been handed over."))
    if not site_organisation():
        frappe.throw(_("Set the Site Organisation in NGS Desk Settings before handover."))
    if apps := apps_to_strip():
        frappe.throw(_(
            "Remove the custom apps the client was not given before handover: {0}. "
            "Uninstall them from the site and rebuild the image without them in NGS_APPS."
        ).format(", ".join(apps)))


def lock() -> list[str]:
    """Freeze the blocked modules in the site config and drop NGS Super Admin. Returns them."""
    check_ready()
    clear_cache()
    blocked = sorted(get_blocked_modules())
    frappe.local.conf.ngs_blocked_modules = blocked
    frappe.local.conf.ngs_entitlements_locked = 1
    frappe.db.delete("Has Role", {"role": SUPER_ADMIN_ROLE, "parenttype": "User"})
    sync_module_profile()
    frappe.db.commit()
    # Written only after the database changes are final, so a failure above leaves the site unlocked and retryable.
    update_site_config("ngs_blocked_modules", blocked)
    update_site_config("ngs_entitlements_locked", 1)
    frappe.clear_cache()
    return blocked
