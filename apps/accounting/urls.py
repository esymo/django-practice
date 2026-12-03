from django.urls import path

from . import views
app_name = "accounting"

urlpatterns = [
    path(
        "journal-entries/",
        views.journal_entry_list,
        name="journal_entry_list",
    ),

    path(
        "journal-entries/create/",
        views.journal_entry_create,
        name="journal_entry_create",
    ),

    path(
        "journal-entries/<int:pk>/",
        views.journal_entry_detail,
        name="journal_entry_detail",
    ),
    path(
    "accounts/<int:pk>/ledger/",
    views.account_ledger,
    name="account_ledger",
    ),
    path(
    "accounts/",
    views.account_list,
    name="account_list",
    ),
    path(
    "reports/trial-balance/",
    views.trial_balance,
    name="trial_balance",
    ),
    path(
    "opening-balances/create/",
    views.opening_balance_create,
    name="opening_balance_create",
    ),
    path(
    "opening-balances/",
    views.opening_balance_list,
    name="opening_balance_list",
    ),
    path(
    "opening-balances/<int:pk>/",
    views.opening_balance_detail,
    name="opening_balance_detail",
    ),
    path("fiscal-years/", views.fiscal_year_list, name="fiscal_year_list"),
    path("fiscal-years/create/", views.fiscal_year_create, name="fiscal_year_create"),
    path(
    "fiscal-years/<int:pk>/delete/",
    views.fiscal_year_delete,
    name="fiscal_year_delete",
    ),
    path(
    "fiscal-years/<int:pk>/edit/",
    views.fiscal_year_edit,
    name="fiscal_year_edit",
    ),
    path(
    "journal-entries/<int:pk>/edit/",
    views.journal_entry_edit,
    name="journal_entry_edit",
    ),
    path(
    "journal-entries/<int:pk>/post/",
    views.journal_entry_post,
    name="journal_entry_post",
    ),
    path(
    "journal-entries/<int:pk>/cancel/",
    views.journal_entry_cancel,
    name="journal_entry_cancel",
    ),
]