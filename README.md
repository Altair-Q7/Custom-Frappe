# NGS ERP

The NGS ERP platform: unmodified ERPNext 16 and Frappe, plus NGS apps.

- `apps/ngs_erp`: the shared core: module entitlements, client theming, the
  NGS Desk and the handover lock. See [its README](apps/ngs_erp/README.md).
- `apps/ngs_*`: custom module apps, created with `scripts/new-module.sh`.
- `Dockerfile`, `compose.yaml`, `scripts/bootstrap.sh`: the local stack.

Open [NGS Home](http://ngs.localhost:8083/desk/ngs-home) for live company
metrics, workspaces, quick actions and administration. Nexora is the first
implementation. A client site runs the same app with its own database, theme
and optional modules.

- [Installation](INSTALLATION.md)
- [Provisioning a client system](docs/client-provisioning.md)
- [Changes to ERPNext and Frappe source](docs/erpnext-patches.md)
- [Audit and architecture](docs/2026-12-17-audit-and-architecture.md)
