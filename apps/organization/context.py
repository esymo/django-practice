
from contextvars import ContextVar

_current_company = ContextVar("current_company", default=None)


class CompanyContext:

    @staticmethod
    def get_current_company():
        return _current_company.get()

    @staticmethod
    def set_current_company(company):
        return _current_company.set(company)

    @staticmethod
    def reset_current_company(token):
        _current_company.reset(token)

    @staticmethod
    def clear_current_company():
        _current_company.set(None)
