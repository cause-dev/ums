from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied
from django.test import TestCase

from django_ums.constants import DEFAULT_ROLE_NAMES
from django_ums.models import User
from django_ums.services.roles import assign_role


class AssignRoleTests(TestCase):
    @classmethod
    def setUpTestData(cls):
        cls.groups = {name: Group.objects.get(name=name) for name in DEFAULT_ROLE_NAMES}

    def create_user(self, identifier, role=None, is_superuser=False):
        user = User.objects.create_user(
            **{User.USERNAME_FIELD: identifier},
            email=f"{identifier}@example.com",
            password="test-password",
        )

        if is_superuser:
            user.is_superuser = True
            user.save(update_fields=["is_superuser"])

        if role:
            user.groups.add(self.groups[role])

        return user

    def get_app_roles(self, user):
        return set(
            user.groups.filter(name__in=DEFAULT_ROLE_NAMES).values_list(
                "name", flat=True
            )
        )

    # --------------------------------------------------
    # Successful role assignments
    # --------------------------------------------------

    def test_admin_can_assign_viewer_to_unassigned_user(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target")

        result = assign_role(admin, "Viewer", target)

        self.assertEqual(result.pk, target.pk)
        self.assertEqual(self.get_app_roles(target), {"Viewer"})

    def test_manager_can_assign_editor_to_viewer(self):
        manager = self.create_user("manager", role="Manager")
        target = self.create_user("target", role="Viewer")

        assign_role(manager, "Editor", target)

        self.assertEqual(self.get_app_roles(target), {"Editor"})

    def test_manager_can_assign_viewer_to_unassigned_user(self):
        manager = self.create_user("manager", role="Manager")
        target = self.create_user("target")

        assign_role(manager, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), {"Viewer"})

    def test_admin_can_assign_manager_to_unassigned_user(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target")

        assign_role(admin, "Manager", target)

        self.assertEqual(self.get_app_roles(target), {"Manager"})

    def test_superuser_can_assign_admin_to_regular_user(self):
        superuser = self.create_user("superuser", is_superuser=True)
        target = self.create_user("target")

        assign_role(superuser, "Admin", target)

        self.assertEqual(self.get_app_roles(target), {"Admin"})

    # --------------------------------------------------
    # Role assignment restrictions
    # --------------------------------------------------

    def test_viewer_cannot_assign_roles(self):
        viewer = self.create_user("viewer", role="Viewer")
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(viewer, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_editor_cannot_assign_roles(self):
        editor = self.create_user("editor", role="Editor")
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(editor, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_admin_cannot_assign_admin_role(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(admin, "Admin", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_manager_cannot_assign_manager_role(self):
        manager = self.create_user("manager", role="Manager")
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(manager, "Manager", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_manager_cannot_modify_admin(self):
        manager = self.create_user("manager", role="Manager")
        target = self.create_user("target", role="Admin")

        with self.assertRaises(PermissionDenied):
            assign_role(manager, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), {"Admin"})

    def test_admin_cannot_modify_another_admin(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target", role="Admin")

        with self.assertRaises(PermissionDenied):
            assign_role(admin, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), {"Admin"})

    def test_manager_cannot_modify_another_manager(self):
        manager = self.create_user("manager", role="Manager")
        target = self.create_user("target", role="Manager")

        with self.assertRaises(PermissionDenied):
            assign_role(manager, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), {"Manager"})

    # --------------------------------------------------
    # Superuser restrictions
    # --------------------------------------------------

    def test_superuser_cannot_modify_another_superuser(self):
        superuser = self.create_user("superuser", is_superuser=True)
        target = self.create_user(
            "target",
            is_superuser=True,
        )

        with self.assertRaises(PermissionDenied):
            assign_role(superuser, "Admin", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_non_superuser_cannot_modify_superuser(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user(
            "target",
            is_superuser=True,
        )

        with self.assertRaises(PermissionDenied):
            assign_role(admin, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), set())

    def test_superuser_can_assign_own_application_role(self):
        superuser = self.create_user(
            "superuser",
            is_superuser=True,
        )

        assign_role(superuser, "Admin", superuser)

        self.assertEqual(self.get_app_roles(superuser), {"Admin"})

    # --------------------------------------------------
    # Self-role assignments
    # --------------------------------------------------

    def test_admin_can_change_own_role(self):
        admin = self.create_user("admin", role="Admin")

        assign_role(admin, "Manager", admin)

        self.assertEqual(self.get_app_roles(admin), {"Manager"})

    def test_manager_can_change_own_role(self):
        manager = self.create_user("manager", role="Manager")

        assign_role(manager, "Editor", manager)

        self.assertEqual(self.get_app_roles(manager), {"Editor"})

    def test_manager_cannot_promote_self_to_admin(self):
        manager = self.create_user("manager", role="Manager")

        with self.assertRaises(PermissionDenied):
            assign_role(manager, "Admin", manager)

        self.assertEqual(self.get_app_roles(manager), {"Manager"})

    # --------------------------------------------------
    # Existing memberships and consistency
    # --------------------------------------------------

    def test_assigning_existing_role_is_idempotent(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target", role="Viewer")

        assign_role(admin, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), {"Viewer"})

    def test_target_with_multiple_application_roles_is_rejected(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target", role="Editor")

        target.groups.add(self.groups["Viewer"])

        with self.assertRaises(PermissionDenied):
            assign_role(admin, "Viewer", target)

        self.assertEqual(
            self.get_app_roles(target),
            {"Editor", "Viewer"},
        )

    def test_superuser_cannot_modify_inconsistent_target(self):
        superuser = self.create_user("superuser", is_superuser=True)
        target = self.create_user("target", role="Editor")

        target.groups.add(self.groups["Viewer"])

        with self.assertRaises(PermissionDenied):
            assign_role(superuser, "Admin", target)

    # --------------------------------------------------
    # Invalid input and authentication
    # --------------------------------------------------

    def test_anonymous_user_cannot_assign_role(self):
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(AnonymousUser(), "Viewer", target)

    def test_unknown_role_raises_value_error(self):
        admin = self.create_user("admin", role="Admin")
        target = self.create_user("target")

        with self.assertRaises(ValueError):
            assign_role(admin, "UnknownRole", target)

    def test_user_without_application_role_cannot_assign_roles(self):
        user = self.create_user("user")
        target = self.create_user("target")

        with self.assertRaises(PermissionDenied):
            assign_role(user, "Viewer", target)

        self.assertEqual(self.get_app_roles(target), set())
