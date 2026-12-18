"""Manage Aproch's module policy without sharing a Frappe site or database."""

import frappe
import requests
from frappe import _

from ngs_erp.access import require_super_admin, require_unlocked


METHOD = "/api/method/aproch_payments.module_controls."


@frappe.whitelist(methods=["GET"])
def get_policy():
    return _request("GET", "get_policy")


@frappe.whitelist(methods=["POST"])
def save_policy(manufacturing_enabled: bool | None = None, modules=None):
    changes = frappe.parse_json(modules) if modules is not None else {}
    if not isinstance(changes, dict) or any(type(value) is not bool for value in changes.values()):
        frappe.throw(_("Expected module names with boolean settings."))
    payload = {"modules": changes} if modules is not None else {}
    if manufacturing_enabled is not None:
        payload["manufacturing_enabled"] = manufacturing_enabled
    return _request("POST", "save_policy", payload)


def _request(method, operation, payload=None):
    require_super_admin()
    require_unlocked()
    config = frappe.conf.get("ngs_aproch_module_control") or {}
    if not config.get("url") or not config.get("token"):
        frappe.throw(_("Aproch module control is not configured."))
    try:
        response = requests.request(
            method,
            config["url"].rstrip("/") + METHOD + operation,
            headers={"Authorization": f"token {config['token']}", "Accept": "application/json"},
            json=payload,
            allow_redirects=False,
            timeout=(3, 8),
        )
        if response.status_code != 200:
            raise requests.HTTPError(response=response)
        state = response.json()["message"]
        modules = state["modules"]
        configurable = state.setdefault("configurable", ["Manufacturing"])
        if (
            state["organisation"] != "APROCH"
            or modules["CRM"] is not True
            or modules["Aproch Payments"] is not True
            or modules["Aproch Nutrition"] is not False
            or not isinstance(modules["Manufacturing"], bool)
            or not isinstance(configurable, list)
            or any(
                not isinstance(module, str)
                or module in {"CRM", "Aproch Payments", "Aproch Nutrition"}
                or type(modules.get(module)) is not bool
                for module in configurable
            )
        ):
            raise ValueError("Unexpected Aproch policy.")
        return state
    except (requests.RequestException, KeyError, TypeError, ValueError):
        frappe.throw(_("Aproch ERP did not confirm the module policy. Refresh its status before retrying."))
