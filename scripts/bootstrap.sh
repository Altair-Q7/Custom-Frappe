#!/usr/bin/env bash
set -euo pipefail
umask 077

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
mkdir -p -m 700 .local
exec 9>.local/bootstrap.lock
flock -n 9

compose=(docker compose -f compose.yaml)

if [[ ! -e .env ]]; then
    # The database volume and its root password must be kept together.
    project="${COMPOSE_PROJECT_NAME:-ngs-erp}"
    prefix="${NGS_DATA_PREFIX:-$project}"
    if docker volume inspect "${prefix}_db" >/dev/null 2>&1 ||
        { [[ "$project" == "ngs-erp" && -z "${NGS_DATA_PREFIX:-}" ]] &&
          docker volume inspect ngs_erp_db >/dev/null 2>&1; }; then
        echo 'Restore the existing database credentials before bootstrapping.' >&2
        exit 1
    fi
    db_password="$(openssl rand -hex 32)"
    (set -o noclobber; printf 'NGS_DB_ROOT_PASSWORD=%s\n' "$db_password" > .env)
    unset db_password
fi

site="$("${compose[@]}" config --format json | jq -er '.services.frontend.environment.FRAPPE_SITE_NAME_HEADER')"
read -r -a custom_apps <<< "$("${compose[@]}" config --format json | jq -r '.services.backend.build.args.NGS_APPS // ""')"
db_volume="$("${compose[@]}" config --format json | jq -er '.volumes.ngs_db.name')"
db_container="$("${compose[@]}" ps --all --quiet db)"
if [[ -n "$db_container" ]]; then
    current_volume="$(docker inspect --format '{{range .Mounts}}{{if eq .Destination "/var/lib/mysql"}}{{.Name}}{{end}}{{end}}' "$db_container")"
    if [[ "$current_volume" != "$db_volume" ]]; then
        echo "This stack is using $current_volume. Set NGS_DATA_PREFIX to keep that database before upgrading." >&2
        exit 1
    fi
fi
if [[ ! "$site" =~ ^[a-zA-Z0-9][a-zA-Z0-9.-]+$ || "$site" == *..* ]]; then
    echo 'Set NGS_SITE to a valid DNS name.' >&2
    exit 1
fi
for app in "${custom_apps[@]}"; do
    if [[ ! "$app" =~ ^ngs_[a-z][a-z0-9_]*$ || "$app" == ngs_erp ]]; then
        echo "Invalid optional app name: $app" >&2
        exit 1
    fi
done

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
