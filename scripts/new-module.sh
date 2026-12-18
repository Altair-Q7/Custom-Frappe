#!/usr/bin/env bash
# Scaffold an NGS custom module app in apps/.
#
#   bash scripts/new-module.sh <app_name> "<Module Name>" ["App Title"]
#
# Example: bash scripts/new-module.sh ngs_fleet "Fleet" "NGS Fleet"
#
# The app's modules become switchable in Module Management. Add DocTypes in
# Desk (Developer Mode) or as JSON under apps/<app_name>/<app_name>/<module_folder>/doctype/.
set -euo pipefail

cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."

app="${1:?Usage: new-module.sh <app_name> \"<Module Name>\" [\"App Title\"]}"
module="${2:?Give the module name, e.g. \"Fleet\"}"
title="${3:-$module}"

if [[ ! "$app" =~ ^ngs_[a-z][a-z0-9_]{1,40}$ ]]; then
    echo "App names start with ngs_ and use lowercase letters, digits and underscores." >&2
    exit 1
fi
if [[ ! "$module" =~ ^[A-Z][A-Za-z0-9\ ]{1,60}$ ]]; then
    echo "Module names start with a capital letter and use letters, digits and spaces." >&2
    exit 1
fi
title_pattern='^[A-Za-z0-9][A-Za-z0-9 .&()_-]{0,79}$'
if [[ ! "$title" =~ $title_pattern ]]; then
    echo "Use a plain title with letters, numbers and common punctuation." >&2
    exit 1
fi
if [[ -e "apps/$app" ]]; then
    echo "apps/$app already exists." >&2
    exit 1
fi

module_folder="$(tr '[:upper:] ' '[:lower:]_' <<< "$module")"
root="apps/$app"
mkdir -p "$root/$app/$module_folder/doctype" "$root/$app/public" "$root/$app/tests"

printf '__version__ = "0.1.0"\n' > "$root/$app/__init__.py"
: > "$root/$app/$module_folder/__init__.py"
: > "$root/$app/$module_folder/doctype/__init__.py"
: > "$root/$app/tests/__init__.py"
printf '%s\n' "$module" > "$root/$app/modules.txt"
printf '[pre_model_sync]\n\n[post_model_sync]\n' > "$root/$app/patches.txt"

cat > "$root/$app/hooks.py" <<EOF
app_name = "$app"
app_title = "$title"
app_publisher = "Nexora Global Solutions"
app_description = "NGS custom module: $module"
app_email = ""
app_license = "GPL-3.0"
app_version = "0.1.0"
required_apps = ["erpnext", "ngs_erp"]

# Makes every module of this app switchable in NGS Module Management.
ngs_entitlement_app = True
EOF

cat > "$root/pyproject.toml" <<EOF
[project]
name = "$app"
version = "0.1.0"
description = "NGS custom module: $module"
requires-python = ">=3.10"
dependencies = []

[build-system]
requires = ["flit_core >=3.4,<4"]
build-backend = "flit_core.buildapi"
EOF

cat > "$root/README.md" <<EOF
# $title

NGS custom module app providing the **$module** module. It requires \`ngs_erp\`,
and its module is switchable per client in NGS Module Management.

Include it in an image by adding \`$app\` to \`NGS_APPS\` in \`.env\`, then run
\`bash scripts/bootstrap.sh\`. On an existing site, rebuild and run
\`bench --site <site> install-app $app\`.
EOF

echo "Created $root with module \"$module\"."
echo "Next: add $app to NGS_APPS in .env and run bash scripts/bootstrap.sh."
