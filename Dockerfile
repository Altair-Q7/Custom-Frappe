# syntax=docker/dockerfile:1
ARG ERPNEXT_VERSION=v16.50.0
FROM frappe/erpnext:${ERPNEXT_VERSION}

# Space-separated NGS custom module apps from apps/ to include in this image.
# ngs_erp is always included. A client image lists only the apps the client was given.
ARG NGS_APPS=""

RUN --mount=type=bind,source=apps,target=/tmp/ngs-apps \
    --mount=type=bind,source=Assets,target=/tmp/ngs-assets \
    set -eu; \
    site_packages="$(env/bin/python -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"; \
    for app in ngs_erp ${NGS_APPS}; do \
        if [ ! -f "/tmp/ngs-apps/$app/$app/hooks.py" ]; then echo "Unknown NGS app: $app" >&2; exit 1; fi; \
        cp -r "/tmp/ngs-apps/$app" "apps/$app"; \
        find "apps/$app" -name __pycache__ -prune -exec rm -rf {} +; \
        echo "/home/frappe/frappe-bench/apps/$app" > "$site_packages/$app.pth"; \
        if [ -d "apps/$app/$app/public" ]; then rm -rf "assets/$app"; cp -r "apps/$app/$app/public" "assets/$app"; fi; \
        env/bin/python -c "import $app.hooks"; \
    done; \
    mkdir -p assets/ngs_erp/images; \
    cp "/tmp/ngs-assets/Nexora Global Solutions Logo.png" assets/ngs_erp/images/ngs-logo.png
