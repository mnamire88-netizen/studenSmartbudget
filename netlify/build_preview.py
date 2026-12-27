"""
Saves the pages of the project as plain HTML and CSS for Netlify.

Usage, from the project folder: python netlify/build_preview.py

Netlify cannot run Django, so this script visits every page as the demo student
and writes the result to netlify/public/. It uses a temporary database in
memory. The real database (db.sqlite3) is never opened.

The saved pages cannot store anything. Every page says so, and every form leads
to a page that explains it.
"""

import os
import re
import shutil
import sys
from html import escape, unescape
from pathlib import Path
from urllib.parse import parse_qsl, urljoin, urlsplit

PROJECT = Path(__file__).resolve().parent.parent
OUTPUT = PROJECT / "netlify" / "public"
CODE_URL = "https://github.com/mnamire88-netizen/studenSmartbudget"

sys.path.insert(0, str(PROJECT))
os.environ["DJANGO_SETTINGS_MODULE"] = "config.settings"
os.environ["DJANGO_DEBUG"] = "True"

import django

django.setup()

from django.contrib.auth.models import User
from django.core.management import call_command
from django.db import connection
from django.template.loader import render_to_string
from django.test import Client
from django.test.utils import setup_test_environment

from transactions.management.commands.load_demo_data import MONTH_FACTORS, USERNAME
from transactions.services import current_month, shift_month

LOGIN = "/accounts/login/"
REGISTER = "/accounts/register/"
LOGOUT = "/accounts/logout/"
DASHBOARD = "/dashboard/"
NOT_SAVED = "/preview/"

NOTICE = (
    '<p class="alert"><strong>Preview with sample data.</strong> '
    "Login and saving work in the full Django version of this project.</p>"
)

NOT_SAVED_PAGE = """
{% extends "base.html" %}
{% block title %}Preview | Student Smart Budget Manager{% endblock %}
{% block body %}
<main class="not-found">
  <h1>This is a preview</h1>
  <p>Nothing was saved. These pages show the HTML and CSS of the project with sample data. Accounts, filters and saving need the Django version.</p>
  <a class="button" href="{{ dashboard }}">Back to the dashboard</a>
  <p><a href="{{ code }}">See the complete Django code on GitHub</a></p>
</main>
{% endblock %}
"""


def first_and_last_month():
    """The months with sample data. Budgets can also be planned one month ahead."""
    month = current_month()
    return shift_month(month, 1 - len(MONTH_FACTORS)), shift_month(month, 1)


def static_address(url):
    """/budgets/?month=2026-12 becomes /budgets/month-2026-12/."""
    parts = urlsplit(url)
    values = sorted((k, v) for k, v in parse_qsl(parts.query) if v)
    return parts.path + "".join(f"{name}-{value}/" for name, value in values)


def is_outside_sample_months(url):
    month = dict(parse_qsl(urlsplit(url).query)).get("month")
    first, last = first_and_last_month()
    return bool(month) and not f"{first:%Y-%m}" <= month <= f"{last:%Y-%m}"


def convert_links(html, page_url, found):
    """Point links to the saved pages and collect the addresses still to visit."""

    def convert(match):
        opening, href, rest, text = match.groups()
        url = unescape(href)
        if url.startswith(("#", "http")):
            return match.group(0)
        url = urljoin(page_url, url)
        if is_outside_sample_months(url):
            return "<span></span>"
        found.append(url)
        return f'{opening}{escape(static_address(url))}"{rest}{text}</a>'

    return re.sub(r'(<a\b[^>]*?href=")([^"]*)"([^>]*>)(.*?)</a>', convert, html, flags=re.S)


def convert_forms(html, page_url):
    """Forms lead to another saved page and never send what was typed."""
    html = re.sub(r'<input type="hidden"[^>]*>', "", html)
    html = re.sub(r'(<(?:input|select|textarea)\b[^>]*?) name="[^"]*"', r"\1", html)

    def convert(match):
        target = NOT_SAVED
        if page_url == LOGIN:
            target = DASHBOARD
        elif f'action="{LOGOUT}"' in match.group(0):
            target = LOGIN
        css = re.search(r'class="[^"]*"', match.group(0))
        return f'<form action="{target}"' + (f" {css.group(0)}>" if css else ">")

    html = re.sub(r"<form\b[^>]*>", convert, html)

    # Nobody should type a real password into a preview.
    if 'type="password"' in html:
        html = re.sub(r"<(input|select)\b(?![^>]*menu-toggle)", r"<\1 disabled", html)
    if page_url == LOGIN:
        html = html.replace(">Log in</button>", ">Open the sample account</button>")
    return html


def add_notice(html):
    if "</header>" in html:
        return html.replace("</header>", f"</header>\n    {NOTICE}", 1)
    return html.replace('<div class="auth-form">', f'<div class="auth-form">\n      {NOTICE}', 1)


def save(address, html):
    name = address.strip("/")
    file = OUTPUT / name if name.endswith(".html") else OUTPUT / name / "index.html"
    file.parent.mkdir(parents=True, exist_ok=True)
    # Blank lines left behind by template tags are not needed.
    lines = [line.rstrip() for line in html.splitlines() if line.strip()]
    file.write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")


def main():
    setup_test_environment()
    connection.creation.create_test_db(verbosity=0)  # SQLite creates it in memory
    call_command("load_demo_data", verbosity=0, stdout=open(os.devnull, "w"))

    visitor, student = Client(), Client()
    student.force_login(User.objects.get(username=USERNAME))

    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    shutil.copytree(PROJECT / "static", OUTPUT / "static")

    waiting, done = [LOGIN, REGISTER, DASHBOARD], set()
    while waiting:
        url = waiting.pop()
        address = static_address(url)
        if address in done:
            continue
        done.add(address)

        client = visitor if url in (LOGIN, REGISTER) else student
        response = client.get(url, follow=True)
        if response.status_code != 200:
            raise SystemExit(f"{url} answered with status {response.status_code}")

        html = convert_links(response.content.decode(), url, waiting)
        html = add_notice(convert_forms(html, url))
        save(address, html)
        if url == LOGIN:
            save("/", html)  # the first page of the site

    from django.template import engines

    page = engines["django"].from_string(NOT_SAVED_PAGE.strip())
    save(NOT_SAVED, page.render({"dashboard": DASHBOARD, "code": CODE_URL}))
    save("404.html", render_to_string("404.html"))
    print(f"Saved {len(done) + 3} pages in {OUTPUT.relative_to(PROJECT)}")


if __name__ == "__main__":
    main()
