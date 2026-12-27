# Publishing the project online

The project exists in two versions with the same design:

| Version | Made with | Where records are kept | Services |
|---|---|---|---|
| **A. Browser version** (online now) | HTML, CSS, JavaScript | In the visitor's own browser | GitHub, Netlify |
| **B. Full version** | Python, Django, HTML, CSS | In a database on a server | GitHub, PythonAnywhere, Netlify |

## Way A: browser version

The files are in `netlify/public/`. Netlify publishes them again after every push to GitHub, at https://smarstudentbudget.netlify.app.

Accounts and records are saved with `localStorage`, so they stay in one browser. They do not open on another device, and they are lost if the browser data is cleared. Passwords are saved only as a salted hash, but anyone who uses the same browser profile can read the records.

| File | What it does |
|---|---|
| `index.html` | The only HTML page. It loads the styles and scripts |
| `css/` | Copies of the files in `static/css/` |
| `js/data.js` | Accounts, saving and calculations |
| `js/pages.js` | The HTML of every page |
| `js/app.js` | Chooses the page, checks forms and saves |

## Way B: full version with Django

PythonAnywhere runs Django and keeps the database. Netlify gives the public link and passes every request on to PythonAnywhere, so visitors only see the Netlify link.

```text
Visitor  ->  SITE.netlify.app  ->  PYTHONANYWHERE_USERNAME.pythonanywhere.com  ->  Django and SQLite
```

Replace the words in capital letters with your own names:

- `PYTHONANYWHERE_USERNAME`: your PythonAnywhere username
- `SITE`: the name you choose on Netlify

### Step 1: GitHub

1. Create an account at https://github.com and open https://github.com/new.
2. Name the repository `studenSmartbudget` and choose **Public**.
3. Do not add a README, a .gitignore or a license, because the project already has its own files. Click **Create repository**.
4. Add this at the end of `netlify.toml`, with your own PythonAnywhere username. It makes Netlify show the Django server and not the browser version:

```toml
[[redirects]]
  from = "/*"
  to = "https://PYTHONANYWHERE_USERNAME.pythonanywhere.com/:splat"
  status = 200
  force = true
```

5. In the VS Code terminal, run:

```powershell
git config user.email "374230652+mnamire88-netizen@users.noreply.github.com"
git add .
git commit -m "Student Smart Budget Manager"
git branch -M main
git remote add origin https://github.com/mnamire88-netizen/studenSmartbudget.git
git push -u origin main
```

The first line keeps your personal email address out of the public code history. A window asks you to sign in to GitHub the first time.

The database (`db.sqlite3`) is never uploaded, because `.gitignore` excludes it.

### Step 2: PythonAnywhere

1. Create a free Beginner account at https://www.pythonanywhere.com.
2. Open **Consoles**, start a **Bash** console and run:

```bash
git clone https://github.com/mnamire88-netizen/studenSmartbudget.git budget
cd budget
python3.13 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
.venv/bin/python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

3. The last command prints a secret key. Copy it for number 6, and do not share it.
4. Open the **Web** page, click **Add a new web app**, then choose **Manual configuration** and **Python 3.13**.
5. On the Web page, fill in:

| Setting | Value |
|---|---|
| Source code | `/home/PYTHONANYWHERE_USERNAME/budget` |
| Virtualenv | `/home/PYTHONANYWHERE_USERNAME/budget/.venv` |
| Static files, URL | `/static/` |
| Static files, Directory | `/home/PYTHONANYWHERE_USERNAME/budget/staticfiles` |
| Force HTTPS | Enabled |

6. Click the **WSGI configuration file** link, delete everything in the file and paste this:

```python
import os
import sys

sys.path.insert(0, "/home/PYTHONANYWHERE_USERNAME/budget")

os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "False"
os.environ["DJANGO_SECRET_KEY"] = "PASTE_THE_SECRET_KEY_HERE"
os.environ["DJANGO_ALLOWED_HOSTS"] = "PYTHONANYWHERE_USERNAME.pythonanywhere.com"
os.environ["DJANGO_TRUSTED_ORIGINS"] = (
    "https://PYTHONANYWHERE_USERNAME.pythonanywhere.com,https://SITE.netlify.app"
)

from django.core.wsgi import get_wsgi_application

application = get_wsgi_application()
```

7. Save the file, go back to the Web page and click **Reload**.
8. Open `https://PYTHONANYWHERE_USERNAME.pythonanywhere.com`. The login page should appear.

### Step 3: Netlify

1. Create an account at https://www.netlify.com and sign in with GitHub.
2. Choose to add a new project from an existing repository, then select GitHub and `studenSmartbudget`.
3. Leave the build settings as they are, because `netlify.toml` contains them. Deploy the site.
4. In the project settings, change the site name to the `SITE` name from the WSGI file. The two must match exactly, or forms are refused with "403 Forbidden".
5. Open `https://SITE.netlify.app`. The login page should appear.

### Step 4: Check before sending the link

Open the Netlify link in a private browser window and:

1. Register a new account.
2. Add some income, a budget and an expense.
3. Log out and log in again.

The online database starts empty, so register an account and add some records before the presentation.

### Updating the full version

After changing the code on your computer:

1. Run `git add .`, `git commit -m "Describe the change"` and `git push`.
2. In a PythonAnywhere Bash console, run:

```bash
cd ~/budget
git pull
.venv/bin/python manage.py migrate
.venv/bin/python manage.py collectstatic --noinput
```

3. Click **Reload** on the PythonAnywhere Web page.

### If something goes wrong

| Problem | Solution |
|---|---|
| "Something went wrong" on PythonAnywhere | Open the error log on the Web page. The last lines name the problem, often a wrong path in the WSGI file |
| Page without colours or layout | Check the static files row, run `collectstatic` again and click Reload |
| "400 Bad Request" | `DJANGO_ALLOWED_HOSTS` does not match your PythonAnywhere address |
| "403 Forbidden" after sending a form | `DJANGO_TRUSTED_ORIGINS` does not match your Netlify address. It must start with `https://` and have no `/` at the end |
| The site stopped after some weeks | Free PythonAnywhere web apps expire after one month. Log in and look for the option to extend it on the Web page |
