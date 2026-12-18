import unittest

from ngs_erp.policy import (
    CORE_ERPNEXT_MODULES, OPTIONAL_ERPNEXT_MODULES, blocked_modules, entitlement_catalogue,
)

ERPNEXT = sorted(CORE_ERPNEXT_MODULES | OPTIONAL_ERPNEXT_MODULES)


class TestEntitlementCatalogue(unittest.TestCase):
    def test_core_and_optional_sets_do_not_overlap(self):
        self.assertFalse(CORE_ERPNEXT_MODULES & OPTIONAL_ERPNEXT_MODULES)

    def test_only_optional_erpnext_modules_are_switchable(self):
        catalogue = entitlement_catalogue({"erpnext": ERPNEXT, "frappe": ["Core", "Desk"]}, ["erpnext"])
        self.assertEqual(catalogue, OPTIONAL_ERPNEXT_MODULES)
        self.assertFalse(catalogue & {"Accounts", "Selling", "Core"})

    def test_custom_app_modules_are_switchable(self):
        catalogue = entitlement_catalogue(
            {"erpnext": ERPNEXT, "ngs_fleet": ["Fleet", "Fleet Reports"], "other": ["Other"]},
            ["erpnext", "ngs_fleet"],
        )
        self.assertTrue({"Fleet", "Fleet Reports"} <= catalogue)
        self.assertNotIn("Other", catalogue)

    def test_missing_optional_modules_are_ignored(self):
        self.assertEqual(entitlement_catalogue({"erpnext": ["CRM", "Accounts"]}, ["erpnext"]), {"CRM"})

    def test_blocked_modules(self):
        catalogue = {"CRM", "Projects", "Fleet"}
        self.assertEqual(blocked_modules(catalogue, {"CRM", "Retired"}, active=True), {"Projects", "Fleet"})
        self.assertEqual(blocked_modules(catalogue, {"CRM"}, active=False), catalogue)
        self.assertEqual(blocked_modules(catalogue, catalogue, active=True), frozenset())
