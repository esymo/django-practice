from decimal import Decimal

from django.db import transaction
from django.core.exceptions import ValidationError

from .models import (
    Account,
    JournalEntry,
    JournalEntryLine,
    OpeningBalance,
    OpeningBalanceLine,
)



@transaction.atomic
def create_journal_entry(
    *,
    fiscal_year,
    date,
    description,
    lines,
    reference="",
    status=JournalEntry.EntryStatus.POSTED,
):
    if len(lines) < 2:
        raise ValidationError(
            "A journal entry requires at least two lines."
        )

    # کنترل محدوده تاریخ سال مالی
    if date < fiscal_year.start_date or date > fiscal_year.end_date:
        raise ValidationError(
            "تاریخ سند باید داخل محدوده سال مالی انتخاب‌شده باشد."
        )

    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for line in lines:
        account = line["account"]
        debit = Decimal(str(line.get("debit", 0)))
        credit = Decimal(str(line.get("credit", 0)))

        # کنترل تعلق حساب به شرکت سال مالی
        if account.company_id != fiscal_year.company_id:
            raise ValidationError(
                f"حساب {account.code} - {account.name} "
                "متعلق به شرکت انتخاب‌شده نیست."
            )

        if account.level != Account.AccountLevel.DETAIL:
            raise ValidationError(
                f"Account {account.code} - {account.name} "
                "cannot be used directly in a journal entry."
            )

        if not account.is_active:
            raise ValidationError(
                f"Account {account.code} - {account.name} is inactive."
            )

        if debit < 0 or credit < 0:
            raise ValidationError(
                "Debit and credit amounts cannot be negative."
            )

        if debit > 0 and credit > 0:
            raise ValidationError(
                "A journal line cannot have both debit and credit."
            )

        if debit == 0 and credit == 0:
            raise ValidationError(
                "A journal line must have either debit or credit."
            )

        total_debit += debit
        total_credit += credit

    if total_debit != total_credit:
        raise ValidationError(
            f"Journal entry is not balanced. "
            f"Debit: {total_debit}, Credit: {total_credit}"
        )

    entry = JournalEntry.objects.create(
        fiscal_year=fiscal_year,
        date=date,
        description=description,
        reference=reference,
        status=status,
    )

    for line in lines:
        JournalEntryLine.objects.create(
            journal_entry=entry,
            account=line["account"],
            debit=Decimal(str(line.get("debit", 0))),
            credit=Decimal(str(line.get("credit", 0))),
            description=line.get("description", ""),
        )

    return entry


@transaction.atomic
def create_opening_balance(
    *,
    fiscal_year,
    date,
    description,
    lines,
):
    if len(lines) < 2:
        raise ValidationError(
            "An opening balance requires at least two lines."
        )

    # کنترل محدوده تاریخ سال مالی
    if date < fiscal_year.start_date or date > fiscal_year.end_date:
        raise ValidationError(
            "تاریخ مانده افتتاحیه باید داخل محدوده سال مالی انتخاب‌شده باشد."
        )

    total_debit = Decimal("0")
    total_credit = Decimal("0")
    seen_accounts = set()

    for line in lines:
        account = line["account"]
        debit = Decimal(str(line.get("debit", 0)))
        credit = Decimal(str(line.get("credit", 0)))

        # کنترل تعلق حساب به شرکت سال مالی
        if account.company_id != fiscal_year.company_id:
            raise ValidationError(
                f"حساب {account.code} - {account.name} "
                "متعلق به شرکت انتخاب‌شده نیست."
            )

        if account.level != Account.AccountLevel.DETAIL:
            raise ValidationError(
                f"Account {account.code} - {account.name} "
                "cannot be used directly in an opening balance."
            )

        if not account.is_active:
            raise ValidationError(
                f"Account {account.code} - {account.name} is inactive."
            )

        if debit < 0 or credit < 0:
            raise ValidationError(
                "Debit and credit amounts cannot be negative."
            )

        if debit > 0 and credit > 0:
            raise ValidationError(
                "A line cannot have both debit and credit."
            )

        if debit == 0 and credit == 0:
            raise ValidationError(
                "A line must have either debit or credit."
            )

        # جلوگیری از تکرار یک حساب در همین مانده افتتاحیه
        if account.pk in seen_accounts:
            raise ValidationError(
                f"حساب {account.code} - {account.name} "
                "در این مانده افتتاحیه بیش از یک بار انتخاب شده است."
            )

        seen_accounts.add(account.pk)

        # جلوگیری از ثبت مجدد مانده افتتاحیه برای حساب در همان سال مالی
        if OpeningBalanceLine.objects.filter(
            opening_balance__fiscal_year=fiscal_year,
            account=account,
        ).exists():
            raise ValidationError(
                f"برای حساب {account.code} - {account.name} "
                f"در سال مالی {fiscal_year.name} قبلاً مانده افتتاحیه ثبت شده است."
            )

        total_debit += debit
        total_credit += credit

    if total_debit != total_credit:
        raise ValidationError(
            f"Opening balance is not balanced. "
            f"Debit: {total_debit}, Credit: {total_credit}"
        )

    opening_balance = OpeningBalance.objects.create(
        fiscal_year=fiscal_year,
        date=date,
        description=description,
    )

    for line in lines:
        OpeningBalanceLine.objects.create(
            opening_balance=opening_balance,
            account=line["account"],
            debit=Decimal(str(line.get("debit", 0))),
            credit=Decimal(str(line.get("credit", 0))),
            description=line.get("description", ""),
        )

    return opening_balance
