# Development guide

This guide shows how Student Smart Budget Manager is built, step by step, with the complete code of every file.

**The finished project is already in this folder.** You do not need to paste anything to run it: see the [README](../README.md). Use this guide to understand the code, to explain it in a presentation, or to rebuild the project from an empty folder. Publishing it online is explained in [DEPLOYMENT.md](DEPLOYMENT.md).

## How to use the steps

- The heading above each listing is the file name, starting from the project folder. Create the file at that path, or replace its content, and paste the whole listing.
- Commands are for the VS Code terminal on Windows, opened in the project folder.
- After each step, run `.venv\Scripts\python manage.py check`. It should report no issues.
- The sidebar links to every page. When you rebuild from scratch, pages behind the login therefore open only after step 9 is finished. Do the browser tests of steps 4 to 9 at that point.

| Step | What you build |
|---|---|
| 1 | Project, apps and settings |
| 2 | Database models |
| 3 | Shared layout and CSS |
| 4 | Authentication and profile |
| 5 | Shared calculations |
| 6 | Dashboard |
| 7 | Income, expenses and categories |
| 8 | Budgets |
| 9 | Reports |
| 10 | Demo data and automated tests |

## Step 1: Project, apps and settings

You create a virtual environment, install Django, and create one project (`config`) with five apps. Each app has one responsibility, which keeps the files short and easy to find.

### Commands

```powershell
python -m venv .venv
.venv\Scripts\python -m pip install "Django>=5.2.8,<6.0"
.venv\Scripts\python -m django startproject config .
```

Create the apps, and give each one an empty `urls.py` for now:

```powershell
foreach ($app in "accounts", "transactions", "budgets", "dashboard", "reports") {
    .venv\Scripts\python manage.py startapp $app
    "urlpatterns = []" | Out-File "$app\urls.py" -Encoding ascii
}
```

Create the folders for templates, CSS, template filters and commands:

```powershell
mkdir templates\includes, templates\accounts, templates\dashboard, templates\transactions, templates\budgets, templates\reports, static\css
mkdir transactions\templatetags, transactions\management\commands
New-Item transactions\templatetags\__init__.py, transactions\management\__init__.py, transactions\management\commands\__init__.py
```

The dashboard and reports apps only read data from the other apps, so you can delete their `models.py`, `admin.py` and `migrations` folder.

### `requirements.txt`

Lists the packages the project needs. Django 5.2 is a long-term support version.

```text
Django>=5.2.8,<6.0
```

### `config/settings.py`

Registers the apps, the template and CSS folders, the SQLite database, the password rules and the login addresses. The last section holds the project's own options.

```python
"""
Django settings for the Student Smart Budget Manager project.

Values that change between a laptop and a real server are read from environment
variables. The defaults are meant for local development only.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured


def env_list(name):
    """Read a comma-separated environment variable as a list."""
    return [item.strip() for item in os.environ.get(name, "").split(",") if item.strip()]


BASE_DIR = Path(__file__).resolve().parent.parent


# --- Core -------------------------------------------------------------------

DEBUG = os.environ.get("DJANGO_DEBUG", "True") == "True"

# This key is public because it is part of the code, so it is only for local
# development. A real server must have its own key in DJANGO_SECRET_KEY.
LOCAL_KEY = "django-insecure-replace-this-with-your-own-key"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", LOCAL_KEY)
if not DEBUG and SECRET_KEY == LOCAL_KEY:
    raise ImproperlyConfigured("Set DJANGO_SECRET_KEY to a new secret value.")

# Addresses of the real server, for example "name.pythonanywhere.com".
ALLOWED_HOSTS = env_list("DJANGO_ALLOWED_HOSTS")

# Addresses that may send forms, for example "https://site.netlify.app". This is
# needed when visitors reach the server through another address.
CSRF_TRUSTED_ORIGINS = env_list("DJANGO_TRUSTED_ORIGINS")


# --- Applications -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Project apps
    "accounts",
    "transactions",
    "budgets",
    "dashboard",
    "reports",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # Stops browsers and other servers from keeping copies of pages
    "config.middleware.PrivatePagesMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]


# --- Database (SQLite, used only through the Django ORM) --------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": BASE_DIR / "db.sqlite3",
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Authentication ---------------------------------------------------------

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LOGIN_URL = "accounts:login"
LOGIN_REDIRECT_URL = "dashboard:home"
LOGOUT_REDIRECT_URL = "accounts:login"


# --- Language and time ------------------------------------------------------

LANGUAGE_CODE = "en-us"
TIME_ZONE = "Africa/Nairobi"  # change this to your own time zone if needed
USE_I18N = True
USE_TZ = True


# --- Static files (CSS) -----------------------------------------------------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
# The command "collectstatic" copies all CSS here for a real server.
STATIC_ROOT = BASE_DIR / "staticfiles"


# --- Security for a real server (HTTPS) -------------------------------------
# The hosting service redirects http:// to https:// (see docs/DEPLOYMENT.md).

if not DEBUG:
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True


# --- Student Smart Budget Manager options -----------------------------------

# Shown in front of every amount, for example "$", "KSh " or "£".
CURRENCY_SYMBOL = "$"

# A budget shows a warning once this percentage of it has been spent.
BUDGET_WARNING_PERCENT = 80
```

### `config/middleware.py`

Create this new file. Middleware runs for every request. This one stops browsers and other servers from keeping copies of pages, so the Back button shows nothing after logout.

```python
from django.utils.cache import add_never_cache_headers


class PrivatePagesMiddleware:
    """
    Tell browsers and other servers not to keep copies of any page.

    - On a shared computer, pressing the Back button after logging out must not
      show the previous student's financial records.
    - A service that passes pages on, such as Netlify, must never store one
      student's page and show it to someone else.

    CSS files are not affected.
    """

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        add_never_cache_headers(response)
        return response
```

### `config/urls.py`

Sends each address to the right app. The empty address leads to the dashboard.

```python
"""Main URL configuration. Each app keeps its own urls.py file."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

urlpatterns = [
    path("", RedirectView.as_view(pattern_name="dashboard:home"), name="index"),
    path("admin/", admin.site.urls),
    path("accounts/", include("accounts.urls")),
    path("dashboard/", include("dashboard.urls")),
    path("transactions/", include("transactions.urls")),
    path("budgets/", include("budgets.urls")),
    path("reports/", include("reports.urls")),
]
```

### How to test

Run:

```powershell
.venv\Scripts\python manage.py check
```

Expected: `System check identified no issues`.

## Step 2: Database models

You describe the data as Python classes, and Django creates the SQLite tables from them.

- Every record links to a `User`, which is how the system knows its owner.
- `Income` and `Expense` inherit their common fields from the abstract model `Transaction`.
- Signals run when a new user is saved. They create the profile and the default categories.

### `accounts/models.py`

`StudentProfile` has a one-to-one link to Django's `User`, which already stores the username, password, name and email.

```python
from django.conf import settings
from django.db import models
from django.db.models import Q


class StudentProfile(models.Model):
    """Extra details about a student. Login details stay in Django's User model."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    student_id = models.CharField("student ID", max_length=30, blank=True)
    university = models.CharField(max_length=120, blank=True)
    course = models.CharField("course or programme", max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Two students cannot share an ID, but the ID may be left empty.
            models.UniqueConstraint(
                fields=["student_id"],
                condition=~Q(student_id=""),
                name="unique_student_id",
                violation_error_message="This student ID is already registered.",
            )
        ]

    def __str__(self):
        return self.user.get_full_name() or self.user.username
```

### `accounts/signals.py`

Create this new file.

```python
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import StudentProfile


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_student_profile(sender, instance, created, raw, **kwargs):
    """Give every new user a profile, including users made with createsuperuser."""
    if created and not raw:
        StudentProfile.objects.create(user=instance)
```

### `accounts/apps.py`

`ready()` connects the signals when Django starts.

```python
from django.apps import AppConfig


class AccountsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "accounts"

    def ready(self):
        from . import signals  # noqa: F401  (importing connects the signals)
```

### `accounts/admin.py`

Shows the model on the administration site.

```python
from django.contrib import admin

from .models import StudentProfile


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ["user", "student_id", "university", "course", "created_at"]
    search_fields = ["user__username", "user__email", "student_id", "university"]
```

### `transactions/models.py`

`RESTRICT` prevents a category from being deleted while records use it, but still allows a whole account to be deleted. `CheckConstraint` makes the database itself refuse amounts of zero or less.

```python
from datetime import date
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q
from django.db.models.functions import Lower
from django.utils import timezone

EARLIEST_DATE = date(2000, 1, 1)


def validate_transaction_date(value):
    """A transaction records money that has already moved, so no future dates."""
    if value > timezone.localdate():
        raise ValidationError("The date cannot be in the future.")
    if value < EARLIEST_DATE:
        raise ValidationError("The date cannot be earlier than the year 2000.")


class Category(models.Model):
    """
    A label for a transaction. Income categories are the "income sources",
    expense categories are the "expense categories".

    Every student has their own set, so they can rename or delete them freely.
    """

    class Kind(models.TextChoices):
        INCOME = "income", "Income source"
        EXPENSE = "expense", "Expense category"

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="categories",
    )
    kind = models.CharField(max_length=10, choices=Kind.choices)
    name = models.CharField(max_length=50)

    class Meta:
        ordering = ["name"]
        verbose_name_plural = "categories"
        constraints = [
            # "Food" and "food" count as the same category for one student.
            models.UniqueConstraint(
                "user", "kind", Lower("name"), name="unique_category_per_user"
            )
        ]

    def __str__(self):
        return self.name


class Transaction(models.Model):
    """
    Fields shared by Income and Expense.

    This model is abstract: Django creates no table for it. Income and Expense
    inherit the fields and each get a table of their own.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="%(class)ss",  # becomes user.incomes and user.expenses
    )
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"), "The amount must be more than zero.")
        ],
    )
    date = models.DateField(
        default=timezone.localdate, validators=[validate_transaction_date]
    )
    description = models.CharField(max_length=200, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        abstract = True
        ordering = ["-date", "-created_at"]
        indexes = [models.Index(fields=["user", "date"])]
        constraints = [
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="%(class)s_amount_above_zero"
            )
        ]


class Income(Transaction):
    """Money received by a student."""

    kind = Category.Kind.INCOME

    # RESTRICT: a source cannot be deleted while income still uses it.
    source = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT,
        related_name="incomes",
        limit_choices_to={"kind": Category.Kind.INCOME},
    )

    class Meta(Transaction.Meta):
        verbose_name_plural = "income"

    def __str__(self):
        return f"{self.source}: {self.amount} on {self.date}"

    @property
    def category_name(self):
        return self.source.name


class Expense(Transaction):
    """Money spent by a student."""

    kind = Category.Kind.EXPENSE

    # RESTRICT: a category cannot be deleted while expenses still use it.
    category = models.ForeignKey(
        Category,
        on_delete=models.RESTRICT,
        related_name="expenses",
        limit_choices_to={"kind": Category.Kind.EXPENSE},
    )

    class Meta(Transaction.Meta):
        verbose_name_plural = "expenses"

    def __str__(self):
        return f"{self.category}: {self.amount} on {self.date}"

    @property
    def category_name(self):
        return self.category.name
```

### `transactions/signals.py`

Create this new file. It holds the default income sources and expense categories.

```python
from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Category

DEFAULT_INCOME_SOURCES = [
    "Monthly Allowance",
    "Scholarship",
    "Part-time Work",
    "Family Support",
    "Other Income",
]

DEFAULT_EXPENSE_CATEGORIES = [
    "Food",
    "Transportation",
    "Education",
    "Accommodation",
    "Internet",
    "Personal Expenses",
    "Entertainment",
    "Other",
]


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_default_categories(sender, instance, created, raw, **kwargs):
    """Give every new student a starting set of sources and categories."""
    if not created or raw:
        return

    categories = [
        Category(user=instance, kind=Category.Kind.INCOME, name=name)
        for name in DEFAULT_INCOME_SOURCES
    ]
    categories += [
        Category(user=instance, kind=Category.Kind.EXPENSE, name=name)
        for name in DEFAULT_EXPENSE_CATEGORIES
    ]
    Category.objects.bulk_create(categories)
```

### `transactions/apps.py`

Connects the signals, as in the accounts app.

```python
from django.apps import AppConfig


class TransactionsConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "transactions"

    def ready(self):
        from . import signals  # noqa: F401  (importing connects the signals)
```

### `transactions/admin.py`

Shows the three models on the administration site.

```python
from django.contrib import admin

from .models import Category, Expense, Income


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "user"]
    list_filter = ["kind"]
    search_fields = ["name", "user__username"]


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ["user", "source", "amount", "date", "description"]
    list_filter = ["date"]
    search_fields = ["user__username", "description"]
    date_hierarchy = "date"


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["user", "category", "amount", "date", "description"]
    list_filter = ["date"]
    search_fields = ["user__username", "description"]
    date_hierarchy = "date"
```

### `budgets/models.py`

A budget without a category is the limit for the whole month. Two unique constraints allow one monthly budget per month, and one budget per category per month.

```python
from decimal import Decimal

from django.conf import settings
from django.core.validators import MinValueValidator
from django.db import models
from django.db.models import Q

from transactions.models import Category


class Budget(models.Model):
    """
    A spending limit for one month.

    - category is empty: the limit covers all spending in the month.
    - category is set:   the limit covers that expense category only.
    """

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="budgets",
    )
    category = models.ForeignKey(
        Category,
        on_delete=models.CASCADE,
        related_name="budgets",
        limit_choices_to={"kind": Category.Kind.EXPENSE},
        null=True,
        blank=True,
    )
    month = models.DateField(help_text="Stored as the first day of the month.")
    amount = models.DecimalField(
        max_digits=10,
        decimal_places=2,
        validators=[
            MinValueValidator(Decimal("0.01"), "The amount must be more than zero.")
        ],
    )
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-month", "category__name"]
        constraints = [
            models.UniqueConstraint(
                fields=["user", "month"],
                condition=Q(category__isnull=True),
                name="one_monthly_budget_per_month",
            ),
            models.UniqueConstraint(
                fields=["user", "month", "category"],
                condition=Q(category__isnull=False),
                name="one_category_budget_per_month",
            ),
            models.CheckConstraint(
                condition=Q(amount__gt=0), name="budget_amount_above_zero"
            ),
        ]

    def __str__(self):
        return f"{self.name}, {self.month:%B %Y}"

    @property
    def name(self):
        return f"{self.category.name} budget" if self.category else "Monthly budget"

    def save(self, *args, **kwargs):
        self.month = self.month.replace(day=1)
        super().save(*args, **kwargs)
```

### `budgets/admin.py`

Shows the model on the administration site.

```python
from django.contrib import admin

from .models import Budget


@admin.register(Budget)
class BudgetAdmin(admin.ModelAdmin):
    list_display = ["user", "name", "month", "amount"]
    list_filter = ["month"]
    search_fields = ["user__username", "category__name"]
```

### How to test

Create the tables and an administrator account:

```powershell
.venv\Scripts\python manage.py makemigrations
.venv\Scripts\python manage.py migrate
.venv\Scripts\python manage.py createsuperuser
.venv\Scripts\python manage.py runserver
```

1. Open http://127.0.0.1:8000/admin/ and log in.
2. Check that Student profiles, Categories, Income, Expenses and Budgets are listed.
3. Open Categories. Your new account should have 13.

If `migrate` reports `attempt to write a readonly database`, run it again. This can happen when Windows is still scanning the new file.

## Step 3: Shared layout and CSS

You build the parts that every page shares. `base.html` is the outer page. `base_app.html` adds the sidebar for logged-in pages, and `base_auth.html` is the layout for login and registration. The files in `includes` are small pieces used on several pages.

Two things that normally need JavaScript are done without it:

- **Menu on small screens:** a hidden checkbox remembers whether the menu is open, and CSS shows or hides the sidebar.
- **Charts:** each bar is an HTML element, and its length is a percentage calculated in Python.

### `templates/base.html`

The outer page that all other templates extend.

```html
{% load static %}<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{% block title %}Student Smart Budget Manager{% endblock %}</title>
  <link rel="icon" type="image/svg+xml" href="{% static 'favicon.svg' %}">
  <link rel="stylesheet" href="{% static 'css/base.css' %}">
  <link rel="stylesheet" href="{% static 'css/layout.css' %}">
  <link rel="stylesheet" href="{% static 'css/components.css' %}">
  <link rel="stylesheet" href="{% static 'css/forms.css' %}">
  {% block styles %}{% endblock %}
</head>
<body>
  {% block body %}{% endblock %}
</body>
</html>
```

### `templates/base_app.html`

Sidebar, page heading and messages. `aria-current` marks the page the student is on. Logout is a form because it must be sent as POST.

```html
{% extends "base.html" %}
{# Layout for every page behind the login: sidebar on the left, content on the right. #}

{% block body %}
{% with current=request.resolver_match.view_name %}
<a class="skip-link" href="#content">Skip to content</a>

{# On small screens this checkbox opens and closes the menu, so no JavaScript is needed. #}
<input type="checkbox" id="menu-toggle" class="menu-toggle" aria-label="Show menu">
<div class="topbar">
  <span class="brand">{% include "includes/brand.html" %}</span>
  <label for="menu-toggle" class="menu-button">{% include "includes/icon.html" with name="menu" %} Menu</label>
</div>

<div class="shell">
  <aside class="sidebar">
    <a class="brand" href="{% url 'dashboard:home' %}">{% include "includes/brand.html" %}</a>

    <nav class="nav" aria-label="Main">
      <a href="{% url 'dashboard:home' %}" {% if current == "dashboard:home" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="dashboard" %} Dashboard</a>
      <a href="{% url 'transactions:list' %}" {% if current == "transactions:list" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="list" %} My Transactions</a>
      <a href="{% url 'transactions:income_add' %}" {% if current == "transactions:income_add" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="income" %} Add Income</a>
      <a href="{% url 'transactions:expense_add' %}" {% if current == "transactions:expense_add" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="expense" %} Add Expense</a>
      <a href="{% url 'budgets:list' %}" {% if request.resolver_match.app_name == "budgets" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="budget" %} My Budget</a>
      <a href="{% url 'transactions:category_list' %}" {% if "category" in request.resolver_match.url_name and request.resolver_match.app_name == "transactions" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="category" %} Categories</a>
      <a href="{% url 'reports:monthly' %}" {% if current == "reports:monthly" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="report" %} Reports</a>
    </nav>

    <div class="nav nav-account">
      <a href="{% url 'accounts:profile' %}" {% if request.resolver_match.app_name == "accounts" %}aria-current="page"{% endif %}>
        {% include "includes/icon.html" with name="profile" %} Profile</a>
      {# Logging out changes data, so it is sent as a POST form with a CSRF token. #}
      <form method="post" action="{% url 'accounts:logout' %}">
        {% csrf_token %}
        <button type="submit">{% include "includes/icon.html" with name="logout" %} Logout</button>
      </form>
    </div>
  </aside>

  <main class="content" id="content">
    <header class="page-header">
      <div>
        <h1>{% block heading %}{% endblock %}</h1>
        {% block subheading %}{% endblock %}
      </div>
      {% block actions %}{% endblock %}
    </header>
    {% include "includes/messages.html" %}
    {% block content %}{% endblock %}
  </main>
</div>
{% endwith %}
{% endblock %}
```

### `templates/base_auth.html`

Two-part layout for login and registration.

```html
{% extends "base.html" %}
{# Layout for the login and registration pages. #}
{% load static %}

{% block styles %}<link rel="stylesheet" href="{% static 'css/auth.css' %}">{% endblock %}

{% block body %}
<div class="auth">
  <div class="auth-side">
    <span class="brand">{% include "includes/brand.html" %}</span>
    <div class="auth-art" aria-hidden="true">
      <span></span><span></span><span></span><span></span><span></span><span></span><span></span><span></span>
    </div>
    <p class="auth-text">Record what comes in, record what goes out, and see how much of this month's budget is left.</p>
  </div>
  <main class="auth-main">
    <div class="auth-form">
      {% include "includes/messages.html" %}
      {% block content %}{% endblock %}
    </div>
  </main>
</div>
{% endblock %}
```

### `templates/404.html`

Shown for missing pages and for records that belong to someone else. Django uses it when `DEBUG` is off. While `DEBUG` is on, you see Django's own yellow 404 page.

```html
{% extends "base.html" %}

{% block title %}Page not found{% endblock %}

{% block body %}
<main class="not-found">
  <h1>Page not found</h1>
  <p>This page does not exist, or it belongs to another account.</p>
  <a class="button" href="{% url 'dashboard:home' %}">Go to my dashboard</a>
</main>
{% endblock %}
```

### `templates/includes/brand.html`

Logo and name.

```html
<svg class="brand-mark" viewBox="0 0 32 32" width="30" height="30" aria-hidden="true"><rect x="3" y="16" width="6" height="12" rx="2" fill="#e0653a"/><rect x="13" y="10" width="6" height="18" rx="2" fill="#fff"/><rect x="23" y="4" width="6" height="24" rx="2" fill="#4aa8d8"/></svg>
<span>Student Smart<br>Budget Manager</span>
```

### `templates/includes/icon.html`

All icons, drawn as SVG.

```html
{# Usage: {% include "includes/icon.html" with name="budget" %} #}
<svg class="icon" viewBox="0 0 24 24" width="20" height="20" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">
{% if name == "dashboard" %}<rect x="3.5" y="3.5" width="7" height="9" rx="1.5"/><rect x="13.5" y="3.5" width="7" height="5" rx="1.5"/><rect x="13.5" y="11.5" width="7" height="9" rx="1.5"/><rect x="3.5" y="15.5" width="7" height="5" rx="1.5"/>
{% elif name == "list" %}<path d="M8.5 6h12M8.5 12h12M8.5 18h12M4 6h.01M4 12h.01M4 18h.01"/>
{% elif name == "income" %}<path d="M12 4v11M7.5 10.5 12 15l4.5-4.5M4.5 20h15"/>
{% elif name == "expense" %}<path d="M12 15V4M7.5 8.5 12 4l4.5 4.5M4.5 20h15"/>
{% elif name == "budget" %}<circle cx="12" cy="12" r="8.5"/><path d="M12 3.5V12l6 6"/>
{% elif name == "category" %}<path d="M11.5 3.5H5A1.5 1.5 0 0 0 3.5 5v6.5l8.6 8.6a1.5 1.5 0 0 0 2.1 0l5.9-5.9a1.5 1.5 0 0 0 0-2.1zM8 8h.01"/>
{% elif name == "report" %}<path d="M4 20h16M7 16v-4M12 16V7M17 16v-6"/>
{% elif name == "profile" %}<circle cx="12" cy="8" r="4"/><path d="M4.5 20c.8-3.6 3.8-5.5 7.5-5.5s6.7 1.9 7.5 5.5"/>
{% elif name == "logout" %}<path d="M14 4.5H6A1.5 1.5 0 0 0 4.5 6v12A1.5 1.5 0 0 0 6 19.5h8M10 12h10.5M17 8.5l3.5 3.5-3.5 3.5"/>
{% elif name == "menu" %}<path d="M4 7h16M4 12h16M4 17h16"/>
{% endif %}</svg>
```

### `templates/includes/messages.html`

Success, warning and error messages.

```html
{% if messages %}
<div class="messages" role="status">
  {% for message in messages %}
  <p class="alert alert-{{ message.level_tag }}">
    {% if message.level_tag == "warning" %}<strong>Budget warning.</strong>{% endif %}
    {{ message }}
  </p>
  {% endfor %}
</div>
{% endif %}
```

### `templates/includes/form.html`

Draws the fields of any form, with labels, help texts and errors.

```html
{# Draws every field of a form with its label, help text and errors. #}
{% if form.non_field_errors %}
<div class="alert alert-error" role="alert">{{ form.non_field_errors }}</div>
{% endif %}
{% for field in form.hidden_fields %}{{ field }}{% endfor %}
{% for field in form.visible_fields %}
<div class="field {% if field.errors %}field-invalid{% endif %}">
  <label for="{{ field.id_for_label }}">{{ field.label }}</label>
  {{ field }}
  {{ field.errors }}
  {% if field.help_text %}<div class="help" id="{{ field.auto_id }}_helptext">{{ field.help_text|safe }}</div>{% endif %}
</div>
{% endfor %}
```

### `templates/includes/bar_list.html`

Horizontal bar chart.

```html
{# Horizontal bar chart. Usage: {% include "includes/bar_list.html" with rows=expense_summary tone="expense" %} #}
{% load money %}
<ul class="bar-list">
  {% for row in rows %}
  <li>
    <span class="bar-name">{{ row.name }}</span>
    <span class="bar-track"><span class="bar bar-{{ tone }}" style="width: {{ row.bar }}%"></span></span>
    <span class="bar-value">{{ row.total|money }}</span>
  </li>
  {% endfor %}
</ul>
```

### `templates/includes/meter.html`

Progress bar of a budget.

```html
{# Progress bar for a budget. Needs a "status" variable. #}
<div class="meter meter-{{ status.level }}" role="img" aria-label="{{ status.percent }}% of the budget is spent">
  <span style="width: {{ status.bar }}%"></span>
</div>
```

### `templates/includes/budget_status.html`

Name, status, progress bar and amounts of one budget.

```html
{# Progress bar for one budget. Usage: {% include "includes/budget_status.html" with status=overall %} #}
{% load money %}
<div class="budget-status">
  <div class="budget-status-head">
    <span class="budget-name">{% if status.budget.category %}{{ status.budget.category }}{% else %}Monthly budget{% endif %}</span>
    <span class="badge badge-{{ status.level }}">{{ status.label }}</span>
  </div>
  {% include "includes/meter.html" %}
  <div class="budget-status-foot">
    <span>{{ status.spent|money }} of {{ status.budget.amount|money }} spent ({{ status.percent }}%)</span>
    <span>{% if status.level == "over" %}Over by {{ status.overspent|money }}{% else %}{{ status.remaining|money }} left{% endif %}</span>
  </div>
</div>
```

### `templates/includes/budget_warnings.html`

Warnings on the dashboard and the budget page.

```html
{# Needs a "warnings" list of budget statuses that are near or over their limit. #}
{% if warnings %}
<div class="messages">
  {% for status in warnings %}
  <p class="alert alert-{% if status.level == 'over' %}error{% else %}warning{% endif %}"><strong>Budget warning.</strong> {{ status.warning }}</p>
  {% endfor %}
</div>
{% endif %}
```

### `templates/includes/transaction_table.html`

Table of transactions, used on the dashboard, history and report pages.

```html
{# Usage: {% include "includes/transaction_table.html" with items=recent show_actions=True %} #}
{% load money %}
<table class="table table-stack">
  <thead>
    <tr>
      <th scope="col">Date</th>
      <th scope="col">Type</th>
      <th scope="col">Category</th>
      <th scope="col">Description</th>
      <th scope="col" class="number">Amount</th>
      {% if show_actions %}<th scope="col"><span class="visually-hidden">Actions</span></th>{% endif %}
    </tr>
  </thead>
  <tbody>
    {% for item in items %}
    <tr>
      <td data-label="Date" class="nowrap">{{ item.date|date:"j M Y" }}</td>
      <td data-label="Type"><span class="type type-{{ item.kind }}">{% if item.kind == "income" %}Income{% else %}Expense{% endif %}</span></td>
      <td data-label="Category">{{ item.category_name }}</td>
      <td data-label="Description" class="description">{{ item.description|default:"–" }}</td>
      <td data-label="Amount" class="number">{% if item.kind == "income" %}+{% else %}−{% endif %}{{ item.amount|money }}</td>
      {% if show_actions %}
      <td class="row-actions">
        {% if item.kind == "income" %}
        <a href="{% url 'transactions:income_edit' item.pk %}">Edit</a>
        <a href="{% url 'transactions:income_delete' item.pk %}">Delete</a>
        {% else %}
        <a href="{% url 'transactions:expense_edit' item.pk %}">Edit</a>
        <a href="{% url 'transactions:expense_delete' item.pk %}">Delete</a>
        {% endif %}
      </td>
      {% endif %}
    </tr>
    {% endfor %}
  </tbody>
</table>
```

### `static/favicon.svg`

Small icon for the browser tab.

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 32 32"><rect width="32" height="32" rx="7" fill="#0f2f45"/><rect x="8" y="15" width="4" height="9" rx="1.5" fill="#e0653a"/><rect x="14" y="11" width="4" height="13" rx="1.5" fill="#fff"/><rect x="20" y="7" width="4" height="17" rx="1.5" fill="#4aa8d8"/></svg>
```

### `static/css/base.css`

Colours, fonts and basic elements. Change the colours at the top to restyle the whole site.

```css
/* base.css: colours, fonts and basic elements used on every page. */

:root {
  color-scheme: light;

  /* Surfaces and text */
  --page: #f2f5f7;
  --surface: #ffffff;
  --line: #dde5ea;
  --ink: #16242e;
  --muted: #566773;

  /* Brand */
  --navy: #0f2f45;
  --navy-light: #1b4663;
  --accent: #17678f;
  --accent-dark: #10506f;

  /* Blue always means income and orange always means expenses.
     The pair stays distinguishable for colour-blind readers. */
  --income: #1c7fb0;
  --expense: #e0653a;

  /* Budget levels, each with a pale version for backgrounds */
  --ok: #2b8a57;
  --ok-pale: #dcefe4;
  --warning: #e5a11a;
  --warning-pale: #fcf0d3;
  --danger: #c93636;
  --danger-pale: #fae1e0;

  --radius: 10px;
  --radius-small: 7px;
}

*,
*::before,
*::after {
  box-sizing: border-box;
}

body {
  margin: 0;
  background: var(--page);
  color: var(--ink);
  font-family: system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  font-size: 1rem;
  line-height: 1.5;
}

h1,
h2,
p,
ul,
dl,
dd {
  margin: 0;
}

h1 {
  font-size: 1.625rem;
  font-weight: 650;
  line-height: 1.25;
  letter-spacing: -0.01em;
  text-wrap: balance;
}

h2 {
  font-size: 1rem;
  font-weight: 600;
}

ul {
  padding: 0;
  list-style: none;
}

a {
  color: var(--accent);
  text-underline-offset: 0.2em;
}

a:hover {
  color: var(--accent-dark);
}

:focus-visible {
  outline: 3px solid #4aa8d8;
  outline-offset: 2px;
}

.icon {
  flex: none;
}

.nowrap {
  white-space: nowrap;
}

/* Hidden on screen, but still read aloud by screen readers. */
.visually-hidden {
  position: absolute;
  width: 1px;
  height: 1px;
  overflow: hidden;
  clip-path: inset(50%);
  white-space: nowrap;
}

.skip-link {
  position: absolute;
  top: -4rem;
  left: 1rem;
  z-index: 10;
  padding: 0.5rem 1rem;
  background: var(--surface);
}

.skip-link:focus {
  top: 1rem;
}

.not-found {
  display: grid;
  gap: 1rem;
  justify-items: start;
  max-width: 34rem;
  margin: 18vh auto 0;
  padding: 0 1.5rem;
}
```

### `static/css/layout.css`

Sidebar, page header and small-screen menu.

```css
/* layout.css: sidebar, page header and the small-screen menu. */

.shell {
  display: grid;
  grid-template-columns: 15.5rem minmax(0, 1fr);
  min-height: 100vh;
}

.brand {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  color: #ffffff;
  font-weight: 600;
  line-height: 1.25;
  text-decoration: none;
}

.brand:hover {
  color: #ffffff;
}

.brand-mark {
  flex: none;
}

/* --- Sidebar --- */

.sidebar {
  position: sticky;
  top: 0;
  display: flex;
  flex-direction: column;
  gap: 2rem;
  height: 100vh;
  padding: 1.5rem 0.875rem;
  overflow-y: auto;
  background: var(--navy);
}

.sidebar .brand {
  padding: 0 0.75rem;
}

.nav {
  display: grid;
  gap: 0.125rem;
}

.nav-account {
  margin-top: auto;
  padding-top: 0.875rem;
  border-top: 1px solid var(--navy-light);
}

.nav a,
.nav button {
  display: flex;
  align-items: center;
  gap: 0.75rem;
  width: 100%;
  padding: 0.625rem 0.75rem;
  border: 0;
  border-radius: var(--radius-small);
  background: none;
  color: #c6d6e0;
  font: inherit;
  font-size: 0.9375rem;
  text-align: left;
  text-decoration: none;
  cursor: pointer;
}

.nav a:hover,
.nav button:hover {
  background: var(--navy-light);
  color: #ffffff;
}

.nav a[aria-current="page"] {
  background: #ffffff;
  color: var(--navy);
  font-weight: 600;
}

/* --- Content --- */

.content {
  display: grid;
  gap: 1.25rem;
  align-content: start;
  width: 100%;
  max-width: 74rem;
  padding: 2rem 2.25rem 3rem;
}

.page-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 1rem;
  min-height: 2.75rem;
}

.subheading {
  color: var(--muted);
}

.actions {
  display: flex;
  flex-wrap: wrap;
  gap: 0.625rem;
}

.two-columns {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 1.25rem;
  align-items: start;
}

/* --- Small-screen menu --- */

.topbar,
.menu-toggle {
  display: none;
}

@media (max-width: 900px) {
  .topbar {
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 0.75rem 1rem;
    background: var(--navy);
    color: #ffffff;
    font-size: 0.875rem;
  }

  .menu-button {
    display: flex;
    align-items: center;
    gap: 0.5rem;
    padding: 0.5rem 0.75rem;
    border: 1px solid #3a627d;
    border-radius: var(--radius-small);
    cursor: pointer;
  }

  /* The checkbox is invisible but can still be reached with the keyboard. */
  .menu-toggle {
    display: block;
    position: absolute;
    top: 1.25rem;
    right: 1.5rem;
    opacity: 0;
  }

  .menu-toggle:focus-visible ~ .topbar .menu-button {
    outline: 3px solid #4aa8d8;
    outline-offset: 2px;
  }

  .shell {
    display: block;
    min-height: 0;
  }

  .sidebar {
    position: static;
    display: none;
    gap: 0.75rem;
    height: auto;
    padding: 0.5rem 0.875rem 1rem;
  }

  .menu-toggle:checked ~ .shell .sidebar {
    display: flex;
  }

  .sidebar .brand {
    display: none;
  }

  .content {
    padding: 1.5rem 1rem 2.5rem;
  }

  .two-columns {
    grid-template-columns: minmax(0, 1fr);
  }
}
```

### `static/css/components.css`

Buttons, alerts, cards and tables.

```css
/* components.css: cards, buttons, alerts, tables and other shared pieces. */

/* --- Buttons --- */

.button {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  padding: 0.5625rem 1.125rem;
  border: 1px solid var(--accent);
  border-radius: var(--radius-small);
  background: var(--accent);
  color: #ffffff;
  font: inherit;
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
  white-space: nowrap;
  cursor: pointer;
}

.button:hover {
  border-color: var(--accent-dark);
  background: var(--accent-dark);
  color: #ffffff;
}

.button-secondary {
  border-color: #c3d0d8;
  background: var(--surface);
  color: var(--ink);
}

.button-secondary:hover {
  border-color: var(--accent);
  background: var(--surface);
  color: var(--accent-dark);
}

.button-danger {
  border-color: var(--danger);
  background: var(--danger);
}

.button-danger:hover {
  border-color: #a42a2a;
  background: #a42a2a;
}

.button-wide {
  width: 100%;
  padding-block: 0.6875rem;
}

/* --- Alerts --- */

.messages {
  display: grid;
  gap: 0.625rem;
}

.alert {
  padding: 0.75rem 1rem;
  border-radius: var(--radius-small);
  background: #dcebf4;
  font-size: 0.9375rem;
}

.alert-success {
  background: var(--ok-pale);
}

.alert-warning {
  background: var(--warning-pale);
}

.alert-error {
  background: var(--danger-pale);
}

/* --- Cards --- */

.card {
  min-width: 0;
  padding: 1.25rem 1.375rem 1.375rem;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--surface);
}

.card-form {
  display: grid;
  gap: 1.25rem;
  max-width: 32rem;
}

.card-narrow {
  max-width: 46rem;
}

.card-header {
  display: flex;
  flex-wrap: wrap;
  align-items: baseline;
  justify-content: space-between;
  gap: 0.25rem 1rem;
  margin-bottom: 1rem;
  font-size: 0.875rem;
}

.card-note {
  color: var(--muted);
}

.empty {
  color: var(--muted);
}

.empty + .button {
  margin-top: 1rem;
}

/* --- Summary cards --- */

.stats {
  display: grid;
  grid-template-columns: repeat(4, minmax(0, 1fr));
  gap: 1.25rem;
}

.stat {
  padding: 1.125rem 1.25rem;
  border: 1px solid var(--line);
  border-radius: var(--radius);
  background: var(--surface);
}

.stat h2 {
  color: var(--muted);
  font-size: 0.875rem;
  font-weight: 500;
}

.stat-value {
  margin: 0.25rem 0 0.125rem;
  font-size: 1.75rem;
  font-weight: 650;
  line-height: 1.25;
  letter-spacing: -0.015em;
  overflow-wrap: anywhere;
}

.stat-note {
  color: var(--muted);
  font-size: 0.8125rem;
}

.stat-empty {
  color: var(--muted);
  font-weight: 500;
}

.stat-main {
  border-color: var(--navy);
  background: var(--navy);
  color: #ffffff;
}

.stat-main h2,
.stat-main .stat-note {
  color: #c6d6e0;
}

/* Small coloured square that identifies income or expenses. */
.key {
  display: inline-block;
  width: 0.625rem;
  height: 0.625rem;
  border-radius: 3px;
}

.key-income {
  background: var(--income);
}

.key-expense {
  background: var(--expense);
}

/* --- Tables --- */

.table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.9375rem;
}

.table th,
.table td {
  padding: 0.6875rem 0.75rem;
  border-bottom: 1px solid var(--line);
  text-align: left;
  vertical-align: baseline;
}

.table th:first-child,
.table td:first-child {
  padding-left: 0;
}

.table th:last-child,
.table td:last-child {
  padding-right: 0;
}

.table tbody tr:last-child > * {
  border-bottom: 0;
}

.table thead th {
  color: var(--muted);
  font-size: 0.8125rem;
  font-weight: 500;
}

.table tbody th {
  font-weight: 400;
}

.table .number {
  font-variant-numeric: tabular-nums;
  text-align: right;
  white-space: nowrap;
}

.table td.number {
  font-weight: 600;
}

.table .description {
  color: var(--muted);
  overflow-wrap: anywhere;
}

.type {
  display: inline-flex;
  align-items: center;
  gap: 0.5rem;
}

.type::before {
  content: "";
  width: 0.625rem;
  height: 0.625rem;
  border-radius: 3px;
}

.type-income::before {
  background: var(--income);
}

.type-expense::before {
  background: var(--expense);
}

.row-actions {
  font-size: 0.875rem;
  text-align: right;
  white-space: nowrap;
}

.table td.row-actions {
  text-align: right;
}

.row-actions a + a {
  margin-left: 0.75rem;
}

/* --- Tabs, totals and page links above and below the transaction table --- */

.tabs {
  display: flex;
  flex-wrap: wrap;
  gap: 0.375rem;
}

.tabs a {
  padding: 0.4375rem 0.9375rem;
  border-radius: var(--radius-small);
  color: var(--muted);
  font-size: 0.9375rem;
  text-decoration: none;
}

.tabs a:hover {
  background: #e3eaee;
  color: var(--ink);
}

.tabs a[aria-current] {
  background: var(--navy);
  color: #ffffff;
  font-weight: 600;
}

.totals {
  display: flex;
  flex-wrap: wrap;
  gap: 0.25rem 1.75rem;
  margin: 1.25rem 0 0.5rem;
  color: var(--muted);
  font-size: 0.9375rem;
}

.totals strong {
  color: var(--ink);
}

.pagination {
  display: grid;
  grid-template-columns: 1fr auto 1fr;
  margin-top: 1rem;
  font-size: 0.9375rem;
}

.pagination > :last-child {
  text-align: right;
}

.month-nav {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.375rem 1.125rem;
  font-size: 0.9375rem;
}

.month-nav a {
  text-decoration: none;
}

/* --- Lists of details and categories --- */

.details {
  display: grid;
  gap: 0.75rem;
}

.details > div {
  display: grid;
  grid-template-columns: 11rem minmax(0, 1fr);
  gap: 1rem;
}

.details dt {
  color: var(--muted);
}

.details dd {
  font-weight: 500;
  overflow-wrap: anywhere;
}

.item-list li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto auto;
  gap: 1.25rem;
  align-items: baseline;
  padding: 0.6875rem 0;
  border-top: 1px solid var(--line);
}

.item-list li.empty {
  display: block;
}

.item-name {
  overflow-wrap: anywhere;
}

.item-note {
  color: var(--muted);
  font-size: 0.875rem;
}

/* --- Small screens --- */

@media (max-width: 1100px) {
  .stats {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .stats {
    gap: 0.75rem;
  }

  .stat {
    padding: 0.875rem 1rem;
  }

  .stat-value {
    font-size: 1.375rem;
  }

  .details > div {
    grid-template-columns: minmax(0, 1fr);
    gap: 0;
  }

  .item-list li {
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 0 1rem;
  }

  .item-list .row-actions {
    grid-row: 1 / span 2;
    grid-column: 2;
    align-self: center;
  }

  /* Each table row becomes a small block with its own labels. */
  .table-stack thead {
    display: none;
  }

  .table-stack tr {
    display: block;
    padding: 0.75rem 0;
    border-bottom: 1px solid var(--line);
  }

  .table-stack tbody tr:last-child {
    border-bottom: 0;
  }

  .table-stack td,
  .table-stack td.number {
    display: flex;
    justify-content: space-between;
    gap: 1.5rem;
    padding: 0.1875rem 0;
    border: 0;
    text-align: right;
  }

  .table-stack td[data-label]::before {
    content: attr(data-label);
    color: var(--muted);
    font-weight: 400;
  }

  .table-stack td.row-actions {
    justify-content: flex-end;
    gap: 0.25rem;
    padding-top: 0.5rem;
  }
}
```

### `static/css/forms.css`

Form fields and the filter bar.

```css
/* forms.css: labels, inputs and validation messages. */

.form {
  display: grid;
  gap: 1.125rem;
}

.form-two-columns {
  grid-template-columns: repeat(2, minmax(0, 1fr));
  align-items: start;
}

/* Everything that is not a field spans both columns. */
.form-two-columns > :not(.field) {
  grid-column: 1 / -1;
}

.field {
  display: grid;
  gap: 0.375rem;
  min-width: 0;
}

.field label {
  font-size: 0.9375rem;
  font-weight: 500;
}

.field input,
.field select {
  width: 100%;
  min-height: 2.75rem;
  padding: 0.5rem 0.75rem;
  border: 1px solid #a9bac5;
  border-radius: var(--radius-small);
  background: var(--surface);
  color: var(--ink);
  font: inherit;
}

.field input:hover,
.field select:hover {
  border-color: var(--accent);
}

.field-invalid input,
.field-invalid select {
  border-color: var(--danger);
}

.errorlist {
  color: #a82727;
  font-size: 0.875rem;
  font-weight: 500;
}

.alert .errorlist {
  color: inherit;
  font-size: inherit;
}

.help {
  color: var(--muted);
  font-size: 0.875rem;
}

.help ul {
  display: grid;
  gap: 0.125rem;
  padding-left: 1.125rem;
  list-style: disc;
}

.form-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 0.75rem;
}

/* --- Filter bar on the transactions page --- */

.filters {
  grid-template-columns: 12.5rem 13rem minmax(10rem, 1fr) auto;
  align-items: end;
  padding-bottom: 1.25rem;
  border-bottom: 1px solid var(--line);
}

.filters .button {
  min-height: 2.75rem;
}

@media (max-width: 1100px) {
  .filters {
    grid-template-columns: repeat(2, minmax(0, 1fr));
  }
}

@media (max-width: 640px) {
  .form-two-columns,
  .filters {
    grid-template-columns: minmax(0, 1fr);
  }
}
```

### `static/css/charts.css`

Progress bars and charts.

```css
/* charts.css: budget progress bars and bar charts drawn with HTML and CSS. */

/* --- Budget progress --- */

.budget-status {
  display: grid;
  gap: 0.4375rem;
}

.budget-status + .budget-status {
  margin-top: 1.125rem;
}

.budget-status-head,
.budget-status-foot {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 0.125rem 1rem;
}

.budget-status-foot {
  color: var(--muted);
  font-size: 0.875rem;
}

.budget-name {
  font-weight: 500;
}

.badge {
  display: inline-block;
  padding: 0.0625rem 0.5625rem;
  border-radius: 1rem;
  font-size: 0.8125rem;
  font-weight: 600;
}

.badge-ok {
  background: var(--ok-pale);
  color: #17613a;
}

.badge-warning {
  background: var(--warning-pale);
  color: #744d00;
}

.badge-over {
  background: var(--danger-pale);
  color: #982323;
}

.meter {
  height: 0.5rem;
  overflow: hidden;
  border-radius: 0.25rem;
}

.meter span {
  display: block;
  height: 100%;
  border-radius: 0.25rem;
}

.meter-ok {
  background: var(--ok-pale);
}

.meter-ok span {
  background: var(--ok);
}

.meter-warning {
  background: var(--warning-pale);
}

.meter-warning span {
  background: var(--warning);
}

.meter-over {
  background: var(--danger-pale);
}

.meter-over span {
  background: var(--danger);
}

.meter-note {
  margin-top: 0.4375rem;
  color: var(--muted);
  font-size: 0.875rem;
}

.budget-figures {
  display: flex;
  flex-wrap: wrap;
  gap: 1rem 3rem;
  margin-bottom: 1.25rem;
}

.budget-figures span {
  display: block;
  color: var(--muted);
  font-size: 0.875rem;
}

.budget-figures strong {
  font-size: 1.375rem;
  font-weight: 650;
}

.budget-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(20rem, 1fr));
  gap: 1.75rem 2.5rem;
}

.budget-grid .row-actions {
  display: block;
  margin-top: 0.25rem;
  text-align: left;
}

/* --- Horizontal bars --- */

.bar {
  display: block;
  height: 0.75rem;
  border-radius: 0 4px 4px 0;
}

.bar-income {
  background: var(--income);
}

.bar-expense {
  background: var(--expense);
}

.bar-list {
  display: grid;
  gap: 0.75rem;
}

.bar-list li {
  display: grid;
  grid-template-columns: minmax(0, 1fr) auto;
  gap: 0.25rem 1rem;
  font-size: 0.9375rem;
}

.bar-name {
  overflow-wrap: anywhere;
}

.bar-value {
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}

.bar-track {
  grid-row: 2;
  grid-column: 1 / -1;
}

/* --- Legend and vertical columns --- */

.legend {
  display: flex;
  gap: 1.125rem;
  color: var(--muted);
}

.columns {
  display: grid;
  grid-template-columns: auto minmax(0, 1fr);
  gap: 0.5rem 0.75rem;
  padding-top: 0.5rem;
}

.columns-axis {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  /* Half a line taller than the plot at each end, so labels line up with it. */
  height: 13.75rem;
  margin-block: -0.625rem;
  line-height: 1.25rem;
  color: var(--muted);
  font-size: 0.8125rem;
  font-variant-numeric: tabular-nums;
  text-align: right;
}

.columns-plot {
  display: flex;
  height: 12.5rem;
  border-bottom: 1px solid #a9bac5;
  /* Two thin lines: one at the top of the chart and one halfway. */
  background:
    linear-gradient(var(--line), var(--line)) 0 0 / 100% 1px no-repeat,
    linear-gradient(var(--line), var(--line)) 0 50% / 100% 1px no-repeat;
}

.column-group {
  position: relative;
  display: flex;
  flex: 1;
  align-items: flex-end;
  justify-content: center;
  gap: 2px;
}

.column-group:hover {
  background: rgb(15 47 69 / 5%);
}

.column {
  width: min(1.5rem, 32%);
  border-radius: 4px 4px 0 0;
}

.column-income {
  background: var(--income);
}

.column-expense {
  background: var(--expense);
}

.columns-labels {
  display: flex;
  grid-column: 2;
  color: var(--muted);
  font-size: 0.875rem;
  text-align: center;
}

.columns-labels span {
  flex: 1;
}

/* Exact numbers, shown when a month is hovered or focused. */
.column-tip {
  position: absolute;
  bottom: calc(100% - 3rem);
  left: 50%;
  z-index: 2;
  display: none;
  gap: 0.125rem;
  padding: 0.625rem 0.875rem;
  border-radius: var(--radius-small);
  background: var(--surface);
  box-shadow: 0 0 0 1px var(--line), 0 6px 20px rgb(15 47 69 / 18%);
  font-size: 0.875rem;
  white-space: nowrap;
  transform: translateX(-50%);
}

.column-group:hover .column-tip,
.column-group:focus .column-tip {
  display: grid;
}

.column-group:first-child .column-tip {
  left: 0;
  transform: none;
}

.column-group:last-child .column-tip {
  right: 0;
  left: auto;
  transform: none;
}

.table-view {
  margin-top: 1rem;
  font-size: 0.9375rem;
}

.table-view summary {
  color: var(--accent);
  cursor: pointer;
}

.table-view .table {
  margin-top: 0.5rem;
}
```

### How to test

Run `.venv\Scripts\python manage.py check`. The layout becomes visible with the login page in the next step.

## Step 4: Authentication and profile

You add registration, login, logout, the profile and password changes. Django provides the login, logout and password views, so you write only the registration and profile pages.

`RegisterForm` extends Django's `UserCreationForm`, which checks the password rules and stores the password as a hash.

### `accounts/forms.py`

Create this new file. `transaction.atomic` saves the user and the profile together, or not at all.

```python
from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import StudentProfile


def check_email_is_free(email, current_user=None):
    """Raise an error if another account already uses this email address."""
    matches = User.objects.filter(email__iexact=email)
    if current_user is not None:
        matches = matches.exclude(pk=current_user.pk)
    if matches.exists():
        raise forms.ValidationError("An account with this email already exists.")
    return email


class RegisterForm(UserCreationForm):
    """
    Creates the login account and fills in the student profile.

    UserCreationForm already checks that the username is unique, that both
    passwords match, and that the password is strong enough. It also hashes
    the password, so the plain text is never stored.
    """

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    student_id = forms.CharField(label="Student ID", max_length=30)
    university = forms.CharField(max_length=120)

    field_order = [
        "first_name",
        "last_name",
        "email",
        "student_id",
        "university",
        "username",
        "password1",
        "password2",
    ]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.pop("autofocus", None)
        self.fields["first_name"].widget.attrs.update(
            {"autofocus": True, "autocomplete": "given-name"}
        )
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["username"].help_text = "Letters, numbers and @ . + - _ only."

    def clean_email(self):
        return check_email_is_free(self.cleaned_data["email"])

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if StudentProfile.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError("This student ID is already registered.")
        return student_id

    @transaction.atomic
    def save(self, commit=True):
        # Saving the user also creates the profile (see accounts/signals.py).
        user = super().save()
        user.profile.student_id = self.cleaned_data["student_id"]
        user.profile.university = self.cleaned_data["university"]
        user.profile.save()
        return user


class ProfileForm(forms.ModelForm):
    """Edits the student profile together with the name and email on the User."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    field_order = [
        "first_name",
        "last_name",
        "email",
        "phone",
        "student_id",
        "university",
        "course",
    ]

    class Meta:
        model = StudentProfile
        fields = ["student_id", "university", "course", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def clean_email(self):
        return check_email_is_free(
            self.cleaned_data["email"], current_user=self.instance.user
        )

    @transaction.atomic
    def save(self, commit=True):
        user = self.instance.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        user.save()
        return super().save()
```

### `accounts/views.py`

`@login_required` sends visitors without a login to the login page.

```python
from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth.decorators import login_required
from django.shortcuts import redirect, render

from .forms import ProfileForm, RegisterForm


def register(request):
    if request.user.is_authenticated:
        return redirect("dashboard:home")

    form = RegisterForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        user = form.save()
        login(request, user)
        messages.success(
            request, "Your account is ready. Start by setting a monthly budget."
        )
        return redirect("dashboard:home")
    return render(request, "accounts/register.html", {"form": form})


@login_required
def profile(request):
    return render(request, "accounts/profile.html", {"profile": request.user.profile})


@login_required
def profile_edit(request):
    form = ProfileForm(request.POST or None, instance=request.user.profile)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Profile updated.")
        return redirect("accounts:profile")
    return render(request, "accounts/profile_form.html", {"form": form})
```

### `accounts/urls.py`

Replace the empty file from step 1.

```python
from django.contrib.auth import views as auth_views
from django.contrib.messages.views import SuccessMessageMixin
from django.urls import path, reverse_lazy

from . import views

app_name = "accounts"


class PasswordChangeView(SuccessMessageMixin, auth_views.PasswordChangeView):
    template_name = "accounts/password_form.html"
    success_url = reverse_lazy("accounts:profile")
    success_message = "Password changed."


urlpatterns = [
    path("register/", views.register, name="register"),
    path(
        "login/",
        auth_views.LoginView.as_view(
            template_name="accounts/login.html", redirect_authenticated_user=True
        ),
        name="login",
    ),
    path("logout/", auth_views.LogoutView.as_view(), name="logout"),
    path("profile/", views.profile, name="profile"),
    path("profile/edit/", views.profile_edit, name="profile_edit"),
    path("profile/password/", PasswordChangeView.as_view(), name="password_change"),
]
```

### `templates/accounts/login.html`

Login page.

```html
{% extends "base_auth.html" %}

{% block title %}Log in | Student Smart Budget Manager{% endblock %}

{% block content %}
<h1>Log in</h1>
<form method="post" class="form">
  {% csrf_token %}
  {% include "includes/form.html" %}
  <input type="hidden" name="next" value="{{ next }}">
  <button type="submit" class="button button-wide">Log in</button>
</form>
<p class="auth-switch">New here? <a href="{% url 'accounts:register' %}">Create an account</a></p>
{% endblock %}
```

### `templates/accounts/register.html`

Registration page.

```html
{% extends "base_auth.html" %}

{% block title %}Create an account | Student Smart Budget Manager{% endblock %}

{% block content %}
<h1>Create an account</h1>
<form method="post" class="form form-two-columns">
  {% csrf_token %}
  {% include "includes/form.html" %}
  <button type="submit" class="button button-wide">Create account</button>
</form>
<p class="auth-switch">Already registered? <a href="{% url 'accounts:login' %}">Log in</a></p>
{% endblock %}
```

### `templates/accounts/profile.html`

Shows the student's details.

```html
{% extends "base_app.html" %}

{% block title %}Profile | Student Smart Budget Manager{% endblock %}
{% block heading %}Profile{% endblock %}
{% block actions %}
<div class="actions">
  <a class="button button-secondary" href="{% url 'accounts:password_change' %}">Change password</a>
  <a class="button" href="{% url 'accounts:profile_edit' %}">Edit profile</a>
</div>
{% endblock %}

{% block content %}
<section class="card card-narrow">
  <dl class="details">
    <div><dt>Name</dt><dd>{{ user.get_full_name|default:"Not set" }}</dd></div>
    <div><dt>Username</dt><dd>{{ user.username }}</dd></div>
    <div><dt>Email</dt><dd>{{ user.email|default:"Not set" }}</dd></div>
    <div><dt>Phone</dt><dd>{{ profile.phone|default:"Not set" }}</dd></div>
    <div><dt>Student ID</dt><dd>{{ profile.student_id|default:"Not set" }}</dd></div>
    <div><dt>University</dt><dd>{{ profile.university|default:"Not set" }}</dd></div>
    <div><dt>Course or programme</dt><dd>{{ profile.course|default:"Not set" }}</dd></div>
    <div><dt>Member since</dt><dd>{{ user.date_joined|date:"j F Y" }}</dd></div>
  </dl>
</section>
{% endblock %}
```

### `templates/accounts/profile_form.html`

Edits the student's details.

```html
{% extends "base_app.html" %}

{% block title %}Edit profile | Student Smart Budget Manager{% endblock %}
{% block heading %}Edit profile{% endblock %}

{% block content %}
<section class="card card-narrow">
  <form method="post" class="form form-two-columns">
    {% csrf_token %}
    {% include "includes/form.html" %}
    <div class="form-actions">
      <button type="submit" class="button">Save changes</button>
      <a class="button button-secondary" href="{% url 'accounts:profile' %}">Cancel</a>
    </div>
  </form>
</section>
{% endblock %}
```

### `templates/accounts/password_form.html`

Changes the password.

```html
{% extends "base_app.html" %}

{% block title %}Change password | Student Smart Budget Manager{% endblock %}
{% block heading %}Change password{% endblock %}

{% block content %}
<section class="card card-form">
  <form method="post" class="form">
    {% csrf_token %}
    {% include "includes/form.html" %}
    <div class="form-actions">
      <button type="submit" class="button">Change password</button>
      <a class="button button-secondary" href="{% url 'accounts:profile' %}">Cancel</a>
    </div>
  </form>
</section>
{% endblock %}
```

### `static/css/auth.css`

Design of the login and registration pages.

```css
/* auth.css: login and registration pages. */

.auth {
  display: grid;
  grid-template-columns: minmax(18rem, 2fr) 3fr;
  min-height: 100vh;
}

.auth-side {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  gap: 2.5rem;
  padding: 2.5rem;
  background: var(--navy);
  color: #ffffff;
}

.auth-text {
  max-width: 24rem;
  color: #dbe6ed;
  font-size: 1.125rem;
}

/* Decorative columns in the income and expense colours. */
.auth-art {
  display: flex;
  align-items: flex-end;
  gap: 0.375rem;
  height: 14rem;
}

.auth-art span {
  flex: 1;
  max-width: 2.25rem;
  border-radius: 4px 4px 0 0;
  background: #4aa8d8;
}

.auth-art span:nth-child(even) {
  margin-right: 0.75rem;
  background: var(--expense);
}

.auth-art span:nth-child(1) { height: 62%; }
.auth-art span:nth-child(2) { height: 55%; }
.auth-art span:nth-child(3) { height: 74%; }
.auth-art span:nth-child(4) { height: 51%; }
.auth-art span:nth-child(5) { height: 80%; }
.auth-art span:nth-child(6) { height: 44%; }
.auth-art span:nth-child(7) { height: 100%; }
.auth-art span:nth-child(8) { height: 36%; }

.auth-main {
  display: grid;
  place-items: center;
  padding: 2.5rem 1.5rem;
  background: var(--surface);
}

.auth-form {
  display: grid;
  gap: 1.5rem;
  width: 100%;
  max-width: 25rem;
}

.auth-form:has(.form-two-columns) {
  max-width: 36rem;
}

.auth-switch {
  color: var(--muted);
}

@media (max-width: 760px) {
  .auth {
    grid-template-rows: auto 1fr;
    grid-template-columns: minmax(0, 1fr);
  }

  .auth-side {
    padding: 1rem 1.5rem;
  }

  .auth-art,
  .auth-text {
    display: none;
  }

  .auth-main {
    place-items: start center;
  }
}
```

### How to test

1. Open http://127.0.0.1:8000/accounts/register/ and try the password `12345678`. Expected: "This password is too common."
2. Register with a stronger password. Expected: you are logged in and see the dashboard.
3. Log out, then press the browser's Back button. Expected: the login page.
4. Log in with a wrong password. Expected: an error message.
5. Open Profile, edit your details and change your password.

## Step 5: Shared calculations

You write the functions that calculate totals, group records by category and compare spending with budgets. The dashboard, budget page and reports all use them, so the numbers always agree.

### `transactions/services.py`

Create this new file. It holds the month helpers and the totals.

```python
"""
Calculations shared by the dashboard, budgets and reports pages.

Keeping them in one place means every page shows the same numbers.
"""

from datetime import date, datetime
from decimal import Decimal
from itertools import chain

from django.db.models import Sum
from django.utils import timezone

ZERO = Decimal("0.00")


# --- Months -----------------------------------------------------------------
# A month is always represented by its first day, e.g. date(2026, 12, 1).


def current_month():
    return timezone.localdate().replace(day=1)


def shift_month(month, count):
    """Move forward (or backward, if count is negative) by whole months."""
    index = month.year * 12 + (month.month - 1) + count
    return date(index // 12, index % 12 + 1, 1)


def parse_month(text):
    """Turn "2026-12" into date(2026, 12, 1). Return None if it is not valid."""
    try:
        month = datetime.strptime(text or "", "%Y-%m").date()
    except ValueError:
        return None
    return month if 2000 <= month.year <= 2100 else None


def in_month(queryset, month):
    """Keep only the transactions dated within the given month."""
    return queryset.filter(date__year=month.year, date__month=month.month)


# --- Totals -----------------------------------------------------------------


def get_total(queryset):
    """Add up the amounts in a queryset of Income or Expense records."""
    total = queryset.aggregate(total=Sum("amount"))["total"] or ZERO
    return total.quantize(ZERO)


def summarise(queryset, field):
    """
    Group transactions by category, largest total first.

    field is "source" for Income and "category" for Expense. Each row has:
    - share: percentage of the overall total
    - bar:   bar length, as a percentage of the largest row
    """
    rows = list(
        queryset.values(f"{field}__name")
        .annotate(total=Sum("amount"))
        .order_by("-total")
    )
    if not rows:
        return []

    overall = sum(row["total"] for row in rows)
    largest = rows[0]["total"]
    return [
        {
            "name": row[f"{field}__name"],
            "total": row["total"],
            "share": round(row["total"] * 100 / overall),
            "bar": max(1, round(row["total"] * 100 / largest)),
        }
        for row in rows
    ]


def merge_transactions(incomes, expenses):
    """Combine income and expenses into one list, newest first."""
    return sorted(
        chain(incomes, expenses),
        key=lambda item: (item.date, item.created_at),
        reverse=True,
    )
```

### `transactions/templatetags/money.py`

Create this new file. It lets templates write `{{ amount|money }}` to show `$1,234.50`.

```python
from decimal import Decimal

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def money(value):
    """Format an amount for display: 1234.5 becomes $1,234.50."""
    amount = Decimal(value).quantize(Decimal("0.01"))
    sign = "-" if amount < 0 else ""
    return f"{sign}{settings.CURRENCY_SYMBOL}{abs(amount):,.2f}"


@register.filter
def money_short(value):
    """Format a round amount without cents, for chart axes: $1,200."""
    return f"{settings.CURRENCY_SYMBOL}{Decimal(value):,.0f}"
```

### `budgets/services.py`

Create this new file. `BudgetStatus` decides whether a budget is on track, near its limit or over it.

```python
"""Works out how much of each budget has been spent and when to warn."""

from dataclasses import dataclass
from decimal import Decimal

from django.conf import settings
from django.db.models import Sum

from transactions.services import ZERO, in_month
from transactions.templatetags.money import money

from .models import Budget


@dataclass
class BudgetStatus:
    """A budget together with the amount spent against it."""

    budget: Budget
    spent: Decimal

    @property
    def remaining(self):
        return self.budget.amount - self.spent

    @property
    def overspent(self):
        return max(-self.remaining, ZERO)

    @property
    def percent(self):
        """Percentage spent, rounded down so 99.9% is never shown as 100%."""
        return int(self.spent * 100 / self.budget.amount)

    @property
    def bar(self):
        """Width of the progress bar, which cannot be longer than its track."""
        return min(self.percent, 100)

    @property
    def level(self):
        if self.spent > self.budget.amount:
            return "over"
        limit = self.budget.amount * settings.BUDGET_WARNING_PERCENT / 100
        return "warning" if self.spent >= limit else "ok"

    @property
    def label(self):
        if self.level == "over":
            return "Over budget"
        if self.remaining == 0:
            return "Limit reached"
        return "Near limit" if self.level == "warning" else "On track"

    @property
    def warning(self):
        """A warning sentence, or an empty string if spending is on track."""
        if self.level == "ok":
            return ""
        category = self.budget.category
        name = f"{category.name} budget" if category else "monthly budget"
        name = f"{name} for {self.budget.month:%B %Y}"
        if self.level == "over":
            return f"You are {money(self.overspent)} over your {name}."
        if self.remaining == 0:
            return f"You have used all of your {name}."
        return (
            f"You have used {self.percent}% of your {name}. "
            f"{money(self.remaining)} is left."
        )


def get_budget_statuses(user, month):
    """
    Return (overall, categories) for one month.

    overall is the status of the monthly budget, or None if it is not set.
    categories is a list with the status of each category budget.
    """
    rows = (
        in_month(user.expenses.all(), month)
        .order_by()
        .values("category")
        .annotate(total=Sum("amount"))
    )
    spent_by_category = {row["category"]: row["total"] for row in rows}
    total_spent = sum(spent_by_category.values(), ZERO)

    overall = None
    categories = []
    for budget in user.budgets.filter(month=month).select_related("category"):
        if budget.category_id is None:
            overall = BudgetStatus(budget, total_spent)
        else:
            spent = spent_by_category.get(budget.category_id, ZERO)
            categories.append(BudgetStatus(budget, spent))
    return overall, categories


def get_warnings(overall, categories):
    """The budgets that are near or over their limit, monthly budget first."""
    statuses = [overall, *categories] if overall else categories
    return [status for status in statuses if status.warning]


def expense_warnings(expense):
    """Warnings for the budgets that this expense counts towards."""
    overall, categories = get_budget_statuses(
        expense.user, expense.date.replace(day=1)
    )
    affected = [s for s in categories if s.budget.category_id == expense.category_id]
    return [status.warning for status in get_warnings(overall, affected)]
```

### How to test

Run `.venv\Scripts\python manage.py check`. The automated tests in step 10 check these calculations, including the limits at exactly 80% and 100%.

## Step 6: Dashboard

You build the first page a student sees. The view collects the numbers from step 5, and the template arranges them in cards. The three totals cover all time. The remaining budget and the summaries cover the current month.

### `dashboard/views.py`

Every query starts from `request.user`, so only the student's own records are read.

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from budgets.services import get_budget_statuses, get_warnings
from transactions.services import (
    current_month,
    get_total,
    in_month,
    merge_transactions,
    summarise,
)

RECENT_COUNT = 6


@login_required
def home(request):
    incomes = request.user.incomes.select_related("source")
    expenses = request.user.expenses.select_related("category")

    # Summary cards: the first three cover all time.
    total_income = get_total(incomes)
    total_expenses = get_total(expenses)

    # Everything else on the page covers the current month.
    month = current_month()
    month_incomes = in_month(incomes, month)
    month_expenses = in_month(expenses, month)
    overall, categories = get_budget_statuses(request.user, month)

    most_used_first = sorted(categories, key=lambda s: s.percent, reverse=True)

    return render(
        request,
        "dashboard/home.html",
        {
            "month": month,
            "balance": total_income - total_expenses,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "month_income": get_total(month_incomes),
            "month_expenses": get_total(month_expenses),
            "overall": overall,
            "category_budgets": most_used_first[:4],
            "warnings": get_warnings(overall, categories),
            "expense_summary": summarise(month_expenses, "category")[:6],
            "income_summary": summarise(month_incomes, "source")[:6],
            # The newest six of each kind always contain the newest six overall.
            "recent": merge_transactions(
                incomes[:RECENT_COUNT], expenses[:RECENT_COUNT]
            )[:RECENT_COUNT],
        },
    )
```

### `dashboard/urls.py`

Replace the empty file from step 1.

```python
from django.urls import path

from . import views

app_name = "dashboard"

urlpatterns = [
    path("", views.home, name="home"),
]
```

### `templates/dashboard/home.html`

The dashboard page.

```html
{% extends "base_app.html" %}
{% load static money %}

{% block title %}Dashboard | Student Smart Budget Manager{% endblock %}
{% block styles %}
<link rel="stylesheet" href="{% static 'css/charts.css' %}">
<link rel="stylesheet" href="{% static 'css/dashboard.css' %}">
{% endblock %}

{% block heading %}Hello, {{ user.first_name|default:user.username }}{% endblock %}
{% block subheading %}<p class="subheading">Your finances for {{ month|date:"F Y" }}</p>{% endblock %}

{% block content %}
{% include "includes/budget_warnings.html" %}

<section class="stats" aria-label="Summary">
  <div class="stat stat-main">
    <h2>Total Balance</h2>
    <p class="stat-value">{{ balance|money }}</p>
    <p class="stat-note">All income minus all expenses</p>
  </div>
  <div class="stat">
    <h2><span class="key key-income"></span> Total Income</h2>
    <p class="stat-value">{{ total_income|money }}</p>
    <p class="stat-note">{{ month_income|money }} this month</p>
  </div>
  <div class="stat">
    <h2><span class="key key-expense"></span> Total Expenses</h2>
    <p class="stat-value">{{ total_expenses|money }}</p>
    <p class="stat-note">{{ month_expenses|money }} this month</p>
  </div>
  <div class="stat">
    <h2>Remaining Budget</h2>
    {% if overall %}
    <p class="stat-value">{{ overall.remaining|money }}</p>
    <p class="stat-note">of {{ overall.budget.amount|money }} for {{ month|date:"F" }}</p>
    {% else %}
    <p class="stat-value stat-empty">Not set</p>
    <p class="stat-note"><a href="{% url 'budgets:monthly_add' %}">Set a budget for {{ month|date:"F" }}</a></p>
    {% endif %}
  </div>
</section>

<div class="dashboard-grid">
  <section class="card area-budget">
    <div class="card-header">
      <h2>Monthly Budget Overview</h2>
      <a href="{% url 'budgets:list' %}">View budgets</a>
    </div>
    {% if overall or category_budgets %}
      {% if overall %}{% include "includes/budget_status.html" with status=overall %}{% endif %}
      {% for status in category_budgets %}{% include "includes/budget_status.html" %}{% endfor %}
    {% else %}
    <p class="empty">You have no budget for {{ month|date:"F" }} yet. <a href="{% url 'budgets:monthly_add' %}">Set a monthly budget</a> to see how much you can still spend.</p>
    {% endif %}
  </section>

  <section class="card area-actions">
    <div class="card-header"><h2>Quick Actions</h2></div>
    <div class="quick-actions">
      <a href="{% url 'transactions:expense_add' %}">{% include "includes/icon.html" with name="expense" %} Add expense</a>
      <a href="{% url 'transactions:income_add' %}">{% include "includes/icon.html" with name="income" %} Add income</a>
      <a href="{% url 'budgets:list' %}">{% include "includes/icon.html" with name="budget" %} Manage budget</a>
      <a href="{% url 'reports:monthly' %}">{% include "includes/icon.html" with name="report" %} View report</a>
    </div>
  </section>

  <section class="card area-expenses">
    <div class="card-header">
      <h2>Expense Summary</h2>
      <span class="card-note">{{ month|date:"F Y" }}</span>
    </div>
    {% if expense_summary %}
    {% include "includes/bar_list.html" with rows=expense_summary tone="expense" %}
    {% else %}
    <p class="empty">No expenses this month.</p>
    {% endif %}
  </section>

  <section class="card area-income">
    <div class="card-header">
      <h2>Income Summary</h2>
      <span class="card-note">{{ month|date:"F Y" }}</span>
    </div>
    {% if income_summary %}
    {% include "includes/bar_list.html" with rows=income_summary tone="income" %}
    {% else %}
    <p class="empty">No income this month.</p>
    {% endif %}
  </section>

  <section class="card area-recent">
    <div class="card-header">
      <h2>Recent Transactions</h2>
      <a href="{% url 'transactions:list' %}">View all</a>
    </div>
    {% if recent %}
    {% include "includes/transaction_table.html" with items=recent %}
    {% else %}
    <p class="empty">Nothing recorded yet. <a href="{% url 'transactions:income_add' %}">Add your first income</a> or <a href="{% url 'transactions:expense_add' %}">add an expense</a>.</p>
    {% endif %}
  </section>
</div>
{% endblock %}
```

### `static/css/dashboard.css`

Arranges the cards in a grid, and in one column on small screens.

```css
/* dashboard.css: arrangement of the dashboard cards. */

.dashboard-grid {
  display: grid;
  grid-template-areas:
    "budget budget budget actions actions actions"
    "budget budget budget expenses expenses expenses"
    "recent recent recent recent income income";
  grid-template-rows: auto 1fr auto;
  grid-template-columns: repeat(6, minmax(0, 1fr));
  gap: 1.25rem;
}

.area-budget { grid-area: budget; }
.area-actions { grid-area: actions; }
.area-expenses { grid-area: expenses; }
.area-income { grid-area: income; }
.area-recent { grid-area: recent; }

.quick-actions {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 0.625rem;
}

.quick-actions a {
  display: flex;
  align-items: center;
  gap: 0.625rem;
  padding: 0.6875rem 0.875rem;
  border-radius: var(--radius-small);
  background: #e6eff4;
  color: var(--navy);
  font-size: 0.9375rem;
  font-weight: 600;
  text-decoration: none;
}

.quick-actions a:hover {
  background: #d5e4ed;
}

@media (max-width: 1100px) {
  .dashboard-grid {
    grid-template-areas: "actions" "budget" "expenses" "income" "recent";
    grid-template-rows: none;
    grid-template-columns: minmax(0, 1fr);
  }
}
```

### How to test

1. Log in with a new account. Expected: totals of $0.00 and links to get started.
2. Add some income and an expense. Expected: the balance equals the income minus the expenses.
3. Make the browser window narrow. Expected: the cards stack and a Menu button appears.

## Step 7: Income, expenses and categories

You add the pages for recording money. Income and expenses work the same way:

- One page adds a record, one edits it and one asks for confirmation before deleting it.
- The history page shows both kinds, with tabs and filters.
- `get_object_or_404(Income, pk=pk, user=request.user)` finds a record only if it belongs to the logged-in student.

### `transactions/forms.py`

Create this new file. The forms offer only the student's own categories, and take the owner from the login instead of the page.

```python
from django import forms
from django.utils import timezone

from .models import Category, Expense, Income


class MonthField(forms.DateField):
    """A month picker. The value is the first day of the chosen month."""

    widget = forms.DateInput(
        format="%Y-%m", attrs={"type": "month", "placeholder": "YYYY-MM"}
    )
    input_formats = ["%Y-%m"]
    default_error_messages = {"invalid": "Enter the month as YYYY-MM."}

    def clean(self, value):
        month = super().clean(value)
        if month and not 2000 <= month.year <= 2100:
            raise forms.ValidationError("Choose a year between 2000 and 2100.")
        return month


class TransactionForm(forms.ModelForm):
    """Shared behaviour of the income and expense forms."""

    category_field = None  # set by each child form
    category_kind = None

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # The owner always comes from the logged-in user, never from the form.
        self.instance.user = user

        # Offer only this student's own categories. Django also rejects any
        # other category ID that is sent by editing the page.
        field = self.fields[self.category_field]
        field.queryset = user.categories.filter(kind=self.category_kind)
        field.empty_label = "Choose one"

        self.fields["amount"].widget.attrs.update({"min": "0.01", "autofocus": True})
        self.fields["date"].widget.attrs["max"] = timezone.localdate().isoformat()


class IncomeForm(TransactionForm):
    category_field = "source"
    category_kind = Category.Kind.INCOME

    class Meta:
        model = Income
        fields = ["amount", "source", "date", "description"]
        labels = {"source": "Income source", "description": "Description (optional)"}
        widgets = {"date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


class ExpenseForm(TransactionForm):
    category_field = "category"
    category_kind = Category.Kind.EXPENSE

    class Meta:
        model = Expense
        fields = ["amount", "category", "date", "description"]
        labels = {"description": "Description (optional)"}
        widgets = {"date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["kind", "name"]
        labels = {"kind": "Type"}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user
        self.fields["name"].widget.attrs["autofocus"] = True
        # The type cannot change later: existing records depend on it.
        if self.instance.pk:
            del self.fields["kind"]

    def clean(self):
        data = super().clean()
        kind = data.get("kind") or self.instance.kind
        name = data.get("name")
        if kind and name:
            same_name = Category.objects.filter(
                user=self.instance.user, kind=kind, name__iexact=name
            ).exclude(pk=self.instance.pk)
            if same_name.exists():
                self.add_error("name", "You already have a category with this name.")
        return data


class TransactionFilterForm(forms.Form):
    """The search bar above the transaction list."""

    TYPES = [("", "All"), ("income", "Income"), ("expense", "Expenses")]

    type = forms.ChoiceField(choices=TYPES, required=False, widget=forms.HiddenInput)
    month = MonthField(required=False)
    category = forms.ChoiceField(required=False)
    search = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"type": "search", "placeholder": "Description or category"}
        ),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.categories = {str(c.pk): c for c in user.categories.all()}
        groups = {Category.Kind.INCOME: [], Category.Kind.EXPENSE: []}
        for pk, category in self.categories.items():
            groups[category.kind].append((pk, category.name))
        self.fields["category"].choices = [
            ("", "All categories"),
            ("Income sources", groups[Category.Kind.INCOME]),
            ("Expense categories", groups[Category.Kind.EXPENSE]),
        ]

    def clean_category(self):
        """Replace the chosen ID with the Category itself."""
        return self.categories.get(self.cleaned_data["category"])
```

### `transactions/views.py`

All pages for income, expenses and categories.

```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from budgets.services import expense_warnings

from .forms import CategoryForm, ExpenseForm, IncomeForm, TransactionFilterForm
from .models import Category, Expense, Income
from .services import get_total, in_month, merge_transactions

# Security note: every lookup below includes user=request.user. If a student
# types the address of another student's record, the result is "404 Not found".


# --- Transaction history ----------------------------------------------------


@login_required
def transaction_list(request):
    form = TransactionFilterForm(request.GET, user=request.user)
    form.is_valid()
    filters = form.cleaned_data  # holds only the values that passed validation

    incomes = request.user.incomes.select_related("source")
    expenses = request.user.expenses.select_related("category")

    if filters.get("type") == "income":
        expenses = expenses.none()
    elif filters.get("type") == "expense":
        incomes = incomes.none()

    if filters.get("month"):
        incomes = in_month(incomes, filters["month"])
        expenses = in_month(expenses, filters["month"])

    if filters.get("category"):
        incomes = incomes.filter(source=filters["category"])
        expenses = expenses.filter(category=filters["category"])

    if filters.get("search"):
        text = filters["search"]
        incomes = incomes.filter(
            Q(description__icontains=text) | Q(source__name__icontains=text)
        )
        expenses = expenses.filter(
            Q(description__icontains=text) | Q(category__name__icontains=text)
        )

    total_income = get_total(incomes)
    total_expenses = get_total(expenses)
    paginator = Paginator(merge_transactions(incomes, expenses), 15)

    return render(
        request,
        "transactions/transaction_list.html",
        {
            "form": form,
            "active_type": filters.get("type", ""),
            "is_filtered": any(
                filters.get(name) for name in ["month", "category", "search"]
            ),
            "page": paginator.get_page(request.GET.get("page")),
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net": total_income - total_expenses,
        },
    )


# --- Income -----------------------------------------------------------------


@login_required
def income_add(request):
    form = IncomeForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Income added.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Add income", "button": "Add income"},
    )


@login_required
def income_edit(request, pk):
    income = get_object_or_404(Income, pk=pk, user=request.user)
    form = IncomeForm(request.POST or None, instance=income, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Income updated.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Edit income", "button": "Save changes"},
    )


@login_required
def income_delete(request, pk):
    income = get_object_or_404(Income, pk=pk, user=request.user)
    if request.method == "POST":
        income.delete()
        messages.success(request, "Income deleted.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"item": income, "title": "Delete income"},
    )


# --- Expenses ---------------------------------------------------------------


def show_budget_warnings(request, expense):
    """After saving an expense, warn if a budget is nearly or fully spent."""
    for warning in expense_warnings(expense):
        messages.warning(request, warning)


@login_required
def expense_add(request):
    form = ExpenseForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        expense = form.save()
        messages.success(request, "Expense added.")
        show_budget_warnings(request, expense)
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Add expense", "button": "Add expense"},
    )


@login_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    form = ExpenseForm(request.POST or None, instance=expense, user=request.user)
    if request.method == "POST" and form.is_valid():
        expense = form.save()
        messages.success(request, "Expense updated.")
        show_budget_warnings(request, expense)
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Edit expense", "button": "Save changes"},
    )


@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"item": expense, "title": "Delete expense"},
    )


# --- Categories -------------------------------------------------------------


@login_required
def category_list(request):
    categories = request.user.categories.annotate(
        income_count=Count("incomes", distinct=True),
        expense_count=Count("expenses", distinct=True),
    ).order_by("name")
    return render(
        request,
        "transactions/category_list.html",
        {
            "expense_categories": categories.filter(kind=Category.Kind.EXPENSE),
            "income_sources": categories.filter(kind=Category.Kind.INCOME),
        },
    )


@login_required
def category_add(request):
    form = CategoryForm(
        request.POST or None,
        user=request.user,
        initial={"kind": request.GET.get("kind", Category.Kind.EXPENSE)},
    )
    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"{category.name} added.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_form.html",
        {"form": form, "title": "Add category", "button": "Add category"},
    )


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    form = CategoryForm(request.POST or None, instance=category, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category renamed.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_form.html",
        {"form": form, "title": "Rename category", "button": "Save changes"},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if category.incomes.exists() or category.expenses.exists():
        messages.error(
            request,
            f"{category.name} is used by your transactions, so it cannot be "
            "deleted. Move those transactions to another category first.",
        )
        return redirect("transactions:category_list")

    if request.method == "POST":
        category.delete()
        messages.success(request, f"{category.name} deleted.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_confirm_delete.html",
        {"category": category, "budget_count": category.budgets.count()},
    )
```

### `transactions/urls.py`

Replace the empty file from step 1.

```python
from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("", views.transaction_list, name="list"),
    # Income
    path("income/add/", views.income_add, name="income_add"),
    path("income/<int:pk>/edit/", views.income_edit, name="income_edit"),
    path("income/<int:pk>/delete/", views.income_delete, name="income_delete"),
    # Expenses
    path("expense/add/", views.expense_add, name="expense_add"),
    path("expense/<int:pk>/edit/", views.expense_edit, name="expense_edit"),
    path("expense/<int:pk>/delete/", views.expense_delete, name="expense_delete"),
    # Categories
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_add, name="category_add"),
    path("categories/<int:pk>/edit/", views.category_edit, name="category_edit"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
]
```

### `templates/transactions/transaction_list.html`

History with tabs, filters and page links.

```html
{% extends "base_app.html" %}
{% load money %}

{% block title %}My transactions | Student Smart Budget Manager{% endblock %}
{% block heading %}My transactions{% endblock %}
{% block actions %}
<div class="actions">
  <a class="button button-secondary" href="{% url 'transactions:income_add' %}">Add income</a>
  <a class="button" href="{% url 'transactions:expense_add' %}">Add expense</a>
</div>
{% endblock %}

{% block content %}
<nav class="tabs" aria-label="Transaction type">
  <a href="{% querystring type=None category=None page=None %}" {% if not active_type %}aria-current="true"{% endif %}>All</a>
  <a href="{% querystring type='income' category=None page=None %}" {% if active_type == "income" %}aria-current="true"{% endif %}>Income history</a>
  <a href="{% querystring type='expense' category=None page=None %}" {% if active_type == "expense" %}aria-current="true"{% endif %}>Expense history</a>
</nav>

<section class="card">
  <form method="get" class="form filters">
    {% include "includes/form.html" %}
    <div class="form-actions">
      <button type="submit" class="button button-secondary">Filter</button>
      {% if is_filtered %}<a href="{% url 'transactions:list' %}{% if active_type %}?type={{ active_type }}{% endif %}">Clear</a>{% endif %}
    </div>
  </form>

  {% if page.object_list %}
  <p class="totals">
    <span><strong>{{ page.paginator.count }}</strong> transaction{{ page.paginator.count|pluralize }}</span>
    {% if active_type != "expense" %}<span>Income <strong>{{ total_income|money }}</strong></span>{% endif %}
    {% if active_type != "income" %}<span>Expenses <strong>{{ total_expenses|money }}</strong></span>{% endif %}
    {% if not active_type %}<span>Difference <strong>{{ net|money }}</strong></span>{% endif %}
  </p>
  {% include "includes/transaction_table.html" with items=page.object_list show_actions=True %}

  {% if page.has_other_pages %}
  <nav class="pagination" aria-label="Pages">
    {% if page.has_previous %}<a href="{% querystring page=page.previous_page_number %}">Newer</a>{% else %}<span></span>{% endif %}
    <span>Page {{ page.number }} of {{ page.paginator.num_pages }}</span>
    {% if page.has_next %}<a href="{% querystring page=page.next_page_number %}">Older</a>{% else %}<span></span>{% endif %}
  </nav>
  {% endif %}

  {% elif is_filtered %}
  <p class="empty">No transactions match these filters.</p>
  {% else %}
  <p class="empty">Nothing recorded here yet. Use the buttons above to add income or an expense.</p>
  {% endif %}
</section>
{% endblock %}
```

### `templates/transactions/transaction_form.html`

Used to add and edit both income and expenses.

```html
{% extends "base_app.html" %}

{% block title %}{{ title }} | Student Smart Budget Manager{% endblock %}
{% block heading %}{{ title }}{% endblock %}

{% block content %}
<section class="card card-form">
  <form method="post" class="form">
    {% csrf_token %}
    {% include "includes/form.html" %}
    <p class="help">Need a different option? <a href="{% url 'transactions:category_list' %}">Manage categories</a></p>
    <div class="form-actions">
      <button type="submit" class="button">{{ button }}</button>
      <a class="button button-secondary" href="{% url 'transactions:list' %}">Cancel</a>
    </div>
  </form>
</section>
{% endblock %}
```

### `templates/transactions/transaction_confirm_delete.html`

Asks before deleting.

```html
{% extends "base_app.html" %}
{% load money %}

{% block title %}{{ title }} | Student Smart Budget Manager{% endblock %}
{% block heading %}{{ title }}{% endblock %}

{% block content %}
<section class="card card-form">
  <p>This record will be deleted permanently, and your totals will change.</p>
  <dl class="details">
    <div><dt>Amount</dt><dd>{{ item.amount|money }}</dd></div>
    <div><dt>Category</dt><dd>{{ item.category_name }}</dd></div>
    <div><dt>Date</dt><dd>{{ item.date|date:"j F Y" }}</dd></div>
    {% if item.description %}<div><dt>Description</dt><dd>{{ item.description }}</dd></div>{% endif %}
  </dl>
  <form method="post" class="form-actions">
    {% csrf_token %}
    <button type="submit" class="button button-danger">{{ title }}</button>
    <a class="button button-secondary" href="{% url 'transactions:list' %}">Cancel</a>
  </form>
</section>
{% endblock %}
```

### `templates/transactions/category_list.html`

Expense categories and income sources.

```html
{% extends "base_app.html" %}

{% block title %}Categories | Student Smart Budget Manager{% endblock %}
{% block heading %}Categories{% endblock %}
{% block subheading %}<p class="subheading">Used to group your income and expenses</p>{% endblock %}

{% block content %}
<div class="two-columns">
  <section class="card">
    <div class="card-header">
      <h2><span class="key key-expense"></span> Expense categories</h2>
      <a href="{% url 'transactions:category_add' %}?kind=expense">Add</a>
    </div>
    <ul class="item-list">
      {% for category in expense_categories %}
      <li>
        <span class="item-name">{{ category.name }}</span>
        <span class="item-note">{{ category.expense_count }} expense{{ category.expense_count|pluralize }}</span>
        <span class="row-actions">
          <a href="{% url 'transactions:category_edit' category.pk %}">Rename</a>
          <a href="{% url 'transactions:category_delete' category.pk %}">Delete</a>
        </span>
      </li>
      {% empty %}
      <li class="empty">No expense categories. Add one before recording an expense.</li>
      {% endfor %}
    </ul>
  </section>

  <section class="card">
    <div class="card-header">
      <h2><span class="key key-income"></span> Income sources</h2>
      <a href="{% url 'transactions:category_add' %}?kind=income">Add</a>
    </div>
    <ul class="item-list">
      {% for category in income_sources %}
      <li>
        <span class="item-name">{{ category.name }}</span>
        <span class="item-note">{{ category.income_count }} record{{ category.income_count|pluralize }}</span>
        <span class="row-actions">
          <a href="{% url 'transactions:category_edit' category.pk %}">Rename</a>
          <a href="{% url 'transactions:category_delete' category.pk %}">Delete</a>
        </span>
      </li>
      {% empty %}
      <li class="empty">No income sources. Add one before recording income.</li>
      {% endfor %}
    </ul>
  </section>
</div>
{% endblock %}
```

### `templates/transactions/category_form.html`

Adds or renames a category.

```html
{% extends "base_app.html" %}

{% block title %}{{ title }} | Student Smart Budget Manager{% endblock %}
{% block heading %}{{ title }}{% endblock %}

{% block content %}
<section class="card card-form">
  <form method="post" class="form">
    {% csrf_token %}
    {% include "includes/form.html" %}
    <div class="form-actions">
      <button type="submit" class="button">{{ button }}</button>
      <a class="button button-secondary" href="{% url 'transactions:category_list' %}">Cancel</a>
    </div>
  </form>
</section>
{% endblock %}
```

### `templates/transactions/category_confirm_delete.html`

Asks before deleting a category.

```html
{% extends "base_app.html" %}

{% block title %}Delete category | Student Smart Budget Manager{% endblock %}
{% block heading %}Delete category{% endblock %}

{% block content %}
<section class="card card-form">
  <p><strong>{{ category.name }}</strong> will be deleted permanently.
  {% if budget_count %}{{ budget_count }} budget{{ budget_count|pluralize }} set for this category will be deleted too.{% endif %}</p>
  <form method="post" class="form-actions">
    {% csrf_token %}
    <button type="submit" class="button button-danger">Delete category</button>
    <a class="button button-secondary" href="{% url 'transactions:category_list' %}">Cancel</a>
  </form>
</section>
{% endblock %}
```

### How to test

1. Add income of 500 from Scholarship and an expense of 20 for Food. Expected: both appear in My Transactions.
2. Edit the expense to 25, then delete it. Expected: a confirmation page appears before the deletion.
3. Enter 0 as an amount, or tomorrow as the date. Expected: the form is not accepted.
4. Use the Income history and Expense history tabs, then filter by month and category.
5. Test privacy: open the edit page of a record and copy its address. Log in as another student and open that address. Expected: "Page not found".
6. Try to delete a category that is in use. Expected: a message explains why it cannot be deleted.

## Step 8: Budgets

You let students set a limit for the whole month and for single categories. `CategoryBudgetForm` inherits from `MonthlyBudgetForm` and only adds the category.

### `budgets/forms.py`

Create this new file. It also refuses a second budget for the same month and category.

```python
from django import forms

from transactions.forms import MonthField
from transactions.models import Category

from .models import Budget


class MonthlyBudgetForm(forms.ModelForm):
    """Sets the limit for all spending in one month."""

    month = MonthField()

    class Meta:
        model = Budget
        fields = ["month", "amount"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user
        self.fields["amount"].widget.attrs["min"] = "0.01"

    def clean(self):
        data = super().clean()
        month = data.get("month")
        category = data.get("category")

        # The category form needs a category before duplicates can be checked.
        if not month or ("category" in self.fields and not category):
            return data

        duplicates = Budget.objects.filter(
            user=self.instance.user, month=month, category=category
        ).exclude(pk=self.instance.pk)
        if duplicates.exists():
            name = f"{category.name} budget" if category else "monthly budget"
            raise forms.ValidationError(
                f"You already have a {name} for {month:%B %Y}. Edit that one instead."
            )
        return data


class CategoryBudgetForm(MonthlyBudgetForm):
    """Sets the limit for one expense category in one month."""

    class Meta(MonthlyBudgetForm.Meta):
        fields = ["month", "category", "amount"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        field = self.fields["category"]
        field.queryset = user.categories.filter(kind=Category.Kind.EXPENSE)
        field.required = True
        field.empty_label = "Choose one"
```

### `budgets/views.py`

Budget page, and pages to add, edit and delete budgets.

```python
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from transactions.services import ZERO, current_month, parse_month, shift_month

from .forms import CategoryBudgetForm, MonthlyBudgetForm
from .models import Budget
from .services import get_budget_statuses, get_warnings


def month_url(month):
    """Address of the budget page for one month."""
    return f"{reverse('budgets:list')}?month={month:%Y-%m}"


@login_required
def budget_list(request):
    month = parse_month(request.GET.get("month")) or current_month()
    overall, categories = get_budget_statuses(request.user, month)

    # Point out category budgets that add up to more than the monthly budget.
    allocated = sum((s.budget.amount for s in categories), ZERO)
    over_allocated = ZERO
    if overall and allocated > overall.budget.amount:
        over_allocated = allocated - overall.budget.amount

    return render(
        request,
        "budgets/budget_list.html",
        {
            "month": month,
            "previous_month": shift_month(month, -1),
            "next_month": shift_month(month, 1),
            "overall": overall,
            "categories": categories,
            "warnings": get_warnings(overall, categories),
            "allocated": allocated,
            "over_allocated": over_allocated,
        },
    )


def add_budget(request, form_class, title):
    """Shared by the two "add" pages below."""
    month = parse_month(request.GET.get("month")) or current_month()
    form = form_class(
        request.POST or None, user=request.user, initial={"month": month}
    )
    if request.method == "POST" and form.is_valid():
        budget = form.save()
        messages.success(request, f"{budget.name} saved.")
        return redirect(month_url(budget.month))
    return render(
        request,
        "budgets/budget_form.html",
        {"form": form, "title": title, "button": "Save budget"},
    )


@login_required
def monthly_budget_add(request):
    return add_budget(request, MonthlyBudgetForm, "Set monthly budget")


@login_required
def category_budget_add(request):
    return add_budget(request, CategoryBudgetForm, "Add category budget")


@login_required
def budget_edit(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    form_class = CategoryBudgetForm if budget.category else MonthlyBudgetForm
    form = form_class(request.POST or None, instance=budget, user=request.user)
    if request.method == "POST" and form.is_valid():
        budget = form.save()
        messages.success(request, f"{budget.name} updated.")
        return redirect(month_url(budget.month))
    return render(
        request,
        "budgets/budget_form.html",
        {"form": form, "title": "Edit budget", "button": "Save changes"},
    )


@login_required
def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    if request.method == "POST":
        name, month = budget.name, budget.month
        budget.delete()
        messages.success(request, f"{name} deleted.")
        return redirect(month_url(month))
    return render(request, "budgets/budget_confirm_delete.html", {"budget": budget})
```

### `budgets/urls.py`

Replace the empty file from step 1.

```python
from django.urls import path

from . import views

app_name = "budgets"

urlpatterns = [
    path("", views.budget_list, name="list"),
    path("monthly/add/", views.monthly_budget_add, name="monthly_add"),
    path("category/add/", views.category_budget_add, name="category_add"),
    path("<int:pk>/edit/", views.budget_edit, name="edit"),
    path("<int:pk>/delete/", views.budget_delete, name="delete"),
]
```

### `templates/budgets/budget_list.html`

Budget page for one month.

```html
{% extends "base_app.html" %}
{% load static money %}

{% block title %}My budget | Student Smart Budget Manager{% endblock %}
{% block styles %}<link rel="stylesheet" href="{% static 'css/charts.css' %}">{% endblock %}
{% block heading %}My budget{% endblock %}
{% block actions %}
<nav class="month-nav" aria-label="Month">
  <a href="?month={{ previous_month|date:'Y-m' }}">‹ {{ previous_month|date:"M Y" }}</a>
  <strong>{{ month|date:"F Y" }}</strong>
  <a href="?month={{ next_month|date:'Y-m' }}">{{ next_month|date:"M Y" }} ›</a>
</nav>
{% endblock %}

{% block content %}
{% include "includes/budget_warnings.html" %}

<section class="card">
  <div class="card-header">
    <h2>Monthly budget {% if overall %}<span class="badge badge-{{ overall.level }}">{{ overall.label }}</span>{% endif %}</h2>
    {% if overall %}
    <span class="row-actions">
      <a href="{% url 'budgets:edit' overall.budget.pk %}">Edit</a>
      <a href="{% url 'budgets:delete' overall.budget.pk %}">Delete</a>
    </span>
    {% endif %}
  </div>
  {% if overall %}
  <div class="budget-figures">
    <div><span>Budget</span><strong>{{ overall.budget.amount|money }}</strong></div>
    <div><span>Spent</span><strong>{{ overall.spent|money }}</strong></div>
    <div><span>Remaining</span><strong>{{ overall.remaining|money }}</strong></div>
  </div>
  {% include "includes/meter.html" with status=overall %}
  <p class="meter-note">{{ overall.percent }}% of the budget is spent</p>
  {% else %}
  <p class="empty">No monthly budget for {{ month|date:"F Y" }}. Set one to limit your total spending.</p>
  <a class="button" href="{% url 'budgets:monthly_add' %}?month={{ month|date:'Y-m' }}">Set monthly budget</a>
  {% endif %}
</section>

<section class="card">
  <div class="card-header">
    <h2>Category budgets</h2>
    <a href="{% url 'budgets:category_add' %}?month={{ month|date:'Y-m' }}">Add category budget</a>
  </div>
  {% if over_allocated %}
  <p class="alert alert-info">Your category budgets add up to {{ allocated|money }}, which is {{ over_allocated|money }} more than your monthly budget.</p>
  {% endif %}
  {% if categories %}
  <div class="budget-grid">
    {% for status in categories %}
    <div>
      {% include "includes/budget_status.html" %}
      <span class="row-actions">
        <a href="{% url 'budgets:edit' status.budget.pk %}">Edit</a>
        <a href="{% url 'budgets:delete' status.budget.pk %}">Delete</a>
      </span>
    </div>
    {% endfor %}
  </div>
  {% else %}
  <p class="empty">No category budgets for {{ month|date:"F Y" }}. Add one to limit spending on something specific, such as food.</p>
  {% endif %}
</section>
{% endblock %}
```

### `templates/budgets/budget_form.html`

Adds or edits a budget.

```html
{% extends "base_app.html" %}

{% block title %}{{ title }} | Student Smart Budget Manager{% endblock %}
{% block heading %}{{ title }}{% endblock %}

{% block content %}
<section class="card card-form">
  <form method="post" class="form">
    {% csrf_token %}
    {% include "includes/form.html" %}
    <div class="form-actions">
      <button type="submit" class="button">{{ button }}</button>
      <a class="button button-secondary" href="{% url 'budgets:list' %}">Cancel</a>
    </div>
  </form>
</section>
{% endblock %}
```

### `templates/budgets/budget_confirm_delete.html`

Asks before deleting.

```html
{% extends "base_app.html" %}
{% load money %}

{% block title %}Delete budget | Student Smart Budget Manager{% endblock %}
{% block heading %}Delete budget{% endblock %}

{% block content %}
<section class="card card-form">
  <p>This budget will be deleted permanently. Your transactions stay as they are.</p>
  <dl class="details">
    <div><dt>Budget</dt><dd>{{ budget.name }}</dd></div>
    <div><dt>Month</dt><dd>{{ budget.month|date:"F Y" }}</dd></div>
    <div><dt>Amount</dt><dd>{{ budget.amount|money }}</dd></div>
  </dl>
  <form method="post" class="form-actions">
    {% csrf_token %}
    <button type="submit" class="button button-danger">Delete budget</button>
    <a class="button button-secondary" href="{% url 'budgets:list' %}?month={{ budget.month|date:'Y-m' }}">Cancel</a>
  </form>
</section>
{% endblock %}
```

### How to test

1. Set a category budget of 100 for Food.
2. Add a Food expense of 85. Expected: "You have used 85% of your Food budget".
3. Add another Food expense of 20. Expected: "You are $5.00 over your Food budget".
4. Set a second Food budget for the same month. Expected: a message says that one already exists.

## Step 9: Reports

You build a report for one month, with a chart that compares the last six months. The view prepares the column heights as percentages, and CSS draws them.

### `reports/services.py`

Create this new file. It prepares the six-month chart.

```python
"""Prepares the numbers behind the six-month chart on the reports page."""

from transactions.services import get_total, in_month, shift_month


def round_up(value):
    """
    Round up to a tidy number for the top of the chart: 1,340 becomes 2,000.

    Every result is a multiple of 10, so the halfway line is a whole number too.
    """
    size = 10
    while value > size * 10:
        size *= 10
    for step in [1, 2, 4, 6, 8, 10]:
        if value <= step * size:
            return step * size


def monthly_trend(user, last_month, count=6):
    """Income and expenses for several months, ending with last_month."""
    months = []
    for offset in range(count - 1, -1, -1):
        month = shift_month(last_month, -offset)
        income = get_total(in_month(user.incomes.all(), month))
        expenses = get_total(in_month(user.expenses.all(), month))
        months.append(
            {
                "month": month,
                "income": income,
                "expenses": expenses,
                "net": income - expenses,
            }
        )

    # Column heights are percentages of the top of the chart.
    top = round_up(max(max(m["income"], m["expenses"]) for m in months))
    for m in months:
        m["income_height"] = round(m["income"] * 100 / top, 1)
        m["expenses_height"] = round(m["expenses"] * 100 / top, 1)

    return {"months": months, "top": top, "middle": top // 2}
```

### `reports/views.py`

The report page.

```python
from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from budgets.services import get_budget_statuses
from transactions.services import (
    current_month,
    get_total,
    in_month,
    merge_transactions,
    parse_month,
    shift_month,
    summarise,
)

from .services import monthly_trend


@login_required
def monthly_report(request):
    this_month = current_month()
    month = parse_month(request.GET.get("month")) or this_month

    incomes = in_month(request.user.incomes.select_related("source"), month)
    expenses = in_month(request.user.expenses.select_related("category"), month)
    total_income = get_total(incomes)
    total_expenses = get_total(expenses)
    overall, _ = get_budget_statuses(request.user, month)

    return render(
        request,
        "reports/monthly_report.html",
        {
            "month": month,
            "previous_month": shift_month(month, -1),
            # Transactions cannot be in the future, so stop at this month.
            "next_month": shift_month(month, 1) if month < this_month else None,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "balance": total_income - total_expenses,
            "overall": overall,
            "expense_summary": summarise(expenses, "category"),
            "income_summary": summarise(incomes, "source"),
            "trend": monthly_trend(request.user, month),
            "transactions": merge_transactions(incomes, expenses),
        },
    )
```

### `reports/urls.py`

Replace the empty file from step 1.

```python
from django.urls import path

from . import views

app_name = "reports"

urlpatterns = [
    path("", views.monthly_report, name="monthly"),
]
```

### `templates/reports/monthly_report.html`

The report page. Point at a month in the chart to see its exact numbers.

```html
{% extends "base_app.html" %}
{% load static money %}

{% block title %}Report for {{ month|date:"F Y" }} | Student Smart Budget Manager{% endblock %}
{% block styles %}
<link rel="stylesheet" href="{% static 'css/charts.css' %}">
<link rel="stylesheet" href="{% static 'css/reports.css' %}">
{% endblock %}

{% block heading %}Report for {{ month|date:"F Y" }}{% endblock %}
{% block subheading %}<p class="subheading print-hint no-print">Press Ctrl + P to print this page or save it as a PDF</p>{% endblock %}
{% block actions %}
<nav class="month-nav no-print" aria-label="Month">
  <a href="?month={{ previous_month|date:'Y-m' }}">‹ {{ previous_month|date:"M Y" }}</a>
  <strong>{{ month|date:"F Y" }}</strong>
  {% if next_month %}<a href="?month={{ next_month|date:'Y-m' }}">{{ next_month|date:"M Y" }} ›</a>{% endif %}
</nav>
{% endblock %}

{% block content %}
<section class="stats" aria-label="Summary">
  <div class="stat">
    <h2><span class="key key-income"></span> Monthly income</h2>
    <p class="stat-value">{{ total_income|money }}</p>
  </div>
  <div class="stat">
    <h2><span class="key key-expense"></span> Monthly expenses</h2>
    <p class="stat-value">{{ total_expenses|money }}</p>
  </div>
  <div class="stat stat-main">
    <h2>Remaining balance</h2>
    <p class="stat-value">{{ balance|money }}</p>
    <p class="stat-note">Income minus expenses</p>
  </div>
  <div class="stat">
    <h2>Budget used</h2>
    {% if overall %}
    <p class="stat-value">{{ overall.percent }}%</p>
    <p class="stat-note">{{ overall.spent|money }} of {{ overall.budget.amount|money }}</p>
    {% else %}
    <p class="stat-value stat-empty">Not set</p>
    {% endif %}
  </div>
</section>

<section class="card">
  <div class="card-header">
    <h2>Income and expenses over six months</h2>
    <span class="legend"><span><span class="key key-income"></span> Income</span><span><span class="key key-expense"></span> Expenses</span></span>
  </div>
  <div class="columns">
    <div class="columns-axis" aria-hidden="true">
      <span>{{ trend.top|money_short }}</span><span>{{ trend.middle|money_short }}</span><span>{{ 0|money_short }}</span>
    </div>
    <div class="columns-plot">
      {% for m in trend.months %}
      <div class="column-group" role="img" tabindex="0" aria-label="{{ m.month|date:'F Y' }}: income {{ m.income|money }}, expenses {{ m.expenses|money }}">
        <span class="column column-income" style="height: {{ m.income_height }}%"></span>
        <span class="column column-expense" style="height: {{ m.expenses_height }}%"></span>
        <span class="column-tip" aria-hidden="true">
          <strong>{{ m.month|date:"F Y" }}</strong>
          <span><span class="key key-income"></span> Income <b>{{ m.income|money }}</b></span>
          <span><span class="key key-expense"></span> Expenses <b>{{ m.expenses|money }}</b></span>
        </span>
      </div>
      {% endfor %}
    </div>
    <div class="columns-labels" aria-hidden="true">
      {% for m in trend.months %}<span>{{ m.month|date:"M" }}</span>{% endfor %}
    </div>
  </div>
  <details class="table-view">
    <summary>Show these numbers as a table</summary>
    <table class="table">
      <thead><tr><th scope="col">Month</th><th scope="col" class="number">Income</th><th scope="col" class="number">Expenses</th><th scope="col" class="number">Balance</th></tr></thead>
      <tbody>
        {% for m in trend.months %}
        <tr><th scope="row">{{ m.month|date:"M Y" }}</th><td class="number">{{ m.income|money }}</td><td class="number">{{ m.expenses|money }}</td><td class="number">{{ m.net|money }}</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </details>
</section>

<div class="two-columns">
  <section class="card">
    <div class="card-header"><h2>Expenses by category</h2></div>
    {% include "reports/category_table.html" with rows=expense_summary tone="expense" total=total_expenses empty="No expenses this month." heading="Category" %}
  </section>
  <section class="card">
    <div class="card-header"><h2>Income by source</h2></div>
    {% include "reports/category_table.html" with rows=income_summary tone="income" total=total_income empty="No income this month." heading="Source" %}
  </section>
</div>

<section class="card">
  <div class="card-header">
    <h2>Transaction history</h2>
    <span class="card-note">{{ transactions|length }} transaction{{ transactions|length|pluralize }}</span>
  </div>
  {% if transactions %}
  {% include "includes/transaction_table.html" with items=transactions %}
  {% else %}
  <p class="empty">No transactions in {{ month|date:"F Y" }}.</p>
  {% endif %}
</section>
{% endblock %}
```

### `templates/reports/category_table.html`

Table with bars, used for both expenses and income.

```html
{% load money %}
{% if rows %}
<table class="table summary-table">
  <thead>
    <tr><th scope="col">{{ heading }}</th><th scope="col"><span class="visually-hidden">Bar</span></th><th scope="col" class="number">Amount</th><th scope="col" class="number">Share</th></tr>
  </thead>
  <tbody>
    {% for row in rows %}
    <tr>
      <th scope="row">{{ row.name }}</th>
      <td class="bar-cell"><span class="bar bar-{{ tone }}" style="width: {{ row.bar }}%"></span></td>
      <td class="number">{{ row.total|money }}</td>
      <td class="number">{{ row.share }}%</td>
    </tr>
    {% endfor %}
  </tbody>
  <tfoot>
    <tr><th scope="row" colspan="2">Total</th><td class="number">{{ total|money }}</td><td></td></tr>
  </tfoot>
</table>
{% else %}
<p class="empty">{{ empty }}</p>
{% endif %}
```

### `static/css/reports.css`

Report tables and the printed version.

```css
/* reports.css: report tables and the printed version of the report. */

.summary-table .bar-cell {
  width: 40%;
  vertical-align: middle;
}

.summary-table tfoot > tr > * {
  border-top: 1px solid #a9bac5;
  border-bottom: 0;
  font-weight: 600;
}

@media (max-width: 640px) {
  .print-hint {
    display: none;
  }

  .summary-table .bar-cell {
    width: 25%;
  }
}

@media print {
  body {
    background: none;
    font-size: 10pt;
  }

  .sidebar,
  .topbar,
  .menu-toggle,
  .skip-link,
  .table-view,
  .no-print {
    display: none !important;
  }

  .shell {
    display: block;
  }

  .content {
    max-width: none;
    padding: 0;
  }

  .stats {
    grid-template-columns: repeat(4, minmax(0, 1fr));
  }

  .stat-value {
    font-size: 1.25rem;
  }

  .card {
    break-inside: avoid;
  }

  /* The transaction history can be longer than one page. */
  .content > .card:last-child {
    break-inside: auto;
  }

  /* Print the coloured bars even when the browser hides backgrounds. */
  .bar,
  .column,
  .columns-plot,
  .key,
  .type::before,
  .stat-main {
    print-color-adjust: exact;
    -webkit-print-color-adjust: exact;
  }
}
```

### How to test

1. Open Reports and compare the totals with My Transactions, filtered by the same month.
2. Move to the previous month. Expected: all numbers change.
3. Press Ctrl + P. Expected: the preview shows the report without the sidebar.

## Step 10: Demo data and automated tests

You add a command that creates a sample student for demonstrations, and tests that check the whole system. Django runs the tests on a temporary database, so your own data is never touched.

### `transactions/management/commands/load_demo_data.py`

Create this new file. It becomes the command `load_demo_data`.

```python
"""
Creates a demo student with six months of sample records.

Usage: python manage.py load_demo_data

Running it again deletes the old demo student and starts fresh. Other accounts
are never touched.
"""

from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth.models import User
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction
from django.utils import timezone

from budgets.models import Budget
from transactions.models import Expense, Income
from transactions.services import shift_month

USERNAME = "demo_student"
PASSWORD = "BudgetDemo2026!"

# (day of the month, category, amount, description)
MONTHLY_INCOME = [
    (1, "Monthly Allowance", 450, "Allowance for the month"),
    (3, "Scholarship", 300, "Scholarship payment"),
    (15, "Part-time Work", 180, "Library assistant shifts"),
]
MONTHLY_EXPENSES = [
    (1, "Accommodation", 280, "Hostel rent"),
    (2, "Internet", 25, "Monthly data plan"),
    (3, "Food", 62, "Groceries"),
    (5, "Transportation", 30, "Bus pass"),
    (8, "Education", 45, "Course handouts and printing"),
    (10, "Food", 48, "Campus meals"),
    (13, "Entertainment", 18, "Cinema with friends"),
    (17, "Food", 55, "Groceries"),
    (20, "Personal Expenses", 35, "Toiletries"),
    (24, "Transportation", 22, "Trip home"),
]
# Makes the months differ from each other. The last value is the current month.
MONTH_FACTORS = ["0.90", "1.05", "0.85", "1.20", "1.00", "1.10"]


class Command(BaseCommand):
    help = "Create a demo student with six months of sample records."

    @transaction.atomic
    def handle(self, *args, **options):
        if not settings.DEBUG:
            raise CommandError("Demo data is only for development (DEBUG = True).")

        User.objects.filter(username=USERNAME).delete()
        user = User.objects.create_user(
            USERNAME,
            email="demo.student@example.com",
            password=PASSWORD,
            first_name="Demo",
            last_name="Student",
        )
        user.profile.student_id = "DEMO-0001"
        user.profile.university = "Example University"
        user.profile.course = "BSc Computer Science"
        user.profile.save()

        today = timezone.localdate()
        categories = {c.name: c for c in user.categories.all()}

        for index, factor in enumerate(MONTH_FACTORS):
            month = shift_month(today.replace(day=1), index - len(MONTH_FACTORS) + 1)

            for day, source, amount, description in MONTHLY_INCOME:
                date = month + timedelta(days=day - 1)
                if date <= today:
                    Income.objects.create(
                        user=user,
                        source=categories[source],
                        amount=Decimal(amount),
                        date=date,
                        description=description,
                    )

            for day, category, amount, description in MONTHLY_EXPENSES:
                date = month + timedelta(days=day - 1)
                if date <= today:
                    Expense.objects.create(
                        user=user,
                        category=categories[category],
                        amount=Decimal(amount) * Decimal(factor),
                        date=date,
                        description=description,
                    )

            Budget.objects.create(user=user, month=month, amount=Decimal(750))
            for category, amount in [
                ("Food", 170),
                ("Transportation", 65),
                ("Education", 100),
                ("Entertainment", 40),
            ]:
                Budget.objects.create(
                    user=user,
                    category=categories[category],
                    month=month,
                    amount=Decimal(amount),
                )

        self.stdout.write(self.style.SUCCESS("Demo student created."))
        self.stdout.write(f"Username: {USERNAME}")
        self.stdout.write(f"Password: {PASSWORD}")
```

### `accounts/tests.py`

Registration, login, protected pages, CSRF and profile.

```python
from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import StudentProfile

REGISTRATION = {
    "first_name": "Amina",
    "last_name": "Otieno",
    "email": "amina@example.com",
    "student_id": "S-100",
    "university": "Example University",
    "username": "amina",
    "password1": "Library-Card-42",
    "password2": "Library-Card-42",
}


class RegistrationTests(TestCase):
    def register(self, **changes):
        return self.client.post(
            reverse("accounts:register"), {**REGISTRATION, **changes}
        )

    def test_registration_creates_account_profile_and_categories(self):
        response = self.register()

        self.assertRedirects(response, reverse("dashboard:home"))
        user = User.objects.get(username="amina")
        self.assertEqual(user.profile.student_id, "S-100")
        self.assertEqual(user.profile.university, "Example University")
        self.assertEqual(user.categories.filter(kind="income").count(), 5)
        self.assertEqual(user.categories.filter(kind="expense").count(), 8)

    def test_password_is_stored_as_a_hash(self):
        self.register()
        user = User.objects.get(username="amina")
        self.assertNotIn("Library-Card-42", user.password)
        self.assertTrue(user.check_password("Library-Card-42"))

    def test_weak_password_is_rejected(self):
        for password in ["12345678", "password", "short1"]:
            with self.subTest(password=password):
                response = self.register(password1=password, password2=password)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors["password2"])
        self.assertFalse(User.objects.exists())

    def test_different_passwords_are_rejected(self):
        response = self.register(password2="Something-Else-42")
        self.assertIn("password2", response.context["form"].errors)

    def test_email_and_student_id_must_be_unique(self):
        self.register()
        self.client.logout()
        response = self.register(username="second", email="AMINA@example.com")
        self.assertIn("email", response.context["form"].errors)
        self.assertIn("student_id", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("amina", password="Library-Card-42")

    def test_login_and_logout(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "amina", "password": "Library-Card-42"},
        )
        self.assertRedirects(response, reverse("dashboard:home"))

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 302)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "amina", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_link_cannot_be_triggered_with_get(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)

    def test_private_pages_send_visitors_to_login(self):
        pages = [
            reverse("dashboard:home"),
            reverse("accounts:profile"),
            reverse("accounts:profile_edit"),
            reverse("accounts:password_change"),
            reverse("transactions:list"),
            reverse("transactions:income_add"),
            reverse("transactions:income_edit", args=[1]),
            reverse("transactions:income_delete", args=[1]),
            reverse("transactions:expense_add"),
            reverse("transactions:expense_edit", args=[1]),
            reverse("transactions:expense_delete", args=[1]),
            reverse("transactions:category_list"),
            reverse("transactions:category_add"),
            reverse("transactions:category_edit", args=[1]),
            reverse("transactions:category_delete", args=[1]),
            reverse("budgets:list"),
            reverse("budgets:monthly_add"),
            reverse("budgets:category_add"),
            reverse("budgets:edit", args=[1]),
            reverse("budgets:delete", args=[1]),
            reverse("reports:monthly"),
        ]
        for page in pages:
            with self.subTest(page=page):
                response = self.client.get(page)
                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={page}",
                    fetch_redirect_response=False,
                )

    def test_pages_are_never_stored_by_browsers_or_proxies(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertIn("no-store", response["Cache-Control"])
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:home"))
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("private", response["Cache-Control"])

    def test_forms_without_a_csrf_token_are_refused(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(reverse("transactions:income_add"), {"amount": "10"})
        self.assertEqual(response.status_code, 403)


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "amina", email="amina@example.com", password="Library-Card-42"
        )
        cls.other = User.objects.create_user("brian", email="brian@example.com")
        StudentProfile.objects.filter(user=cls.other).update(student_id="S-200")

    def setUp(self):
        self.client.force_login(self.user)

    def edit(self, **changes):
        data = {
            "first_name": "Amina",
            "last_name": "Otieno",
            "email": "amina@example.com",
            "phone": "",
            "student_id": "S-100",
            "university": "Example University",
            "course": "Economics",
        }
        return self.client.post(reverse("accounts:profile_edit"), {**data, **changes})

    def test_edit_profile(self):
        self.assertRedirects(self.edit(), reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Amina")
        self.assertEqual(self.user.profile.course, "Economics")

    def test_cannot_take_another_students_email_or_id(self):
        response = self.edit(email="brian@example.com")
        self.assertIn("email", response.context["form"].errors)
        response = self.edit(student_id="S-200")
        self.assertContains(response, "This student ID is already registered.")

    def test_change_password(self):
        response = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "Library-Card-42",
                "new_password1": "Reading-Room-77",
                "new_password2": "Reading-Room-77",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Reading-Room-77"))
```

### `transactions/tests.py`

Records, validation, privacy, filters and categories.

```python
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from .models import Category, Expense, Income
from .services import parse_month, shift_month
from .templatetags.money import money


class TransactionTestCase(TestCase):
    """Creates two students so the tests can check that their data stays apart."""

    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.user = User.objects.create_user("amina")
        cls.other = User.objects.create_user("brian")
        cls.scholarship = cls.user.categories.get(name="Scholarship")
        cls.food = cls.user.categories.get(name="Food")
        cls.other_food = cls.other.categories.get(name="Food")
        cls.other_source = cls.other.categories.get(name="Scholarship")

    def setUp(self):
        self.client.force_login(self.user)

    def income(self, user=None, amount="100", **fields):
        user = user or self.user
        source = user.categories.get(name="Scholarship")
        fields = {"date": self.today, "source": source, **fields}
        return Income.objects.create(user=user, amount=Decimal(amount), **fields)

    def expense(self, user=None, amount="20", **fields):
        user = user or self.user
        category = user.categories.get(name="Food")
        fields = {"date": self.today, "category": category, **fields}
        return Expense.objects.create(user=user, amount=Decimal(amount), **fields)


class IncomeTests(TransactionTestCase):
    def data(self, **changes):
        return {
            "amount": "250.50",
            "source": self.scholarship.pk,
            "date": self.today.isoformat(),
            "description": "Term payment",
            **changes,
        }

    def test_add_income(self):
        response = self.client.post(reverse("transactions:income_add"), self.data())
        self.assertRedirects(response, reverse("transactions:list"))
        income = Income.objects.get()
        self.assertEqual(income.user, self.user)
        self.assertEqual(income.amount, Decimal("250.50"))

    def test_edit_income(self):
        income = self.income()
        url = reverse("transactions:income_edit", args=[income.pk])
        self.assertContains(self.client.get(url), self.today.isoformat())
        self.client.post(url, self.data(amount="75"))
        income.refresh_from_db()
        self.assertEqual(income.amount, Decimal("75"))

    def test_delete_needs_confirmation(self):
        income = self.income()
        url = reverse("transactions:income_delete", args=[income.pk])
        self.client.get(url)  # opening the page must not delete anything
        self.assertTrue(Income.objects.filter(pk=income.pk).exists())
        self.client.post(url)
        self.assertFalse(Income.objects.filter(pk=income.pk).exists())

    def test_invalid_values_are_rejected(self):
        tomorrow = (self.today + timedelta(days=1)).isoformat()
        cases = [
            ("amount", "0"),
            ("amount", "-5"),
            ("amount", "abc"),
            ("amount", ""),
            ("amount", "100000000000"),
            ("date", tomorrow),
            ("date", "1999-12-31"),
            ("source", ""),
            ("source", self.food.pk),  # an expense category
        ]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                response = self.client.post(
                    reverse("transactions:income_add"), self.data(**{field: value})
                )
                self.assertIn(field, response.context["form"].errors)
        self.assertFalse(Income.objects.exists())


class ExpenseTests(TransactionTestCase):
    def data(self, **changes):
        return {
            "amount": "12.00",
            "category": self.food.pk,
            "date": self.today.isoformat(),
            "description": "Lunch",
            **changes,
        }

    def test_add_edit_and_delete_expense(self):
        self.client.post(reverse("transactions:expense_add"), self.data())
        expense = Expense.objects.get()
        self.assertEqual(expense.user, self.user)
        self.assertEqual(expense.description, "Lunch")

        self.client.post(
            reverse("transactions:expense_edit", args=[expense.pk]),
            self.data(amount="15.75"),
        )
        expense.refresh_from_db()
        self.assertEqual(expense.amount, Decimal("15.75"))

        self.client.post(reverse("transactions:expense_delete", args=[expense.pk]))
        self.assertFalse(Expense.objects.exists())

    def test_description_is_escaped(self):
        self.expense(description="<script>alert(1)</script>")
        response = self.client.get(reverse("transactions:list"))
        self.assertNotContains(response, "<script>")
        self.assertContains(response, "&lt;script&gt;")


class PrivacyTests(TransactionTestCase):
    """A student must never see or change another student's records."""

    def test_other_students_records_are_not_found(self):
        income = self.income(user=self.other)
        expense = self.expense(user=self.other)
        urls = [
            reverse("transactions:income_edit", args=[income.pk]),
            reverse("transactions:income_delete", args=[income.pk]),
            reverse("transactions:expense_edit", args=[expense.pk]),
            reverse("transactions:expense_delete", args=[expense.pk]),
            reverse("transactions:category_edit", args=[self.other_food.pk]),
            reverse("transactions:category_delete", args=[self.other_food.pk]),
        ]
        for url in urls:
            with self.subTest(url=url):
                self.assertEqual(self.client.get(url).status_code, 404)
                self.assertEqual(self.client.post(url).status_code, 404)
        self.assertTrue(Income.objects.filter(pk=income.pk).exists())
        self.assertTrue(Expense.objects.filter(pk=expense.pk).exists())

    def test_list_shows_only_own_records(self):
        self.expense(description="My lunch")
        self.expense(user=self.other, description="Secret dinner")
        response = self.client.get(reverse("transactions:list"))
        self.assertContains(response, "My lunch")
        self.assertNotContains(response, "Secret dinner")

    def test_cannot_use_another_students_category(self):
        response = self.client.post(
            reverse("transactions:expense_add"),
            {
                "amount": "5",
                "category": self.other_food.pk,
                "date": self.today.isoformat(),
            },
        )
        self.assertIn("category", response.context["form"].errors)

    def test_owner_cannot_be_changed_through_the_form(self):
        self.client.post(
            reverse("transactions:expense_add"),
            {
                "amount": "5",
                "category": self.food.pk,
                "date": self.today.isoformat(),
                "user": self.other.pk,
            },
        )
        self.assertEqual(Expense.objects.get().user, self.user)

    def test_filtering_by_another_students_category_is_ignored(self):
        self.expense(user=self.other, description="Secret dinner")
        response = self.client.get(
            reverse("transactions:list"), {"category": self.other_food.pk}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, "Secret dinner")


class HistoryFilterTests(TransactionTestCase):
    def setUp(self):
        super().setUp()
        self.income(amount="300", date=date(2026, 3, 5), description="Grant")
        self.expense(amount="40", date=date(2026, 3, 9), description="Groceries")
        self.expense(amount="15", date=date(2026, 2, 9), description="Snacks")

    def descriptions(self, **filters):
        response = self.client.get(reverse("transactions:list"), filters)
        return [item.description for item in response.context["page"]]

    def test_newest_first(self):
        self.assertEqual(self.descriptions(), ["Groceries", "Grant", "Snacks"])

    def test_filters(self):
        self.assertEqual(self.descriptions(type="income"), ["Grant"])
        self.assertEqual(self.descriptions(type="expense"), ["Groceries", "Snacks"])
        self.assertEqual(self.descriptions(month="2026-03"), ["Groceries", "Grant"])
        self.assertEqual(self.descriptions(search="snack"), ["Snacks"])
        self.assertEqual(
            self.descriptions(category=self.food.pk), ["Groceries", "Snacks"]
        )
        self.assertEqual(self.descriptions(month="2026-03", type="income"), ["Grant"])

    def test_invalid_filters_do_not_break_the_page(self):
        for filters in [
            {"month": "abc"},
            {"month": "0001-01"},
            {"category": "x"},
            {"type": "x"},
            {"page": "999"},
            {"search": "\x00"},
        ]:
            with self.subTest(filters=filters):
                self.assertEqual(len(self.descriptions(**filters)), 3)

    def test_long_history_is_split_into_pages(self):
        for _ in range(20):
            self.expense()
        self.assertEqual(len(self.descriptions()), 15)
        self.assertEqual(len(self.descriptions(page=2)), 8)


class CategoryTests(TransactionTestCase):
    def test_add_and_rename(self):
        self.client.post(
            reverse("transactions:category_add"), {"kind": "expense", "name": "Books"}
        )
        category = self.user.categories.get(name="Books")
        self.client.post(
            reverse("transactions:category_edit", args=[category.pk]),
            {"name": "Textbooks"},
        )
        category.refresh_from_db()
        self.assertEqual(category.name, "Textbooks")
        self.assertEqual(category.kind, "expense")

    def test_categories_are_listed_alphabetically(self):
        context = self.client.get(reverse("transactions:category_list")).context
        names = [category.name for category in context["expense_categories"]]
        self.assertEqual(names, sorted(names))

    def test_duplicate_names_are_rejected(self):
        response = self.client.post(
            reverse("transactions:category_add"), {"kind": "expense", "name": "food"}
        )
        self.assertIn("name", response.context["form"].errors)

    def test_category_in_use_cannot_be_deleted(self):
        self.expense()
        url = reverse("transactions:category_delete", args=[self.food.pk])
        self.assertContains(self.client.post(url, follow=True), "cannot be deleted")
        self.assertTrue(Category.objects.filter(pk=self.food.pk).exists())

    def test_unused_category_can_be_deleted(self):
        url = reverse("transactions:category_delete", args=[self.food.pk])
        self.client.post(url)
        self.assertFalse(Category.objects.filter(pk=self.food.pk).exists())

    def test_deleting_a_student_removes_all_their_records(self):
        self.income()
        self.expense()
        self.user.delete()
        self.assertFalse(Income.objects.exists())
        self.assertFalse(Expense.objects.exists())
        self.assertEqual(Category.objects.exclude(user=self.other).count(), 0)


class HelperTests(SimpleTestCase):
    def test_shift_month(self):
        self.assertEqual(shift_month(date(2026, 1, 1), -1), date(2025, 12, 1))
        self.assertEqual(shift_month(date(2026, 12, 1), 1), date(2027, 1, 1))
        self.assertEqual(shift_month(date(2026, 3, 1), -14), date(2025, 1, 1))

    def test_parse_month(self):
        self.assertEqual(parse_month("2026-12"), date(2026, 12, 1))
        for text in [None, "", "abc", "2026-13", "1999-01", "9999-12"]:
            with self.subTest(text=text):
                self.assertIsNone(parse_month(text))

    def test_money(self):
        self.assertEqual(money(Decimal("1234.5")), "$1,234.50")
        self.assertEqual(money(Decimal("-20")), "-$20.00")
        self.assertEqual(money(0), "$0.00")
```

### `budgets/tests.py`

Calculations, warnings and privacy.

```python
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse

from transactions.models import Expense

from .models import Budget
from .services import BudgetStatus, get_budget_statuses

MARCH = date(2026, 3, 1)


class BudgetTestCase(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("amina")
        cls.other = User.objects.create_user("brian")
        cls.food = cls.user.categories.get(name="Food")
        cls.internet = cls.user.categories.get(name="Internet")

    def setUp(self):
        self.client.force_login(self.user)

    def spend(self, amount, category=None, day=date(2026, 3, 10), user=None):
        user = user or self.user
        return Expense.objects.create(
            user=user,
            category=category or user.categories.get(name="Food"),
            amount=Decimal(amount),
            date=day,
        )

    def budget(self, amount, category=None, month=MARCH, user=None):
        return Budget.objects.create(
            user=user or self.user,
            category=category,
            month=month,
            amount=Decimal(amount),
        )


class BudgetCalculationTests(BudgetTestCase):
    def test_remaining_amounts(self):
        self.budget("500")
        self.budget("100", category=self.food)
        self.spend("60")
        self.spend("25", category=self.internet)
        self.spend("999", day=date(2026, 2, 28))  # another month
        self.spend("999", user=self.other)  # another student

        overall, categories = get_budget_statuses(self.user, MARCH)
        self.assertEqual(overall.spent, Decimal("85"))
        self.assertEqual(overall.remaining, Decimal("415"))
        self.assertEqual(categories[0].spent, Decimal("60"))
        self.assertEqual(categories[0].remaining, Decimal("40"))

    def test_warning_levels(self):
        budget = self.budget("100")
        cases = [
            ("0", "ok", "On track"),
            ("79.99", "ok", "On track"),
            ("80", "warning", "Near limit"),
            ("99.99", "warning", "Near limit"),
            ("100", "warning", "Limit reached"),
            ("100.01", "over", "Over budget"),
        ]
        for spent, level, label in cases:
            with self.subTest(spent=spent):
                status = BudgetStatus(budget, Decimal(spent))
                self.assertEqual(status.level, level)
                self.assertEqual(status.label, label)
                self.assertEqual(bool(status.warning), level != "ok")

    def test_progress_bar_stays_inside_its_track(self):
        status = BudgetStatus(self.budget("100"), Decimal("250"))
        self.assertEqual(status.percent, 250)
        self.assertEqual(status.bar, 100)


class BudgetWarningTests(BudgetTestCase):
    def add_expense(self, amount):
        return self.client.post(
            reverse("transactions:expense_add"),
            {"amount": amount, "category": self.food.pk, "date": "2026-03-10"},
            follow=True,
        )

    def test_adding_an_expense_warns_near_and_over_the_limit(self):
        self.budget("100", category=self.food)
        self.assertNotContains(self.add_expense("50"), "Budget warning")
        self.assertContains(
            self.add_expense("35"),
            "You have used 85% of your Food budget for March 2026. $15.00 is left.",
        )
        self.assertContains(
            self.add_expense("20"),
            "You are $5.00 over your Food budget for March 2026.",
        )

    def test_no_warning_without_a_budget(self):
        self.assertNotContains(self.add_expense("5000"), "Budget warning")


class BudgetPageTests(BudgetTestCase):
    def test_set_edit_and_delete_monthly_budget(self):
        response = self.client.post(
            reverse("budgets:monthly_add"), {"month": "2026-03", "amount": "400"}
        )
        self.assertRedirects(response, f"{reverse('budgets:list')}?month=2026-03")
        budget = Budget.objects.get()
        self.assertEqual((budget.month, budget.category), (MARCH, None))

        url = reverse("budgets:edit", args=[budget.pk])
        self.assertContains(self.client.get(url), 'value="2026-03"')
        self.client.post(url, {"month": "2026-03", "amount": "450"})
        budget.refresh_from_db()
        self.assertEqual(budget.amount, Decimal("450"))

        self.client.post(reverse("budgets:delete", args=[budget.pk]))
        self.assertFalse(Budget.objects.exists())

    def test_set_category_budget(self):
        self.client.post(
            reverse("budgets:category_add"),
            {"month": "2026-03", "category": self.food.pk, "amount": "90"},
        )
        self.assertEqual(Budget.objects.get().category, self.food)

    def test_category_is_required_for_a_category_budget(self):
        self.budget("400")
        response = self.client.post(
            reverse("budgets:category_add"), {"month": "2026-03", "amount": "90"}
        )
        self.assertEqual(list(response.context["form"].errors), ["category"])

    def test_duplicate_budgets_are_rejected(self):
        self.budget("400")
        self.budget("90", category=self.food)
        response = self.client.post(
            reverse("budgets:monthly_add"), {"month": "2026-03", "amount": "1"}
        )
        self.assertContains(response, "You already have a monthly budget")
        response = self.client.post(
            reverse("budgets:category_add"),
            {"month": "2026-03", "category": self.food.pk, "amount": "1"},
        )
        self.assertContains(response, "You already have a Food budget")
        self.assertEqual(Budget.objects.count(), 2)

    def test_invalid_values_are_rejected(self):
        for month, amount in [("2026-03", "0"), ("2026-03", "-1"), ("bad", "10")]:
            with self.subTest(month=month, amount=amount):
                response = self.client.post(
                    reverse("budgets:monthly_add"), {"month": month, "amount": amount}
                )
                self.assertTrue(response.context["form"].errors)
        self.assertFalse(Budget.objects.exists())

    def test_note_when_category_budgets_exceed_the_monthly_budget(self):
        self.budget("100")
        self.budget("130", category=self.food)
        response = self.client.get(reverse("budgets:list"), {"month": "2026-03"})
        self.assertContains(response, "$30.00 more than your monthly budget")

    def test_other_students_budgets_are_private(self):
        budget = self.budget("777", user=self.other)
        for name in ["budgets:edit", "budgets:delete"]:
            url = reverse(name, args=[budget.pk])
            self.assertEqual(self.client.get(url).status_code, 404)
            self.assertEqual(self.client.post(url).status_code, 404)
        response = self.client.get(reverse("budgets:list"), {"month": "2026-03"})
        self.assertNotContains(response, "777")
        self.assertTrue(Budget.objects.filter(pk=budget.pk).exists())
```

### `dashboard/tests.py`

Dashboard numbers.

```python
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from budgets.models import Budget
from transactions.models import Expense, Income


class DashboardTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.today = timezone.localdate()
        cls.user = User.objects.create_user("amina", first_name="Amina")
        cls.other = User.objects.create_user("brian")

    def setUp(self):
        self.client.force_login(self.user)

    def add(self, user, income=None, expense=None, day=None):
        day = day or self.today
        if income:
            Income.objects.create(
                user=user,
                source=user.categories.get(name="Scholarship"),
                amount=Decimal(income),
                date=day,
            )
        if expense:
            Expense.objects.create(
                user=user,
                category=user.categories.get(name="Food"),
                amount=Decimal(expense),
                date=day,
            )

    def test_new_student_sees_an_empty_dashboard(self):
        response = self.client.get(reverse("dashboard:home"))
        self.assertContains(response, "Hello, Amina")
        self.assertContains(response, "Nothing recorded yet")
        self.assertContains(response, "Set a monthly budget")
        self.assertEqual(response.context["balance"], 0)

    def test_summary_cards(self):
        self.add(self.user, income="500", expense="120.50")
        self.add(self.user, income="100", expense="30", day=date(2020, 5, 5))
        self.add(self.other, income="9999", expense="8888")
        Budget.objects.create(user=self.user, month=self.today, amount=Decimal("200"))

        context = self.client.get(reverse("dashboard:home")).context
        self.assertEqual(context["total_income"], Decimal("600"))
        self.assertEqual(context["total_expenses"], Decimal("150.50"))
        self.assertEqual(context["balance"], Decimal("449.50"))
        self.assertEqual(context["month_expenses"], Decimal("120.50"))
        self.assertEqual(context["overall"].remaining, Decimal("79.50"))

    def test_budget_warning_is_shown(self):
        self.add(self.user, expense="90")
        Budget.objects.create(user=self.user, month=self.today, amount=Decimal("100"))
        response = self.client.get(reverse("dashboard:home"))
        self.assertContains(response, "You have used 90% of your monthly budget")

    def test_recent_transactions_are_limited_and_private(self):
        for _ in range(5):
            self.add(self.user, income="10", expense="5")
        self.add(self.other, income="9999")
        recent = self.client.get(reverse("dashboard:home")).context["recent"]
        self.assertEqual(len(recent), 6)
        self.assertTrue(all(item.user_id == self.user.pk for item in recent))

    def test_front_page_leads_to_the_dashboard(self):
        self.assertRedirects(self.client.get("/"), reverse("dashboard:home"))
```

### `reports/tests.py`

Report numbers.

```python
from datetime import date
from decimal import Decimal

from django.contrib.auth.models import User
from django.test import SimpleTestCase, TestCase
from django.urls import reverse
from django.utils import timezone

from transactions.models import Expense, Income

from .services import round_up


class ReportTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("amina")
        cls.other = User.objects.create_user("brian")
        for user, factor in [(cls.user, 1), (cls.other, 50)]:
            Income.objects.create(
                user=user,
                source=user.categories.get(name="Scholarship"),
                amount=Decimal(400) * factor,
                date=date(2026, 3, 2),
            )
            for name, amount, day in [
                ("Food", 60, date(2026, 3, 1)),
                ("Food", 15, date(2026, 3, 31)),
                ("Internet", 25, date(2026, 3, 15)),
                ("Internet", 25, date(2026, 2, 28)),
                ("Internet", 25, date(2026, 4, 1)),
            ]:
                Expense.objects.create(
                    user=user,
                    category=user.categories.get(name=name),
                    amount=Decimal(amount) * factor,
                    date=day,
                )

    def setUp(self):
        self.client.force_login(self.user)

    def report(self, month):
        return self.client.get(reverse("reports:monthly"), {"month": month})

    def test_monthly_totals(self):
        context = self.report("2026-03").context
        self.assertEqual(context["total_income"], Decimal("400"))
        self.assertEqual(context["total_expenses"], Decimal("100"))
        self.assertEqual(context["balance"], Decimal("300"))
        self.assertEqual(len(context["transactions"]), 4)

    def test_expenses_are_grouped_by_category(self):
        rows = self.report("2026-03").context["expense_summary"]
        self.assertEqual(
            [(r["name"], r["total"], r["share"], r["bar"]) for r in rows],
            [("Food", Decimal("75"), 75, 100), ("Internet", Decimal("25"), 25, 33)],
        )

    def test_six_month_trend(self):
        trend = self.report("2026-04").context["trend"]
        self.assertEqual(len(trend["months"]), 6)
        self.assertEqual(trend["months"][0]["month"], date(2025, 11, 1))
        self.assertEqual(trend["months"][-1]["expenses"], Decimal("25"))
        self.assertEqual(trend["months"][-2]["income"], Decimal("400"))
        self.assertEqual(trend["top"], 400)

    def test_empty_and_invalid_months(self):
        self.assertContains(self.report("2025-01"), "No transactions in January 2025")
        this_month = timezone.localdate().replace(day=1)
        for month in ["", "abc", "2026-99", "0000-00"]:
            with self.subTest(month=month):
                self.assertEqual(self.report(month).context["month"], this_month)


class RoundUpTests(SimpleTestCase):
    def test_round_up(self):
        cases = [(0, 10), (10, 10), (11, 20), (99, 100), (100, 100), (101, 200)]
        cases += [(930, 1000), (1340, 2000), (2100, 4000), (10000, 10000)]
        for value, expected in cases:
            with self.subTest(value=value):
                self.assertEqual(round_up(Decimal(value)), expected)
```

### How to test

```powershell
.venv\Scripts\python manage.py load_demo_data
.venv\Scripts\python manage.py test
```

Expected: `Ran 60 tests` and `OK`. Then start the server and log in as `demo_student` with the password `BudgetDemo2026!`.
