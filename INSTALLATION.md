# NGS ERP installation

This is the Nexora Global Frappe installation: unmodified ERPNext and Frappe
with the NGS apps in `apps/`. It runs as its own Docker Compose project
(`ngs-erp`) with its own network and volumes, separate from any other Frappe
project on the machine.

## Create the local site

For an existing installation that uses the original `ngs_erp_*` volumes,
add `NGS_DATA_PREFIX=ngs_erp` to its existing `.env` before upgrading.
Keep its database password and back up the site before running the migration.

From this directory, run:

```bash
bash scripts/bootstrap.sh
```

The script builds the local image with `ngs_erp` and the custom apps named in
`NGS_APPS`, starts the services, creates the site named in `NGS_SITE`
(default `ngs.localhost`) once, installs ERPNext and the NGS apps, and runs
`bench migrate`. The generated credentials are stored in `.env` and
`.local/administrator-password` with owner-only access. See `.env.example`
for the settings.

Open [the NGS login](http://ngs.localhost:8083/login), log in as
`Administrator` with the password from `.local/administrator-password`, and
complete ERPNext's setup wizard with Nexora's real company settings. The
frontend listens on loopback. Set `NGS_HTTP_PORT` in `.env` if you need a
different local port.

To set up a client system instead, follow
[docs/client-provisioning.md](docs/client-provisioning.md).

## Add a custom module app

```bash
bash scripts/new-module.sh ngs_fleet "Fleet" "NGS Fleet"
```

Add the app to `NGS_APPS` in `.env` and rerun `bash scripts/bootstrap.sh`.
Its modules appear in NGS Home → Module Management.

## Operate the local stack

```bash
docker compose ps
docker compose stop
docker compose up -d
```

After changing the app source, rerun the bootstrap command. It rebuilds the
image, restarts the services and migrates the site. Volume names follow the
Compose project unless `NGS_DATA_PREFIX` is set. Keep the chosen prefix and
database credentials with the site.
