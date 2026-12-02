from django.contrib import messages
from django.core.exceptions import ValidationError
from django.shortcuts import get_object_or_404, redirect, render
from decimal import Decimal
from django.db.models import Q, Sum

from .forms import (
    FiscalYearDeleteForm,
    FiscalYearForm,
    JournalEntryForm,
    JournalEntryLineFormSet,
    OpeningBalanceForm,
    OpeningBalanceLineFormSet,
)

from apps.organization.context import CompanyContext


from .models import (
    Account,
    FiscalYear,
    JournalEntry,
    JournalEntryLine,
    OpeningBalance,
    OpeningBalanceLine,
)
from .services import create_journal_entry
from .services import (
    create_journal_entry,
    create_opening_balance,
)

def journal_entry_create(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    if request.method == "POST":
        entry_form = JournalEntryForm(request.POST)
        line_formset = JournalEntryLineFormSet(request.POST)

        if entry_form.is_valid() and line_formset.is_valid():
            fiscal_year = entry_form.cleaned_data["fiscal_year"]

            if fiscal_year.company_id != current_company.id:
                entry_form.add_error(
                    "fiscal_year",
                    "سال مالی انتخاب‌شده متعلق به شرکت فعال نیست.",
                )
            else:
                lines = []
                invalid_account = False

                for form in line_formset:
                    cleaned = form.cleaned_data

                    if not cleaned:
                        continue

                    account = cleaned.get("account")
                    debit = cleaned.get("debit") or 0
                    credit = cleaned.get("credit") or 0
                    description = cleaned.get("description", "")

                    if not account:
                        continue

                    if account.company_id != current_company.id:
                        form.add_error(
                            "account",
                            "حساب انتخاب‌شده متعلق به شرکت فعال نیست.",
                        )
                        invalid_account = True
                        continue

                    lines.append({
                        "account": account,
                        "debit": debit,
                        "credit": credit,
                        "description": description,
                    })

                if not invalid_account:
                    try:
                        action = request.POST.get("action", "posted")

                        if action == "draft":
                            status = JournalEntry.EntryStatus.DRAFT
                        else:
                            status = JournalEntry.EntryStatus.POSTED

                        create_journal_entry(
                            fiscal_year=fiscal_year,
                            date=entry_form.cleaned_data["date"],
                            description=entry_form.cleaned_data["description"],
                            reference=entry_form.cleaned_data["reference"],
                            lines=lines,
                            status=status,
                        )

                        if status == JournalEntry.EntryStatus.DRAFT:
                            messages.success(
                                request,
                                "سند به‌عنوان پیش‌نویس ذخیره شد."
                            )
                        else:
                            messages.success(
                                request,
                                "سند حسابداری با موفقیت ثبت نهایی شد."
                            )

                        return redirect("journal_entry_create")

                    except ValidationError as error:
                        entry_form.add_error(None, error)

    else:
        entry_form = JournalEntryForm()
        line_formset = JournalEntryLineFormSet()

    return render(
        request,
        "accounting/journal_entry_form.html",
        {
            "entry_form": entry_form,
            "line_formset": line_formset,
        },
    )


def journal_entry_list(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    entries = (
        JournalEntry.objects
        .filter(
            status=JournalEntry.EntryStatus.POSTED,
            fiscal_year__company=current_company,
        )
        .prefetch_related("lines")
        .order_by("-date", "-id")
    )

    for entry in entries:
        totals = entry.lines.aggregate(
            total_debit=Sum("debit"),
            total_credit=Sum("credit"),
        )

        entry.total_debit = totals["total_debit"] or 0
        entry.total_credit = totals["total_credit"] or 0

    return render(
        request,
        "accounting/journal_entry_list.html",
        {
            "entries": entries,
        },
    )

def journal_entry_detail(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    entry = get_object_or_404(
        JournalEntry.objects
        .prefetch_related("lines__account")
        .filter(
            fiscal_year__company=current_company,
        ),
        pk=pk,
    )

    totals = entry.lines.aggregate(
        total_debit=Sum("debit"),
        total_credit=Sum("credit"),
    )

    total_debit = totals["total_debit"] or 0
    total_credit = totals["total_credit"] or 0

    return render(
        request,
        "accounting/journal_entry_detail.html",
        {
            "entry": entry,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "is_balanced": total_debit == total_credit,
        },
    )
def journal_entry_edit(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    entry = get_object_or_404(
        JournalEntry.objects
        .prefetch_related("lines")
        .filter(
            fiscal_year__company=current_company,
        ),
        pk=pk,
    )

    if entry.status != JournalEntry.EntryStatus.DRAFT:
        messages.error(
            request,
            "فقط اسناد پیش‌نویس قابل ویرایش هستند."
        )
        return redirect("journal_entry_detail", pk=entry.pk)

    if request.method == "POST":
        entry_form = JournalEntryForm(request.POST, instance=entry)
        line_formset = JournalEntryLineFormSet(request.POST)

        if entry_form.is_valid() and line_formset.is_valid():
            fiscal_year = entry_form.cleaned_data["fiscal_year"]

            if fiscal_year.company_id != current_company.id:
                entry_form.add_error(
                    "fiscal_year",
                    "سال مالی انتخاب‌شده متعلق به شرکت فعال نیست.",
                )
            else:
                lines = []
                invalid_account = False

                for form in line_formset:
                    cleaned = form.cleaned_data

                    if not cleaned:
                        continue

                    account = cleaned.get("account")
                    debit = cleaned.get("debit") or Decimal("0")
                    credit = cleaned.get("credit") or Decimal("0")
                    description = cleaned.get("description", "")

                    if not account:
                        continue

                    if account.company_id != current_company.id:
                        form.add_error(
                            "account",
                            "حساب انتخاب‌شده متعلق به شرکت فعال نیست.",
                        )
                        invalid_account = True
                        continue

                    lines.append({
                        "account": account,
                        "debit": debit,
                        "credit": credit,
                        "description": description,
                    })

                if not invalid_account:
                    try:
                        entry.fiscal_year = fiscal_year
                        entry.date = entry_form.cleaned_data["date"]
                        entry.description = entry_form.cleaned_data["description"]
                        entry.reference = entry_form.cleaned_data["reference"]
                        entry.save()

                        entry.lines.all().delete()

                        for line in lines:
                            JournalEntryLine.objects.create(
                                journal_entry=entry,
                                account=line["account"],
                                debit=line["debit"],
                                credit=line["credit"],
                                description=line["description"],
                            )

                        messages.success(
                            request,
                            "پیش‌نویس با موفقیت ویرایش شد."
                        )

                        return redirect(
                            "journal_entry_detail",
                            pk=entry.pk,
                        )

                    except ValidationError as error:
                        entry_form.add_error(None, error)

    else:
        entry_form = JournalEntryForm(instance=entry)

        initial_lines = [
            {
                "account": line.account,
                "debit": line.debit,
                "credit": line.credit,
                "description": line.description,
            }
            for line in entry.lines.all()
        ]

        line_formset = JournalEntryLineFormSet(
            initial=initial_lines
        )

    return render(
        request,
        "accounting/journal_entry_form.html",
        {
            "entry_form": entry_form,
            "line_formset": line_formset,
            "is_edit": True,
            "entry": entry,
        },
    )
def journal_entry_post(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    entry = get_object_or_404(
        JournalEntry,
        pk=pk,
        fiscal_year__company=current_company,
    )

    if entry.status != JournalEntry.EntryStatus.DRAFT:
        messages.error(
            request,
            "فقط اسناد پیش‌نویس قابل ثبت نهایی هستند."
        )
        return redirect("journal_entry_detail", pk=entry.pk)

    if request.method == "POST":
        totals = entry.lines.aggregate(
            total_debit=Sum("debit"),
            total_credit=Sum("credit"),
        )

        total_debit = totals["total_debit"] or Decimal("0")
        total_credit = totals["total_credit"] or Decimal("0")

        if total_debit != total_credit:
            messages.error(
                request,
                "سند متوازن نیست و قابل ثبت نهایی نیست."
            )
            return redirect("journal_entry_detail", pk=entry.pk)

        entry.status = JournalEntry.EntryStatus.POSTED
        entry.save(update_fields=["status"])

        messages.success(
            request,
            "سند با موفقیت ثبت نهایی شد."
        )

    return redirect("journal_entry_detail", pk=entry.pk)

def journal_entry_cancel(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    entry = get_object_or_404(
        JournalEntry,
        pk=pk,
        fiscal_year__company=current_company,
    )

    if entry.status != JournalEntry.EntryStatus.POSTED:
        messages.error(
            request,
            "فقط اسناد ثبت نهایی‌شده قابل ابطال هستند."
        )
        return redirect("journal_entry_detail", pk=entry.pk)

    if request.method == "POST":
        entry.status = JournalEntry.EntryStatus.CANCELLED
        entry.save(update_fields=["status"])

        messages.success(
            request,
            "سند با موفقیت ابطال شد."
        )

    return redirect("journal_entry_detail", pk=entry.pk)

def account_ledger(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    account = get_object_or_404(
        Account,
        pk=pk,
        company=current_company,
    )

    fiscal_year_id = request.GET.get("fiscal_year")

    fiscal_years = FiscalYear.objects.filter(
        company=current_company,
        is_active=True,
    ).order_by("-start_date")

    journal_lines = (
        JournalEntryLine.objects
        .select_related("journal_entry", "account")
        .filter(
            account=account,
            journal_entry__status=JournalEntry.EntryStatus.POSTED,
            journal_entry__fiscal_year__company=current_company,
            **(
                {"journal_entry__fiscal_year_id": fiscal_year_id}
                if fiscal_year_id
                else {}
            ),
        )
        .order_by(
            "journal_entry__date",
            "journal_entry__id",
            "id",
        )
    )

    opening_lines = (
        OpeningBalanceLine.objects
        .select_related("opening_balance", "account")
        .filter(
            account=account,
            opening_balance__fiscal_year__company=current_company,
            **(
                {"opening_balance__fiscal_year_id": fiscal_year_id}
                if fiscal_year_id
                else {}
            ),
        )
        .order_by(
            "opening_balance__date",
            "opening_balance__id",
            "id",
        )
    )

    ledger_lines = []

    for line in opening_lines:
        ledger_lines.append(
            {
                "date": line.opening_balance.date,
                "entry_id": None,
                "description": line.opening_balance.description,
                "line_description": line.description,
                "debit": line.debit,
                "credit": line.credit,
                "is_opening": True,
            }
        )

    for line in journal_lines:
        ledger_lines.append(
            {
                "date": line.journal_entry.date,
                "entry_id": line.journal_entry.id,
                "description": line.journal_entry.description,
                "line_description": line.description,
                "debit": line.debit,
                "credit": line.credit,
                "is_opening": False,
            }
        )

    ledger_lines.sort(
        key=lambda item: (
            item["date"],
            item["entry_id"] or 0,
        )
    )

    total_debit = Decimal("0")
    total_credit = Decimal("0")
    balance = Decimal("0")

    for line in ledger_lines:
        total_debit += line["debit"]
        total_credit += line["credit"]

        balance += line["debit"]
        balance -= line["credit"]

        line["balance"] = balance

    return render(
        request,
        "accounting/account_ledger.html",
        {
            "account": account,
            "lines": ledger_lines,
            "total_debit": total_debit,
            "total_credit": total_credit,
            "balance": balance,
            "fiscal_years": fiscal_years,
            "selected_fiscal_year": fiscal_year_id,
        },
    )
def account_list(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    accounts = (
        Account.objects
        .filter(company=current_company)
        .select_related("parent")
        .prefetch_related("children")
        .order_by("code")
    )

    return render(
        request,
        "accounting/account_list.html",
        {"accounts": accounts},
    )

    return render(
        request,
        "accounting/account_list.html",
        {
            "accounts": accounts,
        },
    )
def trial_balance(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    from_date = request.GET.get("from_date")
    to_date = request.GET.get("to_date")
    fiscal_year_id = request.GET.get("fiscal_year")

    fiscal_years = (
        FiscalYear.objects
        .filter(
            company=current_company,
            is_active=True,
        )
        .order_by("-start_date")
    )

    # اگر سال مالی انتخاب‌شده متعلق به شرکت فعال نباشد،
    # آن را نادیده می‌گیریم.
    if fiscal_year_id:
        selected_fiscal_year = fiscal_years.filter(
            id=fiscal_year_id
        ).first()

        if selected_fiscal_year is None:
            fiscal_year_id = None

    accounts = (
        Account.objects
        .filter(
            company=current_company,
            level=Account.AccountLevel.DETAIL,
            is_active=True,
        )
        .order_by("code")
    )

    opening_totals = OpeningBalanceLine.objects.none()

    if fiscal_year_id:
        opening_totals = (
            OpeningBalanceLine.objects
            .filter(
                opening_balance__fiscal_year_id=fiscal_year_id,
                opening_balance__fiscal_year__company=current_company,
            )
            .values("account_id")
            .annotate(
                total_debit=Sum("debit"),
                total_credit=Sum("credit"),
            )
        )

    opening_map = {
        item["account_id"]: {
            "debit": item["total_debit"] or Decimal("0"),
            "credit": item["total_credit"] or Decimal("0"),
        }
        for item in opening_totals
    }

    journal_filter = {
        "journal_entry__fiscal_year__company": current_company,
    }

    if fiscal_year_id:
        journal_filter["journal_entry__fiscal_year_id"] = fiscal_year_id

    if from_date:
        journal_filter["journal_entry__date__gte"] = from_date

    if to_date:
        journal_filter["journal_entry__date__lte"] = to_date

    journal_totals = (
        JournalEntryLine.objects
        .filter(
            journal_entry__status=JournalEntry.EntryStatus.POSTED,
            **journal_filter,
        )
        .values("account_id")
        .annotate(
            total_debit=Sum("debit"),
            total_credit=Sum("credit"),
        )
    )

    journal_map = {
        item["account_id"]: {
            "debit": item["total_debit"] or Decimal("0"),
            "credit": item["total_credit"] or Decimal("0"),
        }
        for item in journal_totals
    }

    total_opening_debit = Decimal("0")
    total_opening_credit = Decimal("0")
    total_debit = Decimal("0")
    total_credit = Decimal("0")
    total_balance_debit = Decimal("0")
    total_balance_credit = Decimal("0")

    for account in accounts:
        opening = opening_map.get(
            account.id,
            {
                "debit": Decimal("0"),
                "credit": Decimal("0"),
            },
        )

        journal = journal_map.get(
            account.id,
            {
                "debit": Decimal("0"),
                "credit": Decimal("0"),
            },
        )

        account.opening_debit = opening["debit"]
        account.opening_credit = opening["credit"]

        account.total_debit = journal["debit"]
        account.total_credit = journal["credit"]

        net_balance = (
            account.opening_debit
            - account.opening_credit
            + account.total_debit
            - account.total_credit
        )

        if net_balance >= 0:
            account.balance_debit = net_balance
            account.balance_credit = Decimal("0")
        else:
            account.balance_debit = Decimal("0")
            account.balance_credit = abs(net_balance)

        total_opening_debit += account.opening_debit
        total_opening_credit += account.opening_credit

        total_debit += account.total_debit
        total_credit += account.total_credit

        total_balance_debit += account.balance_debit
        total_balance_credit += account.balance_credit

    return render(
        request,
        "accounting/trial_balance.html",
        {
            "accounts": accounts,
            "fiscal_years": fiscal_years,
            "selected_fiscal_year": fiscal_year_id,

            "total_opening_debit": total_opening_debit,
            "total_opening_credit": total_opening_credit,

            "total_debit": total_debit,
            "total_credit": total_credit,

            "total_balance_debit": total_balance_debit,
            "total_balance_credit": total_balance_credit,

            "is_balanced": (
                total_opening_debit == total_opening_credit
                and total_debit == total_credit
            ),

            "from_date": from_date,
            "to_date": to_date,
        },
    )
def opening_balance_create(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    if request.method == "POST":
        opening_form = OpeningBalanceForm(request.POST)
        line_formset = OpeningBalanceLineFormSet(request.POST)

        if opening_form.is_valid() and line_formset.is_valid():
            fiscal_year = opening_form.cleaned_data["fiscal_year"]

            if fiscal_year.company_id != current_company.id:
                opening_form.add_error(
                    "fiscal_year",
                    "سال مالی انتخاب‌شده متعلق به شرکت فعال نیست.",
                )
            else:
                lines = []
                invalid_account = False

                for form in line_formset:
                    cleaned = form.cleaned_data

                    if not cleaned:
                        continue

                    account = cleaned.get("account")
                    debit = cleaned.get("debit") or 0
                    credit = cleaned.get("credit") or 0
                    description = cleaned.get("description", "")

                    if not account:
                        continue

                    if account.company_id != current_company.id:
                        form.add_error(
                            "account",
                            "حساب انتخاب‌شده متعلق به شرکت فعال نیست.",
                        )
                        invalid_account = True
                        continue

                    lines.append(
                        {
                            "account": account,
                            "debit": debit,
                            "credit": credit,
                            "description": description,
                        }
                    )

                if not invalid_account:
                    try:
                        create_opening_balance(
                            fiscal_year=fiscal_year,
                            date=opening_form.cleaned_data["date"],
                            description=opening_form.cleaned_data["description"],
                            lines=lines,
                        )

                        messages.success(
                            request,
                            "مانده افتتاحیه با موفقیت ثبت شد."
                        )

                        return redirect("opening_balance_create")

                    except ValidationError as error:
                        opening_form.add_error(None, error)

    else:
        opening_form = OpeningBalanceForm()
        line_formset = OpeningBalanceLineFormSet()

    return render(
        request,
        "accounting/opening_balance_form.html",
        {
            "opening_form": opening_form,
            "line_formset": line_formset,
        },
    )
def opening_balance_list(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    opening_balances = (
        OpeningBalance.objects
        .filter(
            fiscal_year__company=current_company,
        )
        .select_related("fiscal_year")
        .prefetch_related("lines__account")
        .order_by("-date", "-id")
    )

    for opening_balance in opening_balances:
        totals = opening_balance.lines.aggregate(
            total_debit=Sum("debit"),
            total_credit=Sum("credit"),
        )

        opening_balance.total_debit = totals["total_debit"] or 0
        opening_balance.total_credit = totals["total_credit"] or 0

    return render(
        request,
        "accounting/opening_balance_list.html",
        {
            "opening_balances": opening_balances,
        },
    )
def opening_balance_detail(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(request, "شرکت فعالی انتخاب نشده است.")
        return redirect("organization:select_company")

    opening_balance = get_object_or_404(
        OpeningBalance.objects
        .select_related("fiscal_year")
        .prefetch_related("lines__account"),
        pk=pk,
        fiscal_year__company=current_company,
    )

    totals = opening_balance.lines.aggregate(
        total_debit=Sum("debit"),
        total_credit=Sum("credit"),
    )

    return render(
        request,
        "accounting/opening_balance_detail.html",
        {
            "opening_balance": opening_balance,
            "total_debit": totals["total_debit"] or 0,
            "total_credit": totals["total_credit"] or 0,
        },
    )
def fiscal_year_list(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(
            request,
            "شرکت فعالی انتخاب نشده است."
        )
        return redirect("organization:select_company")

    fiscal_years = FiscalYear.objects.filter(
        company=current_company
    ).order_by("-start_date")

    return render(
        request,
        "accounting/fiscal_year_list.html",
        {
            "fiscal_years": fiscal_years,
        },
    )


def fiscal_year_create(request):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(
            request,
            "شرکت فعالی انتخاب نشده است."
        )
        return redirect("organization:select_company")

    if request.method == "POST":
        form = FiscalYearForm(request.POST)

        if form.is_valid():
            fiscal_year = form.save(commit=False)
            fiscal_year.company = current_company
            fiscal_year.save()

            messages.success(
                request,
                "سال مالی با موفقیت ایجاد شد."
            )

            return redirect("fiscal_year_list")

    else:
        form = FiscalYearForm()

    return render(
        request,
        "accounting/fiscal_year_form.html",
        {
            "form": form,
        },
    )
def fiscal_year_delete(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(
            request,
            "شرکت فعالی انتخاب نشده است."
        )
        return redirect("organization:select_company")

    fiscal_year = get_object_or_404(
        FiscalYear,
        pk=pk,
        company=current_company,
    )

    has_journal_entries = JournalEntry.objects.filter(
        fiscal_year=fiscal_year
    ).exists()

    has_opening_balances = OpeningBalance.objects.filter(
        fiscal_year=fiscal_year
    ).exists()

    if has_journal_entries or has_opening_balances:
        messages.error(
            request,
            "این سال مالی قابل حذف نیست؛ برای آن سند حسابداری "
            "یا مانده افتتاحیه ثبت شده است."
        )
        return redirect("fiscal_year_list")

    if request.method == "POST":
        form = FiscalYearDeleteForm(request.POST)

        if form.is_valid():
            fiscal_year.delete()

            messages.success(
                request,
                "سال مالی با موفقیت حذف شد."
            )

            return redirect("fiscal_year_list")
    else:
        form = FiscalYearDeleteForm()

    return render(
        request,
        "accounting/fiscal_year_confirm_delete.html",
        {
            "fiscal_year": fiscal_year,
            "form": form,
        },
    )
def fiscal_year_edit(request, pk):
    current_company = CompanyContext.get_current_company()

    if current_company is None:
        messages.error(
            request,
            "شرکت فعالی انتخاب نشده است."
        )
        return redirect("organization:select_company")

    fiscal_year = get_object_or_404(
        FiscalYear,
        pk=pk,
        company=current_company,
    )

    if request.method == "POST":
        form = FiscalYearForm(request.POST, instance=fiscal_year)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                "سال مالی با موفقیت ویرایش شد."
            )

            return redirect("fiscal_year_list")

    else:
        form = FiscalYearForm(instance=fiscal_year)

    return render(
        request,
        "accounting/fiscal_year_form.html",
        {
            "form": form,
            "fiscal_year": fiscal_year,
        },
    )