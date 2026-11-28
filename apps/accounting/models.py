from django.db import models
from django.core.exceptions import ValidationError
from django.db.models import Q
from apps.organization.models import Company


class Account(models.Model):
    class AccountType(models.TextChoices):
        ASSET = "ASSET", "Asset"
        LIABILITY = "LIABILITY", "Liability"
        EQUITY = "EQUITY", "Equity"
        REVENUE = "REVENUE", "Revenue"
        EXPENSE = "EXPENSE", "Expense"

    class AccountLevel(models.IntegerChoices):
        GROUP = 1, "Group"
        LEDGER = 2, "Ledger"
        DETAIL = 3, "Detail"

    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="accounts",
    )

    code = models.CharField(
        max_length=20
    )

    name = models.CharField(
        max_length=200
    )

    account_type = models.CharField(
        max_length=20,
        choices=AccountType.choices
    )

    level = models.PositiveSmallIntegerField(
        choices=AccountLevel.choices,
        default=AccountLevel.DETAIL
    )

    parent = models.ForeignKey(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="children"
    )

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        constraints = [
            models.UniqueConstraint(
                fields=["company", "code"],
                name="unique_account_code_per_company",
            ),
        ]

    def __str__(self):
        return f"{self.code} - {self.name}"
class JournalEntry(models.Model):
    class EntryStatus(models.TextChoices):
        DRAFT = "DRAFT", "پیش‌نویس"
        POSTED = "POSTED", "ثبت نهایی"
        CANCELLED = "CANCELLED", "ابطال‌شده"
    fiscal_year = models.ForeignKey(
        "FiscalYear",
        on_delete=models.PROTECT,
        related_name="journal_entries",
    )
    status = models.CharField(
        max_length=20,
        choices=EntryStatus.choices,
        default=EntryStatus.POSTED,
    )
    reversal_of = models.OneToOneField(
        "self",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="reversal_entry",
        verbose_name="سند اصلی",
    )
    date = models.DateField()
    description = models.CharField(max_length=500)
    reference = models.CharField(max_length=100,blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return f"{self.date} - {self.description}"


class JournalEntryLine(models.Model):
    journal_entry = models.ForeignKey(
        JournalEntry,
        on_delete=models.CASCADE,
        related_name="lines"
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="journal_lines"
    )

    debit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )

    credit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )

    description = models.CharField(
        max_length=300,
        blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(debit__gt=0) & Q(credit=0)) |
                    (Q(credit__gt=0) & Q(debit=0))
                ),
                name="line_debit_or_credit_only",
            ),
        ]

    def clean(self):
        if self.debit > 0 and self.credit > 0:
            raise ValidationError(
                "A journal line cannot have both debit and credit."
            )

        if self.debit == 0 and self.credit == 0:
            raise ValidationError(
                "A journal line must have either debit or credit."
            )

    def __str__(self):
        return f"{self.account} - {self.debit} / {self.credit}"
class FiscalYear(models.Model):
    company = models.ForeignKey(
        Company,
        on_delete=models.PROTECT,
        related_name="fiscal_years",

    )

    name = models.CharField(
        max_length=100
    )

    start_date = models.DateField()

    end_date = models.DateField()

    is_active = models.BooleanField(
        default=True
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    class Meta:
        ordering = ["-start_date"]

    def clean(self):
        if self.start_date >= self.end_date:
            raise ValidationError(
                "تاریخ شروع سال مالی باید قبل از تاریخ پایان باشد."
            )

    def __str__(self):
        return self.name
class OpeningBalance(models.Model):

    fiscal_year = models.ForeignKey(
        "FiscalYear",
        on_delete=models.PROTECT,
        related_name="opening_balances",
    )

    date = models.DateField()

    description = models.CharField(
        max_length=500
    )

    created_at = models.DateTimeField(
        auto_now_add=True
    )

    def __str__(self):
        return f"{self.fiscal_year.name} - {self.description}"




class OpeningBalanceLine(models.Model):
    opening_balance = models.ForeignKey(
        OpeningBalance,
        on_delete=models.CASCADE,
        related_name="lines"
    )

    account = models.ForeignKey(
        Account,
        on_delete=models.PROTECT,
        related_name="opening_balance_lines"
    )

    debit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )

    credit = models.DecimalField(
        max_digits=15,
        decimal_places=2,
        default=0
    )

    description = models.CharField(
        max_length=300,
        blank=True
    )

    class Meta:
        constraints = [
            models.CheckConstraint(
                condition=(
                    (Q(debit__gt=0) & Q(credit=0)) |
                    (Q(credit__gt=0) & Q(debit=0))
                ),
                name="opening_line_debit_or_credit_only",
            ),
        ]

    def clean(self):
        if self.debit > 0 and self.credit > 0:
            raise ValidationError(
                "A line cannot have both debit and credit."
            )

        if self.debit == 0 and self.credit == 0:
            raise ValidationError(
                "A line must have either debit or credit."
            )

    def __str__(self):
        return f"{self.account} - {self.debit} / {self.credit}"
