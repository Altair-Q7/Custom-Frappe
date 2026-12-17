"""Pure entitlement policy evaluation.

This module deliberately has no Frappe import. It is the small, deterministic
kernel that can be unit-tested independently of a bench and is fed by the
database-backed DocTypes.
"""

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field

# ERPNext modules every client receives. Transactions in one of these depend on
# master records in the others (Item in Stock, Customer in Selling, Account in
# Accounts), so they cannot be switched off independently.
CORE_ERPNEXT_MODULES = frozenset({
    "Accounts", "Stock", "Selling", "Buying", "Setup", "Utilities", "Portal",
    "Regional", "Communication", "ERPNext Integrations", "EDI", "Bulk Transaction",
    "Telephony",
})

# ERPNext modules the NGS Super Admin can grant or withhold.
OPTIONAL_ERPNEXT_MODULES = frozenset({
    "CRM", "Projects", "Manufacturing", "Support", "Assets", "Maintenance",
    "Quality Management", "Subcontracting",
})


def entitlement_catalogue(
    modules_by_app: Mapping[str, Iterable[str]], entitlement_apps: Iterable[str]
) -> frozenset[str]:
    """Return the modules the Super Admin can switch on and off.

    ``modules_by_app`` maps each installed app to its modules.
    ``entitlement_apps`` names the installed NGS custom apps; all of their
    modules are switchable. Frappe's modules and ERPNext's core are never
    switchable.
    """
    catalogue = set(OPTIONAL_ERPNEXT_MODULES & set(modules_by_app.get("erpnext", ())))
    for app in entitlement_apps:
        if app not in ("erpnext", "frappe"):
            catalogue.update(modules_by_app.get(app, ()))
    return frozenset(catalogue)


def blocked_modules(
    catalogue: Iterable[str], enabled: Iterable[str], *, active: bool
) -> frozenset[str]:
    """Return the switchable modules that are not granted.

    An inactive organisation has every switchable module blocked.
    """
    catalogue = frozenset(catalogue)
    return catalogue if not active else catalogue - frozenset(enabled)


@dataclass(frozen=True)
class OrganisationPolicy:
    """Effective organisation policy for one request context."""

    enabled_modules: frozenset[str] = field(default_factory=frozenset)
    enabled_features: frozenset[str] = field(default_factory=frozenset)
    role_permissions: dict[str, frozenset[str]] = field(default_factory=dict)

    def allows(
        self,
        *,
        module: str,
        feature: str | None = None,
        roles: frozenset[str] = frozenset(),
        action: str = "read",
    ) -> bool:
        """Return whether the request is allowed by the effective policy.

        Module access is the outer gate. Features can only be used when their
        parent module is enabled. A role must grant the requested action; an
        empty role set therefore cannot accidentally gain access.
        """

        if module not in self.enabled_modules:
            return False
        if feature is not None and feature not in self.enabled_features:
            return False
        return any(action in self.role_permissions.get(role, frozenset()) for role in roles)
