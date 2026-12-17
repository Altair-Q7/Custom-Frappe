#!/usr/bin/env bash
set -euo pipefail
umask 077

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
mkdir -p -m 700 .local
exec 9>.local/bootstrap.lock
flock -n 9

compose=(docker compose --project-name ngs-erp -f compose.yaml)

if [[ ! -e .env ]]; then
    # The database volume and its root password must be kept together.
    if docker volume inspect ngs_erp_db >/dev/null 2>&1; then
        echo 'Restore the existing database credentials before bootstrapping.' >&2
        exit 1
    fi
    db_password="$(openssl rand -hex 32)"
    (set -o noclobber; printf 'NGS_DB_ROOT_PASSWORD=%s\n' "$db_password" > .env)
    unset db_password
fi

# Site and custom apps come from .env (see .env.example); the defaults are the NGS demo.
site="$(sed -n 's/^NGS_SITE=//p' .env | tail -n 1)"
site="${site:-ngs.localhost}"
read -r -a custom_apps <<< "$(sed -n 's/^NGS_APPS=//p' .env | tail -n 1)"

"${compose[@]}" config --quiet
"${compose[@]}" build backend
"${compose[@]}" up -d

if ! "${compose[@]}" exec -T backend test -f "sites/$site/site_config.json"; then
    if [[ ! -e .local/administrator-password ]]; then
        openssl rand -hex -out .local/administrator-password 24
    fi
    # Pipe secrets into the bootstrap process without adding them to the
    # backend service environment or the host command arguments.
    {
        "${compose[@]}" exec -T db printenv MARIADB_ROOT_PASSWORD
        sed -n '1p' .local/administrator-password
    } | "${compose[@]}" exec -T backend bash -euc '
        IFS= read -r db_password
        IFS= read -r admin_password
        bench new-site "$1" --db-host db --mariadb-user-host-login-scope="%" \
            --db-root-password "$db_password" --admin-password "$admin_password" \
            --set-default
    ' bash "$site"
fi

"${compose[@]}" exec -T backend bench --site "$site" install-app erpnext ngs_erp "${custom_apps[@]}"
# Apply schema changes and patches from rebuilt app source to an existing site.
"${compose[@]}" exec -T backend bench --site "$site" migrate
"${compose[@]}" exec -T backend bench --site "$site" list-apps --format text
