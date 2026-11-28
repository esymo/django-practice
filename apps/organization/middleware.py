
from apps.organization.context import CompanyContext
from apps.organization.models import Membership


class CurrentCompanyMiddleware:

    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):

        company = None

        if request.user.is_authenticated:
            company_id = request.session.get("active_company_id")

            if company_id:
                membership = (
                    Membership.objects
                    .select_related("company")
                    .filter(
                        user=request.user,
                        company_id=company_id,
                        is_active=True,
                        company__is_active=True,
                    )
                    .first()
                )

                if membership:
                    company = membership.company

        token = CompanyContext.set_current_company(company)

        try:
            response = self.get_response(request)
            return response
        finally:
            CompanyContext.reset_current_company(token)
