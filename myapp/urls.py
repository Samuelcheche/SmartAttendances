from django.urls import path

from . import views

urlpatterns = [
    path("", views.login_view, name="home"),
    path("login/", views.login_view, name="login"),
    path("logout/", views.logout_view, name="logout"),
    path("register/", views.register, name="register"),
    path("index/", views.index, name="index"),
    path("docs/", views.docs, name="docs"),
    path("kiosk/", views.kiosk, name="kiosk"),
    path("kiosk/check-in/", views.check_in, name="check_in"),
    path("lecturer/", views.lecturer, name="lecturer"),
    path("lecturer/session/start/", views.start_session, name="start_session"),
    path("lecturer/session/close/", views.close_session, name="close_session"),
    path(
        "lecturer/attendance/<int:student_id>/",
        views.override_attendance,
        name="override_attendance",
    ),
    path("student/", views.student, name="student"),
    path(
        "student/attendance/check-in/",
        views.check_in,
        {"return_to": "student"},
        name="student_check_in",
    ),
    path("student/consent/", views.update_consent, name="update_consent"),
    path(
        "student/attendance/<int:record_id>/dispute/",
        views.submit_dispute,
        name="submit_dispute",
    ),
]
