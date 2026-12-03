from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.utils.http import url_has_allowed_host_and_scheme

from apps.organization.models import Membership,Company,Branch,Role

from django.http import HttpResponse, JsonResponse
from apps.organization.context import CompanyContext
from django.contrib.auth.models import User
from django.shortcuts import get_object_or_404, render, redirect

from .forms import UserCreateForm, UserEditForm,CompanyForm,BranchForm,MembershipForm,RoleForm
from django.contrib.auth import authenticate, login, logout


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
@login_required
def user_list(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه دسترسی به مدیریت کاربران را ندارید."
        )
        return redirect("/")

    users = User.objects.all().order_by("username")

    return render(
        request,
        "organization/user_list.html",
        {
            "users": users,
        },
    )
@login_required
def user_create(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه ایجاد کاربر را ندارید."
        )
        return redirect("organization:user_list")

    if request.method == "POST":
        form = UserCreateForm(request.POST)

        if form.is_valid():
            user = form.save()

            messages.success(
                request,
                f"کاربر «{user.username}» با موفقیت ایجاد شد."
            )

            return redirect("organization:user_list")

    else:
        form = UserCreateForm()

    return render(
        request,
        "organization/user_form.html",
        {
            "form": form,
            "is_edit": False,
        },
    )
@login_required
def user_edit(request, pk):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه ویرایش کاربران را ندارید."
        )
        return redirect("organization:user_list")

    user = get_object_or_404(User, pk=pk)

    if request.method == "POST":
        form = UserEditForm(request.POST, instance=user)

        if form.is_valid():
            form.save()

            messages.success(
                request,
                f"اطلاعات کاربر «{user.username}» با موفقیت ویرایش شد."
            )

            return redirect("organization:user_list")

    else:
        form = UserEditForm(instance=user)

    return render(
        request,
        "organization/user_form.html",
        {
            "form": form,
            "user_obj": user,
            "is_edit": True,
        },
    )

def login_view(request):
    if request.user.is_authenticated:
        return JsonResponse({
            "success": True,
            "message": "شما قبلاً وارد سیستم شده‌اید.",
        })

    if request.method != "POST":
        return JsonResponse(
            {
                "success": False,
                "message": "درخواست نامعتبر است.",
            },
            status=400,
        )

    username = request.POST.get("username", "").strip()
    password = request.POST.get("password", "")

    if not username or not password:
        return JsonResponse(
            {
                "success": False,
                "message": "نام کاربری و رمز عبور را وارد کنید.",
            },
            status=400,
        )

    user = authenticate(
        request,
        username=username,
        password=password,
    )

    if user is None:
        return JsonResponse(
            {
                "success": False,
                "message": "نام کاربری یا رمز عبور صحیح نیست.",
            },
            status=401,
        )

    if not user.is_active:
        return JsonResponse(
            {
                "success": False,
                "message": "حساب کاربری شما غیرفعال است.",
            },
            status=403,
        )

    login(request, user)

    return JsonResponse(
        {
            "success": True,
            "message": "ورود با موفقیت انجام شد.",
            "redirect": request.POST.get("next") or request.META.get(
                "HTTP_REFERER",
                "/",
            ),
        }
    )
@login_required
def logout_view(request):
    if request.method == "POST":
        logout(request)

    return redirect("/")
@login_required
def company_list(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه دسترسی به مدیریت شرکت‌ها را ندارید."
        )
        return redirect("/")

    companies = Company.objects.all().order_by("name")

    return render(
        request,
        "organization/company_list.html",
        {"companies": companies},
    )
@login_required
def company_create(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه ایجاد شرکت را ندارید."
        )
        return redirect("organization:company_list")

    if request.method == "POST":
        form = CompanyForm(request.POST)

        if form.is_valid():
            company = form.save()

            messages.success(
                request,
                f"شرکت «{company.name}» با موفقیت ایجاد شد."
            )

            return redirect("organization:company_list")

    else:
        form = CompanyForm()

    return render(
        request,
        "organization/company_form.html",
        {
            "form": form,
            "is_edit": False,
        },
    )
@login_required
def company_edit(request, pk):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه ویرایش شرکت‌ها را ندارید."
        )
        return redirect("organization:company_list")

    company = get_object_or_404(Company, pk=pk)

    if request.method == "POST":
        form = CompanyForm(request.POST, instance=company)

        if form.is_valid():
            company = form.save()

            messages.success(
                request,
                f"اطلاعات شرکت «{company.name}» با موفقیت ویرایش شد."
            )

            return redirect("organization:company_list")

    else:
        form = CompanyForm(instance=company)

    return render(
        request,
        "organization/company_form.html",
        {
            "form": form,
            "company": company,
            "is_edit": True,
        },
    )
@login_required
def branch_list(request):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه مدیریت شعب را ندارید.")
        return redirect("/")

    branches = (
        Branch.objects
        .select_related("company")
        .order_by("company__name", "name")
    )

    return render(
        request,
        "organization/branch_list.html",
        {"branches": branches},
    )


@login_required
def branch_create(request):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه ایجاد شعبه را ندارید.")
        return redirect("organization:branch_list")

    if request.method == "POST":
        form = BranchForm(request.POST)

        if form.is_valid():
            branch = form.save()

            messages.success(
                request,
                f"شعبه «{branch.name}» با موفقیت ایجاد شد."
            )
            return redirect("organization:branch_list")

    else:
        form = BranchForm()

    return render(
        request,
        "organization/branch_form.html",
        {"form": form, "is_edit": False},
    )
@login_required
def branch_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه ویرایش شعب را ندارید.")
        return redirect("organization:branch_list")

    branch = get_object_or_404(Branch, pk=pk)

    if request.method == "POST":
        form = BranchForm(request.POST, instance=branch)

        if form.is_valid():
            branch = form.save()

            messages.success(
                request,
                f"اطلاعات شعبه «{branch.name}» با موفقیت ویرایش شد."
            )

            return redirect("organization:branch_list")

    else:
        form = BranchForm(instance=branch)

    return render(
        request,
        "organization/branch_form.html",
        {
            "form": form,
            "branch": branch,
            "is_edit": True,
        },
    )
@login_required
def membership_list(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه مدیریت عضویت کاربران را ندارید."
        )
        return redirect("/")

    memberships = (
        Membership.objects
        .select_related("user", "company", "role")
        .prefetch_related("branches")
        .order_by("company__name", "user__username")
    )

    return render(
        request,
        "organization/membership_list.html",
        {"memberships": memberships},
    )
@login_required
def membership_create(request):
    if not request.user.is_staff:
        messages.error(
            request,
            "شما اجازه ایجاد عضویت را ندارید."
        )
        return redirect("organization:membership_list")

    if request.method == "POST":
        form = MembershipForm(request.POST)

        if form.is_valid():
            membership = form.save()

            messages.success(
                request,
                f"عضویت کاربر «{membership.user.username}» "
                f"در شرکت «{membership.company.name}» با موفقیت ایجاد شد."
            )

            return redirect("organization:membership_list")

    else:
        form = MembershipForm()

    return render(
        request,
        "organization/membership_form.html",
        {
            "form": form,
            "is_edit": False,
        },
    )
@login_required
def membership_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه ویرایش عضویت‌ها را ندارید.")
        return redirect("organization:membership_list")

    membership = get_object_or_404(
        Membership.objects.select_related("user", "company", "role"),
        pk=pk,
    )

    if request.method == "POST":
        form = MembershipForm(request.POST, instance=membership)

        if form.is_valid():
            membership = form.save()

            messages.success(
                request,
                f"عضویت کاربر «{membership.user.username}» با موفقیت ویرایش شد."
            )

            return redirect("organization:membership_list")
    else:
        form = MembershipForm(instance=membership)

    return render(
        request,
        "organization/membership_form.html",
        {
            "form": form,
            "membership": membership,
            "is_edit": True,
        },
    )
@login_required
def company_branches(request, company_id):
    if not request.user.is_staff:
        return JsonResponse(
            {"error": "دسترسی غیرمجاز"},
            status=403,
        )

    branches = Branch.objects.filter(
        company_id=company_id,
        company__is_active=True,
        is_active=True,
    ).order_by("name")

    data = [
        {
            "id": branch.id,
            "name": branch.name,
        }
        for branch in branches
    ]

    return JsonResponse(data, safe=False)
@login_required
def role_list(request):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه مدیریت نقش‌ها را ندارید.")
        return redirect("/")

    roles = Role.objects.prefetch_related("permissions").order_by("name")

    return render(
        request,
        "organization/role_list.html",
        {"roles": roles},
    )


@login_required
def role_create(request):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه ایجاد نقش را ندارید.")
        return redirect("organization:role_list")

    if request.method == "POST":
        form = RoleForm(request.POST)

        if form.is_valid():
            role = form.save()

            messages.success(
                request,
                f"نقش «{role.name}» با موفقیت ایجاد شد."
            )

            return redirect("organization:role_list")
    else:
        form = RoleForm()

    return render(
        request,
        "organization/role_form.html",
        {"form": form, "is_edit": False},
    )


@login_required
def role_edit(request, pk):
    if not request.user.is_staff:
        messages.error(request, "شما اجازه ویرایش نقش‌ها را ندارید.")
        return redirect("organization:role_list")

    role = get_object_or_404(Role, pk=pk)

    if request.method == "POST":
        form = RoleForm(request.POST, instance=role)

        if form.is_valid():
            role = form.save()

            messages.success(
                request,
                f"نقش «{role.name}» با موفقیت ویرایش شد."
            )

            return redirect("organization:role_list")
    else:
        form = RoleForm(instance=role)

    return render(
        request,
        "organization/role_form.html",
        {
            "form": form,
            "role": role,
            "is_edit": True,
        },
    )