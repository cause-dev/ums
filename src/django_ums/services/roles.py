from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied
from django.db import transaction

from django_ums.constants import DEFAULT_ROLE_NAMES, ROLE_ASSIGNMENT_RULES
from django_ums.models import User


def assign_role(actor: User | AnonymousUser, role: str, target: User):
    if not actor.is_authenticated:
        raise PermissionDenied("You can't perform this operation!")

    if role not in DEFAULT_ROLE_NAMES:
        raise ValueError("Requested role doesn't exist!")

    actor_id = actor.pk
    target_id = target.pk

    with transaction.atomic():
        if actor_id == target_id:
            actor = target = User.objects.select_for_update().get(pk=actor_id)
        else:
            users = list(
                User.objects.select_for_update()
                .filter(pk__in=[actor_id, target_id])
                .order_by("pk")
            )

            if len(users) != 2:
                raise User.DoesNotExist("One or both users do not exist.")

            user_map = {u.pk: u for u in users}
            actor = user_map[actor_id]
            target = user_map[target_id]

        if actor.pk != target.pk and target.is_superuser:
            raise PermissionDenied("You can't modify a superuser!")

        actor_roles = list(
            actor.groups.filter(name__in=DEFAULT_ROLE_NAMES).values_list(
                "name", flat=True
            )
        )

        target_roles = list(
            target.groups.filter(name__in=DEFAULT_ROLE_NAMES).values_list(
                "name", flat=True
            )
        )

        if len(target_roles) > 1:
            raise PermissionDenied("Target has multiple application roles.")

        if not actor.is_superuser:
            if len(actor_roles) != 1:
                raise PermissionDenied("You can't perform this operation!")

            if role not in ROLE_ASSIGNMENT_RULES[actor_roles[0]]:
                raise PermissionDenied("You can't perform this operation!")

            if (
                actor.pk != target.pk
                and len(target_roles) == 1
                and target_roles[0] not in ROLE_ASSIGNMENT_RULES[actor_roles[0]]
            ):
                raise PermissionDenied("You can't perform this operation!")

        if target.groups.filter(name=role).exists():
            return target

        if len(target_roles) == 1:
            target.groups.remove(Group.objects.get(name=target_roles[0]))

        target.groups.add(Group.objects.get(name=role))

        return target
