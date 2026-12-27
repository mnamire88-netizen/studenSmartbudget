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
