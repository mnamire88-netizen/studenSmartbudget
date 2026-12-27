# Student Smart Budget Manager

**Project report**

| | |
|---|---|
| Student | [Your name] |
| Student ID | [Your student ID] |
| Course | [Your course] |
| Supervisor | [Supervisor's name] |
| Date | [Submission date] |

## 1. Project introduction

Student Smart Budget Manager is a web application for university students who want to manage their own money. A student creates an account, records income and expenses, and sets a budget for each month. The system then shows the current balance, the spending in each category, and how much of the budget is left. When spending comes close to a limit, it shows a warning.

The application runs in a web browser and works on computers and phones. It is built with Python and Django, and it stores its data in a SQLite database.

![Dashboard](screenshots/dashboard.png)

## 2. Problem statement

Many students manage money on their own for the first time at university. Their income arrives from several sources, such as an allowance, a scholarship or part-time work, and often at different times of the month. Their spending is made up of many small payments that are easy to forget.

Without a record, a student faces three problems:

1. **No clear balance.** The student does not know how much was received and spent in total.
2. **No view of spending habits.** It is hard to tell which categories use most of the money.
3. **Late discovery of overspending.** The student notices the problem only when the money has run out.

A notebook or spreadsheet can hold the records, but the student must do the calculations and must remember to check the limits. This project does both automatically.

## 3. Project objectives

The main objective is to develop a secure web application that helps students track their income and expenses and control their monthly budget.

The specific objectives are to:

1. Provide registration and login, so that each student has a private account.
2. Allow students to add, edit, delete and view income and expenses.
3. Organise records with income sources and expense categories that students can change.
4. Allow students to set a monthly budget and separate budgets for categories.
5. Warn students when spending approaches or passes a budget.
6. Present monthly reports with totals, category summaries and simple charts.
7. Prevent any student from seeing or changing another student's records.

## 4. Project scope

**Included**

- Accounts, profiles and password changes
- Income, expense and category management
- Monthly and category budgets with warnings
- A dashboard and monthly reports, which can be printed or saved as PDF from the browser
- An administration site for the system administrator

**Not included**

- Connections to banks or mobile money services: students enter records by hand
- Password reset by email, which needs an email server
- More than one currency at the same time
- Records shared between several students

## 5. Technologies used

| Technology | Purpose |
|---|---|
| Python 3.14 | Programming language |
| Django 5.2 (long-term support version) | Web framework: pages, forms, authentication and security |
| Django ORM | Reads and writes the database using Python classes |
| SQLite | Database, stored in one file |
| HTML | Structure of the pages |
| CSS | Design, responsive layout and charts |

No JavaScript or external front-end framework is used. The charts are HTML elements whose sizes are set with CSS, and the menu on small screens uses an HTML checkbox.

## 6. System features

| Area | Features |
|---|---|
| Authentication | Registration, login, logout, password rules, password change, profile |
| Dashboard | Total balance, total income, total expenses, remaining budget, recent transactions, budget overview, expense and income summaries, quick actions |
| Income | Add, edit, delete, history, income sources |
| Expenses | Add, edit, delete, history, categories, descriptions, dates |
| History | Filter by type, month or category, search, and pages of 15 records |
| Categories | Five income sources and eight expense categories to start with. Students can add, rename and delete them |
| Budgets | Monthly budget, category budgets, remaining amount, progress bars, warnings |
| Reports | Monthly income, expenses and balance, category summaries, six-month chart, transaction history |

![Transaction history](screenshots/transactions.png)

## 7. Database design

### 7.1 Tables

The system has five models of its own. Login details are kept in Django's built-in `User` model.

**StudentProfile**: extra details about a student

| Field | Type | Notes |
|---|---|---|
| user | One-to-one link to User | One profile for each user |
| student_id | Text (30) | Unique when filled in |
| university | Text (120) | |
| course | Text (120) | Optional |
| phone | Text (20) | Optional |
| created_at | Date and time | Set automatically |

**Category**: an income source or an expense category

| Field | Type | Notes |
|---|---|---|
| user | Link to User | Owner |
| kind | Text (10) | `income` or `expense` |
| name | Text (50) | Unique for each student and kind, ignoring capital letters |

**Income**: money received

| Field | Type | Notes |
|---|---|---|
| user | Link to User | Owner |
| source | Link to Category | An income source |
| amount | Decimal (10 digits, 2 decimals) | Must be more than zero |
| date | Date | Cannot be in the future |
| description | Text (200) | Optional |
| created_at | Date and time | Set automatically |

**Expense**: money spent

| Field | Type | Notes |
|---|---|---|
| user | Link to User | Owner |
| category | Link to Category | An expense category |
| amount | Decimal (10 digits, 2 decimals) | Must be more than zero |
| date | Date | Cannot be in the future |
| description | Text (200) | Optional |
| created_at | Date and time | Set automatically |

**Budget**: a spending limit for one month

| Field | Type | Notes |
|---|---|---|
| user | Link to User | Owner |
| category | Link to Category | Empty for the monthly budget |
| month | Date | First day of the month |
| amount | Decimal (10 digits, 2 decimals) | Must be more than zero |
| created_at | Date and time | Set automatically |

### 7.2 Relationships

| Relationship | Type | When the first record is deleted |
|---|---|---|
| User – StudentProfile | One to one | The profile is deleted |
| User – Category, Income, Expense, Budget | One to many | All of the student's records are deleted |
| Category – Income, Expense | One to many | Not allowed while records still use the category |
| Category – Budget | One to many | The budgets of that category are deleted |

### 7.3 Design decisions

- **Every record has an owner.** Each table links directly to `User`, so every query can be limited to the logged-in student.
- **Each student has their own categories.** A new account receives a default set. Renaming a category therefore never affects another student.
- **Income and Expense share an abstract model.** The common fields are written once in `Transaction`, and Django creates two separate tables.
- **Amounts are decimals.** Floating-point numbers can cause rounding errors, so they are not used for money.
- **Totals are not stored.** Balances and budget use are calculated from the records each time, so they cannot become out of date.
- **The database checks the rules too.** Constraints prevent amounts of zero or less, duplicate categories and duplicate budgets, even if a form check is missed.

## 8. System implementation

### 8.1 Architecture

The project follows Django's Model-View-Template pattern. The browser sends a request, a URL pattern selects a view, the view reads the models and passes the results to a template, and the template produces the HTML page.

| App | Responsibility |
|---|---|
| `config` | Settings, main URLs and middleware |
| `accounts` | Registration, login and profiles |
| `transactions` | Income, expenses, categories and shared calculations |
| `budgets` | Budgets and warnings |
| `dashboard` | Dashboard page |
| `reports` | Monthly report |

Calculations are kept in `services.py` files, separate from the views. The dashboard, budget page and reports use the same functions, so they always show the same numbers.

### 8.2 Main calculations

| Value | Calculation |
|---|---|
| Total balance | All income − all expenses |
| Remaining balance (report) | Income of the month − expenses of the month |
| Remaining budget | Budget − expenses of the month |
| Budget used | Expenses × 100 ÷ budget |

### 8.3 Budget warnings

| Budget used | Status | Message |
|---|---|---|
| Below 80% | On track | None |
| 80% to below 100% | Near limit | Percentage used and amount left |
| Exactly 100% | Limit reached | The whole budget is used |
| Above 100% | Over budget | Amount over the budget |

Warnings appear after an expense is saved, on the dashboard and on the budget page.

![Budget page](screenshots/budget.png)

### 8.4 Reports

The report page shows one month at a time. It contains the totals, a chart of the last six months, the expenses by category, the income by source and the full list of transactions. The chart values are also available as a table. A print style removes the menu, so the report can be saved as a clean PDF.

![Monthly report](screenshots/report.png)

### 8.5 Security

| Risk | Protection |
|---|---|
| Stolen passwords | Django stores salted PBKDF2 hashes, never the password itself |
| Weak passwords | Four validators reject short, common, numeric and personal passwords |
| Access without login | Every private view uses `@login_required` |
| Access to another student's record | Every lookup includes the logged-in user. Other records return "404 Not found" |
| Use of another student's category | Forms accept only the student's own categories |
| Cross-site request forgery | Every form that changes data uses POST and a CSRF token |
| SQL injection | All queries go through the Django ORM |
| Cross-site scripting | Templates escape everything that users type |
| Shared computers | Private pages are not stored by the browser, so the Back button shows nothing after logout |

## 9. Testing

### 9.1 Automated tests

The project has 60 automated tests. They run on a temporary database with this command:

```powershell
.venv\Scripts\python manage.py test
```

| App | Tests | What is checked |
|---|---|---|
| accounts | 14 | Registration, password rules, login, logout, protected pages, CSRF, profile |
| transactions | 24 | Add, edit, delete, validation, privacy, filters, pages, categories |
| budgets | 12 | Calculations, warning levels, duplicates, privacy |
| dashboard | 5 | Summary cards, warnings, recent transactions, privacy |
| reports | 5 | Monthly totals, category groups, six-month chart, invalid months |
| **Total** | **60** | **All passed** |

### 9.2 Selected test cases

| No. | Test | Expected result | Result |
|---|---|---|---|
| 1 | Register with valid details | Account, profile and 13 categories are created | Pass |
| 2 | Register with the password `12345678` | Rejected with a message | Pass |
| 3 | Register with an email or student ID already in use | Rejected with a message | Pass |
| 4 | Open each private page without logging in | Redirected to the login page | Pass |
| 5 | Add income of 250.50 | Saved for the logged-in student | Pass |
| 6 | Add an amount of 0, −5 or `abc` | Rejected with a message | Pass |
| 7 | Add a transaction dated tomorrow | Rejected with a message | Pass |
| 8 | Spend 85 of a 100 food budget | Warning: 85% used, 15.00 left | Pass |
| 9 | Spend 105 of a 100 food budget | Warning: 5.00 over budget | Pass |
| 10 | Set two monthly budgets for the same month | Second one is rejected | Pass |
| 11 | Open or delete another student's expense | "404 Not found", and the record is unchanged | Pass |
| 12 | Send a form without a CSRF token | Refused with "403 Forbidden" | Pass |
| 13 | Delete a category that has expenses | Refused with an explanation | Pass |
| 14 | View a report for one month | Totals include that month only | Pass |

### 9.3 Browser testing

The application was also tested in Google Chrome on Windows 11, at a computer size (1366 pixels wide) and a phone size (390 pixels wide). Fourteen pages were checked for failed requests, browser errors and content wider than the screen, and none were found. A full walkthrough was completed as a new student: registration, budget, income, expense, warnings, editing, report and deletion.

## 10. Conclusion

The project meets its objectives. Students can record their income and expenses, set budgets, receive warnings before they overspend, and review each month in a report. Each account is private, and the automated tests confirm this.

Possible future improvements are:

- Password reset by email
- Recurring transactions, such as monthly rent
- Export of reports to a spreadsheet
- Savings goals
- A limit on repeated failed logins

## 11. References

- Django Software Foundation, *Django documentation*, https://docs.djangoproject.com/en/5.2/
- Python Software Foundation, *Python documentation*, https://docs.python.org/3/
- SQLite, *SQLite documentation*, https://www.sqlite.org/docs.html
