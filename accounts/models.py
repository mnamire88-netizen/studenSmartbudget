from django.conf import settings
from django.db import models
from django.db.models import Q


class StudentProfile(models.Model):
    """Extra details about a student. Login details stay in Django's User model."""

    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    student_id = models.CharField("student ID", max_length=30, blank=True)
    university = models.CharField(max_length=120, blank=True)
    course = models.CharField("course or programme", max_length=120, blank=True)
    phone = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [
            # Two students cannot share an ID, but the ID may be left empty.
            models.UniqueConstraint(
                fields=["student_id"],
                condition=~Q(student_id=""),
                name="unique_student_id",
                violation_error_message="This student ID is already registered.",
            )
        ]

    def __str__(self):
        return self.user.get_full_name() or self.user.username
