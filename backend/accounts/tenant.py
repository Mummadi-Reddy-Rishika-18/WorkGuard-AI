from contextvars import ContextVar
from django.db import models

_current_company_id = ContextVar("workguard_current_company_id", default=None)
_current_employee_id = ContextVar("workguard_current_employee_id", default=None)
_current_manager_id = ContextVar("workguard_current_manager_id", default=None)


def set_current_company_id(company_id):
    return _current_company_id.set(company_id)


def reset_current_company_id(token):
    _current_company_id.reset(token)


def get_current_company_id():
    return _current_company_id.get()


def set_current_employee_id(employee_id):
    return _current_employee_id.set(employee_id)


def reset_current_employee_id(token):
    _current_employee_id.reset(token)


def get_current_employee_id():
    return _current_employee_id.get()


def set_current_manager_id(manager_id):
    return _current_manager_id.set(manager_id)


def reset_current_manager_id(token):
    _current_manager_id.reset(token)


def get_current_manager_id():
    return _current_manager_id.get()


class TenantManager(models.Manager):
    """Company-scoped ORM manager with employee and manager data isolation."""

    def create(self, **kwargs):
        company_id = get_current_company_id()
        if (self.model.__name__ == "Employee" and company_id is not None
                and "company" not in kwargs and "company_id" not in kwargs):
            kwargs["company_id"] = company_id
        return super().create(**kwargs)

    def get_queryset(self):
        queryset = super().get_queryset()
        company_id = get_current_company_id()
        employee_id = get_current_employee_id()
        manager_id = get_current_manager_id()
        model_name = self.model.__name__

        if model_name == "Employee":
            if company_id is not None:
                queryset = queryset.filter(company_id=company_id)
            if manager_id is not None:
                queryset = queryset.filter(manager_id=manager_id)
            if employee_id is not None:
                queryset = queryset.filter(pk=employee_id)
            return queryset

        if model_name in {"Attendance", "Payroll", "ComplianceDocument", "LeaveRequest"}:
            if company_id is not None:
                queryset = queryset.filter(employee__company_id=company_id)

            # Managers may work with attendance and leave records for their
            # assigned employees, but must never access payroll or compliance.
            if manager_id is not None:
                if model_name in {"Payroll", "ComplianceDocument"}:
                    return queryset.none()
                queryset = queryset.filter(employee__manager_id=manager_id)

            # Employees may access only their own payroll and compliance
            # documents, as well as their own attendance and leave records.
            if employee_id is not None:
                queryset = queryset.filter(employee_id=employee_id)

        return queryset
