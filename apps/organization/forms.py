from django import forms
from django.contrib.auth.models import User,Permission
from apps.organization.models import Company,Branch,Role,Membership


class UserCreateForm(forms.ModelForm):
    password = forms.CharField(
        label="رمز عبور",
        widget=forms.PasswordInput(
            attrs={"class": "form-control"}
        ),
        min_length=8,
    )

    password_confirm = forms.CharField(
        label="تکرار رمز عبور",
        widget=forms.PasswordInput(
            attrs={"class": "form-control"}
        ),
    )

    class Meta:
        model = User
        fields = [
            "username",
            "first_name",
            "last_name",
            "email",
            "is_active",
        ]
        widgets = {
            "username": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "first_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "last_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control"}
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def clean_username(self):
        username = self.cleaned_data["username"]

        if User.objects.filter(username=username).exists():
            raise forms.ValidationError(
                "این نام کاربری قبلاً استفاده شده است."
            )

        return username

    def clean(self):
        cleaned_data = super().clean()

        password = cleaned_data.get("password")
        password_confirm = cleaned_data.get("password_confirm")

        if password and password != password_confirm:
            raise forms.ValidationError(
                "رمز عبور و تکرار آن یکسان نیستند."
            )

        return cleaned_data

    def save(self, commit=True):
        user = super().save(commit=False)
        user.set_password(self.cleaned_data["password"])

        if commit:
            user.save()

        return user


class UserEditForm(forms.ModelForm):
    class Meta:
        model = User
        fields = [
            "first_name",
            "last_name",
            "email",
            "is_active",
        ]
        widgets = {
            "first_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "last_name": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "email": forms.EmailInput(
                attrs={"class": "form-control"}
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
class CompanyForm(forms.ModelForm):
    class Meta:
        model = Company
        fields = [
            "name",
            "legal_name",
            "national_id",
            "economic_code",
            "registration_number",
            "is_active",
        ]
        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "legal_name": forms.TextInput(attrs={"class": "form-control"}),
            "national_id": forms.TextInput(attrs={"class": "form-control"}),
            "economic_code": forms.TextInput(attrs={"class": "form-control"}),
            "registration_number": forms.TextInput(
                attrs={"class": "form-control"}
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = [
            "company",
            "name",
            "code",
            "is_active",
        ]
        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }
class BranchForm(forms.ModelForm):
    class Meta:
        model = Branch
        fields = [
            "company",
            "name",
            "code",
            "is_active",
        ]
        widgets = {
            "company": forms.Select(attrs={"class": "form-select"}),
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        )
class MembershipForm(forms.ModelForm):
    class Meta:
        model = Membership
        fields = [
            "user",
            "company",
            "role",
            "branches",
            "is_active",
        ]
        widgets = {
            "user": forms.Select(attrs={"class": "form-select"}),
            "company": forms.Select(attrs={"class": "form-select"}),
            "role": forms.Select(attrs={"class": "form-select"}),
            "branches": forms.SelectMultiple(
                attrs={
                    "class": "form-select",
                    "size": 6,
                }
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["user"].queryset = User.objects.filter(
            is_active=True
        ).order_by("username")

        self.fields["company"].queryset = Company.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["role"].queryset = Role.objects.filter(
            is_active=True
        ).order_by("name")

        self.fields["branches"].queryset = Branch.objects.none()

        company_id = None

        if self.instance and self.instance.pk:
            company_id = self.instance.company_id

        if not company_id:
            company_id = self.data.get("company")

        if company_id:
            self.fields["branches"].queryset = Branch.objects.filter(
                company_id=company_id,
                is_active=True,
            ).order_by("name")

    def clean(self):
        cleaned_data = super().clean()

        company = cleaned_data.get("company")
        branches = cleaned_data.get("branches")

        if company and branches:
            invalid_branches = branches.exclude(
                company=company
            )

            if invalid_branches.exists():
                raise forms.ValidationError(
                    "شعب انتخاب‌شده باید متعلق به شرکت انتخاب‌شده باشند."
                )

        return cleaned_data
class RoleForm(forms.ModelForm):
    class Meta:
        model = Role
        fields = [
            "name",
            "code",
            "description",
            "permissions",
            "is_active",
        ]

        widgets = {
            "name": forms.TextInput(attrs={"class": "form-control"}),
            "code": forms.TextInput(attrs={"class": "form-control"}),
            "description": forms.TextInput(attrs={"class": "form-control"}),
            "permissions": forms.SelectMultiple(
                attrs={"class": "form-select", "size": 10}
            ),
            "is_active": forms.CheckboxInput(
                attrs={"class": "form-check-input"}
            ),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        self.fields["permissions"].queryset = (
            Permission.objects
            .select_related("content_type")
            .order_by("content_type__app_label", "codename")
        )