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
