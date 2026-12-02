
from apps.organization.context import CompanyContext
from apps.organization.models import Membership


def user_company_context(request):
    current_company = CompanyContext.get_current_company()
    active_membership = None

    if request.user.is_authenticated and current_company:
        active_membership = (
            Membership.objects
            .select_related("role", "company")
            .filter(
                user=request.user,
                company=current_company,
                is_active=True,
                company__is_active=True,
            )
            .first()
        )

    return {
        "current_company": current_company,
        "active_membership": active_membership,
    }
