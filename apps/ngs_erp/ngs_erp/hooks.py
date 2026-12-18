app_name = "ngs_erp"
app_title = "NGS ERP"
app_publisher = "Nexora Global Solutions"
app_description = "NGS platform: module entitlements, client theming and the NGS Desk for ERPNext"
app_email = ""
app_license = "GPL-3.0"
<<<<<<< HEAD
app_version = "0.4.3"
=======
from ngs_erp import __version__ as app_version
>>>>>>> origin/main
required_apps = ["erpnext"]

app_logo_url = "/assets/ngs_erp/images/ngs-logo.png"
app_home = "/desk/ngs-home"
get_website_user_home_page = "ngs_erp.api.desk.get_home_page"
app_include_css = [f"/assets/ngs_erp/css/desk.css?v={app_version}"]
app_include_js = [f"/assets/ngs_erp/js/desk-navigation.js?v={app_version}"]
web_include_css = [f"/assets/ngs_erp/css/login.css?v={app_version}"]
add_to_apps_screen = [{
    "name": app_name,
    "title": app_title,
    "logo": app_logo_url,
    "route": app_home,
    "has_permission": "ngs_erp.api.desk.can_use_desk",
    "sequence_id": 5,
}]

before_install = "ngs_erp.access.ensure_super_admin_role"
before_migrate = "ngs_erp.access.ensure_super_admin_role"
after_install = "ngs_erp.setup.after_install"
after_migrate = "ngs_erp.setup.after_migrate"

# Optional client policy supplements native permissions when a site chooses an organisation.
permission_query_conditions = {
    "*": "ngs_erp.enforcement.query_conditions",
    "NGS Organisation": "ngs_erp.access.organisation_query_conditions",
}
has_permission = {
    "*": "ngs_erp.enforcement.has_permission",
    "NGS Organisation": "ngs_erp.access.organisation_has_permission",
}
before_request = ["ngs_erp.enforcement.guard_request"]
doc_events = {"User": {"validate": "ngs_erp.access.on_user_validate"}}

# Client theme.
boot_session = "ngs_erp.theme.boot_session"
update_website_context = "ngs_erp.theme.website_context"
