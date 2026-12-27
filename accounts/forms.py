from django import forms
from django.contrib.auth.forms import UserCreationForm
from django.contrib.auth.models import User
from django.db import transaction

from .models import StudentProfile


def check_email_is_free(email, current_user=None):
    """Raise an error if another account already uses this email address."""
    matches = User.objects.filter(email__iexact=email)
    if current_user is not None:
        matches = matches.exclude(pk=current_user.pk)
    if matches.exists():
        raise forms.ValidationError("An account with this email already exists.")
    return email


class RegisterForm(UserCreationForm):
    """
    Creates the login account and fills in the student profile.

    UserCreationForm already checks that the username is unique, that both
    passwords match, and that the password is strong enough. It also hashes
    the password, so the plain text is never stored.
    """

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()
    student_id = forms.CharField(label="Student ID", max_length=30)
    university = forms.CharField(max_length=120)

    field_order = [
        "first_name",
        "last_name",
        "email",
        "student_id",
        "university",
        "username",
        "password1",
        "password2",
    ]

    class Meta(UserCreationForm.Meta):
        model = User
        fields = ["username", "first_name", "last_name", "email"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].widget.attrs.pop("autofocus", None)
        self.fields["first_name"].widget.attrs.update(
            {"autofocus": True, "autocomplete": "given-name"}
        )
        self.fields["last_name"].widget.attrs["autocomplete"] = "family-name"
        self.fields["email"].widget.attrs["autocomplete"] = "email"
        self.fields["username"].help_text = "Letters, numbers and @ . + - _ only."

    def clean_email(self):
        return check_email_is_free(self.cleaned_data["email"])

    def clean_student_id(self):
        student_id = self.cleaned_data["student_id"]
        if StudentProfile.objects.filter(student_id=student_id).exists():
            raise forms.ValidationError("This student ID is already registered.")
        return student_id

    @transaction.atomic
    def save(self, commit=True):
        # Saving the user also creates the profile (see accounts/signals.py).
        user = super().save()
        user.profile.student_id = self.cleaned_data["student_id"]
        user.profile.university = self.cleaned_data["university"]
        user.profile.save()
        return user


class ProfileForm(forms.ModelForm):
    """Edits the student profile together with the name and email on the User."""

    first_name = forms.CharField(max_length=150)
    last_name = forms.CharField(max_length=150)
    email = forms.EmailField()

    field_order = [
        "first_name",
        "last_name",
        "email",
        "phone",
        "student_id",
        "university",
        "course",
    ]

    class Meta:
        model = StudentProfile
        fields = ["student_id", "university", "course", "phone"]

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        user = self.instance.user
        self.fields["first_name"].initial = user.first_name
        self.fields["last_name"].initial = user.last_name
        self.fields["email"].initial = user.email

    def clean_email(self):
        return check_email_is_free(
            self.cleaned_data["email"], current_user=self.instance.user
        )

    @transaction.atomic
    def save(self, commit=True):
        user = self.instance.user
        user.first_name = self.cleaned_data["first_name"]
        user.last_name = self.cleaned_data["last_name"]
        user.email = self.cleaned_data["email"]
        user.save()
        return super().save()
