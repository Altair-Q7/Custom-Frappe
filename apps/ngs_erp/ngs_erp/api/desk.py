"""Permission-aware data and preferences for the NGS Desk."""

import json
from datetime import timedelta

import frappe
from frappe import _
from frappe.desk.desktop import get_workspaces
from frappe.model import get_permitted_fields
from frappe.permissions import has_permission
from frappe.utils import add_months, cint, flt, getdate, nowdate, strip_html

from ngs_erp.access import is_super_admin, require_super_admin, require_unlocked
from ngs_erp.enforcement import (
    bypasses_entitlements, catalogue, get_blocked_modules, is_locked, site_organisation,
)
from ngs_erp.theme import get_theme


# Workspace titles may differ from their ERPNext module names.
MODULES = (
    ("CRM", "CRM", "heart-handshake", "Lead"),
    ("Selling", "Selling", "shopping-cart", "Sales Order"),
    ("Buying", "Buying", "shopping-bag", "Purchase Order"),
    ("Stock", "Stock", "box", "Stock Entry"),
    ("Accounting", "Accounting", "landmark", "Sales Invoice"),
    ("HR", "HR", "users", "Employee"),
    ("Projects", "Projects", "folder", "Project"),
    ("Manufacturing", "Manufacturing", "settings-2", "Work Order"),
    ("Quality", "Quality", "badge-check", "Quality Inspection"),
    ("Assets", "Assets", "layers", "Asset"),
    ("Support", "Support", "headphones", "Issue"),
)
# Sidebar entries that belong to a switchable module.
ENTITLEMENT_MODULES = {
    "CRM": "CRM", "Projects": "Projects", "Manufacturing": "Manufacturing",
    "Quality": "Quality Management", "Assets": "Assets", "Support": "Support",
}
FEATURES = {
    "show_trend": "Business trend",
    "show_activity": "Recent activity",
    "show_tasks": "My tasks",
    "show_actions": "Quick actions",
}
TRANSACTIONS = {
    "invoices": ("Sales Invoice", "posting_date", "base_net_total"),
    "orders": ("Sales Order", "transaction_date", None),
    "purchases": ("Purchase Order", "transaction_date", None),
}
QUICK_ACTIONS = (
    ("Sales Order", "New Sales Order", "shopping-cart"),
    ("Purchase Order", "New Purchase Order", "shopping-bag"),
    ("Sales Invoice", "New Invoice", "file-text"),
    ("Customer", "Add Customer", "user-plus"),
    ("Stock Entry", "Stock Entry", "box"),
    ("Payment Entry", "Record Payment", "wallet"),
)


def can_use_desk(user=None) -> bool:
    user = user or frappe.session.user
    return user == "Administrator" or (
        user != "Guest" and "Desk User" in frappe.get_roles(user)
    )


def get_home_page(user):
    return "desk/ngs-home" if can_use_desk(user) else None


def ensure_desk_access():
    if not can_use_desk():
        frappe.throw(_("Desk access is required."), frappe.PermissionError)


def can_use(doctype, permission="read"):
    return frappe.db.exists("DocType", doctype) and has_permission(
        doctype, permission, print_logs=False
    )


def navigation():
    visible = {page.title: page.name for page in get_workspaces()["pages"] if not page.is_hidden}
    return [
        {"key": key, "name": _(key), "workspace": visible.get(workspace), "icon": icon, "doctype": doctype}
        for key, workspace, icon, doctype in MODULES
        if (workspace in visible or can_use(doctype))
        and (bypasses_entitlements() or ENTITLEMENT_MODULES.get(key) not in get_blocked_modules())
    ]


def preferences():
    doc = frappe.get_single("NGS Desk Settings")
    return {
        "hidden": json.loads(doc.hidden_modules or "[]"),
        "features": {key: bool(cint(doc.get(key))) for key in FEATURES},
    }


def entitlements():
    """The site organisation's switchable modules, for the Super Admin's Module Management."""
    organisation = site_organisation()
    state = {"organisation": organisation, "locked": is_locked(), "modules": []}
    if not organisation:
        return state
    doc = frappe.get_doc("NGS Organisation", organisation)
    switchable = catalogue()
    state.update(
        organisation_name=doc.organisation_name,
        active=bool(doc.active),
        modules=[
            {"module": row.module_key, "label": _(row.module_key), "enabled": bool(row.enabled)}
            for row in doc.module_entitlements if row.module_key in switchable
        ],
    )
    return state


@frappe.whitelist(methods=["GET"])
def get_shell():
    ensure_desk_access()
    settings = preferences()
    modules = navigation()
    has_manage = is_super_admin()
    theme = get_theme()
    companies = (
        frappe.get_list("Company", fields=["name", "default_currency"], order_by="name", limit=0)
        if can_use("Company")
        else []
    )
    return {
        "brand": theme["brand_name"],
        "logo": theme["logo"],
        "companies": companies,
        "default_company": frappe.defaults.get_user_default("Company") or frappe.defaults.get_global_default("company"),
        "modules": modules,
        "can_manage": has_manage,
        "can_manage_aproch": has_manage and not is_locked() and bool(frappe.conf.get("ngs_aproch_module_control")),
        "entitlements": entitlements() if has_manage else None,
        "settings": settings,
        "feature_labels": {key: _(label) for key, label in FEATURES.items()},
        "links": {
            name: bool(can_use(name))
            for name in ("Report", "Sales Invoice", "Purchase Invoice", "Sales Order", "Purchase Order",
                         "Company", "User", "Role", "Website Settings", "System Settings", "Selling Settings",
                         "Buying Settings", "Stock Settings", "Accounts Settings", "Currency",
                         "Quotation", "Delivery Note", "Serial No", "Batch", "Timesheet")
        },
    }


@frappe.whitelist(methods=["POST"])
def save_preferences(features: str | dict[str, bool]):
    require_super_admin()
    features = frappe.parse_json(features)
    if (
        not isinstance(features, dict)
        or set(features) != set(FEATURES)
        or any(not isinstance(value, bool) for value in features.values())
    ):
        frappe.throw(_("Invalid NGS feature setting."))
    settings = frappe.get_single("NGS Desk Settings")
    for key, value in features.items():
        settings.set(key, cint(value))
    settings.save()
    return preferences()


@frappe.whitelist(methods=["POST"])
def save_navigation(hidden: str | list[str]):
    require_super_admin()
    hidden = frappe.parse_json(hidden)
    allowed = {key for key, *_ in MODULES}
    if not isinstance(hidden, list) or any(not isinstance(key, str) or key not in allowed for key in hidden):
        frappe.throw(_("Invalid navigation settings."))
    settings = frappe.get_single("NGS Desk Settings")
    settings.hidden_modules = json.dumps(sorted(set(hidden)))
    settings.save()
    return preferences()


@frappe.whitelist(methods=["POST"])
def save_entitlements(modules: str | dict[str, bool]):
    """Grant or withhold the site organisation's switchable modules."""
    require_super_admin()
    require_unlocked()
    modules = frappe.parse_json(modules)
    organisation = site_organisation()
    if not organisation:
        frappe.throw(_("Set the Site Organisation in NGS Desk Settings first."))
    if not isinstance(modules, dict) or any(not isinstance(value, bool) for value in modules.values()):
        frappe.throw(_("Invalid module entitlement setting."))
    doc = frappe.get_doc("NGS Organisation", organisation)
    rows = {row.module_key: row for row in doc.module_entitlements}
    if unknown := set(modules) - (set(rows) & catalogue()):
        frappe.throw(_("Unknown modules: {0}").format(", ".join(sorted(unknown))))
    for module, enabled in modules.items():
        rows[module].enabled = int(enabled)
    doc.save()
    return entitlements()


def periods(period, today):
    months = {"month": 1, "quarter": 3, "year": 12}.get(period)
    if not months:
        frappe.throw(_("Select a supported reporting period."))
    start = add_months(today.replace(day=1), 1 - months)
    if months == 1:
        boundaries = []
        cursor = start
        while cursor <= today:
            end = min(cursor + timedelta(days=6), today)
            boundaries.append((cursor, end, cursor.strftime("%d %b")))
            cursor = end + timedelta(days=1)
        return start, boundaries
    return start, [
        (cursor, min(add_months(cursor, 1) - timedelta(days=1), today), cursor.strftime("%b"))
        for i in range(months)
        if (cursor := add_months(start, i)) <= today
    ]


def readable(doctype, fields):
    return can_use(doctype) and set(fields).issubset(get_permitted_fields(doctype))


def measure(doctype, filters, field=None):
    columns = set(filters) | ({field} if field else set())
    if not readable(doctype, columns):
        return None
    function = {"SUM" if field else "COUNT": field or "name", "as": "value"}
    rows = frappe.get_list(doctype, fields=[function], filters=filters, order_by=None)
    return flt(rows[0].value) if rows else 0


def transaction_total(series, company, start, end):
    doctype, date_field, amount = TRANSACTIONS[series]
    return measure(doctype, {"company": company, "docstatus": 1, date_field: ("between", [start, end])}, amount)


def recent_activity(company):
    records = []
    for doctype, party in (
        ("Sales Order", "customer_name"), ("Purchase Order", "supplier_name"),
        ("Sales Invoice", "customer_name"), ("Payment Entry", "party_name"),
    ):
        if not readable(doctype, ("name", "modified", "company", party)):
            continue
        rows = frappe.get_list(
            doctype, fields=["name", "modified", party],
            filters={"company": company, "docstatus": 1}, order_by="modified desc", limit=5,
        )
        records.extend(
            {"doctype": doctype, "name": row.name, "party": row.get(party), "modified": row.modified}
            for row in rows
        )
    return sorted(records, key=lambda row: row["modified"], reverse=True)[:5]


def my_tasks():
    if not readable("ToDo", ("description", "priority", "date", "status", "allocated_to")):
        return []
    rows = frappe.get_list(
        "ToDo", fields=["name", "description", "priority", "date"],
        filters={"allocated_to": frappe.session.user, "status": "Open"}, order_by="date asc", limit=5,
    )
    return [dict(row, description=strip_html(row.description or "")[:160]) for row in rows]


@frappe.whitelist(methods=["GET"])
def get_dashboard(company: str, period: str = "month", series: str = "invoices"):
    ensure_desk_access()
    if not can_use("Company") or not frappe.get_list("Company", filters={"name": company}, pluck="name", limit=1):
        frappe.throw(_("You do not have access to this company."), frappe.PermissionError)
    if series not in TRANSACTIONS:
        frappe.throw(_("Select a supported business metric."))

    today = getdate(nowdate())
    start, buckets = periods(period, today)
    features = preferences()["features"]
    currency = frappe.db.get_value("Company", company, "default_currency")
    receivable_filters = {
        "company": company, "docstatus": 1, "outstanding_amount": (">", 0),
        "party_account_currency": currency,
    }
    return {
        "currency": currency,
        "from_date": start,
        "to_date": today,
        "metrics": {
            "invoices": transaction_total("invoices", company, start, today),
            "receivables": measure("Sales Invoice", receivable_filters, "outstanding_amount"),
            "orders": transaction_total("orders", company, start, today),
            "purchases": transaction_total("purchases", company, start, today),
        },
        "payables": measure("Purchase Invoice", receivable_filters, "outstanding_amount"),
        "trend": [
            {"label": label, "value": transaction_total(series, company, first, last)}
            for first, last, label in buckets
        ] if features["show_trend"] else [],
        "activity": recent_activity(company) if features["show_activity"] else [],
        "tasks": my_tasks() if features["show_tasks"] else [],
        "actions": [
            {"doctype": doctype, "label": _(label), "icon": icon}
            for doctype, label, icon in QUICK_ACTIONS if can_use(doctype, "create")
        ] if features["show_actions"] else [],
    }
