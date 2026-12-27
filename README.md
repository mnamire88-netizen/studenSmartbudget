# Student Smart Budget Manager

**Online:** https://smarstudentbudget.netlify.app (browser version, made with HTML, CSS and JavaScript)

A web application that helps university students record income and expenses, set monthly budgets and see where their money goes. Built with Python, Django, HTML and CSS, with a SQLite database. The Django version uses no JavaScript and no front-end framework.

## Run the project

Open a terminal in this folder (in VS Code: Terminal > New Terminal).

```powershell
.venv\Scripts\python manage.py runserver
```

Then open http://127.0.0.1:8000/ in a browser. Press Ctrl + C in the terminal to stop the server.

### First time on a new computer

Install Python 3.12 or newer, then run:

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py load_demo_data
```

On macOS or Linux, write `.venv/bin/python` instead of `.venv\Scripts\python`.

## Demo account

`load_demo_data` creates a student with six months of sample records. Running it again resets that account and leaves all others alone.

| Username | Password |
|---|---|
| `demo_student` | `BudgetDemo2026!` |

## Administrator account

```powershell
.venv\Scripts\python manage.py createsuperuser
```

Then open http://127.0.0.1:8000/admin/. An administrator can see the records of every student.

## Run the tests

```powershell
.venv\Scripts\python manage.py test
```

## Options

These are in `config/settings.py`:

| Setting | Meaning | Default |
|---|---|---|
| `CURRENCY_SYMBOL` | Shown in front of every amount | `$` |
| `BUDGET_WARNING_PERCENT` | Percentage of a budget that triggers a warning | `80` |
| `TIME_ZONE` | Decides what counts as "today" | `Africa/Nairobi` |

## Project structure

```text
config/         Settings, main URLs and middleware
accounts/       Registration, login, profile (StudentProfile)
transactions/   Income, expenses and categories (Income, Expense, Category)
budgets/        Monthly and category budgets, warnings (Budget)
dashboard/      Dashboard page
reports/        Monthly report and six-month chart
templates/      HTML pages, one folder per app
static/css/     CSS files, one per purpose
netlify/        Browser version for Netlify (HTML, CSS, JavaScript)
docs/           Project report, guides and screenshots
```

## Documentation

- [Project report](docs/PROJECT_REPORT.md): introduction, objectives, database design, implementation and testing
- [Development guide](docs/DEVELOPMENT_GUIDE.md): how the project is built, step by step, with the complete code
- [Publishing online](docs/DEPLOYMENT.md): GitHub, PythonAnywhere and Netlify
