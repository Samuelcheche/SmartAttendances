from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase
from django.urls import reverse
from django.utils import timezone

from .forms import StudentRegistrationForm
from .models import (
    AttendanceRecord,
    AttendanceSession,
    StudentProfile,
)


User = get_user_model()


class StudentAccountTests(TestCase):
    def test_registration_password_requires_letters_and_numbers(self):
        registration_data = {
            "account_type": "student",
            "name": "Amina Wanjiru",
            "email": "amina@example.edu",
            "registration_number": "CS/001/2026",
            "pin": "4821",
        }

        for password in ("OnlyLetters!", "12345678"):
            with self.subTest(password=password):
                form = StudentRegistrationForm(
                    {
                        **registration_data,
                        "password": password,
                        "confirm_password": password,
                    }
                )
                self.assertFalse(form.is_valid())
                self.assertIn(
                    "Password must contain at least one letter and one number.",
                    form.errors["password"],
                )

    def test_registration_page_has_no_camera_capture_controls(self):
        response = self.client.get(reverse("register"))

        self.assertNotContains(response, "getUserMedia")
        self.assertNotContains(response, "Capture photo")

    def test_registration_creates_account_and_logs_in(self):
        response = self.client.post(
            reverse("register"),
            {
                "name": "Amina Wanjiru",
                "email": "amina@example.edu",
                "registration_number": "CS/001/2026",
                "pin": "4821",
                "password": "Strong-Uncommon-Pass-728!",
                "confirm_password": "Strong-Uncommon-Pass-728!",
            },
        )

        self.assertRedirects(response, reverse("student"))
        user = User.objects.get(email="amina@example.edu")
        self.assertTrue(user.check_password("Strong-Uncommon-Pass-728!"))
        self.assertEqual(user.student_profile.registration_number, "CS/001/2026")
        self.assertNotEqual(user.student_profile.pin_hash, "4821")
        self.assertEqual(self.client.get(reverse("student")).status_code, 200)

    def test_registration_and_login_accept_non_email_sign_in_id(self):
        self.assertNotContains(self.client.get(reverse("register")), 'type="email"')
        self.assertNotContains(self.client.get(reverse("login")), 'type="email"')

        response = self.client.post(
            reverse("register"),
            {
                "name": "Amina Wanjiru",
                "email": "student-id",
                "registration_number": "CS/006/2026",
                "pin": "4821",
                "password": "Strong-Uncommon-Pass-728!",
                "confirm_password": "Strong-Uncommon-Pass-728!",
            },
        )

        self.assertRedirects(response, reverse("student"))
        self.client.logout()

        response = self.client.post(
            reverse("login"),
            {"email": "STUDENT-ID", "password": "Strong-Uncommon-Pass-728!"},
        )

        self.assertRedirects(response, reverse("student"))

    def test_lecturer_registration_creates_pending_request_without_staff_access(self):
        response = self.client.post(
            reverse("register"),
            {
                "account_type": "lecturer",
                "name": "Lydia Lecturer",
                "email": "lydia@example.com",
                "password": "Strong-Uncommon-Pass-728!",
                "confirm_password": "Strong-Uncommon-Pass-728!",
            },
        )

        self.assertRedirects(response, reverse("index"))
        user = User.objects.get(email="lydia@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(hasattr(user, "student_profile"))
        self.assertFalse(user.lecturer_profile.is_approved)
        self.assertEqual(self.client.get(reverse("lecturer")).status_code, 302)
        self.assertContains(
            self.client.get(reverse("index")),
            "awaiting administrator approval",
        )

    def test_admin_registration_creates_pending_request_without_admin_access(self):
        response = self.client.post(
            reverse("register"),
            {
                "account_type": "admin",
                "name": "Ari Administrator",
                "email": "ari@example.com",
                "password": "Strong-Uncommon-Pass-728!",
                "confirm_password": "Strong-Uncommon-Pass-728!",
            },
        )

        self.assertRedirects(response, reverse("index"))
        user = User.objects.get(email="ari@example.com")
        self.assertFalse(user.is_staff)
        self.assertFalse(user.is_superuser)
        self.assertFalse(user.admin_profile.is_approved)

    def test_duplicate_email_is_rejected(self):
        User.objects.create_user(
            username="existing@example.edu",
            email="existing@example.edu",
            password="Strong-Uncommon-Pass-728!",
        )
        response = self.client.post(
            reverse("register"),
            {
                "name": "Existing User",
                "email": "EXISTING@example.edu",
                "registration_number": "CS/002/2026",
                "pin": "1234",
                "password": "Another-Strong-Password-728!",
                "confirm_password": "Another-Strong-Password-728!",
            },
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "An account already exists")

    def test_dashboard_requires_login_and_login_uses_email(self):
        user = User.objects.create_user(
            username="student@example.edu",
            email="student@example.edu",
            password="Strong-Uncommon-Pass-728!",
        )
        StudentProfile.objects.create(
            user=user,
            registration_number="CS/003/2026",
            pin_hash=make_password("1234"),
        )

        response = self.client.get(reverse("index"))
        self.assertRedirects(response, f"{reverse('login')}?next={reverse('index')}")
        response = self.client.post(
            reverse("login"),
            {"email": "STUDENT@example.edu", "password": "Strong-Uncommon-Pass-728!"},
        )
        self.assertRedirects(response, reverse("student"))

    def test_lecturer_login_redirects_to_lecturer_page(self):
        User.objects.create_user(
            username="lecturer@example.edu",
            email="lecturer@example.edu",
            password="Strong-Uncommon-Pass-728!",
            is_staff=True,
        )

        response = self.client.post(
            reverse("login"),
            {"email": "lecturer@example.edu", "password": "Strong-Uncommon-Pass-728!"},
        )

        self.assertRedirects(response, reverse("lecturer"))

    def test_admin_login_redirects_to_admin_page(self):
        User.objects.create_superuser(
            username="admin@example.edu",
            email="admin@example.edu",
            password="Strong-Uncommon-Pass-728!",
        )

        response = self.client.post(
            reverse("login"),
            {"email": "admin@example.edu", "password": "Strong-Uncommon-Pass-728!"},
        )

        self.assertRedirects(response, reverse("admin:index"))

    def test_student_is_redirected_from_non_student_pages(self):
        user = User.objects.create_user(
            username="student-only@example.edu",
            email="student-only@example.edu",
            password="Strong-Uncommon-Pass-728!",
        )
        StudentProfile.objects.create(
            user=user,
            registration_number="CS/005/2026",
            pin_hash=make_password("1234"),
        )
        self.client.force_login(user)

        for page in ("index", "docs", "login", "register"):
            with self.subTest(page=page):
                response = self.client.get(reverse(page))
                self.assertRedirects(
                    response,
                    reverse("student"),
                    fetch_redirect_response=False,
                )

        self.assertEqual(self.client.get(reverse("kiosk")).status_code, 200)


class KioskAttendanceTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username="student@example.edu",
            email="student@example.edu",
            password="Strong-Uncommon-Pass-728!",
        )
        StudentProfile.objects.create(
            user=self.user,
            registration_number="CS/004/2026",
            pin_hash=make_password("4821"),
        )
        self.client.force_login(self.user)
        self.session = AttendanceSession.objects.create(started_at=timezone.now())

    def school_id_photo(self, contents=b"\xff\xd8\xff\xe0\x00\x10JFIF\x00\x01"):
        return SimpleUploadedFile(
            "school-id.jpg", contents, content_type="image/jpeg"
        )

    def test_valid_id_and_pin_records_one_attendance(self):
        response = self.client.post(
            reverse("check_in"),
            {"pin": "4821", "id_photo": self.school_id_photo()},
        )
        self.assertRedirects(response, reverse("kiosk"))
        self.assertEqual(AttendanceRecord.objects.filter(session=self.session).count(), 1)

        duplicate_response = self.client.post(
            reverse("check_in"),
            {"pin": "4821", "id_photo": self.school_id_photo()},
        )
        self.assertRedirects(duplicate_response, reverse("kiosk"))
        self.assertEqual(AttendanceRecord.objects.filter(session=self.session).count(), 1)

    def test_check_in_records_only_the_signed_in_student(self):
        other_user = User.objects.create_user(
            username="other-student@example.edu",
            email="other-student@example.edu",
            password="Another-Strong-Password-728!",
        )
        StudentProfile.objects.create(
            user=other_user,
            registration_number="CS/999/2026",
            pin_hash=make_password("5678"),
        )

        self.client.post(
            reverse("check_in"),
            {
                "registration_number": "CS/999/2026",
                "pin": "4821",
                "id_photo": self.school_id_photo(),
            },
        )

        record = AttendanceRecord.objects.get(session=self.session)
        self.assertEqual(record.student, self.user)

    def test_invalid_pin_does_not_record_attendance(self):
        self.client.post(
            reverse("check_in"),
            {"pin": "0000", "id_photo": self.school_id_photo()},
        )
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_check_in_requires_a_valid_photo(self):
        response = self.client.post(reverse("check_in"), {"pin": "4821"})

        self.assertRedirects(response, reverse("kiosk"))
        self.assertFalse(AttendanceRecord.objects.exists())

        response = self.client.post(
            reverse("check_in"),
            {
                "pin": "4821",
                "id_photo": self.school_id_photo(b"not an image"),
            },
        )

        self.assertRedirects(response, reverse("kiosk"))
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_closed_session_rejects_check_in(self):
        self.session.closed_at = timezone.now()
        self.session.save(update_fields=("closed_at",))

        self.client.post(
            reverse("check_in"),
            {"pin": "4821", "id_photo": self.school_id_photo()},
        )
        self.assertFalse(AttendanceRecord.objects.exists())

    def test_lecturer_sees_present_student_count_for_active_session(self):
        AttendanceRecord.objects.create(
            session=self.session,
            student=self.user,
            status=AttendanceRecord.PRESENT,
            method=AttendanceRecord.ID_PIN,
        )
        lecturer_user = User.objects.create_user(
            username="lecturer@example.edu",
            email="lecturer@example.edu",
            password="Strong-Uncommon-Pass-728!",
            is_staff=True,
        )
        self.client.force_login(lecturer_user)

        response = self.client.get(reverse("lecturer"))

        self.assertEqual(response.context["attendance_count"], 1)
        self.assertContains(response, "Students present (on time or late): 1")
