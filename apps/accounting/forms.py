from decimal import Decimal

from django import forms
from django.core.exceptions import ValidationError
from django.forms import formset_factory
from django.forms import BaseFormSet
from apps.organization.context import CompanyContext
from .models import Account, FiscalYear, JournalEntry, OpeningBalance



class JournalEntryForm(forms.ModelForm):
    class Meta:
        model = JournalEntry
        fields = ["fiscal_year", "date", "description", "reference"]
        widgets = {
            "fiscal_year": forms.Select(
                attrs={"class": "form-select"}
            ),
            "date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "description": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "شرح سند",
                }
            ),
            "reference": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "شماره / مرجع",
                }
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current_company = CompanyContext.get_current_company()

        if current_company is None:
            active_years = FiscalYear.objects.none()
        else:
            active_years = FiscalYear.objects.filter(
                company=current_company,
                is_active=True,
            ).order_by("-start_date")

        self.fields["fiscal_year"].queryset = active_years

        if not self.is_bound and not self.instance.pk:
            active_year = active_years.first()

            if active_year:
                self.fields["fiscal_year"].initial = active_year
class JournalEntryLineForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        label="حساب",
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    debit = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        label="بدهکار",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control debit-input",
                "min": "0",
                "step": "0.01",
                "placeholder": "0",
            }
        ),
    )

    credit = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        label="بستانکار",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control credit-input",
                "min": "0",
                "step": "0.01",
                "placeholder": "0",
            }
        ),
    )

    description = forms.CharField(
        required=False,
        label="شرح",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "شرح ردیف",
            }
        ),
    )

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current_company = CompanyContext.get_current_company()

        if current_company is None:
            self.fields["account"].queryset = Account.objects.none()
        else:
            self.fields["account"].queryset = (
                Account.objects
                .filter(
                    company=current_company,
                    level=Account.AccountLevel.DETAIL,
                    is_active=True,
                )
                .order_by("code")
            )

    def clean(self):
        cleaned_data = super().clean()

        account = cleaned_data.get("account")
        debit = cleaned_data.get("debit") or Decimal("0")
        credit = cleaned_data.get("credit") or Decimal("0")

        if not account and debit == 0 and credit == 0:
            return cleaned_data

        if not account:
            raise ValidationError("حساب را انتخاب کنید.")

        if debit > 0 and credit > 0:
            raise ValidationError(
                "یک ردیف نمی‌تواند همزمان بدهکار و بستانکار باشد."
            )

        if debit == 0 and credit == 0:
            raise ValidationError(
                "برای ردیف حسابداری مبلغ بدهکار یا بستانکار را وارد کنید."
            )

        return cleaned_data
class BaseJournalEntryLineFormSet(BaseFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        total_debit = Decimal("0")
        total_credit = Decimal("0")
        valid_lines = 0

        for form in self.forms:
            if not form.cleaned_data:
                continue

            account = form.cleaned_data.get("account")
            debit = form.cleaned_data.get("debit") or Decimal("0")
            credit = form.cleaned_data.get("credit") or Decimal("0")

            if not account:
                continue

            valid_lines += 1
            total_debit += debit
            total_credit += credit

        if valid_lines < 2:
            raise ValidationError(
                "سند حسابداری باید حداقل دو ردیف داشته باشد."
            )

        if total_debit != total_credit:
            raise ValidationError(
                f"سند نامتوازن است. "
                f"بدهکار: {total_debit} - "
                f"بستانکار: {total_credit}"
            )

JournalEntryLineFormSet = formset_factory(
    JournalEntryLineForm,
    formset=BaseJournalEntryLineFormSet,
    extra=2,
    min_num=2,
    validate_min=True,
)
class OpeningBalanceForm(forms.ModelForm):
    class Meta:
        model = OpeningBalance
        fields = ["fiscal_year", "date", "description"]
        widgets = {
            "fiscal_year": forms.Select(attrs={"class": "form-select"}),
            "date": forms.DateInput(
                attrs={"type": "date", "class": "form-control"}
            ),
            "description": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "شرح مانده افتتاحیه",
                }
            ),
        }
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current_company = CompanyContext.get_current_company()

        if current_company is None:
            active_years = FiscalYear.objects.none()
        else:
            active_years = FiscalYear.objects.filter(
                company=current_company,
                is_active=True,
            ).order_by("-start_date")

        self.fields["fiscal_year"].queryset = active_years

        if not self.is_bound and not self.instance.pk:
            active_year = active_years.first()

            if active_year:
                self.fields["fiscal_year"].initial = active_year


class OpeningBalanceLineForm(forms.Form):
    account = forms.ModelChoiceField(
        queryset=Account.objects.none(),
        label="حساب",
        widget=forms.Select(
            attrs={
                "class": "form-select",
            }
        ),
    )

    debit = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        label="بدهکار",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control opening-debit-input",
                "min": "0",
                "step": "0.01",
                "placeholder": "0",
            }
        ),
    )

    credit = forms.DecimalField(
        max_digits=15,
        decimal_places=2,
        min_value=Decimal("0"),
        required=False,
        label="بستانکار",
        widget=forms.NumberInput(
            attrs={
                "class": "form-control opening-credit-input",
                "min": "0",
                "step": "0.01",
                "placeholder": "0",
            }
        ),
    )

    description = forms.CharField(
        required=False,
        label="شرح",
        widget=forms.TextInput(
            attrs={
                "class": "form-control",
                "placeholder": "شرح ردیف",
            }
        ),
    )
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        current_company = CompanyContext.get_current_company()

        if current_company is None:
            self.fields["account"].queryset = Account.objects.none()
        else:
            self.fields["account"].queryset = (
                Account.objects
                .filter(
                    company=current_company,
                    level=Account.AccountLevel.DETAIL,
                    is_active=True,
                )
                .order_by("code")
            )
    def clean(self):
        cleaned_data = super().clean()

        account = cleaned_data.get("account")
        debit = cleaned_data.get("debit") or Decimal("0")
        credit = cleaned_data.get("credit") or Decimal("0")

        if not account and debit == 0 and credit == 0:
            return cleaned_data

        if not account:
            raise ValidationError("حساب را انتخاب کنید.")

        if debit > 0 and credit > 0:
            raise ValidationError(
                "یک ردیف نمی‌تواند همزمان بدهکار و بستانکار باشد."
            )

        if debit == 0 and credit == 0:
            raise ValidationError(
                "برای ردیف حسابداری مبلغ بدهکار یا بستانکار را وارد کنید."
            )

        return cleaned_data


class BaseOpeningBalanceLineFormSet(BaseFormSet):

    def clean(self):
        super().clean()

        if any(self.errors):
            return

        total_debit = Decimal("0")
        total_credit = Decimal("0")
        valid_lines = 0

        for form in self.forms:
            if not form.cleaned_data:
                continue

            account = form.cleaned_data.get("account")
            debit = form.cleaned_data.get("debit") or Decimal("0")
            credit = form.cleaned_data.get("credit") or Decimal("0")

            if not account:
                continue

            valid_lines += 1
            total_debit += debit
            total_credit += credit

        if valid_lines < 2:
            raise ValidationError(
                "مانده افتتاحیه باید حداقل دو ردیف داشته باشد."
            )

        if total_debit != total_credit:
            raise ValidationError(
                f"مانده افتتاحیه نامتوازن است. "
                f"بدهکار: {total_debit} - "
                f"بستانکار: {total_credit}"
            )


OpeningBalanceLineFormSet = formset_factory(
    OpeningBalanceLineForm,
    formset=BaseOpeningBalanceLineFormSet,
    extra=2,
    min_num=2,
    validate_min=True,
)
class FiscalYearForm(forms.ModelForm):
    class Meta:
        model = FiscalYear
        fields = ["name", "start_date", "end_date", "is_active"]
        widgets = {
            "name": forms.TextInput(
                attrs={
                    "class": "form-control",
                    "placeholder": "مثلاً سال مالی 1406",
                }
            ),
            "start_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),
            "end_date": forms.DateInput(
                attrs={
                    "type": "date",
                    "class": "form-control",
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={
                    "class": "form-check-input",
                }
            ),
        }

    def clean(self):
        cleaned_data = super().clean()

        start_date = cleaned_data.get("start_date")
        end_date = cleaned_data.get("end_date")

        if start_date and end_date:

            if start_date >= end_date:
                raise forms.ValidationError(
                    "تاریخ شروع سال مالی باید قبل از تاریخ پایان باشد."
                )
            overlapping_year = FiscalYear.objects.filter(
                start_date__lte=end_date,
                end_date__gte=start_date,
            )

            if self.instance.pk:
                overlapping_year = overlapping_year.exclude(
                    pk=self.instance.pk
                )

            if overlapping_year.exists():
                raise forms.ValidationError(
                    "بازه زمانی این سال مالی با یک سال مالی دیگر هم‌پوشانی دارد."
                )
            if cleaned_data.get("is_active"):
                active_years = FiscalYear.objects.filter(
                    is_active=True
                )

                if self.instance.pk:
                    active_years = active_years.exclude(
                        pk=self.instance.pk
                )

                if active_years.exists():
                    raise forms.ValidationError(
                        "در حال حاضر یک سال مالی فعال وجود دارد. "
                        "ابتدا سال مالی فعال فعلی را غیرفعال کنید."
                 )

        return cleaned_data
class FiscalYearDeleteForm(forms.Form):
    confirm = forms.BooleanField(
        required=True,
        label="تأیید حذف سال مالی",
        widget=forms.CheckboxInput(
            attrs={"class": "form-check-input"}
        ),
    )