import click
from frappe.commands import get_site, pass_context


@click.command("ngs-handover")
@click.option("--yes", is_flag=True, help="Confirm the handover without prompting.")
@pass_context
def ngs_handover(context, yes=False):
    """Freeze the site's NGS module entitlements and remove NGS Super Admin. Irreversible."""
    import frappe

    from ngs_erp.handover import check_ready, lock

    site = get_site(context)
    frappe.init(site)
    frappe.connect()
    try:
        check_ready()
        if not yes:
            click.confirm(f"Hand over {site}? Entitlements will be frozen and NGS Super Admin removed.", abort=True)
        blocked = lock()
        click.echo(f"{site} handed over. Blocked modules: {', '.join(blocked) or 'none'}")
    finally:
        frappe.destroy()


commands = [ngs_handover]
