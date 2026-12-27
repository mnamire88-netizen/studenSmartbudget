from django.contrib import admin

from .models import Category, Expense, Income


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ["name", "kind", "user"]
    list_filter = ["kind"]
    search_fields = ["name", "user__username"]


@admin.register(Income)
class IncomeAdmin(admin.ModelAdmin):
    list_display = ["user", "source", "amount", "date", "description"]
    list_filter = ["date"]
    search_fields = ["user__username", "description"]
    date_hierarchy = "date"


@admin.register(Expense)
class ExpenseAdmin(admin.ModelAdmin):
    list_display = ["user", "category", "amount", "date", "description"]
    list_filter = ["date"]
    search_fields = ["user__username", "description"]
    date_hierarchy = "date"
