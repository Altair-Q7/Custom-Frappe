import frappe
from frappe.tests import IntegrationTestCase

from ngs_erp.access import SUPER_ADMIN_ROLE
from ngs_erp.api.entitlements import get_module_entitlements, require_module_enabled
from ngs_erp.ngs_erp.doctype.ngs_organisation.ngs_organisation import installed_module_keys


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

    def selling(self, organisation):
        return next(row for row in organisation.module_entitlements if row.module_key == "Selling")

    def test_catalogue_defaults_are_disabled(self):
        doc = self.new_organisation(organisation_code=f"test-{frappe.generate_hash(length=8)}")
        self.assertEqual(doc.name, doc.organisation_code.upper())
        state = get_module_entitlements(doc.name)
        self.assertEqual({row["module"] for row in state["modules"]}, installed_module_keys())
        self.assertTrue(all(not row["enabled"] and not row["effective"] for row in state["modules"]))
        with self.assertRaises(frappe.PermissionError):
            require_module_enabled(doc.name, "Selling")

    def test_enable_disable_and_suspend_keep_each_organisations_state(self):
        first = self.new_organisation()
        second = self.new_organisation()
        selling = self.selling(first)
        original_row = selling.name
        selling.enabled = 1
        first.save(ignore_version=False)
        self.assertIsNone(require_module_enabled(first.name, "Selling"))
        with self.assertRaises(frappe.PermissionError):
            require_module_enabled(second.name, "Selling")

        first.active = 0
        first.save()
        with self.assertRaises(frappe.PermissionError):
            require_module_enabled(first.name, "Selling")
        self.assertEqual(self.selling(first.reload()).enabled, 1)

        first.active = 1
        first.save()
        self.assertIsNone(require_module_enabled(first.name, "Selling"))
        self.selling(first).enabled = 0
        first.save()
        self.assertEqual(self.selling(first.reload()).name, original_row)
        with self.assertRaises(frappe.PermissionError):
            require_module_enabled(first.name, "Selling")
        self.assertTrue(frappe.db.exists("Version", {"ref_doctype": first.doctype, "docname": first.name}))

    def test_super_admin_can_save_without_system_manager_role(self):
        self.use_role(SUPER_ADMIN_ROLE)
        doc = self.new_organisation()
        self.assertIn(doc.name, frappe.get_list(doc.doctype, pluck="name"))
        self.selling(doc).enabled = 1
        doc.save()
        self.assertIsNone(require_module_enabled(doc.name, "Selling"))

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
            get_module_entitlements(doc.name)

    def test_module_keys_and_organisation_identity_are_validated(self):
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(organisation_code="not a code")
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(module_entitlements=[{"module_key": "Not an ERPNext module"}])
        with self.assertRaises(frappe.ValidationError):
            self.new_organisation(
                module_entitlements=[{"module_key": "Selling"}, {"module_key": "Selling"}]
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
        self.selling(first).name = self.selling(second).name
        with self.assertRaises(frappe.ValidationError):
            first.save()
        first.reload()
        first.remove(self.selling(first))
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
