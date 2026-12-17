# NGS Demo Module

NGS custom module app providing the **Demo Module** module. It requires `ngs_erp`,
and its module is switchable per client in NGS Module Management.

Include it in an image by adding `ngs_demo_module` to `NGS_APPS` in `.env`, then run
`bash scripts/bootstrap.sh`. On an existing site, rebuild and run
`bench --site <site> install-app ngs_demo_module`.
