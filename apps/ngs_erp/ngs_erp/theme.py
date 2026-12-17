"""Apply the site's NGS Theme Settings to the desk and the website pages."""

import frappe

from ngs_erp.ngs_erp.doctype.ngs_theme_settings.ngs_theme_settings import DEFAULTS, HEX_COLOUR


def get_theme() -> dict:
    values = dict(DEFAULTS)
    try:
        stored = frappe.get_cached_doc("NGS Theme Settings")
    except frappe.DoesNotExistError:
        # The app's DocTypes are not synced yet (during installation).
        stored = None
    if stored:
        values.update({key: stored.get(key) for key in DEFAULTS if stored.get(key)})
    values["login_logo"] = values.get("login_logo") or values["logo"]
    return values


def css_variables(theme: dict) -> str:
    colours = {
        "--ngs-blue": theme["primary_color"],
        "--ngs-navy": theme["sidebar_color"],
    }
    # Only validated hex colours reach the page.
    declarations = ";".join(f"{name}:{value}" for name, value in colours.items() if HEX_COLOUR.fullmatch(value or ""))
    return f":root{{{declarations}}}"


def boot_session(bootinfo) -> None:
    theme = get_theme()
    bootinfo.ngs_theme = {"brand_name": theme["brand_name"], "logo": theme["logo"], "css": css_variables(theme)}


def website_context(context):
    # head_html is rendered on every website page, including login, after any
    # head HTML configured in Website Settings.
    style = f'<style id="ngs-theme">{css_variables(get_theme())}</style>'
    return {"head_html": (context.get("head_html") or "") + style}
