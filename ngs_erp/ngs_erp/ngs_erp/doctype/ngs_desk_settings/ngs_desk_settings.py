from frappe.model.document import Document

from ngs_erp.access import require_super_admin


class NGSDeskSettings(Document):
    def validate(self):
        require_super_admin()
