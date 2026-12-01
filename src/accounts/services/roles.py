from django.contrib.auth.models import AnonymousUser, Group
from django.core.exceptions import PermissionDenied
from django.db import transaction

from accounts.constants import DEFAULT_ROLE_NAMES, ROLE_ASSIGNMENT_RULES
from accounts.models import User


def assign_role(actor: User | AnonymousUser, role: str, target: User):
    if not actor.is_authenticated:
        raise PermissionDenied("You can't perform this operation!")

    if role not in DEFAULT_ROLE_NAMES:
        raise ValueError("Requested role doesn't exist!")

    if not actor.is_superuser:
        actor_roles = list(
            actor.groups.filter(name__in=DEFAULT_ROLE_NAMES).values_list(
                "name", flat=True
            )
        )

        if len(actor_roles) != 1:
            raise PermissionDenied("You can't perform this operation!")

        if role not in ROLE_ASSIGNMENT_RULES[actor_roles[0]]:
            raise PermissionDenied("You can't perform this operation!")

    target_id = target.pk

    with transaction.atomic():
        target = User.objects.select_for_update().get(pk=target_id)

        if target.is_superuser:
            raise PermissionDenied("You can't modify a superuser!")

        target_roles = list(
            target.groups.filter(name__in=DEFAULT_ROLE_NAMES).values_list(
                "name", flat=True
            )
        )

        if len(target_roles) > 1:
            raise PermissionDenied("Target has multiple application roles.")

        if target.groups.filter(name=role).exists():
            return target

        if (
            not actor.is_superuser
            and actor.pk != target.pk
            and len(target_roles) == 1
            and target_roles[0] not in ROLE_ASSIGNMENT_RULES[actor_roles[0]]
        ):
            raise PermissionDenied("You can't perform this operation!")

        if len(target_roles) == 1:
            target.groups.remove(Group.objects.get(name=target_roles[0]))

        target.groups.add(Group.objects.get(name=role))

        return target
