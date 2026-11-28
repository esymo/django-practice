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
    """
    Create a balanced double-entry journal entry.

    lines example:

    [
        {
            "account": account,
            "debit": Decimal("1000000"),
            "credit": Decimal("0"),
        },
        {
            "account": account,
            "debit": Decimal("0"),
            "credit": Decimal("1000000"),
        },
    ]
    """

    if not lines:
        raise ValidationError("Journal entry must contain at least two lines.")

    if len(lines) < 2:
        raise ValidationError("A journal entry requires at least two lines.")

    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for line in lines:
        account = line["account"]

        if account.level != Account.AccountLevel.DETAIL:
             raise ValidationError(
            f"Account {account.code} - {account.name} "
            "cannot be used directly in a journal entry."
            )

        if not account.is_active:
             raise ValidationError(
            f"Account {account.code} - {account.name} is inactive."
             )
        debit = Decimal(str(line.get("debit", 0)))
        credit = Decimal(str(line.get("credit", 0)))
        account = line["account"]

        if account.level != Account.AccountLevel.DETAIL:
            raise ValidationError(
                f"Account {account.code} - {account.name} "
                 "cannot be used directly in a journal entry."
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
            description=line.get("description", "")
        )
    if date < fiscal_year.start_date or date > fiscal_year.end_date:
        raise ValidationError(
        "تاریخ سند باید داخل محدوده سال مالی انتخاب‌شده باشد."
    )

    return entry
@transaction.atomic
def create_opening_balance(*, fiscal_year, date, description, lines
):
    """
    Create a balanced opening balance.

    lines example:

    [
        {
            "account": account,
            "debit": Decimal("5000000"),
            "credit": Decimal("0"),
        },
        {
            "account": account,
            "debit": Decimal("0"),
            "credit": Decimal("5000000"),
        },
    ]
    """

    if not lines:
        raise ValidationError(
            "Opening balance must contain at least two lines."
        )

    if len(lines) < 2:
        raise ValidationError(
            "An opening balance requires at least two lines."
        )

    total_debit = Decimal("0")
    total_credit = Decimal("0")

    for line in lines:
        account = line["account"]

        if account.level != Account.AccountLevel.DETAIL:
            raise ValidationError(
                f"Account {account.code} - {account.name} "
                "cannot be used directly in an opening balance."
            )

        if not account.is_active:
            raise ValidationError(
                f"Account {account.code} - {account.name} is inactive."
            )

        debit = Decimal(str(line.get("debit", 0)))
        credit = Decimal(str(line.get("credit", 0)))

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

        total_debit += debit
        total_credit += credit

    if total_debit != total_credit:
        raise ValidationError(
            f"Opening balance is not balanced. "
            f"Debit: {total_debit}, Credit: {total_credit}"
        )
    for line in lines:
        account = line["account"]
        if OpeningBalanceLine.objects.filter(
             opening_balance__fiscal_year=fiscal_year,
             account=account,
        ).exists():
            raise ValidationError(
                f"برای حساب {account.code} - {account.name} "
                 f"در سال مالی {fiscal_year.name} قبلاً مانده افتتاحیه ثبت شده است."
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
    if date < fiscal_year.start_date or date > fiscal_year.end_date:
        raise ValidationError(
        "تاریخ مانده افتتاحیه باید داخل محدوده سال مالی انتخاب‌شده باشد."
    )
    return opening_balance