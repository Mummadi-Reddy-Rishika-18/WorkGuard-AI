from contextvars import ContextVar
from django.db import models

_current_company_id = ContextVar("workguard_current_company_id", default=None)


def set_current_company_id(company_id):
    return _current_company_id.set(company_id)


def reset_current_company_id(token):
    _current_company_id.reset(token)


def get_current_company_id():
    return _current_company_id.get()


class TenantManager(models.Manager):
    """
    Scopes normal ORM queries to the company attached to the current API request.

    Outside an authenticated tenant request (for example migrations and the
    Django superuser admin), the manager does not apply a tenant filter.
    """

    def create(self, **kwargs):
        company_id = get_current_company_id()
        if (
            self.model.__name__ == "Employee"
            and company_id is not None
            and "company" not in kwargs
            and "company_id" not in kwargs
        ):
            kwargs["company_id"] = company_id
        return super().create(**kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        company_id = get_current_company_id()

        if company_id is None:
            return queryset

        model_name = self.model.__name__
        if model_name == "Employee":
            return queryset.filter(company_id=company_id)

        if model_name in {
            "Attendance",
            "Payroll",
            "ComplianceDocument",
            "LeaveRequest",
        }:
            return queryset.filter(employee__company_id=company_id)

        return queryset
