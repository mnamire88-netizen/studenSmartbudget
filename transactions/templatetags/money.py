from decimal import Decimal

from django import template
from django.conf import settings

register = template.Library()


@register.filter
def money(value):
    """Format an amount for display: 1234.5 becomes $1,234.50."""
    amount = Decimal(value).quantize(Decimal("0.01"))
    sign = "-" if amount < 0 else ""
    return f"{sign}{settings.CURRENCY_SYMBOL}{abs(amount):,.2f}"


@register.filter
def money_short(value):
    """Format a round amount without cents, for chart axes: $1,200."""
    return f"{settings.CURRENCY_SYMBOL}{Decimal(value):,.0f}"
