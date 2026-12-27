from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from budgets.services import get_budget_statuses, get_warnings
from transactions.services import (
    current_month,
    get_total,
    in_month,
    merge_transactions,
    summarise,
)

RECENT_COUNT = 6


@login_required
def home(request):
    incomes = request.user.incomes.select_related("source")
    expenses = request.user.expenses.select_related("category")

    # Summary cards: the first three cover all time.
    total_income = get_total(incomes)
    total_expenses = get_total(expenses)

    # Everything else on the page covers the current month.
    month = current_month()
    month_incomes = in_month(incomes, month)
    month_expenses = in_month(expenses, month)
    overall, categories = get_budget_statuses(request.user, month)

    most_used_first = sorted(categories, key=lambda s: s.percent, reverse=True)

    return render(
        request,
        "dashboard/home.html",
        {
            "month": month,
            "balance": total_income - total_expenses,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "month_income": get_total(month_incomes),
            "month_expenses": get_total(month_expenses),
            "overall": overall,
            "category_budgets": most_used_first[:4],
            "warnings": get_warnings(overall, categories),
            "expense_summary": summarise(month_expenses, "category")[:6],
            "income_summary": summarise(month_incomes, "source")[:6],
            # The newest six of each kind always contain the newest six overall.
            "recent": merge_transactions(
                incomes[:RECENT_COUNT], expenses[:RECENT_COUNT]
            )[:RECENT_COUNT],
        },
    )
