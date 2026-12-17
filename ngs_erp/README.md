# NGS ERP custom app

`ngs_erp` extends standard Frappe and ERPNext for NGS, the first implementation
of the custom ERP. Use native ERPNext Company records, roles, permissions and
workflows for NGS operations. Add extensions in this app when the native
workflow needs something specific to the implementation.

## NGS Desk

Open `/desk/ngs-home` for the NGS dashboard. Select a Company and period to
see net invoiced sales, submitted order counts and invoice receivables.
Accounting Overview also shows invoice payables. The dashboard uses the
records the signed-in user can read through ERPNext permissions. The balance
cards show invoices in the company's accounting currency. Open Accounts
Receivable and Accounts Payable for full accounting reports.

The sidebar opens native ERPNext workspaces. Quick actions open standard
document forms, and activity and tasks open their underlying records.
NGS Super Admin can save which workspaces are shown in the NGS sidebar and
which dashboard tools are enabled. Use Role Permissions to grant document
access and the native ERPNext settings for business features such as invoicing,
stock and currencies.

## Branding

NGS is the first brand. The current workspace uses the supplied NGS logo.
Use Website Settings for the site's application name and login logo. Keep
future client themes, logos and workspace presentation separate from reusable
workflow and permission code. The shared Desk styles live in
`ngs_erp/public/css/desk.css` and the login styles in `login.css`.

## Organisation administration

Open **NGS Administration → Organisations** in Desk. An Administrator or a
user granted **NGS Super Admin** can create an organisation with a permanent
code and a display name. Save once to populate the ERPNext module list. Use
the **Enabled** checkboxes to set entitlements, then save. Clearing **Active**
suspends all effective entitlements and preserves the configured checkboxes.
Frappe records changes in the organisation's timeline.

The app provisions the role. The site administrator assigns it to users who
manage the NGS records. Use native ERPNext roles and User Permissions for access
to business records.

## Policy boundary

The module catalogue comes from the installed ERPNext app. Missing, disabled
or retired modules and inactive organisations fail the NGS module check. The
configured flags are effective only within the NGS policy boundary today.

An authenticated NGS Super Admin can read effective entitlements through
`GET /api/method/ngs_erp.api.entitlements.get_module_entitlements?organisation=CODE`.
The native organisation form and resource API share the same server controller
and DocType permissions. Treat the entitlement records as optional NGS policy
data. ERPNext's native permissions govern sales, purchasing, accounting and
other business transactions.

## Verify on a test site

```bash
python3 -m unittest discover -s tests -v
CI=1 bench --site test-ngs.localhost run-tests --app ngs_erp --doctype "NGS Organisation"
```

