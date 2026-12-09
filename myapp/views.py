from datetime import time
from functools import wraps

from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.contrib.auth.decorators import login_required, user_passes_test
from django.contrib.auth.models import User
from django.db import IntegrityError, transaction
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .forms import StudentRegistrationForm
from .models import AttendanceDispute, AttendanceRecord, AttendanceSession, StudentProfile


def _is_student(user):
    return user.is_authenticated and hasattr(user, "student_profile")


def _is_lecturer(user):
    return user.is_authenticated and user.is_staff


def _is_valid_id_photo(photo):
    if photo.size == 0 or photo.size > 5 * 1024 * 1024:
        return False

    header = photo.read(12)
    photo.seek(0)
    return (
        header.startswith(b"\xff\xd8\xff")
        or header.startswith(b"\x89PNG\r\n\x1a\n")
        or (header[:4] == b"RIFF" and header[8:12] == b"WEBP")
        or (
            header[4:8] == b"ftyp"
            and header[8:12] in {b"heic", b"heix", b"hevc", b"mif1", b"msf1"}
        )
    )


def _students_use_student_area(view):
    @wraps(view)
    def wrapped(request, *args, **kwargs):
        if request.user.is_authenticated and _is_student(request.user):
            return redirect("student")
        return view(request, *args, **kwargs)

    return wrapped


def _landing_page(user):
    if user.is_superuser:
        return "admin:index"
    if user.is_staff:
        return "lecturer"
    if _is_student(user):
        return "student"
    return "index"


@_students_use_student_area
@login_required
def index(request):
    return render(request, "index.html")


@_students_use_student_area
def docs(request):
    return render(request, "docs.html")


def kiosk(request):
    active_session = AttendanceSession.objects.filter(closed_at__isnull=True).order_by(
        "-started_at"
    ).first()
    return render(request, "kiosk.html", {"active_session": active_session})


@login_required
@user_passes_test(_is_lecturer)
def lecturer(request):
    active_session = AttendanceSession.objects.filter(closed_at__isnull=True).order_by(
        "-started_at"
    ).first()
    students = StudentProfile.objects.select_related("user").order_by(
        "registration_number"
    )
    attendance = {}
    if active_session:
        attendance = {
            record.student_id: record
            for record in AttendanceRecord.objects.filter(session=active_session)
        }
    attendance_count = sum(
        record.status in (AttendanceRecord.PRESENT, AttendanceRecord.LATE)
        for record in attendance.values()
    )
    student_rows = [
        {"profile": profile, "record": attendance.get(profile.user_id)}
        for profile in students
    ]
    return render(
        request,
        "lecturer.html",
        {
            "active_session": active_session,
            "student_rows": student_rows,
            "attendance_count": attendance_count,
        },
    )


@_students_use_student_area
def login_view(request):
    if request.user.is_authenticated:
        return redirect(_landing_page(request.user))
    if request.method == "POST":
        email = request.POST.get("email", "").strip().lower()
        password = request.POST.get("password", "")
        username = User.objects.filter(email__iexact=email).values_list(
            "username", flat=True
        ).first()
        user = (
            authenticate(request, username=username, password=password)
            if username is not None
            else None
        )
        if user is not None:
            login(request, user)
            messages.success(request, "You are now logged in!")
            return redirect(_landing_page(user))
        messages.error(request, "Invalid sign-in ID or password.")
    return render(request, "login.html")


@_students_use_student_area
def register(request):
    if request.user.is_authenticated:
        return redirect(_landing_page(request.user))
    form = StudentRegistrationForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        try:
            with transaction.atomic():
                user = form.save()
        except IntegrityError:
            messages.error(
                request,
                "That sign-in ID or registration number is already registered. Please check and try again.",
            )
        else:
            login(request, user, backend="django.contrib.auth.backends.ModelBackend")
            account_type = form.cleaned_data["account_type"]
            if account_type == "lecturer":
                messages.success(
                    request,
                    "Your account has been created. Lecturer access is pending administrator approval.",
                )
            elif account_type == "admin":
                messages.success(
                    request,
                    "Your account has been created. Administrator access is pending approval.",
                )
            else:
                messages.success(request, "Your student account has been created.")
            return redirect(_landing_page(user))
    return render(request, "register.html", {"form": form})


@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)
        messages.success(request, "You have been signed out.")
    return redirect("login")


@login_required
@user_passes_test(_is_student)
def student(request):
    profile = request.user.student_profile
    records = AttendanceRecord.objects.filter(student=request.user).select_related(
        "session"
    )
    active_session = AttendanceSession.objects.filter(
        closed_at__isnull=True
    ).order_by("-started_at").first()
    active_record = (
        records.filter(session=active_session).first() if active_session else None
    )
    return render(
        request,
        "student.html",
        {
            "profile": profile,
            "records": records,
            "active_session": active_session,
            "active_record": active_record,
        },
    )


@login_required
@user_passes_test(_is_student)
def update_consent(request):
    if request.method == "POST":
        profile = request.user.student_profile
        profile.biometric_consent = request.POST.get("consent") == "true"
        profile.consent_updated_at = timezone.now()
        profile.save(update_fields=("biometric_consent", "consent_updated_at"))
        messages.success(
            request,
            "Biometric consent updated. This demo does not perform face recognition or retain camera images.",
        )
    return redirect("student")


@login_required
@user_passes_test(_is_student)
def submit_dispute(request, record_id):
    if request.method == "POST":
        record = get_object_or_404(
            AttendanceRecord, pk=record_id, student=request.user
        )
        reason = request.POST.get("reason", "").strip()
        if not reason:
            messages.error(request, "Please provide a reason for your dispute.")
        else:
            AttendanceDispute.objects.create(
                student=request.user, record=record, reason=reason
            )
            messages.success(request, "Your attendance dispute has been submitted.")
    return redirect("student")


@login_required
@user_passes_test(_is_student)
def check_in(request, return_to="kiosk"):
    if request.method != "POST":
        return redirect(return_to)

    profile = request.user.student_profile
    registration_number = request.POST.get("registration_number", "").strip()
    if registration_number.casefold() != profile.registration_number.casefold():
        messages.error(
            request, "Registration number does not match your signed-in account."
        )
        return redirect(return_to)

    photo = request.FILES.get("id_photo")
    if photo is None or not _is_valid_id_photo(photo):
        messages.error(
            request,
            "Upload a valid face photo (JPEG, PNG, WebP or HEIC) no larger than 5 MB.",
        )
        return redirect(return_to)

    active_session = AttendanceSession.objects.filter(closed_at__isnull=True).order_by(
        "-started_at"
    ).first()
    if active_session is None:
        messages.error(request, "There is no open attendance session.")
        return redirect(return_to)

    now = timezone.now()
    local_time = timezone.localtime(now).replace(tzinfo=None).time()
    status = (
        AttendanceRecord.LATE
        if local_time >= active_session.late_after
        else AttendanceRecord.PRESENT
    )
    try:
        with transaction.atomic():
            AttendanceRecord.objects.create(
                session=active_session,
                student=request.user,
                status=status,
                method=AttendanceRecord.FACE_REG,
                marked_at=now,
            )
    except IntegrityError:
        messages.error(request, "You have already been marked for this session.")
    else:
        messages.success(request, "Your attendance has been received.")
    return redirect(return_to)


@login_required
@user_passes_test(_is_lecturer)
def start_session(request):
    if request.method == "POST":
        unit_code = request.POST.get("unit_code", "").strip() or "CSC201"
        unit_name = request.POST.get("unit_name", "").strip() or "Data Structures and Algorithms"
        hall = request.POST.get("hall", "").strip() or "Main Lecture Hall A"
        if len(unit_code) > 20 or len(unit_name) > 120 or len(hall) > 120:
            messages.error(request, "Unit code, unit name, or lecture hall is too long.")
            return redirect("lecturer")
        with transaction.atomic():
            AttendanceSession.objects.filter(closed_at__isnull=True).update(
                closed_at=timezone.now()
            )
            AttendanceSession.objects.create(
                unit_code=unit_code,
                unit_name=unit_name,
                hall=hall,
                late_after=time(8, 15),
            )
        messages.success(request, "Attendance session started.")
    return redirect("lecturer")


@login_required
@user_passes_test(_is_lecturer)
def close_session(request):
    if request.method == "POST":
        AttendanceSession.objects.filter(closed_at__isnull=True).update(
            closed_at=timezone.now()
        )
        messages.success(request, "Attendance session closed.")
    return redirect("lecturer")


@login_required
@user_passes_test(_is_lecturer)
def override_attendance(request, student_id):
    if request.method == "POST":
        session = AttendanceSession.objects.filter(closed_at__isnull=True).order_by(
            "-started_at"
        ).first()
        status = request.POST.get("status", "")
        reason = request.POST.get("reason", "").strip()
        valid_statuses = {choice[0] for choice in AttendanceRecord.STATUS_CHOICES}
        if session is None:
            messages.error(request, "Start an attendance session before making corrections.")
        elif status not in valid_statuses or not reason:
            messages.error(request, "Choose a valid status and provide a correction reason.")
        else:
            student_user = get_object_or_404(
                StudentProfile, user_id=student_id
            ).user
            AttendanceRecord.objects.update_or_create(
                session=session,
                student=student_user,
                defaults={
                    "status": status,
                    "method": AttendanceRecord.MANUAL,
                    "marked_at": timezone.now(),
                    "override_reason": reason,
                },
            )
            messages.success(request, "Attendance correction saved.")
    return redirect("lecturer")
