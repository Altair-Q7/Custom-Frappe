import unittest

from ngs_erp.policy import OrganisationPolicy


class TestOrganisationPolicy(unittest.TestCase):
    def setUp(self):
        self.policy = OrganisationPolicy(
            enabled_modules=frozenset({"Selling"}),
            enabled_features=frozenset({"Selling.Quotation"}),
            role_permissions={
                "Sales User": frozenset({"read", "create"}),
                "Sales Manager": frozenset({"read", "create", "submit"}),
            },
        )

    def test_allows_enabled_module_feature_and_role_action(self):
        self.assertTrue(self.policy.allows(
            module="Selling", feature="Selling.Quotation",
            roles=frozenset({"Sales User"}), action="create"
        ))

    def test_denies_disabled_module(self):
        self.assertFalse(self.policy.allows(
            module="Accounting", roles=frozenset({"Sales Manager"})
        ))

    def test_denies_disabled_feature_without_deleting_data(self):
        self.assertFalse(self.policy.allows(
            module="Selling", feature="Selling.Invoice",
            roles=frozenset({"Sales Manager"})
        ))

    def test_denies_action_not_granted_to_role(self):
        self.assertFalse(self.policy.allows(
            module="Selling", feature="Selling.Quotation",
            roles=frozenset({"Sales User"}), action="submit"
        ))


if __name__ == "__main__":
    unittest.main()

