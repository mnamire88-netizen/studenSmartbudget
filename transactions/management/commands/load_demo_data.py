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
