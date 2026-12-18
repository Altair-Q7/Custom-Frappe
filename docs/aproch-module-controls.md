# Manage Aproch modules from NGS

**NGS Home → Module Management → Aproch ERP modules** displays the policy applied by the independent Aproch ERP site. An NGS Super Admin can change Accounts, Assets, Buying, Maintenance, Manufacturing, Projects, Quality Management, Selling, Stock, Subcontracting and Support. CRM and Aproch Payments stay enabled for booking operations. Core ERPNext services stay available. Aproch Nutrition is empty and disabled. The site keeps records when a module is disabled.

Aproch stores the effective policy and enforces it on Desk routes, standard document permissions and queries, and covered Frappe API requests. Reload Aproch to update its dock, the available modules in Administration, onboarding and Desk search. ERPNext role permissions still apply inside enabled modules. NGS sends the changed switches only, and repeating an update is safe. If a request times out, reopen Module Management to read the applied policy.

## Connect the sites

Set `aproch_ngs_module_controller` in Aproch’s site config to the username of a dedicated Frappe Website User. Set `ngs_aproch_module_control` in NGS’s site config to an object with `url` and `token`. The token is that user’s Frappe API key and secret joined by a colon. Keep the credentials in protected site configuration.

When both stacks share a Docker host, create the private peer network once.

```sh
docker network create --internal ngs-aproch-modules
```

Run NGS with `-f compose.yaml -f compose.aproch-control.yaml` and Aproch with `-f erp/compose.yaml -f erp/compose.ngs-control.yaml`. Use `http://aproch-module-policy` as the NGS controller URL. The network connects the NGS backend to the Aproch frontend only. For separate hosts use a private HTTPS origin.

When releasing changes to the NGS Home Page script, run `bench --site ngs.localhost execute frappe.cache_manager.reset_metadata_version` and reload the Desk so existing browser sessions load the new switches.
