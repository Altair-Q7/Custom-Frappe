frappe.pages["ngs-home"].on_page_load = function (wrapper) {
    const page = frappe.ui.make_app_page({
        parent: wrapper, title: __("NGS Home"), single_column: true, hide_sidebar: true, hide_dock: true,
    });
    wrapper.ngsDesk = new NgsDesk(page.main.get(0));
    wrapper.ngsDesk.start();
};

frappe.pages["ngs-home"].on_page_show = function (wrapper) {
    wrapper.ngsDesk?.refresh();
};

function ngsElement(tag, className, text) {
    const element = document.createElement(tag);
    if (className) element.className = className;
    if (text !== undefined) element.textContent = text;
    return element;
}

function ngsIcon(name, className = "") {
    const icon = ngsElement("span", "ngs-icon " + className);
    icon.setAttribute("aria-hidden", "true");
    icon.innerHTML = frappe.utils.icon(name, "sm");
    return icon;
}

function ngsButton(label, action, icon, className = "ngs-button") {
    const button = ngsElement("button", className);
    button.type = "button";
    if (icon) button.append(ngsIcon(icon));
    button.append(ngsElement("span", "", label));
    button.addEventListener("click", action);
    return button;
}

class NgsDesk {
    constructor(container) {
        this.root = ngsElement("div", "ngs-shell");
        container.append(this.root);
        this.view = "home";
        this.period = "month";
        this.series = "invoices";
        this.request = 0;
    }

    async start() {
        if (this.loading) return;
        this.loading = true;
        this.root.replaceChildren(ngsElement("p", "ngs-empty", __("Loading your workspace…")));
        try {
            this.shell = await this.call("get_shell");
            this.company = this.shell.companies.find(row => row.name === this.shell.default_company)?.name
                || this.shell.companies[0]?.name;
            this.render();
            await this.refresh();
        } catch {
            this.root.replaceChildren(ngsElement("p", "ngs-empty", __("The workspace could not be loaded.")),
                ngsButton(__("Retry"), () => this.start(), "refresh-cw"));
        } finally {
            this.loading = false;
        }
    }

    async call(method, args = {}, type = "GET") {
        const endpoint = method.includes(".") ? method : "ngs_erp.api.desk." + method;
        const response = await frappe.call({ method: endpoint, args, type });
        return response.message;
    }

    async refresh() {
        if (!this.shell || !this.company || !["home", "accounting"].includes(this.view)) return;
        const request = ++this.request;
        this.data = null;
        this.failed = false;
        this.render();
        try {
            const data = await this.call("get_dashboard", {
                company: this.company, period: this.period, series: this.series,
            });
            if (request !== this.request) return;
            this.data = data;
        } catch {
            if (request !== this.request) return;
            this.failed = true;
        }
        this.render();
    }

    open(view) {
        this.view = view;
        if (view === "modules" && this.shell.can_manage_aproch) this.loadAprochPolicy();
        this.render();
        if (!this.data) this.refresh();
    }

    go(doctype, name) {
        return name ? frappe.set_route("Form", doctype, name) : frappe.set_route("List", doctype);
    }

    moduleRoute(module) {
        return module.workspace ? frappe.set_route("Workspaces", module.workspace) : this.go(module.doctype);
    }

    render() {
        if (!this.shell) return;
        const side = ngsElement("aside", "ngs-sidebar");
        side.append(this.sidebar());
        this.sidebarNode = side;
        const main = ngsElement("main", "ngs-main");
        const content = ngsElement("div", "ngs-content");
        main.append(this.toolbar(), content);
        if (this.view === "home" || this.view === "accounting") this.dashboard(content);
        if (this.view === "modules") this.modules(content);
        if (this.view === "features") this.features(content);
        if (this.view === "settings") this.settings(content);
        if (this.view === "reports") this.reports(content);
        this.root.replaceChildren(side, main);
        if (frappe.boot.desk_settings.notifications && !this.notifications) {
            this.notifications = new frappe.ui.Notifications({
                wrapper: $(this.toolbarNode),
                popover: true,
            });
        }
    }

    toolbar() {
        if (this.toolbarNode) return this.toolbarNode;
        const toolbar = ngsElement("header", "ngs-toolbar");
        const menuButton = ngsButton(__("Menu"), () => {
            const open = this.sidebarNode.classList.toggle("ngs-menu-open");
            menuButton.setAttribute("aria-expanded", String(open));
        }, "menu", "ngs-toolbar-button ngs-mobile-menu");
        menuButton.setAttribute("aria-expanded", "false");
        toolbar.append(menuButton);
        if (frappe.boot.desk_settings.search_bar) {
            const search = ngsButton(__("Search or run a command"), () => {
                document.querySelector(".body-sidebar .navbar-modal-search-mobile")?.click();
            }, "search", "ngs-toolbar-button ngs-search");
            search.append(ngsElement("kbd", "", "Ctrl K"));
            toolbar.append(search);
        }
        if (frappe.boot.desk_settings.notifications) {
            toolbar.append(ngsButton(__("Notifications"), () => {},
                "bell", "ngs-toolbar-button ngs-notifications desktop-notification-icon"));
        }
        const account = ngsElement("details", "ngs-menu ngs-account");
        const summary = ngsElement("summary", "ngs-toolbar-button");
        const avatar = ngsElement("span", "ngs-avatar", (frappe.session.user_fullname || "N").slice(0, 2).toUpperCase());
        summary.append(avatar, ngsElement("span", "ngs-account-name", frappe.session.user_fullname), ngsIcon("chevron-down"));
        const options = ngsElement("div", "ngs-menu-items");
        options.append(
            ngsButton(__("My Profile"), () => {
                account.open = false;
                frappe.require("user_settings_dialog.bundle.js").then(() => frappe.ui.show_user_settings("profile"));
            }, "user", "ngs-menu-item"),
            ngsButton(__("Sign Out"), () => frappe.app.logout(), "log-out", "ngs-menu-item"),
        );
        account.append(summary, options);
        toolbar.append(account);
        this.toolbarNode = toolbar;
        return this.toolbarNode;
    }

    sidebar() {
        const fragment = document.createDocumentFragment();
        const brand = ngsElement("button", "ngs-brand");
        brand.type = "button";
        brand.addEventListener("click", () => this.open("home"));
        const logo = ngsElement("img", "ngs-logo");
        logo.src = this.shell.logo;
        logo.alt = "";
        const brandText = ngsElement("span", "ngs-brand-copy");
        brandText.append(ngsElement("strong", "", this.shell.brand),
            ngsElement("small", "", __("Business workspace")));
        brand.append(logo, brandText);
        fragment.append(brand);

        const nav = ngsElement("nav", "ngs-nav");
        nav.setAttribute("aria-label", __("NGS navigation"));
        const item = (label, icon, view, action) => {
            const active = this.view === view;
            const button = ngsButton(label, action || (() => this.open(view)), icon,
                "ngs-nav-item" + (active ? " is-current" : ""));
            if (active) button.setAttribute("aria-current", "page");
            nav.append(button);
        };
        item(__("Home"), "home", "home");
        nav.append(ngsElement("span", "ngs-nav-heading", __("Operations")));
        for (const module of this.shell.modules) {
            if (this.shell.settings.hidden.includes(module.key)) continue;
            if (module.key === "Accounting") {
                item(module.name, module.icon, "accounting");
            } else {
                item(module.name, module.icon, "module-" + module.key, () => this.moduleRoute(module));
            }
        }
        item(__("Reports"), "chart-no-axes-column", "reports");
        nav.append(ngsElement("span", "ngs-nav-heading", __("Administration")));
        if (this.shell.can_manage) {
            item(__("Module Management"), "layout-grid", "modules");
            item(__("Feature Management"), "sliders-horizontal", "features");
        }
        item(__("Settings"), "settings", "settings");
        item(__("ERPNext Apps"), "grid", "desktop", () => frappe.set_route("desktop"));
        fragment.append(nav);
        return fragment;
    }

    heading(parent, title, description, controls) {
        const header = ngsElement("header", "ngs-heading");
        const copy = ngsElement("div", "ngs-heading-copy");
        copy.append(ngsElement("h1", "", title));
        if (description) copy.append(ngsElement("p", "", description));
        header.append(copy);
        if (controls) header.append(controls);
        parent.append(header);
    }

    select(label, options, value, onChange) {
        const control = ngsElement("label", "ngs-select");
        control.append(ngsElement("span", "ngs-control-label", label));
        const select = ngsElement("select");
        for (const [key, text] of options) {
            const option = ngsElement("option", "", text);
            option.value = key;
            option.selected = key === value;
            select.append(option);
        }
        select.addEventListener("change", () => onChange(select.value));
        control.append(select);
        return control;
    }

    dashboard(parent) {
        const accounting = this.view === "accounting";
        const controls = ngsElement("div", "ngs-controls");
        if (this.shell.companies.length) {
            controls.append(this.select(__("Company"), this.shell.companies.map(row => [row.name, row.name]),
                this.company, value => { this.company = value; this.refresh(); }));
            controls.append(this.select(__("Period"), [
                ["month", __("This Month")], ["quarter", __("Last 3 Months")], ["year", __("Last 12 Months")],
            ], this.period, value => { this.period = value; this.refresh(); }));
        }
        if (this.data?.actions.length) controls.append(this.createMenu(this.data.actions));
        const name = (frappe.session.user_fullname || frappe.session.user).trim().split(/\s+/)[0];
        this.heading(parent, accounting ? __("Accounting Overview") : __("Welcome, {0}", [name]),
            accounting ? __("Review invoice balances and open the accounting reports.")
                : __("Here’s what’s happening in your business."),
            controls);
        if (!this.company) {
            parent.append(this.panel(__("Company required"), __("Ask your administrator for access to an ERPNext Company.")));
            return;
        }
        if (this.failed || !this.data) {
            const status = this.panel(this.failed ? __("Dashboard unavailable") : __("Loading company data"),
                this.failed ? __("Refresh to try again.") : __("Reading the records you have access to."));
            if (this.failed) status.append(ngsButton(__("Retry"), () => this.refresh(), "refresh-cw"));
            parent.append(status);
            return;
        }

        const {metrics, currency, payables} = this.data;
        const cards = accounting ? [
            [__("Invoice receivables"), metrics.receivables, currency, "wallet", "violet", "Sales Invoice", true],
            [__("Invoice payables"), payables, currency, "landmark", "mint", "Purchase Invoice", true],
            [__("Net invoiced sales"), metrics.invoices, currency, "coins", "blue", "Sales Invoice"],
        ] : [
            [__("Net invoiced sales"), metrics.invoices, currency, "coins", "blue", "Sales Invoice"],
            [__("Invoice receivables"), metrics.receivables, currency, "file-text", "violet", "Sales Invoice", true],
            [__("Sales orders"), metrics.orders, null, "shopping-cart", "mint", "Sales Order"],
            [__("Purchase orders"), metrics.purchases, null, "shopping-bag", "sky", "Purchase Order"],
        ];
        const metricsGrid = ngsElement("div", "ngs-metrics" + (accounting ? " ngs-metrics-three" : ""));
        for (const card of cards) metricsGrid.append(this.metric(...card));
        parent.append(metricsGrid);

        const panels = ngsElement("div", "ngs-panel-grid");
        if (this.shell.settings.features.show_trend) panels.append(this.trend());
        if (accounting) {
            const reports = this.panel(__("Accounting reports"));
            this.accountingLinks(reports);
            panels.append(reports);
        } else if (this.shell.settings.features.show_activity) {
            panels.append(this.activity());
        }
        if (this.shell.settings.features.show_tasks) panels.append(this.tasks());
        if (this.shell.settings.features.show_actions) panels.append(this.actions());
        parent.append(panels);
    }

    number(value, currency) {
        if (value === null) return "—";
        const options = currency ? {style: "currency", currency, maximumFractionDigits: 2} : {};
        const language = document.documentElement.lang || "en";
        const locale = currency === "INR" && language.startsWith("en") ? "en-IN" : language;
        return new Intl.NumberFormat(locale, options).format(value);
    }

    metric(label, value, currency, icon, tone, doctype, balance = false) {
        const tile = ngsElement("article", "ngs-metric");
        const detail = ngsElement("div", "ngs-metric-copy");
        const descriptor = balance
            ? __("Open balance in {0}", [currency]) : __("Selected period");
        detail.append(ngsElement("span", "ngs-metric-label", label),
            ngsElement("strong", "ngs-metric-value", this.number(value, currency)),
            ngsElement("small", "ngs-metric-detail", value === null ? __("Restricted by permissions") : descriptor));
        tile.append(ngsIcon(icon, "ngs-badge " + tone), detail);
        if (value !== null) {
            tile.append(ngsButton(__("View"), () => {
                const filters = {company: this.company, docstatus: 1};
                if (balance) {
                    filters.outstanding_amount = [">", 0];
                    filters.party_account_currency = currency;
                } else {
                    const dateField = doctype === "Sales Invoice" ? "posting_date" : "transaction_date";
                    filters[dateField] = ["between", [this.data.from_date, this.data.to_date]];
                }
                frappe.route_options = filters;
                this.go(doctype);
            }, "chevron-right", "ngs-metric-link"));
        }
        return tile;
    }

    panel(title, emptyMessage) {
        const section = ngsElement("section", "ngs-panel");
        const head = ngsElement("div", "ngs-panel-head");
        head.append(ngsElement("h2", "", title));
        section.append(head);
        if (emptyMessage) section.append(ngsElement("p", "ngs-empty", emptyMessage));
        return section;
    }

    trend() {
        const section = this.panel(__("Business Trend"));
        const tabs = ngsElement("div", "ngs-tabs");
        for (const [series, label] of [
            ["invoices", __("Invoiced Sales")], ["orders", __("Sales Orders")], ["purchases", __("Purchases")],
        ]) {
            const button = ngsButton(label, () => { this.series = series; this.refresh(); }, null,
                "ngs-tab" + (this.series === series ? " is-current" : ""));
            button.setAttribute("aria-pressed", String(this.series === series));
            tabs.append(button);
        }
        section.firstChild.append(tabs);
        const values = this.data.trend.filter(row => row.value !== null);
        if (!values.length) {
            section.append(ngsElement("p", "ngs-empty", __("This metric is unavailable for your role.")));
            return section;
        }
        const maximum = Math.max(1, ...values.map(row => Math.abs(row.value)));
        const chart = ngsElement("ul", "ngs-chart");
        chart.setAttribute("aria-label", __("Values for the selected period"));
        for (const row of values) {
            const column = ngsElement("li", "ngs-column");
            const value = this.number(row.value, this.series === "invoices" ? this.data.currency : null);
            column.title = row.label + ": " + value;
            const track = ngsElement("div", "ngs-track");
            const bar = ngsElement("span", "ngs-bar" + (row.value < 0 ? " is-negative" : ""));
            bar.style.height = Math.max(2, Math.abs(row.value) / maximum * 95) + "%";
            track.append(bar);
            column.append(ngsElement("span", "sr-only", value), track, ngsElement("span", "ngs-tick", row.label));
            chart.append(column);
        }
        section.append(chart);
        if (values.every(row => row.value === 0)) {
            section.append(ngsElement("p", "ngs-chart-note", __("No activity in this period.")));
        }
        return section;
    }

    line(label, subtitle, icon, action) {
        const button = ngsElement("button", "ngs-line");
        button.type = "button";
        button.addEventListener("click", action);
        const copy = ngsElement("span", "ngs-line-copy");
        copy.append(ngsElement("strong", "", label), ngsElement("small", "", subtitle));
        button.append(ngsIcon(icon, "ngs-badge sky"), copy, ngsIcon("chevron-right"));
        return button;
    }

    activity() {
        const section = this.panel(__("Recent Activity"));
        for (const row of this.data.activity) section.append(this.line(
            __(row.doctype) + " · " + row.name,
            [row.party, frappe.datetime.prettyDate(row.modified)].filter(Boolean).join(" · "),
            "file-text", () => this.go(row.doctype, row.name)));
        if (!this.data.activity.length) section.append(ngsElement("p", "ngs-empty", __("No submitted activity to show.")));
        return section;
    }

    tasks() {
        const section = this.panel(__("My Tasks"));
        section.firstChild.append(ngsButton(__("View All"), () => this.go("ToDo"), "arrow-up-right", "ngs-text-button"));
        for (const row of this.data.tasks) section.append(this.line(
            row.description || __("Task {0}", [row.name]),
            [__(row.priority || "Open"), row.date ? frappe.datetime.str_to_user(row.date) : ""].filter(Boolean).join(" · "),
            "list-checks", () => this.go("ToDo", row.name)));
        if (!this.data.tasks.length) section.append(ngsElement("p", "ngs-empty", __("You have no open tasks to display.")));
        return section;
    }

    createMenu(actions) {
        const menu = ngsElement("details", "ngs-menu");
        const summary = ngsElement("summary", "ngs-button ngs-primary");
        summary.append(ngsIcon("plus"), ngsElement("span", "", __("Create")), ngsIcon("chevron-down"));
        const options = ngsElement("div", "ngs-menu-items");
        for (const action of actions) options.append(ngsButton(action.label, () => {
            menu.open = false;
            this.createDocument(action.doctype);
        }, action.icon, "ngs-menu-item"));
        menu.append(summary, options);
        return menu;
    }

    createDocument(doctype) {
        const defaults = this.company && doctype !== "Customer" ? {company: this.company} : {};
        frappe.new_doc(doctype, defaults);
    }

    actions() {
        const section = this.panel(__("Quick Actions"));
        const grid = ngsElement("div", "ngs-actions");
        for (const action of this.data.actions) grid.append(ngsButton(action.label,
            () => this.createDocument(action.doctype), action.icon, "ngs-action"));
        if (this.data.actions.length) section.append(grid);
        else section.append(ngsElement("p", "ngs-empty", __("No creation actions are available for your role.")));
        return section;
    }

    settingsForm(method, args, onSaved, label = __("Save Changes"), savedMessage = __("NGS settings saved")) {
        const controls = ngsElement("div", "ngs-controls");
        const button = ngsButton(label, async () => {
            button.disabled = true;
            try {
                onSaved(await this.call(method, args(), "POST"));
                this.data = null;
                this.render();
                frappe.show_alert({message: savedMessage, indicator: "green"});
            } catch {
                frappe.show_alert({message: __("Could not save NGS settings"), indicator: "red"});
            } finally {
                button.disabled = false;
            }
        }, "check", "ngs-button ngs-primary");
        controls.append(button);
        return controls;
    }

    toggle(label, on) {
        const input = ngsElement("input", "ngs-switch");
        input.type = "checkbox";
        input.checked = on;
        input.setAttribute("aria-label", label);
        return input;
    }

    modules(parent) {
        if (!this.shell.can_manage) return;
        if (this.shell.can_manage_aproch) {
            this.heading(parent, __("Module Management"));
            this.aprochModules(parent);
        }
        const state = this.shell.entitlements;
        if (!state.organisation) {
            this.navigationSettings(parent);
            return;
        }
        const description = __("Manage optional modules for this site. ERPNext roles handle business permissions.");
        const inputs = new Map();
        const controls = state.locked ? null : this.settingsForm("save_entitlements",
            () => ({modules: Object.fromEntries([...inputs].map(([key, input]) => [key, input.checked]))}),
            result => { this.shell.entitlements = result; frappe.ui.toolbar.clear_cache?.(); });
        this.heading(parent, this.shell.can_manage_aproch ? __("This NGS site") : __("Module Management"),
            description, controls);
        const status = [__("Organisation: {0}", [state.organisation_name || state.organisation])];
        if (!state.active) status.push(__("Inactive: every switchable module is blocked"));
        if (state.locked) status.push(__("Handed over: entitlements are locked"));
        parent.append(ngsElement("p", "ngs-chart-note", status.join(" · ")));
        const grid = ngsElement("div", "ngs-module-grid");
        for (const module of state.modules) {
            const card = ngsElement("article", "ngs-panel ngs-module-card");
            const input = this.toggle(__("Enable {0}", [module.label]), module.enabled);
            input.disabled = state.locked;
            inputs.set(module.module, input);
            const head = ngsElement("div", "ngs-module-head");
            head.append(ngsIcon("layout-grid", "ngs-badge blue"), ngsElement("h2", "", module.label));
            const footer = ngsElement("div", "ngs-module-footer");
            const label = () => input.checked ? __("Enabled") : __("Disabled");
            const pill = ngsElement("span", "ngs-pill", label());
            input.addEventListener("change", () => { pill.textContent = label(); });
            footer.append(pill, input);
            card.append(head, footer);
            grid.append(card);
        }
        if (!state.modules.length) parent.append(this.panel(__("No switchable modules"),
            __("Save the organisation once to list its modules.")));
        parent.append(grid);
    }

    async loadAprochPolicy() {
        if (this.aprochLoading) return;
        this.aprochLoading = true;
        this.aprochPolicy = null;
        this.render();
        try {
            this.aprochPolicy = await this.call("ngs_erp.api.aproch_modules.get_policy");
        } catch {
            this.aprochPolicy = null;
        } finally {
            this.aprochLoading = false;
            this.render();
        }
    }

    aprochModules(parent) {
        const section = this.panel(__("Aproch ERP modules"));
        parent.append(section);
        if (this.aprochLoading) {
            section.append(ngsElement("p", "ngs-empty", __("Checking Aproch ERP…")));
            return;
        }
        if (!this.aprochPolicy) {
            section.append(ngsElement("p", "ngs-empty", __("Aproch ERP module status is unavailable.")),
                ngsButton(__("Refresh Aproch status"), () => this.loadAprochPolicy(), "refresh-cw"));
            return;
        }
        const modules = this.aprochPolicy.modules;
        const configurable = new Set(this.aprochPolicy.configurable);
        const inputs = new Map();
        section.firstChild.append(this.settingsForm("ngs_erp.api.aproch_modules.save_policy",
            () => ({modules: Object.fromEntries([...inputs]
                .filter(([name, input]) => input.checked !== modules[name])
                .map(([name, input]) => [name, input.checked]))}),
            result => { this.aprochPolicy = result; },
            __("Apply to Aproch"), __("Aproch ERP confirmed the module policy")));
        for (const [name, enabled] of Object.entries(modules)) {
            const row = ngsElement("div", "ngs-feature-row");
            const controls = ngsElement("div", "ngs-module-footer");
            const badge = ngsElement("span", "ngs-pill", enabled ? __("Enabled") : __("Disabled"));
            controls.append(badge);
            if (configurable.has(name)) {
                const toggle = this.toggle(__("Enable {0} for Aproch", [name]), enabled);
                toggle.addEventListener("change", () => {
                    badge.textContent = toggle.checked ? __("Enabled") : __("Disabled");
                });
                inputs.set(name, toggle);
                controls.append(toggle);
            }
            row.append(ngsIcon("layout-grid", "ngs-badge sky"), ngsElement("strong", "", __(name)), controls);
            section.append(row);
        }
    }

    navigationSettings(parent) {
        const inputs = new Map();
        const controls = this.settingsForm("save_navigation", () => {
            const hidden = new Set(this.shell.settings.hidden);
            for (const [key, input] of inputs) {
                if (input.checked) hidden.delete(key);
                else hidden.add(key);
            }
            return {hidden: [...hidden]};
        }, result => { this.shell.settings = result; });
        this.heading(parent, this.shell.can_manage_aproch ? __("NGS Desk navigation") : __("Module Management"),
            __("Choose the modules shown in NGS navigation. Use ERPNext roles to control record access."), controls);
        const grid = ngsElement("div", "ngs-module-grid");
        for (const module of this.shell.modules) {
            const card = ngsElement("article", "ngs-panel ngs-module-card");
            const input = this.toggle(__("Show {0} in navigation", [module.name]),
                !this.shell.settings.hidden.includes(module.key));
            inputs.set(module.key, input);
            const head = ngsElement("div", "ngs-module-head");
            head.append(ngsIcon(module.icon, "ngs-badge blue"), ngsElement("h2", "", module.name));
            const footer = ngsElement("div", "ngs-module-footer");
            const label = () => input.checked ? __("Shown") : __("Hidden");
            const badge = ngsElement("span", "ngs-pill", label());
            input.onchange = () => { badge.textContent = label(); };
            footer.append(badge, input);
            card.append(head, footer, ngsButton(__("Open Workspace"), () => this.moduleRoute(module),
                "arrow-up-right", "ngs-text-button"));
            grid.append(card);
        }
        parent.append(grid);
    }

    features(parent) {
        if (!this.shell.can_manage) return;
        const inputs = new Map();
        this.heading(parent, __("Feature Management"), __("Choose the tools shown on the NGS dashboard."),
            this.settingsForm("save_preferences",
                () => ({features: Object.fromEntries([...inputs].map(([key, input]) => [key, input.checked]))}),
                result => { this.shell.settings = result; }));
        const panel = this.panel(__("Dashboard features"));
        for (const [key, label] of Object.entries(this.shell.feature_labels)) {
            const row = ngsElement("label", "ngs-feature-row");
            const input = this.toggle(label, this.shell.settings.features[key]);
            inputs.set(key, input);
            row.append(ngsIcon("layout-dashboard", "ngs-badge sky"), ngsElement("strong", "", label), input);
            panel.append(row);
        }
        const native = this.panel(__("ERPNext features"));
        this.links(native, [
            ["Quotation", __("Quotations"), "file-text"], ["Delivery Note", __("Delivery Notes"), "truck"],
            ["Serial No", __("Serial Numbers"), "scan-line"], ["Batch", __("Batches"), "package"],
            ["Currency", __("Currencies"), "coins"], ["Timesheet", __("Timesheets"), "clock"],
        ]);
        const grid = ngsElement("div", "ngs-panel-grid");
        grid.append(panel, native);
        parent.append(grid);
    }

    links(parent, entries) {
        for (const [doctype, label, icon, detail] of entries) {
            if (this.shell.links[doctype]) parent.append(this.line(label, detail || __("Open in ERPNext"), icon, () => this.go(doctype)));
        }
    }

    settings(parent) {
        this.heading(parent, __("Organisation Settings"), __("Configure the company, branding and ERP workflows."));
        const company = this.panel(__("Company and branding"));
        this.links(company, [
            ["Company", __("Company Setup"), "building-2", __("General, fiscal and accounting details")],
            ["Website Settings", __("Branding"), "palette", __("Logo, site name and website theme")],
            ["System Settings", __("System Settings"), "settings-2", __("Language, timezone and defaults")],
        ]);
        const operations = this.panel(__("Business settings"));
        this.links(operations, [
            ["Selling Settings", __("Selling Settings"), "shopping-cart"],
            ["Buying Settings", __("Buying Settings"), "shopping-bag"],
            ["Stock Settings", __("Stock Settings"), "box"],
            ["Accounts Settings", __("Accounts Settings"), "landmark"],
        ]);
        const access = this.panel(__("Users and roles"));
        this.links(access, [["User", __("Users"), "users"], ["Role", __("Roles"), "shield"]]);
        if (this.shell.links.Role) access.append(this.line(__("Role Permissions"), __("Manage document access"),
            "key", () => frappe.set_route("permission-manager")));
        if (this.shell.can_manage) {
            access.append(this.line(__("NGS Organisations"), __("Clients and their module entitlements"),
                "building-2", () => this.go("NGS Organisation")));
            company.append(
                this.line(__("Client Theme"), __("Brand name, logos and colours"), "palette",
                    () => frappe.set_route("Form", "NGS Theme Settings")),
                this.line(__("NGS Desk Settings"), __("Site organisation and dashboard features"), "settings-2",
                    () => frappe.set_route("Form", "NGS Desk Settings")));
        }
        const grid = ngsElement("div", "ngs-panel-grid");
        for (const pane of [company, operations, access]) {
            if (pane.childElementCount > 1) grid.append(pane);
        }
        if (!grid.childElementCount) parent.append(this.panel(__("Settings access"), __("Your role has no settings shortcuts.")));
        else parent.append(grid);
    }

    accountingLinks(section) {
        const accounting = this.shell.modules.find(module => module.key === "Accounting");
        if (accounting) section.append(this.line(__("Accounting Workspace"), __("Open in ERPNext"),
            "landmark", () => this.moduleRoute(accounting)));
        for (const [key, name] of [["Sales Invoice", "Accounts Receivable"], ["Purchase Invoice", "Accounts Payable"]]) {
            if (this.shell.links[key]) section.append(this.line(__(name), __("Open report"),
                "chart-no-axes-column", () => {
                    if (this.company) frappe.route_options = {company: this.company};
                    frappe.set_route("query-report", name);
                }));
        }
    }

    reports(parent) {
        this.heading(parent, __("Reports"), __("Open the native ERPNext reporting tools."));
        const report = this.panel(__("Reports and analysis"));
        this.links(report, [["Report", __("Report List"), "clipboard-list"],
            ["Sales Order", __("Sales Order List"), "shopping-cart"],
            ["Purchase Order", __("Purchase Order List"), "shopping-bag"]]);
        this.accountingLinks(report);
        if (report.childElementCount === 1) report.append(ngsElement("p", "ngs-empty", __("No report shortcuts are available for your role.")));
        parent.append(report);
    }
}
