from types import SimpleNamespace
from unittest.mock import patch

import frappe
from frappe.desk.search import search_link
from frappe.installer import update_site_config
from frappe.tests import IntegrationTestCase

from ngs_erp import handover
from ngs_erp.access import CLIENT_ADMIN_ROLE, SUPER_ADMIN_ROLE
from ngs_erp.api.desk import get_shell, save_entitlements
from ngs_erp.enforcement import (
<<<<<<< HEAD
    CACHE_KEY, MODULE_PROFILE, catalogue, clear_cache, get_blocked_modules, guard_request, query_conditions,
=======
    catalogue, clear_cache, get_blocked_modules, query_conditions,
>>>>>>> origin/main
)
from ngs_erp.setup import ensure_client_admin_permissions
from ngs_erp.theme import css_variables


class TestEntitlementEnforcement(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.addCleanup(self.restore_site)
        self.previous_organisation = frappe.db.get_single_value("NGS Desk Settings", "site_organisation")
        self.organisation = frappe.get_doc({
            "doctype": "NGS Organisation",
            "organisation_code": f"ENF-{frappe.generate_hash(length=8)}".upper(),
            "organisation_name": "Enforcement Test Client",
        }).insert()
        self.lead = frappe.get_doc({"doctype": "Lead", "first_name": "Blocked", "last_name": "Lead"}).insert()
        self.set_site_organisation(self.organisation.name)

    def restore_site(self):
        frappe.set_user("Administrator")
        for key in ("ngs_entitlements_locked", "ngs_blocked_modules"):
            if frappe.conf.get(key) is not None:
                update_site_config(key, "None")
                frappe.local.conf.pop(key, None)
        self.set_site_organisation(self.previous_organisation)

    def set_site_organisation(self, organisation):
        settings = frappe.get_single("NGS Desk Settings")
        settings.site_organisation = organisation
        settings.save()
        clear_cache()

    def set_module(self, module, enabled):
        frappe.set_user("Administrator")
        doc = frappe.get_doc("NGS Organisation", self.organisation.name)
        next(row for row in doc.module_entitlements if row.module_key == module).enabled = int(enabled)
        doc.save()

    def use_user(self, *roles):
        user = frappe.get_doc({
            "doctype": "User",
            "email": f"ngs-enf-{frappe.generate_hash(length=10)}@example.com",
            "first_name": "NGS Enforcement",
            "user_type": "System User",
            "send_welcome_email": 0,
            "roles": [{"role": role} for role in roles],
        }).insert(ignore_permissions=True)
        frappe.set_user(user.name)
        return user

    def test_core_modules_are_not_switchable(self):
        modules = catalogue()
        self.assertIn("CRM", modules)
        for core in ("Accounts", "Selling", "Buying", "Stock", "Setup"):
            self.assertNotIn(core, modules)
        with self.assertRaises(frappe.ValidationError):
            frappe.get_doc({
                "doctype": "NGS Organisation",
                "organisation_code": f"CORE-{frappe.generate_hash(length=6)}".upper(),
                "organisation_name": "Core module test",
                "module_entitlements": [{"module_key": "Selling", "enabled": 1}],
            }).insert()

    def test_disabled_module_is_blocked_and_restored(self):
        self.assertIn("CRM", get_blocked_modules())
        self.use_user("Sales User")
        self.assertFalse(frappe.has_permission("Lead", "read", doc=self.lead.name))
        self.assertEqual(frappe.get_list("Lead", pluck="name"), [])
        self.assertNotIn(self.lead.name, [row["value"] for row in search_link("Lead", "")])
        with self.assertRaises(frappe.PermissionError):
            frappe.get_doc({"doctype": "Lead", "first_name": "Refused"}).insert()
        # Core modules keep working.
        self.assertTrue(frappe.has_permission("Sales Order", "read"))
        self.assertTrue(frappe.has_permission("Customer", "read"))
        user = frappe.session.user

        self.set_module("CRM", True)
        frappe.set_user(user)
        self.assertNotIn("CRM", get_blocked_modules())
        self.assertTrue(frappe.has_permission("Lead", "read", doc=self.lead.name))
        self.assertIn(self.lead.name, frappe.get_list("Lead", pluck="name"))

    def test_inactive_organisation_blocks_every_switchable_module(self):
        self.set_module("CRM", True)
        doc = frappe.get_doc("NGS Organisation", self.organisation.name)
        doc.active = 0
        doc.save()
        self.assertEqual(get_blocked_modules(), catalogue())

    def test_administrator_is_unaffected(self):
        self.assertTrue(frappe.has_permission("Lead", "read", doc=self.lead.name))
        self.assertIn(self.lead.name, frappe.get_list("Lead", pluck="name"))
        self.assertEqual(query_conditions("Administrator", "Lead"), "")

    def test_reports_and_pages_of_blocked_modules_are_hidden(self):
        condition = query_conditions("someone@example.com", "Report")
        self.assertIn("'CRM'", condition)
        self.assertEqual(query_conditions("someone@example.com", "Lead"), "1=0")
        self.assertEqual(query_conditions("someone@example.com", "Sales Order"), "")

    def test_entitlements_preserve_native_user_module_choices(self):
        user = self.use_user("Sales User")
        frappe.set_user("Administrator")
        user.reload()
        original_profile = user.module_profile
        user.append("block_modules", {"module": "Projects"})
        user.save()
        self.set_module("CRM", True)
        user.reload()
        self.assertEqual(user.module_profile, original_profile)
        self.assertIn("Projects", {row.module for row in user.block_modules})

    def test_existing_core_entitlement_survives_an_edit(self):
        row = self.organisation.append("module_entitlements", {"module_key": "Selling", "enabled": 1})
        row.db_insert()
        doc = self.organisation.reload()
        doc.organisation_name = "Updated Client"
        doc.save()
        self.assertEqual(frappe.db.get_value("NGS Module Entitlement", row.name, "enabled"), 1)

    def guard(self, path, **form):
        with patch.object(frappe.local, "request", SimpleNamespace(path=path), create=True), \
                patch.object(frappe.local, "form_dict", frappe._dict(form)):
            guard_request()

    def test_direct_requests_for_blocked_modules_are_refused(self):
        self.use_user("Sales User")
        for path, form in (
            ("/api/resource/Lead", {}),
            ("/api/v2/document/Lead/LEAD-1", {}),
            ("/api/method/frappe.client.get_list", {"doctype": "Lead"}),
            ("/api/method/frappe.client.insert", {"doc": '{"doctype": "Lead"}'}),
            ("/api/method/frappe.desk.query_report.run", {"report_name": "Lead Details"}),
        ):
            with self.assertRaises(frappe.PermissionError, msg=path):
                self.guard(path, **form)
        self.guard("/api/resource/Sales%20Order")
        self.guard("/api/method/frappe.client.get_list", doctype="Customer")
        self.guard("/app/lead")

    def test_cache_is_dropped_again_when_the_transaction_ends(self):
        self.set_module("CRM", True)
        self.assertIsNotNone(frappe.cache.get_value(CACHE_KEY))
        frappe.db.after_rollback.run()
        self.assertIsNone(frappe.cache.get_value(CACHE_KEY, use_local_cache=False))

    def test_super_admin_manages_entitlements_from_the_desk(self):
        state = get_shell()["entitlements"]
        self.assertEqual(state["organisation"], self.organisation.name)
        self.assertIn("CRM", {row["module"] for row in state["modules"]})
        state = save_entitlements({"CRM": True})
        self.assertTrue(next(row for row in state["modules"] if row["module"] == "CRM")["enabled"])
        with self.assertRaises(frappe.ValidationError):
            save_entitlements({"Selling": True})
        self.use_user("Sales User")
        with self.assertRaises(frappe.PermissionError):
            save_entitlements({"CRM": False})


class TestClientAdmin(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        ensure_client_admin_permissions()
        self.addCleanup(frappe.set_user, "Administrator")
        self.manager = self.new_user("System Manager").insert()
        self.admin = self.new_user(CLIENT_ADMIN_ROLE).insert()
        frappe.set_user(self.admin.name)

    def new_user(self, *roles):
        return frappe.get_doc({
            "doctype": "User",
            "email": f"ngs-ca-{frappe.generate_hash(length=10)}@example.com",
            "first_name": "NGS Client",
            "user_type": "System User",
            "send_welcome_email": 0,
            "roles": [{"role": role} for role in roles],
        })

    def test_client_admin_manages_business_users(self):
        user = self.new_user("Sales User").insert()
        user.append("roles", {"role": "Accounts User"})
        user.save()
        self.assertIn("Accounts User", frappe.get_roles(user.name))

    def test_client_admin_cannot_grant_privileged_roles(self):
        for role in ("System Manager", "Script Manager", SUPER_ADMIN_ROLE, CLIENT_ADMIN_ROLE):
            with self.assertRaises(frappe.PermissionError):
                self.new_user(role).insert()
        user = self.new_user("Sales User").insert()
        user.append("roles", {"role": "System Manager"})
        with self.assertRaises(frappe.PermissionError):
            user.save()
        # Nor to themselves: Script Manager writes raw-SQL Query Reports.
        me = frappe.get_doc("User", self.admin.name)
        me.append("roles", {"role": "Script Manager"})
        with self.assertRaises(frappe.PermissionError):
            me.save()

    def test_client_admin_cannot_change_privileged_users(self):
        manager = frappe.get_doc("User", self.manager.name)
        manager.first_name = "Changed"
        with self.assertRaises(frappe.PermissionError):
            manager.save()
        administrator = frappe.get_doc("User", "Administrator")
        administrator.first_name = "Changed"
        with self.assertRaises(frappe.PermissionError):
            administrator.save()

    def test_client_admin_has_no_developer_tools(self):
        for doctype in ("Server Script", "Customize Form", "DocType", "Custom Field", "System Console"):
            self.assertFalse(frappe.has_permission(doctype, "write"), doctype)


class TestThemeAndHandover(IntegrationTestCase):
    def setUp(self):
        frappe.set_user("Administrator")
        self.theme = frappe.get_single("NGS Theme Settings").as_dict()
        self.addCleanup(self.restore)

    def restore(self):
        frappe.set_user("Administrator")
        for key in ("ngs_entitlements_locked", "ngs_blocked_modules"):
            if frappe.conf.get(key) is not None:
                update_site_config(key, "None")
                frappe.local.conf.pop(key, None)
        clear_cache()
        theme = frappe.get_single("NGS Theme Settings")
        theme.update({key: self.theme.get(key) for key in ("brand_name", "logo", "login_logo", "primary_color", "sidebar_color")})
        theme.save()

    def test_theme_brands_the_site(self):
        theme = frappe.get_single("NGS Theme Settings")
        theme.brand_name = "Client Brand"
        theme.primary_color = "#aa3300"
        theme.save()
        self.assertEqual(frappe.db.get_single_value("Website Settings", "app_name"), "Client Brand")
        self.assertEqual(get_shell()["brand"], "Client Brand")
        theme.primary_color = "red;}body{display:none"
        with self.assertRaises(frappe.ValidationError):
            theme.save()

    def test_theme_uses_readable_foregrounds(self):
        css = css_variables({"primary_color": "#fbe482", "sidebar_color": "#0b2744"})
        self.assertIn("--ngs-on-primary:#000000", css)
        self.assertIn("--ngs-sidebar-ink:#ffffff", css)

    def test_handover_refuses_while_unentitled_apps_are_installed(self):
        with (
            patch("ngs_erp.handover.site_organisation", return_value="ANY"),
            patch("ngs_erp.handover.entitlement_apps", return_value=["ngs_erp"]),
            patch("ngs_erp.handover.get_blocked_modules", return_value=frozenset({"NGS ERP"})),
        ):
            with self.assertRaises(frappe.ValidationError):
                handover.check_ready()

    def test_handover_freezes_entitlements_and_removes_super_admin(self):
        organisation = frappe.get_doc({
            "doctype": "NGS Organisation",
            "organisation_code": f"HAND-{frappe.generate_hash(length=6)}".upper(),
            "organisation_name": "Handover Client",
        }).insert()
        super_admin = frappe.get_doc({
            "doctype": "User",
            "email": f"ngs-sa-{frappe.generate_hash(length=10)}@example.com",
            "first_name": "NGS Staff",
            "send_welcome_email": 0,
            "roles": [{"role": SUPER_ADMIN_ROLE}],
        }).insert()
        with patch("ngs_erp.handover.site_organisation", return_value=organisation.name), \
                patch("ngs_erp.enforcement.site_organisation", return_value=organisation.name), \
                patch("ngs_erp.handover.entitlement_apps", return_value=[]), \
                patch.object(frappe.db, "commit"):
            blocked = handover.lock()
        self.assertIn("CRM", blocked)
        self.assertTrue(frappe.conf.get("ngs_entitlements_locked"))
        self.assertEqual(get_blocked_modules(), frozenset(blocked))
        self.assertNotIn(SUPER_ADMIN_ROLE, frappe.get_roles(super_admin.name))
        organisation.reload()
        organisation.module_entitlements[0].enabled = 1
        with self.assertRaises(frappe.PermissionError):
            organisation.save()
        with self.assertRaises(frappe.ValidationError):
            handover.check_ready()
