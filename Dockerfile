ARG ERPNEXT_VERSION=v16.50.0
FROM frappe/erpnext:${ERPNEXT_VERSION}

COPY --chown=frappe:root ngs_erp/ngs_erp/ /home/frappe/frappe-bench/apps/ngs_erp/ngs_erp/
COPY --chown=frappe:root ngs_erp/ngs_erp/public/ /home/frappe/frappe-bench/assets/ngs_erp/
COPY --chown=frappe:root ["Assets/Nexora Global Solutions Logo.png", "/home/frappe/frappe-bench/assets/ngs_erp/images/ngs-logo.png"]
ENV PYTHONPATH=/home/frappe/frappe-bench/apps/ngs_erp

RUN env/bin/python -c "import ngs_erp.hooks"
