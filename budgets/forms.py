from django import forms

from transactions.forms import MonthField
from transactions.models import Category

from .models import Budget


class MonthlyBudgetForm(forms.ModelForm):
    """Sets the limit for all spending in one month."""

    month = MonthField()

    class Meta:
        model = Budget
        fields = ["month", "amount"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user
        self.fields["amount"].widget.attrs["min"] = "0.01"

    def clean(self):
        data = super().clean()
        month = data.get("month")
        category = data.get("category")

        # The category form needs a category before duplicates can be checked.
        if not month or ("category" in self.fields and not category):
            return data

        duplicates = Budget.objects.filter(
            user=self.instance.user, month=month, category=category
        ).exclude(pk=self.instance.pk)
        if duplicates.exists():
            name = f"{category.name} budget" if category else "monthly budget"
            raise forms.ValidationError(
                f"You already have a {name} for {month:%B %Y}. Edit that one instead."
            )
        return data


class CategoryBudgetForm(MonthlyBudgetForm):
    """Sets the limit for one expense category in one month."""

    class Meta(MonthlyBudgetForm.Meta):
        fields = ["month", "category", "amount"]

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, user=user, **kwargs)
        field = self.fields["category"]
        field.queryset = user.categories.filter(kind=Category.Kind.EXPENSE)
        field.required = True
        field.empty_label = "Choose one"
