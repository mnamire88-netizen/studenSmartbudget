from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Count, Q
from django.shortcuts import get_object_or_404, redirect, render

from budgets.services import expense_warnings

from .forms import CategoryForm, ExpenseForm, IncomeForm, TransactionFilterForm
from .models import Category, Expense, Income
from .services import get_total, in_month, merge_transactions

# Security note: every lookup below includes user=request.user. If a student
# types the address of another student's record, the result is "404 Not found".


# --- Transaction history ----------------------------------------------------


@login_required
def transaction_list(request):
    form = TransactionFilterForm(request.GET, user=request.user)
    form.is_valid()
    filters = form.cleaned_data  # holds only the values that passed validation

    incomes = request.user.incomes.select_related("source")
    expenses = request.user.expenses.select_related("category")

    if filters.get("type") == "income":
        expenses = expenses.none()
    elif filters.get("type") == "expense":
        incomes = incomes.none()

    if filters.get("month"):
        incomes = in_month(incomes, filters["month"])
        expenses = in_month(expenses, filters["month"])

    if filters.get("category"):
        incomes = incomes.filter(source=filters["category"])
        expenses = expenses.filter(category=filters["category"])

    if filters.get("search"):
        text = filters["search"]
        incomes = incomes.filter(
            Q(description__icontains=text) | Q(source__name__icontains=text)
        )
        expenses = expenses.filter(
            Q(description__icontains=text) | Q(category__name__icontains=text)
        )

    total_income = get_total(incomes)
    total_expenses = get_total(expenses)
    paginator = Paginator(merge_transactions(incomes, expenses), 15)

    return render(
        request,
        "transactions/transaction_list.html",
        {
            "form": form,
            "active_type": filters.get("type", ""),
            "is_filtered": any(
                filters.get(name) for name in ["month", "category", "search"]
            ),
            "page": paginator.get_page(request.GET.get("page")),
            "total_income": total_income,
            "total_expenses": total_expenses,
            "net": total_income - total_expenses,
        },
    )


# --- Income -----------------------------------------------------------------


@login_required
def income_add(request):
    form = IncomeForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Income added.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Add income", "button": "Add income"},
    )


@login_required
def income_edit(request, pk):
    income = get_object_or_404(Income, pk=pk, user=request.user)
    form = IncomeForm(request.POST or None, instance=income, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Income updated.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Edit income", "button": "Save changes"},
    )


@login_required
def income_delete(request, pk):
    income = get_object_or_404(Income, pk=pk, user=request.user)
    if request.method == "POST":
        income.delete()
        messages.success(request, "Income deleted.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"item": income, "title": "Delete income"},
    )


# --- Expenses ---------------------------------------------------------------


def show_budget_warnings(request, expense):
    """After saving an expense, warn if a budget is nearly or fully spent."""
    for warning in expense_warnings(expense):
        messages.warning(request, warning)


@login_required
def expense_add(request):
    form = ExpenseForm(request.POST or None, user=request.user)
    if request.method == "POST" and form.is_valid():
        expense = form.save()
        messages.success(request, "Expense added.")
        show_budget_warnings(request, expense)
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Add expense", "button": "Add expense"},
    )


@login_required
def expense_edit(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    form = ExpenseForm(request.POST or None, instance=expense, user=request.user)
    if request.method == "POST" and form.is_valid():
        expense = form.save()
        messages.success(request, "Expense updated.")
        show_budget_warnings(request, expense)
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_form.html",
        {"form": form, "title": "Edit expense", "button": "Save changes"},
    )


@login_required
def expense_delete(request, pk):
    expense = get_object_or_404(Expense, pk=pk, user=request.user)
    if request.method == "POST":
        expense.delete()
        messages.success(request, "Expense deleted.")
        return redirect("transactions:list")
    return render(
        request,
        "transactions/transaction_confirm_delete.html",
        {"item": expense, "title": "Delete expense"},
    )


# --- Categories -------------------------------------------------------------


@login_required
def category_list(request):
    categories = request.user.categories.annotate(
        income_count=Count("incomes", distinct=True),
        expense_count=Count("expenses", distinct=True),
    ).order_by("name")
    return render(
        request,
        "transactions/category_list.html",
        {
            "expense_categories": categories.filter(kind=Category.Kind.EXPENSE),
            "income_sources": categories.filter(kind=Category.Kind.INCOME),
        },
    )


@login_required
def category_add(request):
    form = CategoryForm(
        request.POST or None,
        user=request.user,
        initial={"kind": request.GET.get("kind", Category.Kind.EXPENSE)},
    )
    if request.method == "POST" and form.is_valid():
        category = form.save()
        messages.success(request, f"{category.name} added.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_form.html",
        {"form": form, "title": "Add category", "button": "Add category"},
    )


@login_required
def category_edit(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    form = CategoryForm(request.POST or None, instance=category, user=request.user)
    if request.method == "POST" and form.is_valid():
        form.save()
        messages.success(request, "Category renamed.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_form.html",
        {"form": form, "title": "Rename category", "button": "Save changes"},
    )


@login_required
def category_delete(request, pk):
    category = get_object_or_404(Category, pk=pk, user=request.user)
    if category.incomes.exists() or category.expenses.exists():
        messages.error(
            request,
            f"{category.name} is used by your transactions, so it cannot be "
            "deleted. Move those transactions to another category first.",
        )
        return redirect("transactions:category_list")

    if request.method == "POST":
        category.delete()
        messages.success(request, f"{category.name} deleted.")
        return redirect("transactions:category_list")
    return render(
        request,
        "transactions/category_confirm_delete.html",
        {"category": category, "budget_count": category.budgets.count()},
    )
