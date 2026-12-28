from typing import cast

from allauth.account.views import LogoutView
from django.contrib.auth.mixins import LoginRequiredMixin
from django.forms import modelform_factory
from django.http import HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.utils.decorators import method_decorator
from django.views import View
from django.views.generic import DetailView, ListView, TemplateView
from django.views.generic.detail import SingleObjectMixin

from django_ums.constants import DEFAULT_ROLE_NAMES
from django_ums.mixins import get_field_name
from django_ums.models import User
from django_ums.permissions import role_required
from django_ums.selectors import get_user_list
from django_ums.services.roles import assign_role
from django_ums.utils import hx_redirect


class ProfileView(LoginRequiredMixin, DetailView):
    """Display the authenticated user's own profile."""

    model = User
    template_name = "account/profile.html"

    def get_object(self, queryset=None):
        return self.request.user

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        user = self.get_object()

        # Choose which fields to display
        fields_to_show = ["display_name", "username", "email"]

        profile_fields = []
        for field_name in fields_to_show:
            field = user._meta.get_field(field_name)
            profile_fields.append(
                {
                    "label": field.verbose_name.title(),
                    "field_name": field_name,
                    "value": getattr(user, field_name),
                }
            )

        context["profile_fields"] = profile_fields
        return context


class UserFieldView(LoginRequiredMixin, DetailView):
    """Render the display partial for a field on an accessible user."""

    model = User
    template_name = "account/profile.html"

    object: User

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        data = get_user_list(queryset=qs, user=user)
        return data

    def get_context_data(self, **kwargs):
        field_name = get_field_name(
            field_name=self.kwargs.get("field_name", ""),
            user=cast(User, self.request.user),
            target=self.object,
        )
        field = self.object._meta.get_field(field_name)

        return super().get_context_data(
            field_name=field_name,
            value=getattr(self.object, field_name),
            label=field.verbose_name.title(),
            **kwargs,
        )

    def get_template_names(self):
        return (f"{self.template_name}#field_display",)


class UserFieldInputView(LoginRequiredMixin, DetailView):
    """Validate field-level permissions and render the corresponding input partial."""

    model = User
    template_name = "account/profile.html"

    object: User

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        data = get_user_list(queryset=qs, user=user)
        return data

    def get_template_names(self):
        return (f"{self.template_name}#field_form",)

    def get_context_data(self, *args, **kwargs):
        field_name = get_field_name(
            field_name=self.kwargs.get("field_name", ""),
            user=cast(User, self.request.user),
            target=self.object,
        )
        field = self.object._meta.get_field(field_name)

        return super().get_context_data(
            field_name=field_name,
            value=getattr(self.object, field_name),
            label=field.verbose_name.title(),
            **kwargs,
        )


class UserFieldUpdateView(LoginRequiredMixin, SingleObjectMixin, View):
    """Handle HTMX field updates, validate submitted values, and return the updated partial."""

    model = User
    template_name = "account/profile.html"

    object: User

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        data = get_user_list(qs, user)
        return data

    def get_partial_template(self):
        return {
            "display": f"{self.template_name}#field_display",
            "edit": f"{self.template_name}#field_form",
        }

    def get_context_data(self, **kwargs):
        field_name = get_field_name(
            field_name=self.kwargs.get("field_name", ""),
            user=cast(User, self.request.user),
            target=self.object,
        )

        field = self.object._meta.get_field(field_name)

        return super().get_context_data(
            field_name=field_name,
            value=getattr(self.object, field_name),
            label=field.verbose_name.title(),
            **kwargs,
        )

    def post(self, request, **kwargs):
        self.object = cast(User, self.get_object())
        field_name = get_field_name(
            field_name=self.kwargs.get("field_name"),
            user=cast(User, self.request.user),
            target=self.object,
        )

        form_class = modelform_factory(
            self.model,
            fields=[field_name],
        )
        form_data = {
            field_name: request.POST.get(field_name, ""),
        }

        form = form_class(data=form_data, instance=self.object)

        if not form.is_valid():
            context = self.get_context_data()
            context["form"] = form

            return render(
                request,
                self.get_partial_template()["edit"],
                context,
            )

        self.object = form.save(commit=False)
        self.object.save(update_fields=[field_name])
        if field_name != "is_active":
            return render(
                self.request,
                self.get_partial_template()["display"],
                self.get_context_data(),
            )
        return HttpResponse("Field updated successfully!")


class UserListView(LoginRequiredMixin, ListView):
    """Display the list of users accessible to the authenticated user."""

    model = User
    template_name = "account/user_list.html"
    partial_template_name = "account/partials/user_list_partial.html#user_list"
    context_object_name = "users"

    def get_queryset(self):
        qs = super().get_queryset()
        user = self.request.user
        data = get_user_list(qs, user)

        status_filter = self.request.GET.get("status")

        if status_filter and status_filter != "all":
            if status_filter == "active":
                return data.filter(is_active=True)

            if status_filter == "inactive":
                return data.filter(is_active=False)
        return data

    def get_template_names(self):
        if self.request.headers.get("HX-Request") == "true":
            return self.partial_template_name
        return self.template_name


class PermissionDeniedView(TemplateView):
    """Default 403 permission denied page."""

    template_name = "django_ums/403.html"

    def render_to_response(self, context, **response_kwargs):
        response_kwargs["status"] = 403
        return super().render_to_response(context, **response_kwargs)


@method_decorator(decorator=role_required("Admin", "Manager"), name="dispatch")
class RolesView(LoginRequiredMixin, ListView):
    model = User
    template_name = "django_ums/roles/roles.html"
    partial_template_name = (
        "django_ums/roles/partials/user_with_roles.html#user_with_roles"
    )
    context_object_name = "users"

    def get_queryset(self):
        queryset = User.objects.all()
        role_filter = self.request.GET.get("role_filter")
        if role_filter and role_filter != "all":
            return queryset.filter(groups__name=role_filter).prefetch_related("groups")
        return queryset.prefetch_related("groups")

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context["roles"] = DEFAULT_ROLE_NAMES
        for user in context["users"]:
            user.app_roles = [
                group.name
                for group in user.groups.all()
                if group.name in DEFAULT_ROLE_NAMES
            ]
        return context

    def get_template_names(self):
        if self.request.headers.get("HX-Request") == "true":
            return self.partial_template_name
        return self.template_name


@method_decorator(decorator=role_required("Admin", "Manager"), name="dispatch")
class UpdateRoleView(LoginRequiredMixin, SingleObjectMixin, View):
    model = User
    template_name = "django_ums/roles/roles.html"
    partial_template_name = "django_ums/roles/partials/roles_row.html#roles_row"
    context_object_name = "user"
    object: User

    def get_context_data(self, *args, **kwargs):
        context = super().get_context_data(*args, **kwargs)
        context["roles"] = DEFAULT_ROLE_NAMES
        context["user"].app_roles = [
            group.name
            for group in self.object.groups.all()
            if group.name in DEFAULT_ROLE_NAMES
        ]
        return context

    def post(self, request, *args, **kwargs):
        role_name = request.POST.get("role")
        user_obj = cast(User, self.get_object())
        self.object = assign_role(request.user, role_name, user_obj)
        return render(
            request,
            f"{self.partial_template_name}",
            self.get_context_data(*args, **kwargs),
        )


class HTMXLogoutView(LogoutView):
    def post(self, *args, **kwargs):
        response = super().post(*args, **kwargs)
        if isinstance(response, HttpResponseRedirect):
            return hx_redirect(self.request, response.url)
        return response
