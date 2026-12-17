# NGS ERP installation

This is the isolated Nexora Global Frappe installation. It is independent from
the Aproch Compose project and from the older runtime under
`/home/altair/Softwares/erpnext`.

## Create the local site

From this directory, run:

```bash
bash scripts/bootstrap.sh
```

The script builds the local image with the `ngs_erp` source, starts the NGS
services, creates `ngs.localhost` once, and installs ERPNext and the NGS custom
app. The generated credentials are stored in `.env` and
`.local/administrator-password` with owner-only access.

Open [the NGS login](http://ngs.localhost:8083/login), log in as
`Administrator` with the password from `.local/administrator-password`, and
complete ERPNext's setup wizard with Nexora's real company settings. The
frontend listens on loopback. Set `NGS_HTTP_PORT` in `.env` if you need a
different local port.

## Operate the local stack

```bash
docker compose --project-name ngs-erp -f compose.yaml ps
docker compose --project-name ngs-erp -f compose.yaml stop
docker compose --project-name ngs-erp -f compose.yaml up -d
```

After changing the app source, rerun the bootstrap command to rebuild the
local image and restart its services. Apply application schema changes with
`bench --site ngs.localhost migrate` in the `backend` service once a
migration is part of the app. Preserve the `ngs_erp_sites`,
`ngs_erp_db`, and `ngs_erp_redis_queue` volumes and the local database
credentials.

