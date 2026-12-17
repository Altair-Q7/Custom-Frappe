ARG ERPNEXT_VERSION=v16.50.0
FROM frappe/erpnext:${ERPNEXT_VERSION} AS select_apps

ARG NGS_APPS=""
COPY --chown=frappe:root apps/ /tmp/ngs-source/
COPY --chown=frappe:root ["Assets/Nexora Global Solutions Logo.png", "/tmp/ngs-logo.png"]
RUN set -eu; \
    mkdir -p /tmp/ngs-selected/apps /tmp/ngs-selected/assets/ngs_erp/images /tmp/ngs-selected/paths; \
    for app in ngs_erp ${NGS_APPS}; do \
        case "$app" in ngs_erp|ngs_*) ;; *) echo "Unexpected app name: $app" >&2; exit 1;; esac; \
        case "$app" in *[!a-z0-9_]*) echo "Invalid app name: $app" >&2; exit 1;; esac; \
        if [ ! -f "/tmp/ngs-source/$app/$app/hooks.py" ]; then echo "Unknown NGS app: $app" >&2; exit 1; fi; \
        cp -r "/tmp/ngs-source/$app" /tmp/ngs-selected/apps/; \
        printf '/home/frappe/frappe-bench/apps/%s\n' "$app" > "/tmp/ngs-selected/paths/$app.pth"; \
        if [ -d "/tmp/ngs-source/$app/$app/public" ]; then \
            mkdir -p "/tmp/ngs-selected/assets/$app"; \
            cp -r "/tmp/ngs-source/$app/$app/public/." "/tmp/ngs-selected/assets/$app/"; \
        fi; \
    done; \
    cp /tmp/ngs-logo.png /tmp/ngs-selected/assets/ngs_erp/images/ngs-logo.png

FROM frappe/erpnext:${ERPNEXT_VERSION}
COPY --from=select_apps --chown=frappe:root /tmp/ngs-selected/apps/ /home/frappe/frappe-bench/apps/
COPY --from=select_apps --chown=frappe:root /tmp/ngs-selected/assets/ /home/frappe/frappe-bench/assets/
COPY --from=select_apps --chown=frappe:root /tmp/ngs-selected/paths/ /tmp/ngs-app-paths/
RUN set -eu; \
    site_packages="$(env/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"; \
    cp /tmp/ngs-app-paths/*.pth "$site_packages/"; \
    env/bin/python -c 'import ngs_erp.hooks'
