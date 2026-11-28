from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import render, redirect
from django.utils.http import url_has_allowed_host_and_scheme

from apps.organization.models import Membership

from django.http import HttpResponse
from apps.organization.context import CompanyContext




@login_required
def select_company(request):

    memberships = (
        Membership.objects
        .select_related("company")
        .filter(
            user=request.user,
            is_active=True,
            company__is_active=True,
        )
        .order_by("company__name")
    )

    if request.method == "POST":
        company_id = request.POST.get("company_id")

        membership = memberships.filter(
            company_id=company_id
        ).first()

        if membership:
            request.session["active_company_id"] = membership.company_id

            messages.success(
                request,
                f"شرکت فعال شما به «{membership.company.name}» تغییر کرد."
            )

            next_url = request.POST.get("next", "/")

            if url_has_allowed_host_and_scheme(
                next_url,
                allowed_hosts={request.get_host()},
                require_https=request.is_secure(),
            ):
                return redirect(next_url)

            return redirect("/")

        messages.error(request, "شرکت انتخاب‌شده معتبر نیست یا دسترسی فعال ندارید.")

    return render(
        request,
        "organization/select_company.html",
        {"memberships": memberships},
    )

@login_required
def current_company_test(request):
    company = CompanyContext.get_current_company()

    if company is None:
        return HttpResponse(
            "هیچ شرکت فعالی برای این کاربر انتخاب نشده است."
        )

    return HttpResponse(
        f"شرکت فعال: {company.name}<br>"
        f"Company ID: {company.id}"
    )
