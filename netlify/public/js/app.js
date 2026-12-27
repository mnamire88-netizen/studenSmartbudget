/*
  app.js: chooses the page for the current address, checks forms and saves.

  The address after # decides the page, for example #/budgets?month=2026-12.
*/

const SITE_NAME = "Student Smart Budget Manager";
const root = document.getElementById("app");
let messages = []; // shown once, on the next page

const flash = (text, level = "success") => messages.push({ text, level });

function go(address) {
  if (location.hash === address) render();
  else location.hash = address;
}

// --- Checking forms ----------------------------------------------------------

const REQUIRED = "This field is required.";

/* Empty and too long fields. Returns an object such as { amount: "message" }. */
function checkFields(fields, values) {
  const errors = {};
  for (const field of fields) {
    const value = field.type === "password" ? values[field.name] : (values[field.name] || "").trim();
    if (!value && !field.optional) errors[field.name] = REQUIRED;
    else if (value && field.max && value.length > field.max) errors[field.name] = `Use at most ${field.max} characters.`;
  }
  return errors;
}

function checkEmail(errors, email, ownUsername) {
  if (errors.email) return;
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) errors.email = "Enter a valid email address.";
  else if (loadUsers().some((user) => sameText(user.email, email) && user.username !== ownUsername)) errors.email = "An account with this email already exists.";
}

function checkNewPassword(errors, password, repeated, username) {
  if (!errors.password) {
    if (password.length < 8) errors.password = "Use at least 8 characters.";
    else if (/^\d+$/.test(password)) errors.password = "Use letters too, not only numbers.";
    else if (sameText(password, username)) errors.password = "The password cannot be the same as your username.";
  }
  if (!errors.repeated && password !== repeated) errors.repeated = "The two passwords are not the same.";
}

function checkAmount(errors, text) {
  const cents = parseAmount(text);
  if (!errors.amount && cents === null) errors.amount = "Enter an amount above 0, with at most two decimals.";
  return cents;
}

const hasErrors = (errors) => Object.keys(errors).length > 0;

// --- Fields used by more than one page ---------------------------------------

const AMOUNT = { name: "amount", label: `Amount (${CURRENCY})`, type: "number", attrs: html`min="0.01" step="0.01" inputmode="decimal"` };
const MONTH = { name: "month", label: "Month", type: "month", attrs: html`placeholder="2026-12"` };
const NAME_FIELDS = [
  { name: "firstName", label: "First name", max: 100, attrs: html`autocomplete="given-name"` },
  { name: "lastName", label: "Last name", max: 100, attrs: html`autocomplete="family-name"` },
  { name: "email", label: "Email", type: "email", max: 200, attrs: html`autocomplete="email"` },
];
const PASSWORD_FIELDS = [
  { name: "password", label: "New password", type: "password", max: 128, help: "At least 8 characters, not only numbers.", attrs: html`autocomplete="new-password"` },
  { name: "repeated", label: "Repeat the password", type: "password", max: 128, attrs: html`autocomplete="new-password"` },
];

const centsToText = (cents) => (cents / 100).toFixed(2);
const categoryOptions = (user, kind) => byName(ofKind(user.categories, kind)).map((item) => [item.id, item.name]);
const trimAll = (values) => Object.fromEntries(Object.entries(values).map(([name, value]) => [name, value.trim()]));

// --- Pages without login -----------------------------------------------------

function loginPage() {
  const fields = [
    { name: "username", label: "Username", attrs: html`autocomplete="username" autocapitalize="none"` },
    { name: "password", label: "Password", type: "password", attrs: html`autocomplete="current-password"` },
  ];
  return {
    title: "Log in",
    layout: authLayout,
    content: (values, errors) => html`
      <form class="form" novalidate>
        ${fieldsHtml(fields, values, errors)}
        <button type="submit" class="button button-wide">Log in</button>
        <button type="button" class="button button-secondary button-wide" id="sample">Open the sample account</button>
      </form>
      <p class="auth-switch">New here? <a href="#/register">Create an account</a></p>
      <p class="help">Accounts and records are saved only in this browser.</p>`,
    async submit(values) {
      const errors = checkFields(fields, values);
      if (hasErrors(errors)) return errors;
      const user = findUser(values.username);
      if (!user || !(await passwordMatches(user, values.password))) return { form: "The username or password is not correct." };
      logIn(user.username);
      go("#/dashboard");
    },
  };
}

function registerPage() {
  const fields = [
    { name: "username", label: "Username", max: 50, attrs: html`autocomplete="username" autocapitalize="none"` },
    ...NAME_FIELDS,
    { ...PASSWORD_FIELDS[0], label: "Password" },
    PASSWORD_FIELDS[1],
  ];
  return {
    title: "Create an account",
    layout: authLayout,
    content: (values, errors) => html`
      <form class="form form-two-columns" novalidate>
        ${fieldsHtml(fields, values, errors)}
        <button type="submit" class="button button-wide">Create account</button>
      </form>
      <p class="auth-switch">Already registered? <a href="#/login">Log in</a></p>
      <p class="help">Your account is saved only in this browser, so it does not open on another device.</p>`,
    async submit(values) {
      const errors = checkFields(fields, values);
      const { username, firstName, lastName, email } = trimAll(values);
      if (!errors.username) {
        if (!/^[\w.@+-]+$/.test(username)) errors.username = "Use only letters, numbers and @ . + - _";
        else if (findUser(username) || sameText(username, SAMPLE_USERNAME)) errors.username = "This username is already taken.";
      }
      checkEmail(errors, email);
      checkNewPassword(errors, values.password, values.repeated, username);
      if (hasErrors(errors)) return errors;
      await createUser({ username, firstName, lastName, email }, values.password);
      logIn(username);
      flash("Welcome! Your account is ready. Start by adding your income.");
      go("#/dashboard");
    },
  };
}

// --- Income and expenses -----------------------------------------------------

function transactionPage(user, kind, item) {
  const isIncome = kind === "income";
  const word = isIncome ? "income" : "expense";
  const fields = [
    AMOUNT,
    { name: "category", label: isIncome ? "Source" : "Category", empty: "Choose one", options: categoryOptions(user, kind) },
    { name: "date", label: "Date", type: "date", attrs: html`max="${today()}"` },
    { name: "description", label: "Description (optional)", optional: true, max: 200, attrs: html`maxlength="200"` },
  ];
  return {
    title: `${item ? "Edit" : "Add"} ${word}`,
    menu: item ? "transactions" : kind,
    values: item
      ? { amount: centsToText(item.amount), category: item.categoryId, date: item.date, description: item.description }
      : { date: today() },
    content: formCard(fields, item ? "Save changes" : `Add ${word}`, "#/transactions"),
    submit(values) {
      const errors = checkFields(fields, values);
      const amount = checkAmount(errors, values.amount);
      if (!errors.date) {
        if (!isDate(values.date)) errors.date = "Enter a valid date.";
        else if (values.date > today()) errors.date = "The date cannot be in the future.";
      }
      const categoryId = Number(values.category);
      if (!errors.category && !ofKind(user.categories, kind).some((category) => category.id === categoryId)) errors.category = "Choose one from the list.";
      if (hasErrors(errors)) return errors;

      const record = { kind, amount, categoryId, date: values.date, description: values.description.trim() };
      updateUser((saved) => {
        if (item) Object.assign(saved.transactions.find((other) => other.id === item.id), record);
        else addRecord(saved, "transactions", record);
      });
      flash(`${isIncome ? "Income" : "Expense"} ${item ? "updated" : "added"}.`);
      if (!isIncome) {
        budgetStatuses(currentUser(), record.date.slice(0, 7)).warnings
          .filter(({ budget }) => !budget.categoryId || budget.categoryId === categoryId)
          .forEach((status) => flash(status.warning, "warning"));
      }
      go("#/transactions");
    },
  };
}

function transactionDeletePage(user, item) {
  const word = item.kind === "income" ? "income" : "expense";
  return {
    title: `Delete ${word}`,
    menu: "transactions",
    content: deleteCard("This record will be deleted permanently, and your totals will change.", [
      ["Amount", money(item.amount)],
      ["Category", categoryName(user, item.categoryId)],
      ["Date", dateLong(item.date)],
      ...(item.description ? [["Description", item.description]] : []),
    ], `Delete ${word}`, "#/transactions"),
    submit() {
      updateUser((saved) => { saved.transactions = saved.transactions.filter((other) => other.id !== item.id); });
      flash(`${item.kind === "income" ? "Income" : "Expense"} deleted.`);
      go("#/transactions");
    },
  };
}

// --- Categories --------------------------------------------------------------

function categoryPage(user, item, kind) {
  const fields = [{ name: "name", label: "Name", max: 50, attrs: html`maxlength="50"` }];
  if (!item) fields.push({ name: "kind", label: "Used for", options: [["expense", "Expenses"], ["income", "Income"]] });
  return {
    title: item ? "Rename category" : "Add category",
    menu: "categories",
    values: item ? { name: item.name } : { kind: kind === "income" ? "income" : "expense" },
    content: formCard(fields, item ? "Save changes" : "Add category", "#/categories"),
    submit(values) {
      const errors = checkFields(fields, values);
      const name = values.name.trim();
      const usedFor = item ? item.kind : values.kind === "income" ? "income" : "expense";
      if (!errors.name && user.categories.some((other) => other.kind === usedFor && other.id !== item?.id && sameText(other.name, name))) errors.name = "You already have a category with this name.";
      if (hasErrors(errors)) return errors;
      updateUser((saved) => {
        if (item) saved.categories.find((other) => other.id === item.id).name = name;
        else addRecord(saved, "categories", { kind: usedFor, name });
      });
      flash(item ? "Category renamed." : `${name} added.`);
      go("#/categories");
    },
  };
}

function categoryDeletePage(user, item) {
  if (user.transactions.some((record) => record.categoryId === item.id)) {
    flash(`${item.name} is used by your transactions, so it cannot be deleted. Move those transactions to another category first.`, "error");
    return go("#/categories");
  }
  const count = user.budgets.filter((budget) => budget.categoryId === item.id).length;
  return {
    title: "Delete category",
    menu: "categories",
    content: deleteCard(html`<strong>${item.name}</strong> will be deleted permanently. ${count > 0 && `${plural(count, "budget")} set for this category will be deleted too.`}`, [], "Delete category", "#/categories"),
    submit() {
      updateUser((saved) => {
        saved.categories = saved.categories.filter((other) => other.id !== item.id);
        saved.budgets = saved.budgets.filter((budget) => budget.categoryId !== item.id);
      });
      flash(`${item.name} deleted.`);
      go("#/categories");
    },
  };
}

// --- Budgets -----------------------------------------------------------------

function budgetPage(user, forCategory, budget, month) {
  const fields = [MONTH, AMOUNT];
  if (forCategory) fields.unshift({ name: "category", label: "Category", empty: "Choose one", options: categoryOptions(user, "expense") });
  return {
    title: budget ? "Edit budget" : forCategory ? "Add category budget" : "Set monthly budget",
    menu: "budgets",
    values: budget ? { category: budget.categoryId, month: budget.month, amount: centsToText(budget.amount) } : { month },
    content: formCard(fields, budget ? "Save changes" : "Save budget", `#/budgets?month=${budget?.month ?? month}`),
    submit(values) {
      const errors = checkFields(fields, values);
      const amount = checkAmount(errors, values.amount);
      const categoryId = forCategory ? Number(values.category) : null;
      if (!errors.month && !isMonth(values.month)) errors.month = "Enter a month such as 2026-12.";
      if (forCategory && !errors.category && !ofKind(user.categories, "expense").some((item) => item.id === categoryId)) errors.category = "Choose one from the list.";
      if (!errors.month && !errors.category && user.budgets.some((other) => other.id !== budget?.id && other.month === values.month && other.categoryId === categoryId)) {
        errors.form = `You already have this budget for ${monthLong(values.month)}. Edit that one instead.`;
      }
      if (hasErrors(errors)) return errors;
      updateUser((saved) => {
        const record = { month: values.month, categoryId, amount };
        if (budget) Object.assign(saved.budgets.find((other) => other.id === budget.id), record);
        else addRecord(saved, "budgets", record);
      });
      flash("Budget saved.");
      go(`#/budgets?month=${values.month}`);
    },
  };
}

function budgetDeletePage(user, budget) {
  const back = `#/budgets?month=${budget.month}`;
  return {
    title: "Delete budget",
    menu: "budgets",
    content: deleteCard("This budget will be deleted permanently. Your transactions stay as they are.", [
      ["Budget", budget.categoryId ? categoryName(user, budget.categoryId) : "Monthly budget"],
      ["Month", monthLong(budget.month)],
      ["Amount", money(budget.amount)],
    ], "Delete budget", back),
    submit() {
      updateUser((saved) => { saved.budgets = saved.budgets.filter((other) => other.id !== budget.id); });
      flash("Budget deleted.");
      go(back);
    },
  };
}

// --- Profile -----------------------------------------------------------------

function profileEditPage(user) {
  const fields = [
    ...NAME_FIELDS,
    { name: "phone", label: "Phone (optional)", type: "tel", optional: true, max: 30, attrs: html`autocomplete="tel"` },
    { name: "studentId", label: "Student ID (optional)", optional: true, max: 50 },
    { name: "university", label: "University (optional)", optional: true, max: 150 },
    { name: "course", label: "Course or programme (optional)", optional: true, max: 150 },
  ];
  return {
    title: "Edit profile",
    menu: "profile",
    values: user,
    content: formCard(fields, "Save changes", "#/profile", true),
    submit(values) {
      const errors = checkFields(fields, values);
      checkEmail(errors, values.email.trim(), user.username);
      if (hasErrors(errors)) return errors;
      const changes = trimAll(Object.fromEntries(fields.map(({ name }) => [name, values[name]])));
      updateUser((saved) => Object.assign(saved, changes));
      flash("Profile updated.");
      go("#/profile");
    },
  };
}

function passwordPage(user) {
  const fields = [{ name: "current", label: "Current password", type: "password", attrs: html`autocomplete="current-password"` }, ...PASSWORD_FIELDS];
  return {
    title: "Change password",
    menu: "profile",
    content: formCard(fields, "Change password", "#/profile"),
    async submit(values) {
      const errors = checkFields(fields, values);
      checkNewPassword(errors, values.password, values.repeated, user.username);
      if (!errors.current && !(await passwordMatches(user, values.current))) errors.current = "This is not your current password.";
      if (hasErrors(errors)) return errors;
      const changes = await newPassword(values.password);
      updateUser((saved) => Object.assign(saved, changes));
      flash("Password changed.");
      go("#/profile");
    },
  };
}

// --- Choosing the page -------------------------------------------------------

const ADD_BUTTONS = html`<div class="actions"><a class="button button-secondary" href="#/income/add">Add income</a> <a class="button" href="#/expense/add">Add expense</a></div>`;
const PROFILE_BUTTONS = html`<div class="actions"><a class="button button-secondary" href="#/profile/password">Change password</a> <a class="button" href="#/profile/edit">Edit profile</a></div>`;

function findPage(user, path, query) {
  const month = isMonth(query.month) ? query.month : thisMonth();
  const [section, id, action] = path.split("/");
  const record = (list) => user[list].find((item) => String(item.id) === id);

  switch (path) {
    case "dashboard":
      return { title: `Hello, ${user.firstName || user.username}`, tab: "Dashboard", menu: "dashboard", subheading: html`<p class="subheading">Your finances for ${monthLong(thisMonth())}</p>`, content: () => dashboardHtml(user) };
    case "transactions":
      return { title: "My transactions", menu: "transactions", actions: ADD_BUTTONS, content: () => transactionsHtml(user, query) };
    case "income/add":
      return transactionPage(user, "income");
    case "expense/add":
      return transactionPage(user, "expense");
    case "categories":
      return { title: "Categories", menu: "categories", subheading: html`<p class="subheading">Used to group your income and expenses</p>`, content: () => categoriesHtml(user) };
    case "categories/add":
      return categoryPage(user, null, query.kind);
    case "budgets":
      return { title: "My budget", menu: "budgets", actions: monthNav("budgets", month), content: () => budgetsHtml(user, month) };
    case "budgets/monthly/add":
      return budgetPage(user, false, null, month);
    case "budgets/category/add":
      return budgetPage(user, true, null, month);
    case "reports": {
      const shown = month > thisMonth() ? thisMonth() : month;
      return { title: `Report for ${monthLong(shown)}`, menu: "reports", subheading: html`<p class="subheading print-hint no-print">Press Ctrl + P to print this page or save it as a PDF</p>`, actions: monthNav("reports", shown, thisMonth()), content: () => reportHtml(user, shown) };
    }
    case "profile":
      return { title: "Profile", menu: "profile", actions: PROFILE_BUTTONS, content: () => profileHtml(user) };
    case "profile/edit":
      return profileEditPage(user);
    case "profile/password":
      return passwordPage(user);
  }

  const item = ["transactions", "categories", "budgets"].includes(section) && record(section);
  if (item && action === "edit") {
    if (section === "transactions") return transactionPage(user, item.kind, item);
    if (section === "categories") return categoryPage(user, item);
    return budgetPage(user, Boolean(item.categoryId), item);
  }
  if (item && action === "delete") {
    if (section === "transactions") return transactionDeletePage(user, item);
    if (section === "categories") return categoryDeletePage(user, item);
    return budgetDeletePage(user, item);
  }
  return { title: "Page not found", content: () => html`<section class="card"><p>This page does not exist. <a href="#/dashboard">Go to the dashboard</a></p></section>` };
}

function render() {
  const [path, queryText] = location.hash.replace(/^#\/?/, "").split("?");
  const query = Object.fromEntries(new URLSearchParams(queryText));
  const user = currentUser();
  const isPublic = path === "login" || path === "register";

  if (!user && !isPublic) return location.replace("#/login");
  if (user && (isPublic || !path)) return location.replace("#/dashboard");

  const page = path === "login" ? loginPage() : path === "register" ? registerPage() : findPage(user, path, query);
  if (!page) return; // the page sent the student somewhere else
  show(page, page.values || {}, {});
  window.scrollTo(0, 0);
}

function show(page, values, errors) {
  const shown = messages;
  messages = [];
  document.title = `${page.tab || page.title} | ${SITE_NAME}`;
  root.innerHTML = (page.layout || appLayout)(page, page.content(values, errors), shown).text;

  document.getElementById("logout")?.addEventListener("click", () => { logOut(); go("#/login"); });
  document.getElementById("sample")?.addEventListener("click", () => attempt(async () => { await openSampleAccount(); go("#/dashboard"); }));

  const filters = document.getElementById("filters");
  filters?.addEventListener("submit", (event) => {
    event.preventDefault();
    go(withQuery("transactions", { type: filters.dataset.type, ...trimAll(Object.fromEntries(new FormData(filters))) }));
  });

  const form = page.submit && root.querySelector("form");
  if (!form) return;
  let isSaving = false;
  form.addEventListener("submit", (event) => {
    event.preventDefault();
    if (isSaving) return; // a double click must not save twice
    isSaving = true;
    const typed = Object.fromEntries(new FormData(form));
    attempt(async () => {
      const found = await page.submit(typed);
      if (found) {
        show(page, typed, found);
        root.querySelector("[aria-invalid]")?.focus();
      }
    }).then((worked) => { isSaving = worked; }); // stays locked until the next page opens
  });
}

/* Run something that saves, and explain it if the browser refuses. */
async function attempt(action) {
  try {
    await action();
    return true;
  } catch (error) {
    console.error(error);
    messages = [];
    alert("This could not be saved. Your browser may be blocking storage, or its storage is full.");
    return false;
  }
}

window.addEventListener("hashchange", render);
render();
