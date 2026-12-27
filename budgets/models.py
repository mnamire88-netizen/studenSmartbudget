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
