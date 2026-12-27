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
