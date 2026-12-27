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
