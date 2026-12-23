from django.contrib.auth import get_user_model
from django.contrib.auth.models import Group
from django.test import TestCase
from django.urls import reverse

User = get_user_model()


class UserViewsTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.user = User.objects.create_user(
            username="alice",
            email="alice@example.com",
            password="test-password",
            first_name="Alice",
        )

        cls.other_user = User.objects.create_user(
            username="bob",
            email="bob@example.com",
            password="test-password",
            first_name="Bob",
        )

        cls.staff = User.objects.create_user(
            username="staff",
            email="staff@example.com",
            password="test-password",
            is_staff=True,
        )

        cls.other_staff = User.objects.create_user(
            username="otherstaff",
            email="otherstaff@example.com",
            password="test-password",
            is_staff=True,
        )

        cls.superuser = User.objects.create_superuser(
            username="admin",
            email="admin@example.com",
            password="test-password",
        )

    def field_url(self, view_name, target, field_name):
        return reverse(
            view_name,
            args=[target, field_name],
        )

    # --------------------------------------------------
    # ProfileView
    # --------------------------------------------------

    def test_profile_requires_authentication(self):
        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 302)

    def test_user_can_view_own_profile(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("profile"))

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["object"], self.user)

    # --------------------------------------------------
    # UserListView
    # --------------------------------------------------

    def test_regular_user_only_sees_themselves(self):
        self.client.force_login(self.user)

        response = self.client.get(reverse("user_list"))

        self.assertEqual(response.status_code, 200)

        user_ids = set(response.context["users"].values_list("pk", flat=True))

        self.assertEqual(user_ids, {self.user.pk})

    def test_staff_sees_themselves_and_regular_users(self):
        self.client.force_login(self.staff)

        response = self.client.get(reverse("user_list"))

        self.assertEqual(response.status_code, 200)

        user_ids = set(response.context["users"].values_list("pk", flat=True))

        self.assertEqual(
            user_ids,
            {
                self.staff.pk,
                self.user.pk,
                self.other_user.pk,
            },
        )

    # --------------------------------------------------
    # UserFieldView
    # --------------------------------------------------

    def test_user_can_view_own_field(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.field_url(
                "user_view_field",
                self.user.pk,
                "first_name",
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["value"], "Alice")

    def test_user_cannot_view_another_users_field(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.field_url(
                "user_view_field",
                self.other_user.pk,
                "first_name",
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_cannot_view_regular_users_field(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            self.field_url(
                "user_view_field",
                self.user.pk,
                "first_name",
            )
        )

        self.assertEqual(response.status_code, 404)
        # self.assertEqual(response.context["value"], "Alice")

    # --------------------------------------------------
    # UserFieldInputView
    # --------------------------------------------------

    def test_user_can_request_own_field_input(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.field_url(
                "user_input_field",
                self.user.pk,
                "first_name",
            )
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.context["field_name"], "first_name")

    def test_user_cannot_request_active_field_input(self):
        self.client.force_login(self.user)

        response = self.client.get(
            self.field_url(
                "user_input_field",
                self.user.pk,
                "is_active",
            )
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_can_request_active_field_for_regular_user(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            self.field_url(
                "user_input_field",
                self.user.pk,
                "is_active",
            )
        )

        self.assertEqual(response.status_code, 200)

    def test_staff_cannot_request_other_regular_fields(self):
        self.client.force_login(self.staff)

        response = self.client.get(
            self.field_url(
                "user_input_field",
                self.user.pk,
                "first_name",
            )
        )

        self.assertEqual(response.status_code, 404)

    # --------------------------------------------------
    # UserFieldUpdateView
    # --------------------------------------------------

    def test_user_can_update_own_first_name(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "first_name",
            ),
            {"first_name": "Updated"},
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(self.user.first_name, "Updated")

    def test_user_cannot_update_own_is_active(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "is_active",
            ),
            {"value": "false"},
        )

        self.assertEqual(response.status_code, 404)

    def test_user_cannot_update_another_user(self):
        self.client.force_login(self.user)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.other_user.pk,
                "first_name",
            ),
            {"value": "Updated"},
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_can_update_own_first_name(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.staff.pk,
                "first_name",
            ),
            {"first_name": "Updated"},
        )

        self.assertEqual(response.status_code, 200)

        self.staff.refresh_from_db()

        self.assertEqual(self.staff.first_name, "Updated")

    def test_staff_cannot_update_own_is_active(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.staff.pk,
                "is_active",
            ),
            {"value": "false"},
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_can_activate_regular_user(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "is_active",
            ),
            {"is_active": "on"},
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertTrue(self.user.is_active)

    def test_staff_can_deactivate_regular_user(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "is_active",
            ),
            {},
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertFalse(self.user.is_active)

    def test_staff_cannot_update_regular_users_other_fields(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "first_name",
            ),
            {"value": "Updated"},
        )

        self.assertEqual(response.status_code, 404)

        self.user.refresh_from_db()

        self.assertEqual(self.user.first_name, "Alice")

    def test_staff_cannot_update_other_staff(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.other_staff.pk,
                "is_active",
            ),
            {"value": "false"},
        )

        self.assertEqual(response.status_code, 404)

    def test_staff_cannot_update_superuser(self):
        self.client.force_login(self.staff)

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.superuser.pk,
                "is_active",
            ),
            {"value": "false"},
        )

        self.assertEqual(response.status_code, 404)

    def test_invalid_email_is_not_saved(self):
        self.client.force_login(self.user)

        original_email = self.user.email

        response = self.client.post(
            self.field_url(
                "user_update_field",
                self.user.pk,
                "email",
            ),
            {"value": "not-an-email"},
        )

        self.assertEqual(response.status_code, 200)

        self.user.refresh_from_db()

        self.assertEqual(self.user.email, original_email)


# --------------------------------------------------
# RolesView and UpdateRoleView
# --------------------------------------------------


class RolesViewTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.admin_role, _ = Group.objects.get_or_create(name="Admin")
        cls.manager_role, _ = Group.objects.get_or_create(name="Manager")
        cls.editor_role, _ = Group.objects.get_or_create(name="Editor")
        cls.viewer_role, _ = Group.objects.get_or_create(name="Viewer")

        cls.admin = User.objects.create_user(
            username="roles_admin",
            email="roles_admin@example.com",
            password="test-password",
        )
        cls.admin.groups.add(cls.admin_role)

        cls.manager = User.objects.create_user(
            username="roles_manager",
            email="roles_manager@example.com",
            password="test-password",
        )
        cls.manager.groups.add(cls.manager_role)

        cls.editor = User.objects.create_user(
            username="roles_editor",
            email="roles_editor@example.com",
            password="test-password",
        )
        cls.editor.groups.add(cls.editor_role)

        cls.viewer = User.objects.create_user(
            username="roles_viewer",
            email="roles_viewer@example.com",
            password="test-password",
        )
        cls.viewer.groups.add(cls.viewer_role)

        cls.unassigned_user = User.objects.create_user(
            username="roles_unassigned",
            email="roles_unassigned@example.com",
            password="test-password",
        )

        cls.superuser = User.objects.create_superuser(
            username="roles_superuser",
            email="roles_superuser@example.com",
            password="test-password",
        )

    def role_update_url(self, target):
        return reverse("user_role_update", args=[target.pk])

    # RolesView access

    def test_admin_can_access_roles_page(self):
        self.client.force_login(self.admin)

        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 200)
        self.assertIn(self.admin, response.context["users"])

    def test_manager_can_access_roles_page(self):
        self.client.force_login(self.manager)

        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 200)

    def test_editor_cannot_access_roles_page(self):
        self.client.force_login(self.editor)

        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 403)

    def test_viewer_cannot_access_roles_page(self):
        self.client.force_login(self.viewer)

        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 403)

    def test_anonymous_user_is_redirected_from_roles_page(self):
        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 302)

    def test_superuser_can_access_roles_page(self):
        self.client.force_login(self.superuser)

        response = self.client.get(reverse("user_roles"))

        self.assertEqual(response.status_code, 200)

    # UpdateRoleView POST

    def test_admin_can_assign_manager_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Manager"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.unassigned_user.refresh_from_db()
        self.assertTrue(self.unassigned_user.groups.filter(name="Manager").exists())

    def test_admin_can_assign_editor_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Editor"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.unassigned_user.refresh_from_db()
        self.assertTrue(self.unassigned_user.groups.filter(name="Editor").exists())

    def test_manager_can_assign_editor_role(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Editor"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.unassigned_user.refresh_from_db()
        self.assertTrue(self.unassigned_user.groups.filter(name="Editor").exists())

    def test_manager_can_assign_viewer_role(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Viewer"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.unassigned_user.refresh_from_db()
        self.assertTrue(self.unassigned_user.groups.filter(name="Viewer").exists())

    def test_assignment_replaces_existing_application_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.role_update_url(self.viewer),
            {"role": "Editor"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.viewer.refresh_from_db()
        self.assertTrue(self.viewer.groups.filter(name="Editor").exists())
        self.assertFalse(self.viewer.groups.filter(name="Viewer").exists())

    def test_manager_cannot_assign_manager_role(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Manager"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.unassigned_user.groups.filter(name="Manager").exists())

    def test_manager_cannot_assign_admin_role(self):
        self.client.force_login(self.manager)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Admin"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.unassigned_user.groups.filter(name="Admin").exists())

    def test_editor_cannot_assign_a_role(self):
        self.client.force_login(self.editor)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Viewer"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.headers["HX-Redirect"],
            reverse("four_zero_three"),
        )
        self.assertFalse(self.unassigned_user.groups.filter(name="Viewer").exists())

    def test_anonymous_user_cannot_assign_a_role(self):
        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Viewer"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertIn("HX-Redirect", response.headers)
        self.assertFalse(self.unassigned_user.groups.filter(name="Viewer").exists())

    def test_user_cannot_change_another_superusers_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.role_update_url(self.superuser),
            {"role": "Viewer"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(self.superuser.groups.filter(name="Viewer").exists())

    def test_superuser_can_assign_role_to_regular_user(self):
        self.client.force_login(self.superuser)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Admin"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertTrue(self.unassigned_user.groups.filter(name="Admin").exists())

    def test_superuser_cannot_change_another_superusers_role(self):
        another_superuser = User.objects.create_superuser(
            username="another_roles_superuser",
            email="another_roles_superuser@example.com",
            password="test-password",
        )
        self.client.force_login(self.superuser)

        response = self.client.post(
            self.role_update_url(another_superuser),
            {"role": "Viewer"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 403)
        self.assertFalse(another_superuser.groups.filter(name="Viewer").exists())

    def test_post_response_contains_updated_role(self):
        self.client.force_login(self.admin)

        response = self.client.post(
            self.role_update_url(self.unassigned_user),
            {"role": "Editor"},
            HTTP_HX_REQUEST="true",
        )

        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Editor")
