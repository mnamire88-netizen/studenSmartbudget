from django.urls import path

from . import views

app_name = "transactions"

urlpatterns = [
    path("", views.transaction_list, name="list"),
    # Income
    path("income/add/", views.income_add, name="income_add"),
    path("income/<int:pk>/edit/", views.income_edit, name="income_edit"),
    path("income/<int:pk>/delete/", views.income_delete, name="income_delete"),
    # Expenses
    path("expense/add/", views.expense_add, name="expense_add"),
    path("expense/<int:pk>/edit/", views.expense_edit, name="expense_edit"),
    path("expense/<int:pk>/delete/", views.expense_delete, name="expense_delete"),
    # Categories
    path("categories/", views.category_list, name="category_list"),
    path("categories/add/", views.category_add, name="category_add"),
    path("categories/<int:pk>/edit/", views.category_edit, name="category_edit"),
    path("categories/<int:pk>/delete/", views.category_delete, name="category_delete"),
]
