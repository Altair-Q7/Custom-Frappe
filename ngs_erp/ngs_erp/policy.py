"""Pure entitlement policy evaluation.

This module deliberately has no Frappe import. It is the small, deterministic
kernel that can be unit-tested independently of a bench and later fed by
database-backed DocTypes.
"""

from dataclasses import dataclass, field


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

