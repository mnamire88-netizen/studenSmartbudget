/*
  data.js: accounts, saved records and calculations.

  Everything is kept in this browser with localStorage. There is no server.
  Amounts are whole cents (1250 means $12.50), so adding them is always exact.
  Dates are text such as "2026-12-27" and months are text such as "2026-12".
*/

const CURRENCY = "$";
const WARNING_PERCENT = 80;
const MAX_CENTS = 9999999999;

const INCOME_SOURCES = ["Monthly Allowance", "Scholarship", "Part-time Work", "Family Support", "Other Income"];
const EXPENSE_CATEGORIES = ["Food", "Transportation", "Education", "Accommodation", "Internet", "Personal Expenses", "Entertainment", "Other"];

// --- Dates and money ---------------------------------------------------------

const MONTH_NAMES = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"];

function today() {
  const now = new Date();
  const two = (number) => String(number).padStart(2, "0");
  return `${now.getFullYear()}-${two(now.getMonth() + 1)}-${two(now.getDate())}`;
}

const thisMonth = () => today().slice(0, 7);

function shiftMonth(month, count) {
  const [year, number] = month.split("-").map(Number);
  const index = year * 12 + number - 1 + count;
  return `${Math.floor(index / 12)}-${String((index % 12) + 1).padStart(2, "0")}`;
}

const isMonth = (text) => /^20\d\d-(0[1-9]|1[0-2])$/.test(text || "");

function isDate(text) {
  if (!/^20\d\d-\d\d-\d\d$/.test(text || "")) return false;
  const date = new Date(`${text}T00:00:00Z`);
  return !isNaN(date) && date.toISOString().slice(0, 10) === text;
}

const monthOnly = (month) => MONTH_NAMES[Number(month.slice(5, 7)) - 1];
const monthLong = (month) => `${monthOnly(month)} ${month.slice(0, 4)}`;
const monthShort = (month) => `${monthOnly(month).slice(0, 3)} ${month.slice(0, 4)}`;
const dateShort = (date) => `${Number(date.slice(8))} ${monthShort(date)}`;
const dateLong = (date) => `${Number(date.slice(8))} ${monthLong(date)}`;

function money(cents) {
  const amount = (Math.abs(cents) / 100).toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  return `${cents < 0 ? "-" : ""}${CURRENCY}${amount}`;
}

const moneyShort = (cents) => CURRENCY + (cents / 100).toLocaleString("en-US", { maximumFractionDigits: 0 });

/* "12.5" becomes 1250. Returns null if the text is not a valid amount. */
function parseAmount(text) {
  const match = /^(\d{1,8})(?:\.(\d{1,2}))?$/.exec((text || "").trim());
  if (!match) return null;
  const cents = Number(match[1]) * 100 + Number((match[2] || "0").padEnd(2, "0"));
  return cents > 0 && cents <= MAX_CENTS ? cents : null;
}

// --- Saving ------------------------------------------------------------------

const loadUsers = () => JSON.parse(localStorage.getItem("budget-users") || "[]");
const saveUsers = (users) => localStorage.setItem("budget-users", JSON.stringify(users));
const sameText = (a, b) => a.trim().toLowerCase() === b.trim().toLowerCase();
const findUser = (username) => loadUsers().find((user) => sameText(user.username, username));

const logIn = (username) => localStorage.setItem("budget-login", username);
const logOut = () => localStorage.removeItem("budget-login");

/* The logged-in student, or undefined. */
function currentUser() {
  const username = localStorage.getItem("budget-login");
  return username ? findUser(username) : undefined;
}

/* Change the logged-in student with a function, then save. */
function updateUser(change) {
  const users = loadUsers();
  const user = users.find((item) => sameText(item.username, localStorage.getItem("budget-login")));
  const result = change(user);
  saveUsers(users);
  return result;
}

function addRecord(user, list, record) {
  const saved = { id: user.nextId++, ...record };
  user[list].push(saved);
  return saved;
}

// --- Accounts ----------------------------------------------------------------

/* Passwords are never saved. Only a salted hash is, which cannot be reversed. */
async function hashPassword(password, salt) {
  const text = new TextEncoder();
  const key = await crypto.subtle.importKey("raw", text.encode(password), "PBKDF2", false, ["deriveBits"]);
  const bits = await crypto.subtle.deriveBits({ name: "PBKDF2", hash: "SHA-256", salt: text.encode(salt), iterations: 200000 }, key, 256);
  return [...new Uint8Array(bits)].map((byte) => byte.toString(16).padStart(2, "0")).join("");
}

async function newPassword(password) {
  const salt = crypto.randomUUID();
  return { salt, hash: await hashPassword(password, salt) };
}

const passwordMatches = async (user, password) => (await hashPassword(password, user.salt)) === user.hash;

async function createUser(details, password) {
  const user = {
    phone: "", studentId: "", university: "", course: "",
    ...details,
    ...(await newPassword(password)),
    joined: today(),
    nextId: 1,
    categories: [],
    transactions: [],
    budgets: [],
  };
  INCOME_SOURCES.forEach((name) => addRecord(user, "categories", { kind: "income", name }));
  EXPENSE_CATEGORIES.forEach((name) => addRecord(user, "categories", { kind: "expense", name }));
  saveUsers([...loadUsers().filter((item) => !sameText(item.username, user.username)), user]);
  return user;
}

// --- Calculations ------------------------------------------------------------

const ofKind = (items, kind) => items.filter((item) => item.kind === kind);
const inMonth = (items, month) => items.filter((item) => item.date.startsWith(month));
const total = (items) => items.reduce((sum, item) => sum + item.amount, 0);
const newestFirst = (items) => [...items].sort((a, b) => b.date.localeCompare(a.date) || b.id - a.id);
const byName = (items) => [...items].sort((a, b) => a.name.localeCompare(b.name));
const categoryName = (user, id) => user.categories.find((item) => item.id === id)?.name ?? "";

/* Group transactions by category, largest total first. */
function summarise(user, items) {
  const totals = new Map();
  items.forEach((item) => totals.set(item.categoryId, (totals.get(item.categoryId) || 0) + item.amount));
  const rows = [...totals].map(([id, amount]) => ({ name: categoryName(user, id), total: amount })).sort((a, b) => b.total - a.total);
  const all = total(items);
  return rows.map((row) => ({
    ...row,
    share: Math.round((row.total * 100) / all),
    bar: Math.max(1, Math.round((row.total * 100) / rows[0].total)),
  }));
}

/* A budget together with the amount spent against it. */
function budgetStatus(user, budget) {
  const expenses = inMonth(ofKind(user.transactions, "expense"), budget.month);
  const spent = total(budget.categoryId ? expenses.filter((item) => item.categoryId === budget.categoryId) : expenses);
  const remaining = budget.amount - spent;
  const percent = Math.floor((spent * 100) / budget.amount);
  const name = budget.categoryId ? categoryName(user, budget.categoryId) : "Monthly budget";
  const sentenceName = `${budget.categoryId ? `${name} budget` : "monthly budget"} for ${monthLong(budget.month)}`;

  let level = "ok", label = "On track", warning = "";
  if (remaining < 0) {
    level = "over";
    label = "Over budget";
    warning = `You are ${money(-remaining)} over your ${sentenceName}.`;
  } else if (spent * 100 >= budget.amount * WARNING_PERCENT) {
    level = "warning";
    label = remaining === 0 ? "Limit reached" : "Near limit";
    warning = remaining === 0
      ? `You have used all of your ${sentenceName}.`
      : `You have used ${percent}% of your ${sentenceName}. ${money(remaining)} is left.`;
  }
  return { budget, name, spent, remaining, percent, bar: Math.min(percent, 100), level, label, warning };
}

function budgetStatuses(user, month) {
  const all = user.budgets.filter((budget) => budget.month === month).map((budget) => budgetStatus(user, budget));
  const overall = all.find((status) => !status.budget.categoryId);
  const categories = byName(all.filter((status) => status.budget.categoryId));
  const warnings = [overall, ...categories].filter((status) => status?.warning);
  return { overall, categories, warnings };
}

/* Round up to a tidy number for the top of the chart: $1,340 becomes $2,000. */
function roundUp(cents) {
  let size = 1000;
  while (cents > size * 10) size *= 10;
  return size * [1, 2, 4, 6, 8, 10].find((step) => cents <= step * size);
}

/* Income and expenses for six months, ending with the given month. */
function monthlyTrend(user, lastMonth) {
  const months = [-5, -4, -3, -2, -1, 0].map((offset) => {
    const month = shiftMonth(lastMonth, offset);
    const items = inMonth(user.transactions, month);
    return { month, income: total(ofKind(items, "income")), expenses: total(ofKind(items, "expense")) };
  });
  const top = roundUp(Math.max(...months.flatMap((item) => [item.income, item.expenses])));
  return { months, top };
}

// --- Sample account ----------------------------------------------------------

const SAMPLE_USERNAME = "demo_student";
const SAMPLE_INCOME = [
  [1, "Monthly Allowance", 450, "Allowance for the month"],
  [3, "Scholarship", 300, "Scholarship payment"],
  [15, "Part-time Work", 180, "Library assistant shifts"],
];
const SAMPLE_EXPENSES = [
  [1, "Accommodation", 280, "Hostel rent"],
  [2, "Internet", 25, "Monthly data plan"],
  [3, "Food", 62, "Groceries"],
  [5, "Transportation", 30, "Bus pass"],
  [8, "Education", 45, "Course handouts and printing"],
  [10, "Food", 48, "Campus meals"],
  [13, "Entertainment", 18, "Cinema with friends"],
  [17, "Food", 55, "Groceries"],
  [20, "Personal Expenses", 35, "Toiletries"],
  [24, "Transportation", 22, "Trip home"],
];
const SAMPLE_BUDGETS = [["Food", 170], ["Transportation", 65], ["Education", 100], ["Entertainment", 40]];
// Makes the months differ from each other. The last value is the current month.
const SAMPLE_PERCENT = [90, 105, 85, 120, 100, 110];

/* Open the sample account. It is made again when a new month has started. */
async function openSampleAccount() {
  const existing = findUser(SAMPLE_USERNAME);
  if (existing?.sampleMonth === thisMonth()) return logIn(SAMPLE_USERNAME);

  await createUser({
    username: SAMPLE_USERNAME, firstName: "Demo", lastName: "Student", email: "demo.student@example.com",
    studentId: "DEMO-0001", university: "Example University", course: "BSc Computer Science", sampleMonth: thisMonth(),
  }, "BudgetDemo2026!");
  logIn(SAMPLE_USERNAME);

  updateUser((user) => {
    const idOf = (name) => user.categories.find((item) => item.name === name).id;
    SAMPLE_PERCENT.forEach((percent, index) => {
      const month = shiftMonth(thisMonth(), index - SAMPLE_PERCENT.length + 1);
      const add = (kind, rows, factor) => rows.forEach(([day, name, amount, description]) => {
        const date = `${month}-${String(day).padStart(2, "0")}`;
        if (date <= today()) addRecord(user, "transactions", { kind, categoryId: idOf(name), amount: amount * factor, date, description });
      });
      add("income", SAMPLE_INCOME, 100);
      add("expense", SAMPLE_EXPENSES, percent);
      addRecord(user, "budgets", { month, categoryId: null, amount: 75000 });
      SAMPLE_BUDGETS.forEach(([name, amount]) => addRecord(user, "budgets", { month, categoryId: idOf(name), amount: amount * 100 }));
    });
  });
}
