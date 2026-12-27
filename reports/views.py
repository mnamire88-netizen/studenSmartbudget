from django.contrib.auth.decorators import login_required
from django.shortcuts import render

from budgets.services import get_budget_statuses
from transactions.services import (
    current_month,
    get_total,
    in_month,
    merge_transactions,
    parse_month,
    shift_month,
    summarise,
)

from .services import monthly_trend


@login_required
def monthly_report(request):
    this_month = current_month()
    month = parse_month(request.GET.get("month")) or this_month

    incomes = in_month(request.user.incomes.select_related("source"), month)
    expenses = in_month(request.user.expenses.select_related("category"), month)
    total_income = get_total(incomes)
    total_expenses = get_total(expenses)
    overall, _ = get_budget_statuses(request.user, month)

    return render(
        request,
        "reports/monthly_report.html",
        {
            "month": month,
            "previous_month": shift_month(month, -1),
            # Transactions cannot be in the future, so stop at this month.
            "next_month": shift_month(month, 1) if month < this_month else None,
            "total_income": total_income,
            "total_expenses": total_expenses,
            "balance": total_income - total_expenses,
            "overall": overall,
            "expense_summary": summarise(expenses, "category"),
            "income_summary": summarise(incomes, "source"),
            "trend": monthly_trend(request.user, month),
            "transactions": merge_transactions(incomes, expenses),
        },
    )
