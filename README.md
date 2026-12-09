# User Management System (UMS) with Django

UMS (User Management System) is a Django-based application for managing users, application roles, and access permissions. It provides a centralized way to manage user accounts and control access to application functionality according to assigned roles.

The application extends Django's built-in authentication system with a custom user model and an application-level role management system. This keeps user authentication and application authorization distinct, allowing access to be controlled through roles such as Admin and Manager.

UMS aims to provide a structured and maintainable foundation for user administration, role assignment, and permission enforcement.

## Requirements

UMS requires the following software:

- Python 3.12 or later
- Django 6.1 or later
- A supported database backend (SQLite is used for development by default)
- uv for dependency and project management

## Quickstart

Follow these steps to integrate UMS into an existing Django project.

### 1. Install UMS

Install UMS from its Git repository:

```bash
pip install git+https://github.com:cause-dev/ums.git
```

### 2. Configure installed applications

Add UMS and its required applications to INSTALLED_APPS:

```python
INSTALLED_APPS = [
    "django_ums",

    # Django applications
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",

    # Third-party applications
    "allauth",
    "allauth.account",
    "django_htmx",
]
```

### 3. Configure middleware

Add the required middleware to your MIDDLEWARE setting:

```python
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",

    # Django Allauth
    "allauth.account.middleware.AccountMiddleware",

    # HTMX
    "django_htmx.middleware.HtmxMiddleware",
]
```

### 4. Configure the custom user model

UMS provides a custom user model. Configure Django to use it:

```python
AUTH_USER_MODEL = "django_ums.User"
```
**Important**: This setting must be configured before creating and applying the initial database migrations.

### 5. Configure authentication

Configure Django's authentication backends:

```python
  AUTHENTICATION_BACKENDS = [
      "allauth.account.auth_backends.AuthenticationBackend",
  ]
```

Configure Django Allauth account settings:

```python
ACCOUNT_LOGIN_METHODS = {"email", "username"}

ACCOUNT_SIGNUP_FIELDS = (
    "username*",
    "email*",
    "password1*",
    "password2*",
)

ACCOUNT_UNIQUE_EMAIL = True
```

### 3. Apply migrations

Run Django's migration commands:

```bash
python manage.py makemigrations
python manage.py migrate
```

### 6. Configure database migrations

Apply the database migrations:

```python
python manage.py migrate
```

### 7. Start your Django project

Run the development server:

```python
python manage.py runserver
```

UMS is now integrated into your Django project.

## Configuration

UMS requires a few Django settings to be configured before it can be used.

### Custom User Model

UMS provides a custom user model that extends Django's `AbstractUser`. Configure Django to use this model:

```python
AUTH_USER_MODEL = "django_ums.User"
```

This setting must be configured before the initial database migrations are applied.

### Installed Applications

Add the UMS application to `INSTALLED_APPS`:

```python
INSTALLED_APPS = [
    "django_ums",
    # Other Django and third-party applications
]
```

### Authentication Backends

If your project uses Django Allauth, configure the authentication backends:

```python
AUTHENTICATION_BACKENDS = [
    "allauth.account.auth_backends.AuthenticationBackend",
]
```

Additional Allauth settings may be configured according to your authentication requirements.

### Middleware

If you use Django Allauth and HTMX integration, include their required middleware:

```python
MIDDLEWARE = [
    # Other Django middleware
    "allauth.account.middleware.AccountMiddleware",
    "django_htmx.middleware.HtmxMiddleware",
]
```

## URL Configuration

UMS provides URL patterns for its account-related functionality. Include its URL configuration in your project's root URL configuration.

In your project's `config/urls.py`:

```python
from django.urls import include, path

urlpatterns = [
    path("accounts/", include("allauth.urls")),
    path("accounts/", include("django_ums.urls")),
]
```

The account-related views will then be accessible under the `/accounts/` URL prefix.

For example, if UMS defines a login route at `login/`, it will be accessible at:

```text
/accounts/login/
```

## Development

UMS uses [mise](https://mise.jdx.dev/) to manage development tasks and [uv](https://docs.astral.sh/uv/) for Python dependency management. JavaScript dependencies and CSS tooling are managed with [Bun](https://bun.sh/).

### Prerequisites

Make sure the following tools are installed:

- Python

- [mise](https://mise.jdx.dev/)

- [uv](https://docs.astral.sh/uv/)

- [Bun](https://bun.sh/)

- Git

### 1. Clone the repository

```
git clone <repository-url>
cd ums
```

### 2. Set up the development environment

Run the setup task:

```
mise run setup
```

This task:

- Installs JavaScript dependencies.

- Installs Python dependencies.

- Installs Git pre-commit hooks.

- Applies database migrations.

### 3. Start the development environment

Run both the Django development server and CSS watcher:

```
mise run dev
```

The Django development server is available at:

```
http://127.0.0.1:8000/
```

### 4. Database management

UMS provides tasks for managing database migrations.

Create migrations:

```
mise run db:makemigrations
```

Apply migrations:

```
mise run db:migrate
```

Check migration status:

```
mise run db:show
```

### 5. Run tests

Run the django_ums application test suite:

```
mise run quality:test
```

### 6. Code quality

Run the configured code quality checks:

```
mise run quality:lint
```

Format Python code and templates:

```
mise run quality:format
```

Automatically fix supported linting issues:

```
mise run quality:fix
```

Run all pre-commit hooks:

```
mise run quality:hooks
```

### 7. Django shell

Open the Django interactive shell:

```
mise run shell
```

### 8. Debugging

Run the Django development server with `debugpy` enabled:

```
mise run debug
```

The debugger listens on port `5678` and waits for a debugger client to attach.

### Available Tasks

| Task                | Description                                        |
| ------------------- | -------------------------------------------------- |
| `setup`             | Install dependencies, configure hooks, and migrate |
| `dev`               | Start Django and CSS development processes         |
| `dev:django`        | Start Django only                                  |
| `dev:css`           | Start CSS watcher only                             |
| `db:makemigrations` | Create database migrations                         |
| `db:migrate`        | Apply database migrations                          |
| `db:show`           | Show migration status                              |
| `quality:lint`      | Run linting and type checks                        |
| `quality:format`    | Format Python and templates                        |
| `quality:fix`       | Automatically fix supported issues                 |
| `quality:test`      | Run application tests                              |
| `quality:hooks`     | Run all pre-commit hooks                           |
| `shell`             | Open Django shell                                  |
| `doctor`            | Display installed tool versions                    |
| `debug`             | Start Django with debugpy                          |

You can also use task aliases defined in `mise.toml`, such as `mise run test`, `mise run lint`, and `mise run fmt`.
