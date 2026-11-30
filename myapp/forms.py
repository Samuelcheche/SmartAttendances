from django import forms
from django.contrib.auth.hashers import make_password
from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.core.validators import RegexValidator
from django.db import transaction

from .models import AdminProfile, LecturerProfile, StudentProfile


class StudentRegistrationForm(forms.Form):
    account_type = forms.ChoiceField(
        choices=(
            ("student", "Student"),
            ("lecturer", "Lecturer"),
            ("admin", "Admin"),
        ),
        label="I am registering as",
        required=False,
        initial="student",
    )
    name = forms.CharField(max_length=150, label="Full name")
    email = forms.CharField(max_length=150, label="Email or sign-in ID")
    registration_number = forms.CharField(
        max_length=32, label="Registration number", required=False
    )
    pin = forms.CharField(
        min_length=4,
        max_length=6,
        validators=[RegexValidator(r"^\d{4,6}$", "Enter a 4 to 6 digit PIN.")],
        widget=forms.PasswordInput,
        required=False,
    )
    password = forms.CharField(
        min_length=8,
        validators=[
            RegexValidator(
                r"^(?=.*[A-Za-z])(?=.*\d).+$",
                "Password must contain at least one letter and one number.",
            )
        ],
        widget=forms.PasswordInput,
        help_text="Use at least 8 characters, including one letter and one number.",
    )
    confirm_password = forms.CharField(widget=forms.PasswordInput)

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if User.objects.filter(email__iexact=email).exists():
            raise ValidationError("An account already exists for this sign-in ID.")
        return email

    def clean_registration_number(self):
        registration_number = self.cleaned_data["registration_number"].strip().upper()
        account_type = self.cleaned_data.get("account_type") or "student"
        if account_type != "student":
            return ""
        if StudentProfile.objects.filter(
            registration_number__iexact=registration_number
        ).exists():
            raise ValidationError("This registration number is already registered.")
        return registration_number

    def clean(self):
        cleaned_data = super().clean()
        account_type = cleaned_data.get("account_type") or "student"
        cleaned_data["account_type"] = account_type
        if account_type == "student":
            if not cleaned_data.get("registration_number"):
                self.add_error(
                    "registration_number", "This field is required for students."
                )
            if not cleaned_data.get("pin"):
                self.add_error("pin", "This field is required for students.")
        elif account_type in {"lecturer", "admin"}:
            cleaned_data["pin"] = ""

        password = cleaned_data.get("password")
        confirm_password = cleaned_data.get("confirm_password")
        if password and confirm_password and password != confirm_password:
            self.add_error("confirm_password", "The passwords do not match.")
        if password:
            candidate = User(
                username=cleaned_data.get("email", ""),
                email=cleaned_data.get("email", ""),
                first_name=cleaned_data.get("name", ""),
            )
            try:
                validate_password(password, user=candidate)
            except ValidationError as error:
                self.add_error("password", error)
        return cleaned_data

    @transaction.atomic
    def save(self):
        if not self.is_valid():
            raise ValueError("Cannot save an invalid student registration form.")
        name = self.cleaned_data["name"].strip()
        first_name, _, last_name = name.partition(" ")
        user = User.objects.create_user(
            username=self.cleaned_data["email"],
            email=self.cleaned_data["email"],
            first_name=first_name,
            last_name=last_name,
            password=self.cleaned_data["password"],
        )
        if self.cleaned_data["account_type"] == "student":
            StudentProfile.objects.create(
                user=user,
                registration_number=self.cleaned_data["registration_number"],
                pin_hash=make_password(self.cleaned_data["pin"]),
            )
        elif self.cleaned_data["account_type"] == "lecturer":
            LecturerProfile.objects.create(user=user)
        else:
            AdminProfile.objects.create(user=user)
        return user
