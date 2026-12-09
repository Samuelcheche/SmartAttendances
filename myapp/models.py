from django.conf import settings
from django.db import models
from datetime import time
from django.utils import timezone


class StudentProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="student_profile",
    )
    registration_number = models.CharField(max_length=32, unique=True)
    biometric_consent = models.BooleanField(default=False)
    consent_updated_at = models.DateTimeField(default=timezone.now)

    def __str__(self):
        return f"{self.registration_number} — {self.user.get_full_name()}"


class LecturerProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lecturer_profile",
    )
    requested_at = models.DateTimeField(default=timezone.now)
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        return f"Lecturer access request — {self.user.get_full_name() or self.user.email}"


class AdminProfile(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="admin_profile",
    )
    requested_at = models.DateTimeField(default=timezone.now)
    is_approved = models.BooleanField(default=False)

    def __str__(self):
        return f"Admin access request — {self.user.get_full_name() or self.user.email}"


class AttendanceSession(models.Model):
    unit_code = models.CharField(max_length=20, default="CSC201")
    unit_name = models.CharField(max_length=120, default="Data Structures and Algorithms")
    hall = models.CharField(max_length=120, default="Main Lecture Hall A")
    late_after = models.TimeField(default=time(8, 15))
    started_at = models.DateTimeField(default=timezone.now)
    closed_at = models.DateTimeField(null=True, blank=True)

    @property
    def is_open(self):
        return self.closed_at is None

    def __str__(self):
        return f"{self.unit_code} — {self.started_at:%Y-%m-%d %H:%M}"


class AttendanceRecord(models.Model):
    PRESENT = "present"
    LATE = "late"
    ABSENT = "absent"
    EXCUSED = "excused"
    STATUS_CHOICES = [
        (PRESENT, "Present"),
        (LATE, "Late"),
        (ABSENT, "Absent"),
        (EXCUSED, "Excused"),
    ]

    FACE_REG = "face_reg"
    ID_PIN = "id_pin"
    MANUAL = "manual"
    METHOD_CHOICES = [
        (FACE_REG, "Face photo and registration number"),
        (ID_PIN, "Legacy student ID and PIN"),
        (MANUAL, "Lecturer correction"),
    ]

    session = models.ForeignKey(
        AttendanceSession, on_delete=models.CASCADE, related_name="records"
    )
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_records"
    )
    status = models.CharField(max_length=10, choices=STATUS_CHOICES)
    method = models.CharField(max_length=10, choices=METHOD_CHOICES)
    marked_at = models.DateTimeField(default=timezone.now)
    override_reason = models.TextField(blank=True)

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=("session", "student"), name="unique_attendance_per_session"
            )
        ]
        ordering = ("-marked_at",)

    def __str__(self):
        return f"{self.student} — {self.session} ({self.status})"


class AttendanceDispute(models.Model):
    student = models.ForeignKey(
        settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="attendance_disputes"
    )
    record = models.ForeignKey(
        AttendanceRecord, on_delete=models.CASCADE, related_name="disputes"
    )
    reason = models.TextField()
    created_at = models.DateTimeField(default=timezone.now)
    is_resolved = models.BooleanField(default=False)

    def __str__(self):
        return f"Dispute by {self.student} for {self.record}"


