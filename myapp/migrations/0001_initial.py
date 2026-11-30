import datetime

import django.db.models.deletion
from django.conf import settings
from django.db import migrations, models
import django.utils.timezone


class Migration(migrations.Migration):
    initial = True

    dependencies = [
        migrations.swappable_dependency(settings.AUTH_USER_MODEL),
    ]

    operations = [
        migrations.CreateModel(
            name="AttendanceSession",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("unit_code", models.CharField(default="CSC201", max_length=20)),
                ("unit_name", models.CharField(default="Data Structures and Algorithms", max_length=120)),
                ("hall", models.CharField(default="Main Lecture Hall A", max_length=120)),
                ("late_after", models.TimeField(default=datetime.time(8, 15))),
                ("started_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("closed_at", models.DateTimeField(blank=True, null=True)),
            ],
        ),
        migrations.CreateModel(
            name="StudentProfile",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("registration_number", models.CharField(max_length=32, unique=True)),
                ("pin_hash", models.CharField(max_length=128)),
                ("biometric_consent", models.BooleanField(default=False)),
                ("consent_updated_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("user", models.OneToOneField(on_delete=django.db.models.deletion.CASCADE, related_name="student_profile", to=settings.AUTH_USER_MODEL)),
            ],
        ),
        migrations.CreateModel(
            name="AttendanceRecord",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("status", models.CharField(choices=[("present", "Present"), ("late", "Late"), ("absent", "Absent"), ("excused", "Excused")], max_length=10)),
                ("method", models.CharField(choices=[("id_pin", "Student ID and PIN"), ("manual", "Lecturer correction")], max_length=10)),
                ("marked_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("override_reason", models.TextField(blank=True)),
                ("session", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="records", to="myapp.attendancesession")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance_records", to=settings.AUTH_USER_MODEL)),
            ],
            options={
                "ordering": ("-marked_at",),
                "constraints": [models.UniqueConstraint(fields=("session", "student"), name="unique_attendance_per_session")],
            },
        ),
        migrations.CreateModel(
            name="AttendanceDispute",
            fields=[
                ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
                ("reason", models.TextField()),
                ("created_at", models.DateTimeField(default=django.utils.timezone.now)),
                ("is_resolved", models.BooleanField(default=False)),
                ("record", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="disputes", to="myapp.attendancerecord")),
                ("student", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attendance_disputes", to=settings.AUTH_USER_MODEL)),
            ],
        ),
    ]
