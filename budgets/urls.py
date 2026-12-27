from django.urls import path

from . import views

app_name = "budgets"

urlpatterns = [
    path("", views.budget_list, name="list"),
    path("monthly/add/", views.monthly_budget_add, name="monthly_add"),
    path("category/add/", views.category_budget_add, name="category_add"),
    path("<int:pk>/edit/", views.budget_edit, name="edit"),
    path("<int:pk>/delete/", views.budget_delete, name="delete"),
]
