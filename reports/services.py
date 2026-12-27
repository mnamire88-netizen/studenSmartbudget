"""Prepares the numbers behind the six-month chart on the reports page."""

from transactions.services import get_total, in_month, shift_month


def round_up(value):
    """
    Round up to a tidy number for the top of the chart: 1,340 becomes 2,000.

    Every result is a multiple of 10, so the halfway line is a whole number too.
    """
    size = 10
    while value > size * 10:
        size *= 10
    for step in [1, 2, 4, 6, 8, 10]:
        if value <= step * size:
            return step * size


def monthly_trend(user, last_month, count=6):
    """Income and expenses for several months, ending with last_month."""
    months = []
    for offset in range(count - 1, -1, -1):
        month = shift_month(last_month, -offset)
        income = get_total(in_month(user.incomes.all(), month))
        expenses = get_total(in_month(user.expenses.all(), month))
        months.append(
            {
                "month": month,
                "income": income,
                "expenses": expenses,
                "net": income - expenses,
            }
        )

    # Column heights are percentages of the top of the chart.
    top = round_up(max(max(m["income"], m["expenses"]) for m in months))
    for m in months:
        m["income_height"] = round(m["income"] * 100 / top, 1)
        m["expenses_height"] = round(m["expenses"] * 100 / top, 1)

    return {"months": months, "top": top, "middle": top // 2}
