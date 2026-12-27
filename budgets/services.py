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
