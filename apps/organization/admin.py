from django.contrib import admin

from .models import Company, Branch, Role, Membership


@admin.register(Company)
class CompanyAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "legal_name",
        "national_id",
        "economic_code",
        "is_active",
        "created_at",
    )
    list_filter = ("is_active",)
    search_fields = (
        "name",
        "legal_name",
        "national_id",
        "economic_code",
    )


@admin.register(Branch)
class BranchAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "company",
        "is_active",
        "created_at",
    )
    list_filter = (
        "company",
        "is_active",
    )
    search_fields = (
        "name",
        "code",
        "company__name",
    )


@admin.register(Role)
class RoleAdmin(admin.ModelAdmin):
    list_display = (
        "name",
        "code",
        "is_active",
    )
    list_filter = ("is_active",)
    search_fields = (
        "name",
        "code",
    )


@admin.register(Membership)
class MembershipAdmin(admin.ModelAdmin):
    list_display = (
        "user",
        "company",
        "role",
        "is_active",
        "created_at",
    )
    list_filter = (
        "company",
        "role",
        "is_active",
    )
    search_fields = (
        "user__username",
        "company__name",
        "role__name",
    )

# Register your models here.
