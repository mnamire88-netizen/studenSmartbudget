from django.contrib.auth.models import User
from django.test import Client, TestCase
from django.urls import reverse

from .models import StudentProfile

REGISTRATION = {
    "first_name": "Amina",
    "last_name": "Otieno",
    "email": "amina@example.com",
    "student_id": "S-100",
    "university": "Example University",
    "username": "amina",
    "password1": "Library-Card-42",
    "password2": "Library-Card-42",
}


class RegistrationTests(TestCase):
    def register(self, **changes):
        return self.client.post(
            reverse("accounts:register"), {**REGISTRATION, **changes}
        )

    def test_registration_creates_account_profile_and_categories(self):
        response = self.register()

        self.assertRedirects(response, reverse("dashboard:home"))
        user = User.objects.get(username="amina")
        self.assertEqual(user.profile.student_id, "S-100")
        self.assertEqual(user.profile.university, "Example University")
        self.assertEqual(user.categories.filter(kind="income").count(), 5)
        self.assertEqual(user.categories.filter(kind="expense").count(), 8)

    def test_password_is_stored_as_a_hash(self):
        self.register()
        user = User.objects.get(username="amina")
        self.assertNotIn("Library-Card-42", user.password)
        self.assertTrue(user.check_password("Library-Card-42"))

    def test_weak_password_is_rejected(self):
        for password in ["12345678", "password", "short1"]:
            with self.subTest(password=password):
                response = self.register(password1=password, password2=password)
                self.assertEqual(response.status_code, 200)
                self.assertTrue(response.context["form"].errors["password2"])
        self.assertFalse(User.objects.exists())

    def test_different_passwords_are_rejected(self):
        response = self.register(password2="Something-Else-42")
        self.assertIn("password2", response.context["form"].errors)

    def test_email_and_student_id_must_be_unique(self):
        self.register()
        self.client.logout()
        response = self.register(username="second", email="AMINA@example.com")
        self.assertIn("email", response.context["form"].errors)
        self.assertIn("student_id", response.context["form"].errors)
        self.assertEqual(User.objects.count(), 1)


class LoginTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user("amina", password="Library-Card-42")

    def test_login_and_logout(self):
        response = self.client.post(
            reverse("accounts:login"),
            {"username": "amina", "password": "Library-Card-42"},
        )
        self.assertRedirects(response, reverse("dashboard:home"))

        response = self.client.post(reverse("accounts:logout"))
        self.assertRedirects(response, reverse("accounts:login"))
        self.assertEqual(self.client.get(reverse("dashboard:home")).status_code, 302)

    def test_wrong_password_is_rejected(self):
        response = self.client.post(
            reverse("accounts:login"), {"username": "amina", "password": "wrong"}
        )
        self.assertEqual(response.status_code, 200)
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_link_cannot_be_triggered_with_get(self):
        self.client.force_login(self.user)
        self.assertEqual(self.client.get(reverse("accounts:logout")).status_code, 405)

    def test_private_pages_send_visitors_to_login(self):
        pages = [
            reverse("dashboard:home"),
            reverse("accounts:profile"),
            reverse("accounts:profile_edit"),
            reverse("accounts:password_change"),
            reverse("transactions:list"),
            reverse("transactions:income_add"),
            reverse("transactions:income_edit", args=[1]),
            reverse("transactions:income_delete", args=[1]),
            reverse("transactions:expense_add"),
            reverse("transactions:expense_edit", args=[1]),
            reverse("transactions:expense_delete", args=[1]),
            reverse("transactions:category_list"),
            reverse("transactions:category_add"),
            reverse("transactions:category_edit", args=[1]),
            reverse("transactions:category_delete", args=[1]),
            reverse("budgets:list"),
            reverse("budgets:monthly_add"),
            reverse("budgets:category_add"),
            reverse("budgets:edit", args=[1]),
            reverse("budgets:delete", args=[1]),
            reverse("reports:monthly"),
        ]
        for page in pages:
            with self.subTest(page=page):
                response = self.client.get(page)
                self.assertRedirects(
                    response,
                    f"{reverse('accounts:login')}?next={page}",
                    fetch_redirect_response=False,
                )

    def test_pages_are_never_stored_by_browsers_or_proxies(self):
        response = self.client.get(reverse("accounts:register"))
        self.assertIn("no-store", response["Cache-Control"])
        self.client.force_login(self.user)
        response = self.client.get(reverse("dashboard:home"))
        self.assertIn("no-store", response["Cache-Control"])
        self.assertIn("private", response["Cache-Control"])

    def test_forms_without_a_csrf_token_are_refused(self):
        client = Client(enforce_csrf_checks=True)
        client.force_login(self.user)
        response = client.post(reverse("transactions:income_add"), {"amount": "10"})
        self.assertEqual(response.status_code, 403)


class ProfileTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            "amina", email="amina@example.com", password="Library-Card-42"
        )
        cls.other = User.objects.create_user("brian", email="brian@example.com")
        StudentProfile.objects.filter(user=cls.other).update(student_id="S-200")

    def setUp(self):
        self.client.force_login(self.user)

    def edit(self, **changes):
        data = {
            "first_name": "Amina",
            "last_name": "Otieno",
            "email": "amina@example.com",
            "phone": "",
            "student_id": "S-100",
            "university": "Example University",
            "course": "Economics",
        }
        return self.client.post(reverse("accounts:profile_edit"), {**data, **changes})

    def test_edit_profile(self):
        self.assertRedirects(self.edit(), reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertEqual(self.user.first_name, "Amina")
        self.assertEqual(self.user.profile.course, "Economics")

    def test_cannot_take_another_students_email_or_id(self):
        response = self.edit(email="brian@example.com")
        self.assertIn("email", response.context["form"].errors)
        response = self.edit(student_id="S-200")
        self.assertContains(response, "This student ID is already registered.")

    def test_change_password(self):
        response = self.client.post(
            reverse("accounts:password_change"),
            {
                "old_password": "Library-Card-42",
                "new_password1": "Reading-Room-77",
                "new_password2": "Reading-Room-77",
            },
        )
        self.assertRedirects(response, reverse("accounts:profile"))
        self.user.refresh_from_db()
        self.assertTrue(self.user.check_password("Reading-Room-77"))
