# NGS ERP repository and environment audit

Date: 2026-12-17 (Asia/Kolkata)

> **Update (ngs_erp 0.4.0).** This audit records the original machine; its
> `/home/altair/...` paths refer to that machine, not to this repository. The
> app now lives in `apps/ngs_erp`, and the NGS Organisation entitlements are
> enforced for the site's organisation. Client systems are provisioned as
> described in [client-provisioning.md](client-provisioning.md). Changes to
> ERPNext source follow [erpnext-patches.md](erpnext-patches.md).

## Current direction

NGS is the first implementation of the custom ERPNext app. Configure NGS's
Company records, users, roles and workflows in its own ERPNext site. Put
reusable enhancements in the custom app and keep branding and workflow
settings specific to each implementation. For future clients, the working
deployment model is a separate site using the same app and a client-specific
theme.

Use native ERPNext permissions for NGS business data. The existing NGS
organisation policy can still be administered within the custom app. The
unreleased membership and global permission hook draft was archived so it
does not enter the next build.

The NGS Desk adds a native Frappe page at `/desk/ngs-home` and uses the
reference's navy sidebar, dashboard, management views and mobile layout.
Navigation and creation links open standard ERPNext workspaces and forms.
The dashboard reads company metrics, activity and personal tasks through
Frappe's permission-aware list API. NGS Desk Settings controls visibility
within NGS, and native Roles and User Permissions control document access.

## Released organisation administration

NGS uses a standard Frappe DocType for organisations and a child table for
module grants. The parent save stores the grants and their version history
together. Module keys follow the installed ERPNext catalogue and newly
discovered modules start disabled. Organisations use permanent codes.
Deactivation preserves both the organisation and its configured grants.

NGS Super Admin owns administration of these records. The native Desk form
and API use the same server validation and access rules. The supplied logo and
the collage's organisation-to-module flow are used in the NGS workspace.
The stored entitlements apply to the NGS policy interface.

The `0.2.0` app was installed and migrated on `test-ngs.localhost`. Seven
Frappe integration tests and four policy unit tests passed. A REST smoke
check verified creation, module changes, row retention, and denied access for
Guest and System Manager. The backed-up `ngs.localhost` site was then
migrated and checked for authenticated Desk and list access, the branded
workspace, and guest denial.

## NGS installation

The NGS project has a dedicated deployment definition in `compose.yaml`.
It builds `ngs-erp-local` from the audited ERPNext image, installs the NGS
app on `ngs.localhost`, and uses the `ngs-erp` Compose project and its own
network and volumes. See `INSTALLATION.md` for the bootstrap and local
sign-in instructions. The audit below records the legacy runtime that was
present before the dedicated installation.

## Findings

### Project isolation

`/home/altair/Altair/Projects/Custom Frappe` is the NGS ERP source project.
`/home/altair/Softwares/erpnext` is the currently running Frappe/ERPNext
runtime being audited for eventual NGS deployment. NGS ERP and Aproch are
separate Frappe projects and must remain separate:

| Project | Source/deployment | Runtime identity | Data boundary |
| --- | --- | --- | --- |
| Nexora Global / NGS ERP | Source: `/home/altair/Altair/Projects/Custom Frappe`; runtime: `/home/altair/Softwares/erpnext` | `frappe/erpnext:v16.50.0`, Compose project `erpnext` | `erpnext_sites`, `erpnext_db-data`, `erpnext_redis-queue-data`, frontend `127.0.0.1:8080` |
| Aproch | `/home/altair/Altair/Projects/Aproch` | `aproch-frappe:client-demo-local`, Compose project `aproch-client-demo` | `aproch-client-demo_sites`, `aproch-client-demo_db`, `aproch-client-demo_redis-queue`, frontend currently `127.0.0.1:8082` |

The Aproch Compose file mounts only `apps/aproch` into its containers. The
custom ERP app is deployed on the dedicated NGS stack described above. Each
project has its own runtime and data.

The current Nexora bench also contains a site named `aproch.localhost` with an
`aproch_payments` installation record. This is pre-existing cross-project
residue, not a reason to couple the projects. It should be backed up, traced to
its owner, and migrated or retired through a separate approved operation; it
will not be used for NGS development and will not be deleted automatically.

### Supplied project assets

`/home/altair/Altair/Projects/Custom Frappe` contains:

- `Assets/Nexora Global Solutions Logo.png` — 1774 x 887 RGB PNG.
- `Visualization/ERPNext Enhanced Dashboard Collage.png` — 1536 x 1024 RGB PNG.

There is no literal `visualizations/` directory. The singular `Visualization/`
directory is the available mandatory reference source. The collage shows an
NGS-branded light interface with a navy/blue palette, left navigation, rounded
cards, compact status badges/toggles, a dashboard, module management, feature
management, organisation settings, list/form views, role dashboards, and a
mobile layout.

The project folder initially contained no application source, Git repository,
tests, or deployment configuration.

### Runtime

- Deployment root: `/home/altair/Softwares/erpnext`.
- Container runtime: Docker Compose, Linux amd64 containers.
- Frappe: 16.50.0.
- ERPNext: 16.50.0, image `frappe/erpnext:v16.50.0`.
- MariaDB: 11.8.
- Redis cache/queue: 8.6-alpine.
- Python inside the image is selected by the Frappe image; host Python is 3.14.10.
- Host Node.js is 26.14.0.
- Frontend is bound to `127.0.0.1:8080`.
- Persistent data is in Docker volumes, including `erpnext_sites`,
  `erpnext_db-data`, and `erpnext_redis-queue-data`.

### Applications and sites

The bench app directory contains only upstream `frappe` and `erpnext`. The
`localhost` site has those two apps. `aproch.localhost` reports an additional
installed app named `aproch_payments`, but no corresponding app directory is
present in the running container. This is configuration/data drift and must be
resolved or explicitly documented before installing another custom app on that
site.

The scheduler is inactive for `aproch.localhost`; the worker pool is online.
This is an operational dependency for queued features and should not be changed
as part of the first entitlement increment.

### Configuration drift

Both `compose.yaml` and `docker-compose.yml` exist. Docker Compose warns that it
uses `compose.yaml` when no file is specified, so the deployment command should
be made explicit and the two files reconciled under change control. No source
checkout or custom image build context is mounted into the live containers.

## Recommended architecture

Use the additive `ngs_erp` Frappe app alongside standard Frappe and ERPNext.
Aproch keeps its separate installation and application.

1. **ERP workflows.** Use standard forms, reports and document lifecycles.
   Capture NGS workflow gaps before extending them in the custom app.
2. **Access.** Configure Frappe roles and User Permissions within the NGS
   site. Use separate site databases for client data in later rollouts.
3. **Presentation.** Use the supplied logo and collage for NGS. Keep the
   site name, login logo and theme values at the site or presentation layer
   so future clients can choose their own.
4. **Upgrades.** Keep custom DocTypes, hooks and assets in the custom app
   and check migrations on the NGS test site before applying them locally.

## Components likely to change

- New `ngs_erp` app: hooks, DocTypes, permissions, API/service layer, tests,
  workspace/page assets, CSS tokens, logo asset, and migration patches.
- Deployment source: custom image/build configuration to include the app, plus
  an explicit Compose file selection.
- Site configuration: install the app only after backup and disposable-site
  migration tests.
- Upstream ERPNext: no direct modifications planned.

## Risks and dependencies

- The missing `aproch_payments` source may make the `aproch.localhost` site
  unsuitable for migration tests until its provenance is recovered. Its
  presence in the Nexora bench is also a project-isolation violation to resolve
  separately from NGS implementation.
- Persistent Docker volumes are not a substitute for verified backups.
- Test user roles against the NGS workflows that each team needs to perform.
- ERPNext upgrades may change workspace and permission internals. Run
  integration tests against the target Frappe and ERPNext versions.

## First implementation milestone

**Milestone 1 — policy kernel and disposable-site app installation.**

Completed in this increment:

- Added an upgrade-safe `ngs_erp` app scaffold.
- Added a dependency-free policy evaluator for module, feature, role, and
  action gates.
- Added unit tests covering allow/deny cases and disabled-feature data
  preservation semantics.

Prioritise the NGS workflow rollout next. Review the native company setup and
the Sales, Buying, Stock and Accounting flows with NGS staff. Use
`test-ngs.localhost` to exercise changes to workflows, permissions and themes.

