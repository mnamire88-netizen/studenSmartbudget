from django import forms
from django.utils import timezone

from .models import Category, Expense, Income


class MonthField(forms.DateField):
    """A month picker. The value is the first day of the chosen month."""

    widget = forms.DateInput(
        format="%Y-%m", attrs={"type": "month", "placeholder": "YYYY-MM"}
    )
    input_formats = ["%Y-%m"]
    default_error_messages = {"invalid": "Enter the month as YYYY-MM."}

    def clean(self, value):
        month = super().clean(value)
        if month and not 2000 <= month.year <= 2100:
            raise forms.ValidationError("Choose a year between 2000 and 2100.")
        return month


class TransactionForm(forms.ModelForm):
    """Shared behaviour of the income and expense forms."""

    category_field = None  # set by each child form
    category_kind = None

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        # The owner always comes from the logged-in user, never from the form.
        self.instance.user = user

        # Offer only this student's own categories. Django also rejects any
        # other category ID that is sent by editing the page.
        field = self.fields[self.category_field]
        field.queryset = user.categories.filter(kind=self.category_kind)
        field.empty_label = "Choose one"

        self.fields["amount"].widget.attrs.update({"min": "0.01", "autofocus": True})
        self.fields["date"].widget.attrs["max"] = timezone.localdate().isoformat()


class IncomeForm(TransactionForm):
    category_field = "source"
    category_kind = Category.Kind.INCOME

    class Meta:
        model = Income
        fields = ["amount", "source", "date", "description"]
        labels = {"source": "Income source", "description": "Description (optional)"}
        widgets = {"date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


class ExpenseForm(TransactionForm):
    category_field = "category"
    category_kind = Category.Kind.EXPENSE

    class Meta:
        model = Expense
        fields = ["amount", "category", "date", "description"]
        labels = {"description": "Description (optional)"}
        widgets = {"date": forms.DateInput(format="%Y-%m-%d", attrs={"type": "date"})}


class CategoryForm(forms.ModelForm):
    class Meta:
        model = Category
        fields = ["kind", "name"]
        labels = {"kind": "Type"}

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.instance.user = user
        self.fields["name"].widget.attrs["autofocus"] = True
        # The type cannot change later: existing records depend on it.
        if self.instance.pk:
            del self.fields["kind"]

    def clean(self):
        data = super().clean()
        kind = data.get("kind") or self.instance.kind
        name = data.get("name")
        if kind and name:
            same_name = Category.objects.filter(
                user=self.instance.user, kind=kind, name__iexact=name
            ).exclude(pk=self.instance.pk)
            if same_name.exists():
                self.add_error("name", "You already have a category with this name.")
        return data


class TransactionFilterForm(forms.Form):
    """The search bar above the transaction list."""

    TYPES = [("", "All"), ("income", "Income"), ("expense", "Expenses")]

    type = forms.ChoiceField(choices=TYPES, required=False, widget=forms.HiddenInput)
    month = MonthField(required=False)
    category = forms.ChoiceField(required=False)
    search = forms.CharField(
        required=False,
        max_length=100,
        widget=forms.TextInput(
            attrs={"type": "search", "placeholder": "Description or category"}
        ),
    )

    def __init__(self, *args, user, **kwargs):
        super().__init__(*args, **kwargs)
        self.categories = {str(c.pk): c for c in user.categories.all()}
        groups = {Category.Kind.INCOME: [], Category.Kind.EXPENSE: []}
        for pk, category in self.categories.items():
            groups[category.kind].append((pk, category.name))
        self.fields["category"].choices = [
            ("", "All categories"),
            ("Income sources", groups[Category.Kind.INCOME]),
            ("Expense categories", groups[Category.Kind.EXPENSE]),
        ]

    def clean_category(self):
        """Replace the chosen ID with the Category itself."""
        return self.categories.get(self.cleaned_data["category"])
