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
