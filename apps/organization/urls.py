
from django.urls import path
from . import views

app_name = "organization"

urlpatterns = [
    path("select-company/",views.select_company,name="select_company"),
    path("current-company/",views.current_company_test, name="current_company"),
    path("users/",views.user_list,name="user_list"),
    path("users/create/",views.user_create,name="user_create" ),
    path("users/<int:pk>/edit/",views.user_edit, name="user_edit"),
    path("login/", views.login_view,name="login"),
    path("logout/",views.logout_view,name="logout"),
    path("companies/", views.company_list, name="company_list"),
    path("companies/create/", views.company_create, name="company_create"),
    path("companies/<int:pk>/edit/",views.company_edit,name="company_edit"),
    path("branches/", views.branch_list, name="branch_list"),
    path("branches/create/", views.branch_create, name="branch_create"),
    path("branches/<int:pk>/edit/",views.branch_edit,name="branch_edit"),
    path("memberships/",views.membership_list,name="membership_list"),
    path("memberships/create/",views.membership_create, name="membership_create"),
    path("memberships/<int:pk>/edit/",views.membership_edit,name="membership_edit"),
    path("companies/<int:company_id>/branches/",views.company_branches,name="company_branches"),
    path("roles/", views.role_list, name="role_list"),
    path("roles/create/", views.role_create, name="role_create"),
    path("roles/<int:pk>/edit/", views.role_edit, name="role_edit"),
]
