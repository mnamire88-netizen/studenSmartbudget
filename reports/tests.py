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
