/*
  pages.js: the HTML of every page.

  Text written by a student is always placed with the html`...` helper, which
  makes characters such as < harmless.
*/

class SafeHtml {
  constructor(text) { this.text = text; }
}

const ESCAPES = { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" };

function toHtml(value) {
  if (value instanceof SafeHtml) return value.text;
  if (Array.isArray(value)) return value.map(toHtml).join("");
  if (value === undefined || value === null || value === false) return "";
  return String(value).replace(/[&<>"']/g, (character) => ESCAPES[character]);
}

const html = (parts, ...values) => new SafeHtml(parts.map((part, i) => part + (i < values.length ? toHtml(values[i]) : "")).join(""));

const plural = (count, word) => `${count} ${word}${count === 1 ? "" : "s"}`;

// --- Icons and layout --------------------------------------------------------

const ICONS = {
  dashboard: html`<rect x="3.5" y="3.5" width="7" height="9" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="5" rx="1.5"/><rect x="13.5" y="11.5" width="7" height="9" rx="1.5"/><rect x="3.5" y="15.5" width="7" height="5" rx="1.5"/>`,
  list: html`<path d="M8.5 6h12M8.5 12h12M8.5 18h12M4 6h.01M4 12h.01M4 18h.01"/>`,
  income: html`<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M4.5 20h15"/>`,
  expense: html`<path d="M12 15V4M7.5 8.5 12 4l4.5 4.5M4.5 20h15"/>`,
  budget: html`<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12l6 6"/>`,
  category: html`<path d="M11.5 3.5H5A1.5 1.5 0 0 0 3.5 5v6.5l8.6 8.6a1.5 1.5 0 0 0 2.1 0l5.9-5.9a1.5 1.5 0 0 0 0-2.1zM8 8h.01"/>`,
  report: html`<path d="M4 20h16M7 16v-4M12 16V7M17 16v-6"/>`,
  profile: html`<circle cx="12" cy="8" r="4"/><path d="M4.5 20c.8-3.6 3.8-5.5 7.5-5.5s6.7 1.9 7.5 5.5"/>`,
  logout: html`<path d="M14 4.5H6A1.5 1.5 0 0 0 4.5 6v12A1.5 1.5 0 0 0 6 19.5h8M10 12h10.5M17 8.5l3.5 3.5-3.5 3.5"/>`,
  menu: html`<path d="M4 7h16M4 12h16M4 17h16"/>`,
};

const icon = (name) => html`<svg class="icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">${ICONS[name]}</svg>`;

const BRAND = html`<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect x="3" y="16" width="6" height="12" rx="2" fill="#e0653a"/><rect x="13" y="10" width="6" height="18" rx="2" fill="#fff"/><rect x="23" y="4" width="6" height="24" rx="2" fill="#4aa8d8"/></svg>
  <span>Student Smart<br>Budget Manager</span>`;

const MENU = [
  ["dashboard", "#/dashboard", "dashboard", "Dashboard"],
  ["transactions", "#/transactions", "list", "My Transactions"],
  ["income", "#/income/add", "income", "Add Income"],
  ["expense", "#/expense/add", "expense", "Add Expense"],
  ["budgets", "#/budgets", "budget", "My Budget"],
  ["categories", "#/categories", "category", "Categories"],
  ["reports", "#/reports", "report", "Reports"],
];

const menuLink = ([key, href, iconName, label], current) =>
  html`<a href="${href}" ${key === current ? html`aria-current="page"` : ""}>${icon(iconName)} ${label}</a>`;

const messageList = (messages) => messages.length > 0 && html`<div class="messages" role="status">
  ${messages.map(({ level, text }) => html`<p class="alert alert-${level}">${level === "warning" && html`<strong>Budget warning.</strong> `}${text}</p>`)}</div>`;

/* Pages behind the login: sidebar on the left, content on the right. */
const appLayout = (page, content, messages) => html`
<input type="checkbox" id="menu-toggle" class="menu-toggle" aria-label="Show menu">
<div class="topbar">
  <span class="brand">${BRAND}</span>
  <label for="menu-toggle" class="menu-button">${icon("menu")} Menu</label>
</div>
<div class="shell">
  <aside class="sidebar">
    <a class="brand" href="#/dashboard">${BRAND}</a>
    <nav class="nav" aria-label="Main">${MENU.map((item) => menuLink(item, page.menu))}</nav>
    <div class="nav nav-account">
      ${menuLink(["profile", "#/profile", "profile", "Profile"], page.menu)}
      <button type="button" id="logout">${icon("logout")} Logout</button>
    </div>
  </aside>
  <main class="content">
    <header class="page-header">
      <div><h1>${page.title}</h1>${page.subheading}</div>
      ${page.actions}
    </header>
    ${messageList(messages)}
    ${content}
  </main>
</div>`;

/* Login and registration pages. */
const authLayout = (page, content, messages) => html`
<div class="auth">
  <div class="auth-side">
    <span class="brand">${BRAND}</span>
    <div class="auth-art" aria-hidden="true">${Array(8).fill(html`<span></span>`)}</div>
    <p class="auth-text">Record what comes in, record what goes out, and see how much of this month's budget is left.</p>
  </div>
  <main class="auth-main"><div class="auth-form">
    ${messageList(messages)}
    <h1>${page.title}</h1>
    ${content}
  </div></main>
</div>`;

// --- Shared pieces -----------------------------------------------------------

function fieldHtml(field, value, error) {
  const id = `field-${field.name}`;
  const required = field.optional ? "" : html`required`;
  const described = error ? html`aria-invalid="true" aria-describedby="${id}-error"` : "";
  const input = field.options
    ? html`<select id="${id}" name="${field.name}" ${required} ${described}>
        ${field.empty && html`<option value="">${field.empty}</option>`}
        ${field.options.map(([key, label]) => html`<option value="${key}" ${String(key) === String(value) && html`selected`}>${label}</option>`)}
      </select>`
    : html`<input id="${id}" name="${field.name}" type="${field.type || "text"}" value="${field.type === "password" ? "" : value}" ${required} ${described} ${field.attrs}>`;
  return html`<div class="field ${error && "field-invalid"}">
    <label for="${id}">${field.label}</label>
    ${input}
    ${error && html`<p class="errorlist" id="${id}-error">${error}</p>`}
    ${field.help && html`<div class="help">${field.help}</div>`}
  </div>`;
}

const fieldsHtml = (fields, values, errors) => html`
  ${errors.form && html`<div class="alert alert-error" role="alert">${errors.form}</div>`}
  ${fields.map((field) => fieldHtml(field, values[field.name] ?? "", errors[field.name]))}`;

const formCard = (fields, button, cancel, wide) => (values, errors) => html`
<section class="card card-form">
  <form class="form ${wide && "form-two-columns"}" novalidate>
    ${fieldsHtml(fields, values, errors)}
    <div class="form-actions">
      <button type="submit" class="button">${button}</button>
      <a class="button button-secondary" href="${cancel}">Cancel</a>
    </div>
  </form>
</section>`;

const deleteCard = (text, details, button, cancel) => () => html`
<section class="card card-form">
  <p>${text}</p>
  ${details.length > 0 && html`<dl class="details">${details.map(([name, value]) => html`<div><dt>${name}</dt><dd>${value}</dd></div>`)}</dl>`}
  <form class="form-actions">
    <button type="submit" class="button button-danger">${button}</button>
    <a class="button button-secondary" href="${cancel}">Cancel</a>
  </form>
</section>`;

const transactionTable = (user, items, showActions) => html`
<table class="table table-stack">
  <thead><tr>
    <th scope="col">Date</th><th scope="col">Type</th><th scope="col">Category</th><th scope="col">Description</th><th scope="col" class="number">Amount</th>
    ${showActions && html`<th scope="col"><span class="visually-hidden">Actions</span></th>`}
  </tr></thead>
  <tbody>${items.map((item) => html`<tr>
    <td data-label="Date" class="nowrap">${dateShort(item.date)}</td>
    <td data-label="Type"><span class="type type-${item.kind}">${item.kind === "income" ? "Income" : "Expense"}</span></td>
    <td data-label="Category">${categoryName(user, item.categoryId)}</td>
    <td data-label="Description" class="description">${item.description || "–"}</td>
    <td data-label="Amount" class="number">${item.kind === "income" ? "+" : "−"}${money(item.amount)}</td>
    ${showActions && html`<td class="row-actions"><a href="#/transactions/${item.id}/edit">Edit</a> <a href="#/transactions/${item.id}/delete">Delete</a></td>`}
  </tr>`)}</tbody>
</table>`;

const barList = (rows, kind) => html`<ul class="bar-list">${rows.map((row) => html`<li>
  <span class="bar-name">${row.name}</span>
  <span class="bar-track"><span class="bar bar-${kind}" style="width: ${row.bar}%"></span></span>
  <span class="bar-value">${money(row.total)}</span>
</li>`)}</ul>`;

const meter = (status) => html`<div class="meter meter-${status.level}" role="img" aria-label="${status.percent}% of the budget is spent"><span style="width: ${status.bar}%"></span></div>`;

const statusHtml = (status) => html`<div class="budget-status">
  <div class="budget-status-head"><span class="budget-name">${status.name}</span><span class="badge badge-${status.level}">${status.label}</span></div>
  ${meter(status)}
  <div class="budget-status-foot">
    <span>${money(status.spent)} of ${money(status.budget.amount)} spent (${status.percent}%)</span>
    <span>${status.level === "over" ? `Over by ${money(-status.remaining)}` : `${money(status.remaining)} left`}</span>
  </div>
</div>`;

const warningList = (warnings) => warnings.length > 0 && html`<div class="messages">
  ${warnings.map((status) => html`<p class="alert alert-${status.level === "over" ? "error" : "warning"}"><strong>Budget warning.</strong> ${status.warning}</p>`)}</div>`;

const monthNav = (path, month, last) => html`<nav class="month-nav no-print" aria-label="Month">
  <a href="#/${path}?month=${shiftMonth(month, -1)}">‹ ${monthShort(shiftMonth(month, -1))}</a>
  <strong>${monthLong(month)}</strong>
  ${(!last || month < last) && html`<a href="#/${path}?month=${shiftMonth(month, 1)}">${monthShort(shiftMonth(month, 1))} ›</a>`}
</nav>`;

const stat = (heading, value, note, main) => html`<div class="stat ${main && "stat-main"}"><h2>${heading}</h2>
  ${value === null ? html`<p class="stat-value stat-empty">Not set</p>` : html`<p class="stat-value">${value}</p>`}
  ${note && html`<p class="stat-note">${note}</p>`}</div>`;

const key = (kind) => html`<span class="key key-${kind}"></span>`;

// --- Pages -------------------------------------------------------------------

function dashboardHtml(user) {
  const month = thisMonth();
  const income = ofKind(user.transactions, "income"), expenses = ofKind(user.transactions, "expense");
  const monthIncome = inMonth(income, month), monthExpenses = inMonth(expenses, month);
  const { overall, categories, warnings } = budgetStatuses(user, month);
  const mostUsed = [...categories].sort((a, b) => b.percent - a.percent).slice(0, 4);
  const incomeRows = summarise(user, monthIncome).slice(0, 6), expenseRows = summarise(user, monthExpenses).slice(0, 6);
  const recent = newestFirst(user.transactions).slice(0, 6);

  return html`
${warningList(warnings)}
<section class="stats" aria-label="Summary">
  ${stat("Total Balance", money(total(income) - total(expenses)), "All income minus all expenses", true)}
  ${stat(html`${key("income")} Total Income`, money(total(income)), `${money(total(monthIncome))} this month`)}
  ${stat(html`${key("expense")} Total Expenses`, money(total(expenses)), `${money(total(monthExpenses))} this month`)}
  ${overall
    ? stat("Remaining Budget", money(overall.remaining), `of ${money(overall.budget.amount)} for ${monthOnly(month)}`)
    : stat("Remaining Budget", null, html`<a href="#/budgets/monthly/add">Set a budget for ${monthOnly(month)}</a>`)}
</section>
<div class="dashboard-grid">
  <section class="card area-budget">
    <div class="card-header"><h2>Monthly Budget Overview</h2><a href="#/budgets">View budgets</a></div>
    ${overall && statusHtml(overall)}${mostUsed.map(statusHtml)}
    ${!overall && !mostUsed.length && html`<p class="empty">You have no budget for ${monthOnly(month)} yet. <a href="#/budgets/monthly/add">Set a monthly budget</a> to see how much you can still spend.</p>`}
  </section>
  <section class="card area-actions">
    <div class="card-header"><h2>Quick Actions</h2></div>
    <div class="quick-actions">
      <a href="#/expense/add">${icon("expense")} Add expense</a>
      <a href="#/income/add">${icon("income")} Add income</a>
      <a href="#/budgets">${icon("budget")} Manage budget</a>
      <a href="#/reports">${icon("report")} View report</a>
    </div>
  </section>
  <section class="card area-expenses">
    <div class="card-header"><h2>Expense Summary</h2><span class="card-note">${monthLong(month)}</span></div>
    ${expenseRows.length ? barList(expenseRows, "expense") : html`<p class="empty">No expenses this month.</p>`}
  </section>
  <section class="card area-income">
    <div class="card-header"><h2>Income Summary</h2><span class="card-note">${monthLong(month)}</span></div>
    ${incomeRows.length ? barList(incomeRows, "income") : html`<p class="empty">No income this month.</p>`}
  </section>
  <section class="card area-recent">
    <div class="card-header"><h2>Recent Transactions</h2><a href="#/transactions">View all</a></div>
    ${recent.length ? transactionTable(user, recent) : html`<p class="empty">Nothing recorded yet. <a href="#/income/add">Add your first income</a> or <a href="#/expense/add">add an expense</a>.</p>`}
  </section>
</div>`;
}

const PAGE_SIZE = 15;
const withQuery = (path, values) => {
  const query = new URLSearchParams(Object.entries(values).filter(([, value]) => value));
  return `#/${path}${query.size ? `?${query}` : ""}`;
};

function transactionsHtml(user, query) {
  const type = ["income", "expense"].includes(query.type) ? query.type : "";
  const month = isMonth(query.month) ? query.month : "";
  const search = (query.search || "").trim();
  const categories = byName(user.categories.filter((item) => !type || item.kind === type));
  const category = categories.find((item) => String(item.id) === query.category);
  const filters = { type, month, category: category?.id, search };
  const isFiltered = Boolean(month || category || search);

  let items = newestFirst(user.transactions);
  if (type) items = ofKind(items, type);
  if (month) items = inMonth(items, month);
  if (category) items = items.filter((item) => item.categoryId === category.id);
  if (search) items = items.filter((item) => `${item.description}\n${categoryName(user, item.categoryId)}`.toLowerCase().includes(search.toLowerCase()));

  const pages = Math.max(1, Math.ceil(items.length / PAGE_SIZE));
  const page = Math.min(pages, Math.max(1, parseInt(query.page, 10) || 1));
  const income = total(ofKind(items, "income")), expenses = total(ofKind(items, "expense"));
  const tab = (value, label) => html`<a href="${withQuery("transactions", { type: value, month, search })}" ${value === type && html`aria-current="true"`}>${label}</a>`;
  const label = (item) => (type ? item.name : `${item.name} (${item.kind})`);

  return html`
<nav class="tabs" aria-label="Transaction type">${tab("", "All")} ${tab("income", "Income history")} ${tab("expense", "Expense history")}</nav>
<section class="card">
  <form class="form filters" id="filters" data-type="${type}">
    ${fieldsHtml([
      { name: "month", label: "Month", type: "month", optional: true },
      { name: "category", label: "Category", optional: true, empty: "All categories", options: categories.map((item) => [item.id, label(item)]) },
      { name: "search", label: "Search", type: "search", optional: true, attrs: html`placeholder="Description or category" maxlength="100"` },
    ], filters, {})}
    <div class="form-actions">
      <button type="submit" class="button button-secondary">Filter</button>
      ${isFiltered && html`<a href="${withQuery("transactions", { type })}">Clear</a>`}
    </div>
  </form>
  ${items.length > 0 && html`
  <p class="totals">
    <span><strong>${items.length}</strong> transaction${items.length !== 1 && "s"}</span>
    ${type !== "expense" && html`<span>Income <strong>${money(income)}</strong></span>`}
    ${type !== "income" && html`<span>Expenses <strong>${money(expenses)}</strong></span>`}
    ${!type && html`<span>Difference <strong>${money(income - expenses)}</strong></span>`}
  </p>
  ${transactionTable(user, items.slice((page - 1) * PAGE_SIZE, page * PAGE_SIZE), true)}`}
  ${pages > 1 && html`<nav class="pagination" aria-label="Pages">
    ${page > 1 ? html`<a href="${withQuery("transactions", { ...filters, page: page - 1 })}">Newer</a>` : html`<span></span>`}
    <span>Page ${page} of ${pages}</span>
    ${page < pages ? html`<a href="${withQuery("transactions", { ...filters, page: page + 1 })}">Older</a>` : html`<span></span>`}
  </nav>`}
  ${!items.length && html`<p class="empty">${isFiltered ? "No transactions match these filters." : "Nothing recorded here yet. Use the buttons above to add income or an expense."}</p>`}
</section>`;
}

function categoriesHtml(user) {
  const list = (kind, heading, word) => html`<section class="card">
    <div class="card-header"><h2>${key(kind)} ${heading}</h2><a href="#/categories/add?kind=${kind}">Add</a></div>
    <ul class="item-list">${byName(ofKind(user.categories, kind)).map((item) => html`<li>
      <span class="item-name">${item.name}</span>
      <span class="item-note">${plural(user.transactions.filter((record) => record.categoryId === item.id).length, word)}</span>
      <span class="row-actions"><a href="#/categories/${item.id}/edit">Rename</a> <a href="#/categories/${item.id}/delete">Delete</a></span>
    </li>`)}</ul>
    ${!ofKind(user.categories, kind).length && html`<p class="empty">Nothing here. Add one before recording ${kind === "income" ? "income" : "an expense"}.</p>`}
  </section>`;
  return html`<div class="two-columns">${list("expense", "Expense categories", "expense")}${list("income", "Income sources", "record")}</div>`;
}

function budgetsHtml(user, month) {
  const { overall, categories, warnings } = budgetStatuses(user, month);
  const allocated = categories.reduce((sum, status) => sum + status.budget.amount, 0);
  const extra = overall ? allocated - overall.budget.amount : 0;
  const links = (budget) => html`<span class="row-actions"><a href="#/budgets/${budget.id}/edit">Edit</a> <a href="#/budgets/${budget.id}/delete">Delete</a></span>`;
  const figure = (name, value) => html`<div><span>${name}</span><strong>${money(value)}</strong></div>`;

  return html`
${warningList(warnings)}
<section class="card">
  <div class="card-header"><h2>Monthly budget ${overall && html`<span class="badge badge-${overall.level}">${overall.label}</span>`}</h2>${overall && links(overall.budget)}</div>
  ${overall
    ? html`<div class="budget-figures">${figure("Budget", overall.budget.amount)}${figure("Spent", overall.spent)}${figure("Remaining", overall.remaining)}</div>
      ${meter(overall)}<p class="meter-note">${overall.percent}% of the budget is spent</p>`
    : html`<p class="empty">No monthly budget for ${monthLong(month)}. Set one to limit your total spending.</p>
      <a class="button" href="#/budgets/monthly/add?month=${month}">Set monthly budget</a>`}
</section>
<section class="card">
  <div class="card-header"><h2>Category budgets</h2><a href="#/budgets/category/add?month=${month}">Add category budget</a></div>
  ${extra > 0 && html`<p class="alert alert-info">Your category budgets add up to ${money(allocated)}, which is ${money(extra)} more than your monthly budget.</p>`}
  ${categories.length
    ? html`<div class="budget-grid">${categories.map((status) => html`<div>${statusHtml(status)}${links(status.budget)}</div>`)}</div>`
    : html`<p class="empty">No category budgets for ${monthLong(month)}. Add one to limit spending on something specific, such as food.</p>`}
</section>`;
}

function reportHtml(user, month) {
  const items = newestFirst(inMonth(user.transactions, month));
  const income = ofKind(items, "income"), expenses = ofKind(items, "expense");
  const { overall } = budgetStatuses(user, month);
  const { months, top } = monthlyTrend(user, month);
  const height = (cents) => ((cents * 100) / top).toFixed(1);

  const table = (rows, kind, sum, heading, empty) => !rows.length ? html`<p class="empty">${empty}</p>` : html`<table class="table summary-table">
    <thead><tr><th scope="col">${heading}</th><th scope="col"><span class="visually-hidden">Bar</span></th><th scope="col" class="number">Amount</th><th scope="col" class="number">Share</th></tr></thead>
    <tbody>${rows.map((row) => html`<tr><th scope="row">${row.name}</th><td class="bar-cell"><span class="bar bar-${kind}" style="width: ${row.bar}%"></span></td><td class="number">${money(row.total)}</td><td class="number">${row.share}%</td></tr>`)}</tbody>
    <tfoot><tr><th scope="row" colspan="2">Total</th><td class="number">${money(sum)}</td><td></td></tr></tfoot>
  </table>`;

  return html`
<section class="stats" aria-label="Summary">
  ${stat(html`${key("income")} Monthly income`, money(total(income)))}
  ${stat(html`${key("expense")} Monthly expenses`, money(total(expenses)))}
  ${stat("Remaining balance", money(total(income) - total(expenses)), "Income minus expenses", true)}
  ${overall ? stat("Budget used", `${overall.percent}%`, `${money(overall.spent)} of ${money(overall.budget.amount)}`) : stat("Budget used", null)}
</section>
<section class="card">
  <div class="card-header"><h2>Income and expenses over six months</h2><span class="legend"><span>${key("income")} Income</span><span>${key("expense")} Expenses</span></span></div>
  <div class="columns">
    <div class="columns-axis" aria-hidden="true"><span>${moneyShort(top)}</span><span>${moneyShort(top / 2)}</span><span>${moneyShort(0)}</span></div>
    <div class="columns-plot">${months.map((item) => html`<div class="column-group" role="img" tabindex="0" aria-label="${monthLong(item.month)}: income ${money(item.income)}, expenses ${money(item.expenses)}">
      <span class="column column-income" style="height: ${height(item.income)}%"></span><span class="column column-expense" style="height: ${height(item.expenses)}%"></span>
      <span class="column-tip" aria-hidden="true"><strong>${monthLong(item.month)}</strong><span>${key("income")} Income <b>${money(item.income)}</b></span><span>${key("expense")} Expenses <b>${money(item.expenses)}</b></span></span>
    </div>`)}</div>
    <div class="columns-labels" aria-hidden="true">${months.map((item) => html`<span>${monthOnly(item.month).slice(0, 3)}</span>`)}</div>
  </div>
  <details class="table-view"><summary>Show these numbers as a table</summary>
    <table class="table">
      <thead><tr><th scope="col">Month</th><th scope="col" class="number">Income</th><th scope="col" class="number">Expenses</th><th scope="col" class="number">Balance</th></tr></thead>
      <tbody>${months.map((item) => html`<tr><th scope="row">${monthShort(item.month)}</th><td class="number">${money(item.income)}</td><td class="number">${money(item.expenses)}</td><td class="number">${money(item.income - item.expenses)}</td></tr>`)}</tbody>
    </table>
  </details>
</section>
<div class="two-columns">
  <section class="card"><div class="card-header"><h2>Expenses by category</h2></div>${table(summarise(user, expenses), "expense", total(expenses), "Category", "No expenses this month.")}</section>
  <section class="card"><div class="card-header"><h2>Income by source</h2></div>${table(summarise(user, income), "income", total(income), "Source", "No income this month.")}</section>
</div>
<section class="card">
  <div class="card-header"><h2>Transaction history</h2><span class="card-note">${plural(items.length, "transaction")}</span></div>
  ${items.length ? transactionTable(user, items) : html`<p class="empty">No transactions in ${monthLong(month)}.</p>`}
</section>`;
}

const profileHtml = (user) => html`<section class="card card-narrow"><dl class="details">${[
  ["Name", `${user.firstName} ${user.lastName}`.trim()],
  ["Username", user.username],
  ["Email", user.email],
  ["Phone", user.phone],
  ["Student ID", user.studentId],
  ["University", user.university],
  ["Course or programme", user.course],
  ["Member since", dateLong(user.joined)],
].map(([name, value]) => html`<div><dt>${name}</dt><dd>${value || "Not set"}</dd></div>`)}</dl></section>`;
