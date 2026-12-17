from frappe.model.document import Document

from ngs_erp.access import require_super_admin, require_unlocked


class NGSDeskSettings(Document):
    def validate(self):
        require_super_admin()
        previous = self.get_doc_before_save()
        if previous and previous.site_organisation != self.site_organisation:
            require_unlocked()

    def on_update(self):
        from ngs_erp.enforcement import sync_module_profile

        sync_module_profile()
