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
    valid = {name: value for name, value in colours.items() if HEX_COLOUR.fullmatch(value or "")}
    if primary := valid.get("--ngs-blue"):
        valid["--ngs-on-primary"] = readable_foreground(primary)
    if sidebar := valid.get("--ngs-navy"):
        foreground = readable_foreground(sidebar)
        valid["--ngs-sidebar-ink"] = foreground
        valid["--ngs-sidebar-shade"] = "#000000" if foreground == "#ffffff" else "#ffffff"
    declarations = ";".join(f"{name}:{value}" for name, value in valid.items())
    return f":root{{{declarations}}}"


def readable_foreground(background: str) -> str:
    """Choose the higher-contrast foreground for an sRGB hex colour."""
    rgb = [int(background[index:index + 2], 16) / 255 for index in (1, 3, 5)]
    linear = [value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4 for value in rgb]
    luminance = sum(value * weight for value, weight in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))
    white_contrast = 1.05 / (luminance + 0.05)
    black_contrast = (luminance + 0.05) / 0.05
    return "#ffffff" if white_contrast >= black_contrast else "#000000"


def boot_session(bootinfo) -> None:
    theme = get_theme()
    bootinfo.ngs_theme = {"brand_name": theme["brand_name"], "logo": theme["logo"], "css": css_variables(theme)}
    bootinfo.app_logo_url = theme["logo"]


def website_context(context):
    # head_html is rendered on every website page, including login, after any
    # head HTML configured in Website Settings.
    style = f'<style id="ngs-theme">{css_variables(get_theme())}</style>'
    return {"head_html": (context.get("head_html") or "") + style}
