
from django.urls import path
from . import views

app_name = "organization"

urlpatterns = [
    path(
        "select-company/",
        views.select_company,
        name="select_company",
    ),
    path(
    "current-company/",
    views.current_company_test,
    name="current_company",
    ),
    path(
    "users/",
    views.user_list,
    name="user_list",
    ),

    path(
    "users/create/",
    views.user_create,
    name="user_create",
    ),

    path(
    "users/<int:pk>/edit/",
    views.user_edit,
    name="user_edit",
    ),
    path(
    "login/",
    views.login_view,
    name="login",
    ),

    path(
    "logout/",
    views.logout_view,
    name="logout",
    ),
]
