# NGS ERP core app

`ngs_erp` is the shared core of every NGS system. It runs on unmodified
ERPNext and Frappe and adds module entitlements, client theming, the NGS Desk
and the handover lock. Custom modules are separate apps in `apps/` that
depend on it (see `scripts/new-module.sh`).

The NGS demo site has every module. A client site is a fresh copy of the code
with only the modules the client was given. See
[`docs/client-provisioning.md`](../../docs/client-provisioning.md).

## Roles

- **Administrator**: the built-in Frappe user, kept by NGS. It bypasses every
  permission check, including entitlements.
- **NGS Super Admin**: NGS staff. Grants modules, sets the theme and the site
  organisation.
- **NGS Client Admin**: the client's business admin. Can manage users,
  Company and the Selling, Buying, Stock and Accounts settings. Cannot grant
  Administrator, System Manager, Script Manager (its raw-SQL Query Reports
  bypass permissions), NGS Super Admin or NGS Client Admin, and cannot change
  users who hold Administrator, System Manager or NGS Super Admin.

## Module entitlements

**NGS Desk Settings → Site Organisation** names the client the site serves.
That **NGS Organisation**'s module rows decide which switchable modules are
granted. Leave it empty on the NGS demo site to allow every module.

- Always available: Frappe's modules and ERPNext's core (`Accounts`, `Stock`,
  `Selling`, `Buying`, `Setup` and the others listed in
  `ngs_erp/policy.py`).
- Switchable: ERPNext's `CRM`, `Projects`, `Manufacturing`, `Support`,
  `Assets`, `Maintenance`, `Quality Management` and `Subcontracting`, and
  every module of an installed app whose hooks declare
  `ngs_entitlement_app = True`.

A module that is not granted is blocked for every user except Administrator
(`ngs_erp/enforcement.py`):

- documents: the `has_permission` hook denies them;
- lists, link search and reports: `permission_query_conditions` returns no
  rows;
- direct API, form, report and page requests: the `before_request` guard
  refuses them;
- navigation: the `NGS Client Entitlements` Module Profile, applied to every
  desk user, hides them.

Data in a blocked module is kept. Enabling the module restores access. An
inactive organisation blocks every switchable module.

The Super Admin switches modules in **NGS Home → Module Management** or on the
organisation form.

## Theme

**NGS Theme Settings** holds the brand name, the desk and login logos, and the
primary and sidebar colours. Saving it updates Website Settings and Navbar
Settings. The colours reach the desk through the boot session and the login
page through the website context. The shared styles in `public/css/` use the
`--ngs-*` CSS variables.

## NGS Desk

`/desk/ngs-home` is the NGS dashboard: company metrics, recent activity, tasks
and quick actions, read through ERPNext permissions. Its sidebar opens native
ERPNext workspaces and leaves out blocked modules. **Feature Management**
toggles the dashboard panels.

## Handover

`bench --site <site> ngs-handover` freezes the blocked modules into the site
config, locks entitlements, the theme and the site organisation, and removes
NGS Super Admin from every user. It refuses while a custom app with no granted
module is installed.

## Tests

```bash
python3 -m unittest discover -s tests -v
CI=1 bench --site test-ngs.localhost run-tests --app ngs_erp
```

Run the integration tests on the test site only: they change the site
organisation, the theme and the site config while they run and restore them
afterwards.
