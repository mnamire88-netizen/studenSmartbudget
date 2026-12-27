from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.urls import reverse

from transactions.services import ZERO, current_month, parse_month, shift_month

from .forms import CategoryBudgetForm, MonthlyBudgetForm
from .models import Budget
from .services import get_budget_statuses, get_warnings


def month_url(month):
    """Address of the budget page for one month."""
    return f"{reverse('budgets:list')}?month={month:%Y-%m}"


@login_required
def budget_list(request):
    month = parse_month(request.GET.get("month")) or current_month()
    overall, categories = get_budget_statuses(request.user, month)

    # Point out category budgets that add up to more than the monthly budget.
    allocated = sum((s.budget.amount for s in categories), ZERO)
    over_allocated = ZERO
    if overall and allocated > overall.budget.amount:
        over_allocated = allocated - overall.budget.amount

    return render(
        request,
        "budgets/budget_list.html",
        {
            "month": month,
            "previous_month": shift_month(month, -1),
            "next_month": shift_month(month, 1),
            "overall": overall,
            "categories": categories,
            "warnings": get_warnings(overall, categories),
            "allocated": allocated,
            "over_allocated": over_allocated,
        },
    )


def add_budget(request, form_class, title):
    """Shared by the two "add" pages below."""
    month = parse_month(request.GET.get("month")) or current_month()
    form = form_class(
        request.POST or None, user=request.user, initial={"month": month}
    )
    if request.method == "POST" and form.is_valid():
        budget = form.save()
        messages.success(request, f"{budget.name} saved.")
        return redirect(month_url(budget.month))
    return render(
        request,
        "budgets/budget_form.html",
        {"form": form, "title": title, "button": "Save budget"},
    )


@login_required
def monthly_budget_add(request):
    return add_budget(request, MonthlyBudgetForm, "Set monthly budget")


@login_required
def category_budget_add(request):
    return add_budget(request, CategoryBudgetForm, "Add category budget")


@login_required
def budget_edit(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    form_class = CategoryBudgetForm if budget.category else MonthlyBudgetForm
    form = form_class(request.POST or None, instance=budget, user=request.user)
    if request.method == "POST" and form.is_valid():
        budget = form.save()
        messages.success(request, f"{budget.name} updated.")
        return redirect(month_url(budget.month))
    return render(
        request,
        "budgets/budget_form.html",
        {"form": form, "title": "Edit budget", "button": "Save changes"},
    )


@login_required
def budget_delete(request, pk):
    budget = get_object_or_404(Budget, pk=pk, user=request.user)
    if request.method == "POST":
        name, month = budget.name, budget.month
        budget.delete()
        messages.success(request, f"{name} deleted.")
        return redirect(month_url(month))
    return render(request, "budgets/budget_confirm_delete.html", {"budget": budget})
