from django.conf import settings
from django.db.models.signals import post_save
from django.dispatch import receiver

from .models import Category

DEFAULT_INCOME_SOURCES = [
    "Monthly Allowance",
    "Scholarship",
    "Part-time Work",
    "Family Support",
    "Other Income",
]

DEFAULT_EXPENSE_CATEGORIES = [
    "Food",
    "Transportation",
    "Education",
    "Accommodation",
    "Internet",
    "Personal Expenses",
    "Entertainment",
    "Other",
]


@receiver(post_save, sender=settings.AUTH_USER_MODEL)
def create_default_categories(sender, instance, created, raw, **kwargs):
    """Give every new student a starting set of sources and categories."""
    if not created or raw:
        return

    categories = [
        Category(user=instance, kind=Category.Kind.INCOME, name=name)
        for name in DEFAULT_INCOME_SOURCES
    ]
    categories += [
        Category(user=instance, kind=Category.Kind.EXPENSE, name=name)
        for name in DEFAULT_EXPENSE_CATEGORIES
    ]
    Category.objects.bulk_create(categories)
