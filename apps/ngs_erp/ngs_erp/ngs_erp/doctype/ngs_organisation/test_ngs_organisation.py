import frappe
from frappe.tests import IntegrationTestCase

from ngs_erp.access import SUPER_ADMIN_ROLE
from ngs_erp.enforcement import catalogue
from ngs_erp.policy import blocked_modules


class TestNGSOrganisation(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.addCleanup(frappe.set_user, "Administrator")

    def new_organisation(self, **fields):
        return frappe.get_doc({
            "doctype": "NGS Organisation",
            "organisation_name": "NGS Test Organisation",
            "organisation_code": f"TEST-{frappe.generate_hash(length=8)}",
            **fields,
        }).insert()

    def use_role(self, role):
        user = frappe.get_doc({
            "doctype": "User",
            "email": f"ngs-{frappe.generate_hash(length=10)}@example.com",
            "first_name": "NGS Test",
            "user_type": "System User",
            "send_welcome_email": 0,
            "roles": [{"role": role}],
        }).insert()
        frappe.set_user(user.name)

    def granted(self, name):
        """The organisation's effective modules, read as the current user."""
        doc = frappe.get_doc("NGS Organisation", name)
        doc.check_permission("read")
        enabled = {row.module_key for row in doc.module_entitlements if row.enabled}
        return catalogue() - blocked_modules(catalogue(), enabled, active=bool(doc.active))

    def crm(self, organisation):
        return next(row for row in organisation.module_entitlements if row.module_key == "CRM")

    def test_catalogue_defaults_are_disabled(self):
        doc = self.new_organisation(organisation_code=f"test-{frappe.generate_hash(length=8)}")
        self.assertEqual(doc.name, doc.organisation_code.upper())
        self.assertEqual({row.module_key for row in doc.module_entitlements}, catalogue())
        self.assertFalse(any(row.enabled for row in doc.module_entitlements))
        self.assertFalse(self.granted(doc.name))

    def test_enable_disable_and_suspend_keep_each_organisations_state(self):
        first = self.new_organisation()
        second = self.new_organisation()
        crm = self.crm(first)
        original_row = crm.name
        crm.enabled = 1
        first.save(ignore_version=False)
        self.assertIn("CRM", self.granted(first.name))
        self.assertNotIn("CRM", self.granted(second.name))

        first.active = 0
        first.save()
        self.assertNotIn("CRM", self.granted(first.name))
        self.assertEqual(self.crm(first.reload()).enabled, 1)

        first.active = 1
        first.save()
        self.assertIn("CRM", self.granted(first.name))
        self.crm(first).enabled = 0
        first.save()
        self.assertEqual(self.crm(first.reload()).name, original_row)
        self.assertNotIn("CRM", self.granted(first.name))
        self.assertTrue(frappe.db.exists("Version", {"ref_doctype": first.doctype, "docname": first.name}))

    def test_super_admin_can_save_without_system_manager_role(self):
        self.use_role(SUPER_ADMIN_ROLE)
        doc = self.new_organisation()
        self.assertIn(doc.name, frappe.get_list(doc.doctype, pluck="name"))
        self.crm(doc).enabled = 1
        doc.save()
        self.assertIn("CRM", self.granted(doc.name))

    def test_system_manager_alone_cannot_read_or_modify_organisation(self):
        doc = self.new_organisation()
        self.use_role("System Manager")
        doc = frappe.get_doc(doc.doctype, doc.name)
        with self.assertRaises(frappe.PermissionError):
            doc.check_permission("read")
        with self.assertRaises(frappe.PermissionError):
            frappe.get_list(doc.doctype, pluck="name")
        with self.assertRaises(frappe.PermissionError):
            doc.save()
        with self.assertRaises(frappe.PermissionError):
            self.new_organisation()
        with self.assertRaises(frappe.PermissionError):
            self.granted(doc.name)

    def test_module_keys_and_organisation_identity_are_validated(self):
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(organisation_code="not a code")
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(module_entitlements=[{"module_key": "Not an ERPNext module"}])
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(
                module_entitlements=[{"module_key": "CRM"}, {"module_key": "CRM"}]
            )
        doc = self.new_organisation()
        with self.assertRaises(frappe.DuplicateEntryError):
            self.new_organisation(organisation_code=doc.organisation_code)
        doc.organisation_code = "DIFFERENT"
        with self.assertRaises(frappe.ValidationError):
            doc.save()

    def test_removal_transfers_and_sharing_are_blocked(self):
        first = self.new_organisation()
        second = self.new_organisation()
        self.crm(first).name = self.crm(second).name
        with self.assertRaises(frappe.ValidationError):
            first.save()
        first.reload()
        first.remove(self.crm(first))
        with self.assertRaises(frappe.ValidationError):
            first.save()
        with self.assertRaises(frappe.ValidationError):
            first.delete()
        with self.assertRaises(frappe.PermissionError):
            frappe.share.add(first.doctype, first.name, everyone=1)

    def test_standard_erpnext_role_permissions_remain_available(self):
        self.new_organisation()
        self.use_role("Sales User")
        self.assertTrue(frappe.has_permission("Sales Order", "read"))
        self.assertFalse(frappe.has_permission("NGS Organisation", "read"))
