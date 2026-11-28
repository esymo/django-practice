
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
]
