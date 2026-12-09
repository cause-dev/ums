from django.conf import settings
from django.db import IntegrityError, transaction
from django.test import TestCase

from django_ums.models import User


class UserModelTests(TestCase):
    def test_auth_user_model_setting(self):
        """AUTH_USER_MODEL should point to the custom User model."""
        self.assertEqual(settings.AUTH_USER_MODEL, "django_ums.User")
        self.assertEqual(User, User)

    def test_create_user(self):
        """A user should be created successfully."""
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPassword123!",
        )

        self.assertIsInstance(user, User)
        self.assertEqual(user.username, "testuser")
        self.assertEqual(user.email, "test@example.com")

    def test_display_name_defaults_to_empty_string(self):
        """display_name should default to an empty string."""
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPassword123!",
        )

        self.assertEqual(user.display_name, "")

    def test_is_verified_defaults_to_false(self):
        """New users should not be verified by default."""
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPassword123!",
        )

        self.assertFalse(user.is_verified)

    def test_create_user_with_custom_fields(self):
        """Custom fields should accept explicitly provided values."""
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPassword123!",
            display_name="Test User",
            is_verified=True,
        )

        self.assertEqual(user.display_name, "Test User")
        self.assertTrue(user.is_verified)

    def test_email_must_be_unique(self):
        """Two users should not be able to share the same email."""
        User.objects.create_user(
            username="user1",
            email="test@example.com",
            password="StrongPassword123!",
        )

        with self.assertRaises(IntegrityError), transaction.atomic():
            User.objects.create_user(
                username="second",
                email="test@example.com",
                password="test-password",
            )

    def test_password_is_hashed(self):
        """Passwords should not be stored as plain text."""
        password = "StrongPassword123!"

        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password=password,
        )

        self.assertNotEqual(user.password, password)

    def test_check_password(self):
        """check_password should validate the correct password."""
        user = User.objects.create_user(
            username="testuser",
            email="test@example.com",
            password="StrongPassword123!",
        )

        self.assertTrue(user.check_password("StrongPassword123!"))
        self.assertFalse(user.check_password("WrongPassword123!"))

    def test_create_superuser(self):
        """Superuser creation should set the expected permissions."""
        superuser = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="StrongPassword123!",
        )

        self.assertTrue(superuser.is_superuser)
        self.assertTrue(superuser.is_staff)
        self.assertTrue(superuser.is_active)
        self.assertEqual(superuser.email, "admin@example.com")
