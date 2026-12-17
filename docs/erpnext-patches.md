# Changes to ERPNext and Frappe source

NGS builds on unmodified ERPNext and Frappe. Everything NGS-specific lives in
`apps/ngs_erp` and the custom module apps, through Frappe hooks. This keeps
ERPNext updates, including security fixes, a matter of changing
`ERPNEXT_VERSION` and running `bench migrate`.

Change ERPNext or Frappe source only when no hook or add-on app can do the job.
When that happens:

1. Make the change in a pinned fork (`ngs-erpnext` or `ngs-frappe`) and build
   the base image from it; point `FROM` in the `Dockerfile` at that image.
2. Record the change below: what changed, why no hook works, and how to
   re-apply it after an upstream update.

## Current changes

None. The image's `apps/frappe` and `apps/erpnext` are identical to
`frappe/erpnext:v16.50.0`.

## Candidates

- **Deleting ERPNext modules from a handed-over client copy.** Today a module
  the client was not given stays in the code and is locked. Removing it would
  need edits across ERPNext, because its modules link to each other.
