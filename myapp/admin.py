from django.contrib import admin
from django.contrib.auth import get_user_model
from django.db import transaction

from .models import (
    AttendanceDispute,
    AttendanceRecord,
    AttendanceSession,
    AdminProfile,
    LecturerProfile,
    StudentProfile,
)


User = get_user_model()


@admin.register(StudentProfile)
class StudentProfileAdmin(admin.ModelAdmin):
    list_display = ("registration_number", "user", "biometric_consent")
    search_fields = ("registration_number", "user__email", "user__first_name", "user__last_name")


@admin.register(LecturerProfile)
class LecturerProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "requested_at", "is_approved")
    list_filter = ("is_approved",)
    search_fields = ("user__email", "user__first_name", "user__last_name")
    actions = ("approve_lecturer_requests",)

    @admin.action(description="Approve selected lecturer access requests")
    @transaction.atomic
    def approve_lecturer_requests(self, request, queryset):
        user_ids = list(
            queryset.filter(is_approved=False).values_list("user_id", flat=True)
        )
        LecturerProfile.objects.filter(user_id__in=user_ids).update(is_approved=True)
        User.objects.filter(pk__in=user_ids).update(is_staff=True)
        self.message_user(
            request, f"{len(user_ids)} lecturer access request(s) approved."
        )


@admin.register(AdminProfile)
class AdminProfileAdmin(admin.ModelAdmin):
    list_display = ("user", "requested_at", "is_approved")
    list_filter = ("is_approved",)
    search_fields = ("user__email", "user__first_name", "user__last_name")
    actions = ("approve_admin_requests",)

    @admin.action(description="Approve selected administrator access requests")
    @transaction.atomic
    def approve_admin_requests(self, request, queryset):
        user_ids = list(
            queryset.filter(is_approved=False).values_list("user_id", flat=True)
        )
        AdminProfile.objects.filter(user_id__in=user_ids).update(is_approved=True)
        User.objects.filter(pk__in=user_ids).update(is_staff=True, is_superuser=True)
        self.message_user(
            request, f"{len(user_ids)} administrator access request(s) approved."
        )


@admin.register(AttendanceSession)
class AttendanceSessionAdmin(admin.ModelAdmin):
    list_display = ("unit_code", "unit_name", "hall", "started_at", "closed_at")
    list_filter = ("unit_code",)


@admin.register(AttendanceRecord)
class AttendanceRecordAdmin(admin.ModelAdmin):
    list_display = ("student", "session", "status", "method", "marked_at")
    list_filter = ("status", "method")
    search_fields = ("student__email", "student__student_profile__registration_number")


@admin.register(AttendanceDispute)
class AttendanceDisputeAdmin(admin.ModelAdmin):
    list_display = ("student", "record", "created_at", "is_resolved")
    list_filter = ("is_resolved",)
