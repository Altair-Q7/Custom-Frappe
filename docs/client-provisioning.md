# Provisioning a client system

A client system is a copy of the NGS code with a fresh site: none of NGS's data,
the client's own theme, and only the modules the client is entitled to.

| Who | Account | Can do |
| --- | --- | --- |
| NGS | `Administrator` (kept by NGS) | Everything. Bypasses all permission checks. |
| NGS staff | users with **NGS Super Admin** | Grant modules, set the theme, set the site organisation. |
| Client admin | users with **NGS Client Admin** | Manage users, roles below admin level, Company and business settings. No developer tools, no module switches. |
| Client staff | ERPNext roles (Sales User, Accounts User…) | Business work in the modules the client has. |

Never give a client the `Administrator` login, `System Manager`, or `NGS Super Admin`.
`System Manager` can edit permissions and run server scripts, so it can undo any restriction.

## 1. Copy the code

```bash
git clone <ngs-repo-url> client-acme && cd client-acme
```

The client copy follows the NGS code. Build new features in the NGS repo first
and bring them into client copies with `git pull` (or by cherry-picking).

## 2. Choose the site and the custom apps

Create `.env` from `.env.example`:

```bash
COMPOSE_PROJECT_NAME=ngs-acme
NGS_SITE=erp.acme.example
NGS_APPS=ngs_fleet
NGS_HTTP_PORT=8084
```

`ngs_erp` is always included. The final image contains the custom apps named
in `NGS_APPS`. A unique Compose project gives this client its own image tag,
network and volumes.

## 3. Bootstrap a fresh site

```bash
bash scripts/bootstrap.sh
```

This builds the image, starts the stack, creates the site with a new database
and installs ERPNext, `ngs_erp` and the apps in `NGS_APPS`. The Administrator
password is in `.local/administrator-password`. NGS keeps it.

Log in as Administrator and complete ERPNext's setup wizard with the client's
company details.

## 4. Create the client organisation

In Desk open **NGS Administration → Organisations → New**. Give the permanent
code (for example `ACME`) and name, and save. Every switchable module starts
disabled.

Then open **NGS Desk Settings**, set **Site Organisation** to `ACME` and save.
From this moment entitlements are enforced on the site.

## 5. Set the theme

Open **NGS Theme Settings** (or NGS Home → Settings → Client Theme): brand name,
desk logo, login logo, primary colour and sidebar colour. Saving updates the
login page, the desk and the browser title.

## 6. Grant modules

Open **NGS Home → Module Management**, switch on the modules the client bought
and select **Save Changes**.

- Always included: Accounting, Stock, Selling, Buying, Setup and the other core
  ERPNext modules, plus Frappe's own modules.
- Switchable: CRM, Projects, Manufacturing, Support, Assets, Maintenance,
  Quality Management, Subcontracting, and every module of the installed NGS
  custom apps.

A disabled module is hidden from the NGS sidebar. The site checks access
through standard document and list permissions and the guarded request paths.
Keep native ERPNext roles configured, and verify each client's reports and
custom integration methods before release. Disabling a module preserves its
data and leaves existing native module profiles in place.

## 7. Create the client admin

To provision the optional client-admin permission rules, set
`ngs_enable_client_admin` to `1` in that site's config and migrate it.
Create the client's admin user with the **NGS Client Admin** role and the
business roles they need (for example Accounts Manager, Sales Manager). They
can then create the rest of their users.

## Handover

Use this only when NGS gives up control, for example when the client hosts the
system themselves.

1. Remove every custom app the client was not given:
   `bench --site <site> uninstall-app <app>`, then remove it from `NGS_APPS`
   and rebuild with `bash scripts/bootstrap.sh`.
2. Run the handover:

   ```bash
   docker compose exec backend \
       bench --site <site> ngs-handover
   ```

The command refuses to run while a custom app the client was not given is
still installed. It writes the blocked modules into the site config, locks the
entitlements, theme and site organisation, and removes **NGS Super Admin**
from every user. It cannot be undone from Desk.

A client with access to the server or the database can edit the site config.
After handover the lock is a licensing measure, not a technical guarantee.
ERPNext's own modules stay in the code, locked; they are not deleted
(see `docs/erpnext-patches.md`).
