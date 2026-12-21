
import json
import re
import traceback
from datetime import timedelta
from decimal import Decimal, InvalidOperation

from django.db.models import Sum
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST

from employees.models import Employee
from attendance.models import Attendance
from payroll.models import Payroll
from compliance.models import ComplianceDocument

from .ai_provider import generate_answer


# ==========================================================
# CONFIGURATION
# ==========================================================

MINISTRY_URL = (
    "https://www.labour.gov.in/offerings/schemes-and-services/"
    "details/labour-codes-gzNzQzMtQWa"
)
EPFO_URL = "https://www.epfindia.gov.in/"
ESIC_URL = "https://www.esic.gov.in/"

# Reference values only. Verify current official notifications.
EPF_WAGE_CEILING = 25000
ESI_WAGE_CEILING = 21000
ESI_DISABILITY_WAGE_CEILING = 25000

EPF_EMPLOYEE_RATE = 12.0
EPF_EMPLOYER_RATE = 12.0
ESI_EMPLOYEE_RATE = 0.75
ESI_EMPLOYER_RATE = 3.25

MAX_QUESTION_LENGTH = 500
MAX_EMPLOYEE_RECORDS = 12
MAX_COMPARISON_EMPLOYEES = 5


# ==========================================================
# GENERAL HELPERS
# ==========================================================

def normalize_text(value):
    value = str(value or "").lower()
    value = re.sub(r"[^a-z0-9\s]", " ", value)
    return " ".join(value.split())


def contains_any(text, phrases):
    return any(phrase in text for phrase in phrases)


def has_word(text, word):
    return bool(re.search(r"\b" + re.escape(word) + r"\b", text))


def format_money(amount):
    try:
        return f"₹{Decimal(str(amount or 0)):,.2f}"
    except (InvalidOperation, TypeError, ValueError):
        return "₹0.00"


def format_date(value):
    return value.strftime("%d %b %Y") if value else "Not specified"


def format_percentage(value):
    return f"{value:g}%"


def get_today():
    return timezone.localdate()


def get_active_employees():
    return Employee.objects.filter(status__iexact="Active")


def get_employee_queryset():
    return Employee.objects.all().order_by("full_name")


def get_employee_name(employee):
    return employee.full_name or "Unnamed employee"


def get_employee_list(queryset):
    employees = list(queryset)

    if not employees:
        return "No matching employees were found."

    return "\n".join(
        f"• {employee.full_name} "
        f"({employee.employee_id}) — {employee.status}"
        for employee in employees
    )


def get_employee_from_question(question):
    """
    Return an employee only when the match is unambiguous.
    Prefer full-name and employee-ID matches.
    """
    normalized = normalize_text(question)
    employees = list(get_employee_queryset())

    exact_matches = []

    for employee in employees:
        full_name = normalize_text(employee.full_name)
        employee_id = normalize_text(employee.employee_id)

        if (
            (full_name and full_name in normalized)
            or (employee_id and employee_id in normalized)
        ):
            exact_matches.append(employee)

    if len(exact_matches) == 1:
        return exact_matches[0]

    if len(exact_matches) > 1:
        return None

    ignored = {
        "show", "give", "tell", "what", "where", "when", "who",
        "which", "employee", "employees", "salary", "payroll",
        "details", "attendance", "present", "absent", "status",
        "paid", "pending", "about", "information", "please",
        "find", "get", "the", "for", "and", "his", "her",
        "their", "document", "documents", "compliance", "expired",
        "expiring", "agreement", "certificate", "all", "list",
        "me", "today", "month", "record", "records", "department",
        "designation", "profile", "report", "summary", "overview",
        "risk", "review", "required", "company", "workforce",
        "compare", "comparison", "between", "with", "against",
    }

    matches = []

    for employee in employees:
        name_parts = normalize_text(employee.full_name).split()

        if any(
            len(part) >= 3
            and part not in ignored
            and part in normalized
            for part in name_parts
        ):
            matches.append(employee)

    return matches[0] if len(matches) == 1 else None


# ==========================================================
# COMPLIANCE HELPERS
# ==========================================================

def get_document_status(document):
    """
    Calculate a document record-management status.
    This is not a legal compliance determination.
    """
    today = get_today()
    issue_date = document.issue_date
    expiry_date = document.expiry_date

    if issue_date and issue_date > today:
        return "Review Required"

    if issue_date and expiry_date and expiry_date < issue_date:
        return "Review Required"

    if not expiry_date:
        return "Pending"

    if expiry_date < today:
        return "Expired"

    if expiry_date <= today + timedelta(days=30):
        return "Expiring Soon"

    return "Valid"


def get_risk_level(status):
    if status in ("Expired", "Review Required"):
        return "High"

    if status in ("Expiring Soon", "Pending"):
        return "Medium"

    return "Low"


def get_compliance_documents():
    return (
        ComplianceDocument.objects
        .select_related("employee")
        .all()
        .order_by("expiry_date", "id")
    )


def format_document_details(document):
    today = get_today()
    status = get_document_status(document)
    risk = get_risk_level(status)

    expiry_text = format_date(document.expiry_date)

    if document.expiry_date:
        days = (document.expiry_date - today).days

        if days < 0:
            expiry_text += f" ({abs(days)} days overdue)"
        elif days == 0:
            expiry_text += " (Expires today)"
        else:
            expiry_text += f" ({days} days remaining)"

    warning = ""

    if document.issue_date and document.issue_date > today:
        warning = (
            "\nWARNING: Issue date is in the future. "
            "Verify the original document."
        )
    elif (
        document.issue_date
        and document.expiry_date
        and document.expiry_date < document.issue_date
    ):
        warning = (
            "\nWARNING: Expiry date is earlier than issue date. "
            "Check the original document."
        )

    employee = document.employee

    return (
        f"Document: {document.document_name or document.document_type}\n"
        f"Type: {document.document_type}\n"
        f"Employee: {get_employee_name(employee)}\n"
        f"Employee ID: {employee.employee_id}\n"
        f"Issue Date: {format_date(document.issue_date)}\n"
        f"Expiry Date: {expiry_text}\n"
        f"Status: {status}\n"
        f"Risk Level: {risk}{warning}"
    )


def get_compliance_summary():
    documents = list(get_compliance_documents())

    summary = {
        "total": len(documents),
        "Valid": 0,
        "Expiring Soon": 0,
        "Expired": 0,
        "Pending": 0,
        "Review Required": 0,
        "High": 0,
        "Medium": 0,
        "Low": 0,
    }

    for document in documents:
        status = get_document_status(document)
        risk = get_risk_level(status)
        summary[status] += 1
        summary[risk] += 1

    return documents, summary


def is_compliance_question(question):
    return contains_any(question, [
        "compliance", "document", "documents", "expired",
        "expiring", "expiry", "expiration", "agreement",
        "certificate", "renewal", "renew", "review required",
        "records requiring review", "date verification",
    ])


def get_requested_document_status(question):
    question = normalize_text(question)

    if contains_any(question, [
        "review required", "requiring review", "needs review",
    ]):
        return "Review Required"

    if contains_any(question, [
        "expiring soon", "expiring", "expires soon",
    ]):
        return "Expiring Soon"

    if contains_any(question, ["expired", "overdue"]):
        return "Expired"

    if contains_any(question, ["valid documents", "valid document"]):
        return "Valid"

    if contains_any(question, ["pending documents", "pending document"]):
        return "Pending"

    return None


def answer_employee_compliance(employee, question):
    documents = list(
        get_compliance_documents().filter(employee=employee)
    )

    if not documents:
        return (
            f"Compliance Records for {employee.full_name}\n\n"
            "No compliance documents are currently recorded."
        )

    selected_status = get_requested_document_status(question)

    if selected_status:
        selected = [
            document for document in documents
            if get_document_status(document) == selected_status
        ]
        heading = f"{selected_status} Documents"
    else:
        selected = documents
        heading = "All Compliance Documents"

    if not selected:
        return (
            f"{heading} for {employee.full_name}\n\n"
            "No matching documents were found in the current records."
        )

    return (
        f"{heading} for {employee.full_name}\n\n"
        + "\n\n--------------------\n\n".join(
            format_document_details(document)
            for document in selected
        )
    )


def answer_compliance_question(question):
    documents, summary = get_compliance_summary()
    selected_status = get_requested_document_status(question)

    if selected_status:
        selected = [
            document for document in documents
            if get_document_status(document) == selected_status
        ]
        heading = f"{selected_status} Compliance Documents"

    elif contains_any(normalize_text(question), [
        "list", "show", "which", "all documents", "register",
        "document list",
    ]):
        selected = documents
        heading = "Compliance Document Register"

    else:
        return (
            "COMPLIANCE OVERVIEW\n\n"
            f"Total Documents: {summary['total']}\n"
            f"Valid Documents: {summary['Valid']}\n"
            f"Expiring Soon: {summary['Expiring Soon']}\n"
            f"Expired Documents: {summary['Expired']}\n"
            f"Pending Documents: {summary['Pending']}\n"
            f"Review Required: {summary['Review Required']}\n\n"
            "RISK OVERVIEW\n"
            f"High Risk: {summary['High']}\n"
            f"Medium Risk: {summary['Medium']}\n"
            f"Low Risk: {summary['Low']}\n\n"
            "Risk levels are internal record-review priorities, "
            "not legal findings."
        )

    if not selected:
        return (
            f"{heading}\n\n"
            "No matching documents were found in the current records."
        )

    return (
        f"{heading}\n\n"
        f"Matching Records: {len(selected)}\n\n"
        + "\n\n--------------------\n\n".join(
            format_document_details(document)
            for document in selected
        )
    )


def answer_review_records():
    documents, _ = get_compliance_summary()

    selected = [
        document for document in documents
        if get_document_status(document) == "Review Required"
    ]

    if not selected:
        return (
            "RECORDS REQUIRING REVIEW\n\n"
            "No records currently require date verification."
        )

    return (
        "COMPLIANCE RECORDS REQUIRING REVIEW\n\n"
        f"Matching Records: {len(selected)}\n\n"
        + "\n\n--------------------\n\n".join(
            format_document_details(document)
            for document in selected
        )
        + "\n\nCheck the original documents before correcting dates."
    )


def answer_compliance_risk():
    documents, summary = get_compliance_summary()
    groups = {"High": [], "Medium": [], "Low": []}

    for document in documents:
        status = get_document_status(document)
        risk = get_risk_level(status)

        groups[risk].append(
            f"• {document.employee.full_name} — "
            f"{document.document_name or document.document_type} "
            f"({status})"
        )

    lines = [
        "COMPLIANCE RISK ASSESSMENT",
        "",
        f"High Risk: {summary['High']}",
        f"Medium Risk: {summary['Medium']}",
        f"Low Risk: {summary['Low']}",
    ]

    for risk in ("High", "Medium", "Low"):
        lines.extend(["", f"{risk.upper()} RISK RECORDS"])
        lines.extend(groups[risk] or ["No records in this category."])

    lines.extend([
        "",
        "Risk levels are internal record-review priorities, "
        "not legal findings.",
    ])

    return "\n".join(lines)


def get_expiry_reminders(document):
    if not document.expiry_date:
        return []

    days = (document.expiry_date - get_today()).days

    if days < 0:
        return [f"Overdue by {abs(days)} days"]

    if days == 0:
        return ["Expiry reminder: Today"]

    reminders = [
        f"{threshold}-day reminder threshold reached"
        for threshold in (30, 15, 7, 1)
        if days <= threshold
    ]

    return reminders or ["Next reminder at 30 days before expiry"]


def answer_expiry_reminders():
    documents = list(get_compliance_documents())
    lines = []

    for document in documents:
        status = get_document_status(document)

        if status not in ("Expired", "Expiring Soon"):
            continue

        lines.append(
            f"• {document.employee.full_name} — "
            f"{document.document_name or document.document_type}\n"
            f"  Expiry: {format_date(document.expiry_date)}\n"
            f"  Status: {status}\n"
            f"  Reminder: {', '.join(get_expiry_reminders(document))}"
        )

    if not lines:
        return (
            "DOCUMENT RENEWAL REMINDERS\n\n"
            "There are currently no expired or soon-expiring "
            "documents in the records."
        )

    return (
        f"DOCUMENT RENEWAL REMINDERS — {format_date(get_today())}\n\n"
        + "\n\n".join(lines)
        + "\n\nThese are calculated in-app reminders. "
        "No email or WhatsApp notification has been sent."
    )


def answer_compliance_action_question():
    return (
        "RECOMMENDED COMPLIANCE REVIEW STEPS\n\n"
        "1. Open Compliance Management.\n"
        "2. Review Expired and Expiring Soon records.\n"
        "3. Review every Review Required record.\n"
        "4. Check the original document before changing details.\n"
        "5. Contact the employee or responsible HR team.\n"
        "6. Upload an updated document where required.\n"
        "7. Enter the correct issue and expiry dates.\n"
        "8. Confirm the status and risk level are updated.\n"
        "9. Review the reminder list regularly.\n\n"
        "An expired record is a record-management alert. "
        "Whether renewal is legally required depends on the "
        "document and applicable rules."
    )


# ==========================================================
# INDIAN LABOUR-COMPLIANCE GUIDANCE
# ==========================================================

def legal_guidance_disclaimer():
    return (
        "\n\nIMPORTANT\n"
        "This is general information, not legal advice or a "
        "determination that an organization complies with the law. "
        "Actual applicability depends on establishment type, "
        "employee count, location, employee category, wage definition "
        "and current notifications. Verify current official rules "
        "before making compliance decisions."
    )


def answer_labour_compliance_basics():
    return (
        "INDIAN LABOUR-COMPLIANCE OVERVIEW\n\n"
        "India's labour framework includes four Labour Codes:\n\n"
        "1. Code on Wages, 2019\n"
        "   Covers wage-related matters, including minimum wages "
        "and timely payment, subject to applicable provisions.\n\n"
        "2. Industrial Relations Code, 2020\n"
        "   Covers industrial relations, trade unions, industrial "
        "disputes and standing-order matters.\n\n"
        "3. Code on Social Security, 2020\n"
        "   Covers social-security arrangements and benefits, "
        "including EPF and ESI-related matters.\n\n"
        "4. Occupational Safety, Health and Working Conditions "
        "Code, 2020\n"
        "   Covers workplace health, safety and working conditions.\n\n"
        "Check commencement notifications, Central Rules and "
        "state-level rules for the relevant establishment.\n\n"
        f"Official Ministry source:\n{MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_epf_guidance():
    return (
        "EPF COMPLIANCE REVIEW\n\n"
        "1. ESTABLISHMENT COVERAGE\n"
        "Check applicable establishment coverage provisions, "
        "employee count, coverage history and notifications.\n\n"
        "2. WAGE CEILING REFERENCE\n"
        f"Configured reference value: {format_money(EPF_WAGE_CEILING)} "
        "per month. Verify the current official notification and "
        "applicable statutory wage definition.\n\n"
        "3. EMPLOYEE ELIGIBILITY\n"
        "Check statutory wages, previous EPF membership, joining "
        "details and applicable membership rules. Do not determine "
        "eligibility using gross salary alone.\n\n"
        "4. COMMON CONTRIBUTION RATE REFERENCE\n"
        f"Employee: {format_percentage(EPF_EMPLOYEE_RATE)}\n"
        f"Employer: {format_percentage(EPF_EMPLOYER_RATE)}\n"
        "Exceptions, allocations and the contribution base must "
        "be checked before calculating dues.\n\n"
        "5. RECORDS TO CHECK\n"
        "• UAN and employee membership details\n"
        "• Statutory wage components\n"
        "• Monthly ECR and challan records\n"
        "• Employee and employer contribution deposits\n"
        "• Joining, exit and KYC details\n"
        "• Payroll and EPFO filing reconciliation\n\n"
        f"Official EPFO portal:\n{EPFO_URL}\n"
        f"Ministry reference:\n{MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_esi_guidance():
    return (
        "ESI COMPLIANCE REVIEW\n\n"
        "1. ESTABLISHMENT COVERAGE\n"
        "Check whether the establishment and its location are "
        "covered or notified under applicable ESI provisions.\n\n"
        "2. WAGE CEILING REFERENCES\n"
        f"Configured standard reference: {format_money(ESI_WAGE_CEILING)} "
        "per month.\n"
        f"Configured disability-related reference: "
        f"{format_money(ESI_DISABILITY_WAGE_CEILING)} per month. "
        "Verify current notifications and employee category.\n\n"
        "3. EMPLOYEE ELIGIBILITY\n"
        "Check statutory wages, employee category and establishment "
        "coverage. Applicable continuation rules must also be checked.\n\n"
        "4. COMMON CONTRIBUTION RATE REFERENCES\n"
        f"Employee: {format_percentage(ESI_EMPLOYEE_RATE)}\n"
        f"Employer: {format_percentage(ESI_EMPLOYER_RATE)}\n\n"
        "5. RECORDS TO CHECK\n"
        "• Employer registration and establishment details\n"
        "• Employee insurance numbers and eligibility\n"
        "• Applicable wage components\n"
        "• Contribution calculations and payment records\n"
        "• Joining, exit and employee details\n"
        "• Payroll and ESIC reconciliation\n\n"
        f"Official ESIC portal:\n{ESIC_URL}\n"
        f"Ministry reference:\n{MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_epf_esi_comparison():
    return (
        "EPF AND ESI COMPLIANCE COMPARISON\n\n"
        "EPF\n"
        f"Configured wage-ceiling reference: "
        f"{format_money(EPF_WAGE_CEILING)}\n"
        f"Common employee rate reference: "
        f"{format_percentage(EPF_EMPLOYEE_RATE)}\n"
        f"Common employer rate reference: "
        f"{format_percentage(EPF_EMPLOYER_RATE)}\n\n"
        "ESI\n"
        f"Configured standard wage-ceiling reference: "
        f"{format_money(ESI_WAGE_CEILING)}\n"
        f"Common employee rate reference: "
        f"{format_percentage(ESI_EMPLOYEE_RATE)}\n"
        f"Common employer rate reference: "
        f"{format_percentage(ESI_EMPLOYER_RATE)}\n\n"
        "These are configured reference values, not an automatic "
        "eligibility or contribution calculation. Check current "
        "official notifications and each employee's circumstances.\n\n"
        f"EPFO: {EPFO_URL}\n"
        f"ESIC: {ESIC_URL}\n"
        f"Ministry: {MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_indian_compliance_topics(question):
    question = normalize_text(question)
    topics = []

    if contains_any(question, [
        "wage", "salary", "minimum pay", "minimum wage",
        "minimum wages",
    ]):
        topics.append(
            "WAGES\n"
            "Review applicable minimum-wage notifications, employee "
            "skill categories, geographical zones, wage periods, "
            "payment records and lawful deductions. Compare actual "
            "wage components with the applicable notification."
        )

    if contains_any(question, ["safety", "workplace", "health"]):
        topics.append(
            "WORKPLACE SAFETY\n"
            "Review applicable safety measures, health requirements, "
            "incident records, risk assessments, welfare facilities "
            "and workplace duties."
        )

    if contains_any(question, [
        "working hours", "overtime", "shift", "work hours",
    ]):
        topics.append(
            "WORKING TIME\n"
            "Verify applicable working-hour limits, rest intervals, "
            "weekly holidays, overtime and state-specific requirements."
        )

    if contains_any(question, ["leave", "holiday"]):
        topics.append(
            "LEAVE\n"
            "Verify applicable leave entitlements, holidays, "
            "attendance records and establishment-specific rules."
        )

    if contains_any(question, [
        "appointment", "employment contract", "appointment letter",
    ]):
        topics.append(
            "EMPLOYMENT RECORDS\n"
            "Maintain accurate appointment terms, employee details, "
            "wage records and required employment documentation."
        )

    if not topics:
        return answer_labour_compliance_basics()

    return (
        "INDIAN LABOUR-COMPLIANCE REVIEW\n\n"
        + "\n\n".join(topics)
        + f"\n\nOfficial Ministry reference:\n{MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


# ==========================================================
# EMPLOYEE PROFILE, PAYROLL AND ATTENDANCE
# ==========================================================

def answer_employee_profile(employee, include_salary=True):
    lines = [
        f"EMPLOYEE PROFILE — {employee.full_name}",
        "",
        f"Employee ID: {employee.employee_id}",
        f"Department: {employee.department or 'Not specified'}",
        f"Designation: {employee.designation or 'Not specified'}",
        f"Email: {employee.email or 'Not specified'}",
        f"Phone: {employee.phone or 'Not specified'}",
        f"Joining Date: {format_date(employee.joining_date)}",
        f"Employment Status: {employee.status}",
    ]
    if include_salary:
        lines.append(f"Monthly Salary: {format_money(employee.monthly_salary)}")
    return "\n".join(lines)


def answer_employee_payroll(employee, question):
    records = Payroll.objects.filter(employee=employee).order_by(
        "-year", "-month", "-id"
    )

    question = normalize_text(question)

    if "pending" in question:
        records = records.filter(status__iexact="Pending")
    elif "paid" in question:
        records = records.filter(status__iexact="Paid")

    total_count = records.count()

    if not total_count:
        return (
            f"PAYROLL DETAILS — {employee.full_name}\n\n"
            "No matching payroll records were found.\n"
            f"Monthly Salary: {format_money(employee.monthly_salary)}"
        )

    lines = []

    for record in records[:MAX_EMPLOYEE_RECORDS]:
        lines.append(
            f"Payroll Period: {record.month}/{record.year}\n"
            f"Basic Salary: {format_money(record.basic_salary)}\n"
            f"Allowances: {format_money(record.allowances)}\n"
            f"Deductions: {format_money(record.deductions)}\n"
            f"Net Salary: {format_money(record.net_salary)}\n"
            f"Payment Status: {record.status}"
        )

    return (
        f"PAYROLL DETAILS — {employee.full_name}\n\n"
        f"Records Found: {total_count}\n\n"
        + "\n\n--------------------\n\n".join(lines)
        + (
            f"\n\nShowing the latest {MAX_EMPLOYEE_RECORDS} records."
            if total_count > MAX_EMPLOYEE_RECORDS else ""
        )
    )


def answer_employee_attendance(employee, question):
    records = Attendance.objects.filter(employee=employee)
    question = normalize_text(question)
    today = get_today()

    if "today" in question:
        records = records.filter(date=today)
        heading = f"TODAY'S ATTENDANCE — {format_date(today)}"
    elif "yesterday" in question:
        yesterday = today - timedelta(days=1)
        records = records.filter(date=yesterday)
        heading = f"YESTERDAY'S ATTENDANCE — {format_date(yesterday)}"
    else:
        heading = "ATTENDANCE SUMMARY"

    total = records.count()
    present = records.filter(status__iexact="Present").count()
    absent = records.filter(status__iexact="Absent").count()

    lines = [
        f"Employee: {employee.full_name}",
        f"Total Records: {total}",
        f"Present: {present}",
        f"Absent: {absent}",
    ]

    if total:
        lines.extend(["", "Recent Attendance Records:"])

        for record in records.order_by("-date", "-id")[:5]:
            lines.append(
                f"• {format_date(record.date)} — {record.status}"
            )
    else:
        lines.append("No attendance records were found.")

    return heading + "\n\n" + "\n".join(lines)


def answer_employee_question(employee, question, include_salary=True):
    normalized = normalize_text(question)

    if is_compliance_question(normalized):
        return answer_employee_compliance(employee, normalized)

    if contains_any(normalized, [
        "attendance", "present", "absent", "attended",
        "check in", "check out", "check-in", "check-out",
    ]):
        return answer_employee_attendance(employee, normalized)

    if contains_any(normalized, [
        "salary", "payroll", "earning", "income", "wage",
        "payment", "paid", "pay", "deduction",
    ]):
        return answer_employee_payroll(employee, normalized)

    return answer_employee_profile(employee, include_salary=include_salary)


# ==========================================================
# WORKFORCE STATISTICS AND HR INSIGHTS
# ==========================================================

def answer_department_employees(question):
    """
    List employees in a department explicitly mentioned by the user.
    Department names are matched against the current workspace records.
    """
    normalized = normalize_text(question)

    if not any(has_word(normalized, word) for word in (
        "employee", "employees", "staff", "people", "team"
    )):
        return None

    departments = (
        Employee.objects.exclude(department__isnull=True)
        .exclude(department__exact="")
        .values_list("department", flat=True)
        .distinct()
    )

    matched_department = None
    for department in departments:
        department_normalized = normalize_text(department)
        if department_normalized and department_normalized in normalized:
            matched_department = department
            break

    if not matched_department:
        return None

    employees = Employee.objects.filter(
        department__iexact=matched_department
    ).order_by("full_name")

    if not employees.exists():
        return f"No employees were found in the {matched_department} department."

    return (
        f"EMPLOYEES IN {matched_department.upper()}\n\n"
        f"Total Employees: {employees.count()}\n\n"
        + get_employee_list(employees)
    )


def answer_employee_statistics(question):
    question = normalize_text(question)
    total = Employee.objects.count()
    active = get_active_employees().count()
    inactive = Employee.objects.filter(status__iexact="Inactive").count()

    if "inactive" in question:
        return (
            f"INACTIVE EMPLOYEES: {inactive}\n\n"
            + get_employee_list(
                Employee.objects.filter(status__iexact="Inactive")
            )
        )

    if "active" in question:
        return (
            f"ACTIVE EMPLOYEES: {active}\n\n"
            + get_employee_list(get_active_employees())
        )

    departments = {}

    for employee in Employee.objects.all():
        department = employee.department or "Unspecified"
        departments[department] = departments.get(department, 0) + 1

    department_lines = [
        f"• {name}: {count}"
        for name, count in sorted(departments.items())
    ]

    return (
        "WORKFORCE OVERVIEW\n\n"
        f"Total Employees: {total}\n"
        f"Active Employees: {active}\n"
        f"Inactive Employees: {inactive}\n\n"
        "EMPLOYEES BY DEPARTMENT\n"
        + (
            "\n".join(department_lines)
            if department_lines else "No department data available."
        )
    )


def answer_highest_salary():
    employee = Employee.objects.order_by(
        "-monthly_salary", "full_name"
    ).first()

    if not employee:
        return "No employee salary records are available."

    return (
        "HIGHEST-PAID EMPLOYEE\n\n"
        f"Name: {employee.full_name}\n"
        f"Employee ID: {employee.employee_id}\n"
        f"Department: {employee.department}\n"
        f"Monthly Salary: {format_money(employee.monthly_salary)}"
    )


def answer_total_salary_expense():
    total = get_active_employees().aggregate(
        total=Sum("monthly_salary")
    )["total"] or 0

    return (
        "MONTHLY SALARY EXPENSE\n\n"
        f"Active Employee Salary Expense: {format_money(total)}\n\n"
        "This figure uses the monthly_salary field of active "
        "employee records. It is not a statutory payroll calculation."
    )


def answer_hr_insights():
    total = Employee.objects.count()
    active = get_active_employees().count()
    inactive = Employee.objects.filter(status__iexact="Inactive").count()

    salary_total = get_active_employees().aggregate(
        total=Sum("monthly_salary")
    )["total"] or 0

    today_records = Attendance.objects.filter(date=get_today())
    present = today_records.filter(status__iexact="Present").count()
    absent = today_records.filter(status__iexact="Absent").count()

    pending = Payroll.objects.filter(status__iexact="Pending")
    pending_count = pending.count()
    pending_amount = pending.aggregate(
        total=Sum("net_salary")
    )["total"] or 0

    _, compliance = get_compliance_summary()
    insights = []

    if inactive:
        insights.append(
            f"• {inactive} employee(s) are currently marked Inactive."
        )

    if absent:
        insights.append(
            f"• {absent} employee(s) are marked absent today."
        )

    if pending_count:
        insights.append(
            f"• {pending_count} payroll record(s) are pending payment, "
            f"totaling {format_money(pending_amount)}."
        )

    if compliance["Expired"]:
        insights.append(
            f"• {compliance['Expired']} compliance document(s) "
            "are expired and need review."
        )

    if compliance["Review Required"]:
        insights.append(
            f"• {compliance['Review Required']} document(s) "
            "require date verification."
        )

    if compliance["Expiring Soon"]:
        insights.append(
            f"• {compliance['Expiring Soon']} document(s) "
            "are approaching expiry."
        )

    if not insights:
        insights.append(
            "• No immediate issues were identified in the "
            "available records."
        )

    return (
        "WORKFORCE HR INSIGHTS\n\n"
        f"Employees: {total} total, {active} active, {inactive} inactive\n"
        f"Today's Attendance: {present} present, {absent} absent\n"
        f"Monthly Salary Expense: {format_money(salary_total)}\n"
        f"Pending Payroll: {pending_count} record(s)\n"
        f"Pending Payroll Amount: {format_money(pending_amount)}\n"
        f"Expired Documents: {compliance['Expired']}\n"
        f"Documents Requiring Review: {compliance['Review Required']}\n"
        f"Documents Expiring Soon: {compliance['Expiring Soon']}\n\n"
        "RECOMMENDED ATTENTION\n"
        + "\n".join(insights)
        + "\n\nThese insights are generated from current database "
        "records and do not replace HR verification."
    )


# ==========================================================
# ATTENDANCE ANALYSIS
# ==========================================================

def answer_attendance_question(question):
    question = normalize_text(question)
    today = get_today()

    if "yesterday" in question:
        target_date = today - timedelta(days=1)
    else:
        target_date = today

    records = Attendance.objects.filter(date=target_date)
    present_records = records.filter(status__iexact="Present")
    absent_records = records.filter(status__iexact="Absent")

    if contains_any(question, [
        "absent", "who missed", "not present",
    ]):
        names = [
            record.employee.full_name
            for record in absent_records.select_related("employee")
        ]

        return (
            f"EMPLOYEES ABSENT — {format_date(target_date)}\n\n"
            + (
                "\n".join(f"• {name}" for name in names)
                if names else "No employees are marked absent."
            )
        )

    if contains_any(question, [
        "who is present", "who was present", "list present",
        "present employees", "names of present",
    ]):
        names = [
            record.employee.full_name
            for record in present_records.select_related("employee")
        ]

        return (
            f"EMPLOYEES PRESENT — {format_date(target_date)}\n\n"
            + (
                "\n".join(f"• {name}" for name in names)
                if names else "No employees are marked present."
            )
        )

    return (
        f"ATTENDANCE OVERVIEW — {format_date(target_date)}\n\n"
        f"Present: {present_records.count()}\n"
        f"Absent: {absent_records.count()}\n"
        f"Total Attendance Records: {records.count()}"
    )


def answer_poor_attendance():
    employees = list(get_employee_queryset())
    results = []

    for employee in employees:
        records = Attendance.objects.filter(employee=employee)
        total = records.count()

        if total < 3:
            continue

        present = records.filter(status__iexact="Present").count()
        absent = records.filter(status__iexact="Absent").count()
        rate = (present / total) * 100

        if rate < 75:
            results.append(
                f"• {employee.full_name} ({employee.employee_id})\n"
                f"  Attendance: {rate:.1f}%\n"
                f"  Present: {present} | Absent: {absent} | Total: {total}"
            )

    if not results:
        return (
            "ATTENDANCE REVIEW\n\n"
            "No employees with at least three attendance records "
            "have an attendance rate below 75%."
        )

    return (
        "EMPLOYEES WITH LOW RECORDED ATTENDANCE\n\n"
        + "\n\n".join(results)
        + "\n\nReview threshold: below 75%, with at least three "
        "recorded attendance entries. This is an internal indicator."
    )


# ==========================================================
# PAYROLL ANALYSIS
# ==========================================================

def answer_payroll_question(question):
    question = normalize_text(question)

    pending = Payroll.objects.filter(status__iexact="Pending")
    paid = Payroll.objects.filter(status__iexact="Paid")

    pending_total = pending.aggregate(
        total=Sum("net_salary")
    )["total"] or 0

    paid_total = paid.aggregate(
        total=Sum("net_salary")
    )["total"] or 0

    if contains_any(question, [
        "who has pending", "list pending", "show pending",
        "pending employees", "which payroll is pending",
        "pending payroll details", "pending payroll records",
        "employees with pending payroll",
    ]):
        records = pending.select_related("employee").order_by(
            "employee__full_name", "-year", "-month"
        )

        if not records.exists():
            return "There are no pending payroll records."

        lines = [
            f"• {record.employee.full_name}: "
            f"{format_money(record.net_salary)} "
            f"({record.month}/{record.year})"
            for record in records
        ]

        return (
            "PENDING PAYROLL DETAILS\n\n"
            f"Pending Records: {records.count()}\n"
            f"Pending Amount: {format_money(pending_total)}\n\n"
            + "\n".join(lines)
        )

    if contains_any(question, [
        "who has paid", "list paid", "show paid",
        "paid employees", "which payroll is paid",
        "paid payroll details", "paid payroll records",
    ]):
        records = paid.select_related("employee").order_by(
            "employee__full_name", "-year", "-month"
        )

        if not records.exists():
            return "There are no paid payroll records."

        return (
            "PAID PAYROLL DETAILS\n\n"
            f"Paid Records: {records.count()}\n"
            f"Paid Amount: {format_money(paid_total)}\n\n"
            + "\n".join(
                f"• {record.employee.full_name}: "
                f"{format_money(record.net_salary)} "
                f"({record.month}/{record.year})"
                for record in records
            )
        )

    return (
        "PAYROLL OVERVIEW\n\n"
        f"Total Payroll Records: {Payroll.objects.count()}\n"
        f"Pending Records: {pending.count()}\n"
        f"Pending Amount: {format_money(pending_total)}\n"
        f"Paid Records: {paid.count()}\n"
        f"Paid Amount: {format_money(paid_total)}"
    )


def answer_payroll_anomalies():
    records = list(
        Payroll.objects.select_related("employee").all().order_by(
            "employee__full_name", "year", "month", "id"
        )
    )

    if not records:
        return "PAYROLL ANOMALY DETECTION\n\nNo payroll records are available."

    issues = []
    grouped = {}

    for record in records:
        key = (record.employee_id, record.month, record.year)
        grouped.setdefault(key, []).append(record)

        basic = Decimal(str(record.basic_salary or 0))
        allowances = Decimal(str(record.allowances or 0))
        deductions = Decimal(str(record.deductions or 0))
        net = Decimal(str(record.net_salary or 0))

        expected_net = basic + allowances - deductions

        if basic < 0 or allowances < 0 or deductions < 0 or net < 0:
            issues.append(
                f"• Negative amount detected: "
                f"{record.employee.full_name}, "
                f"{record.month}/{record.year}"
            )

        if abs(net - expected_net) > Decimal("0.01"):
            issues.append(
                f"• Net salary calculation mismatch: "
                f"{record.employee.full_name}, "
                f"{record.month}/{record.year}\n"
                f"  Recorded: {format_money(net)}\n"
                f"  Expected: {format_money(expected_net)}"
            )

        if record.month < 1 or record.month > 12:
            issues.append(
                f"• Invalid payroll month: "
                f"{record.employee.full_name}, month {record.month}"
            )

        if record.year < 2000 or record.year > get_today().year + 1:
            issues.append(
                f"• Unusual payroll year: "
                f"{record.employee.full_name}, year {record.year}"
            )

        employee_salary = Decimal(
            str(record.employee.monthly_salary or 0)
        )

        if employee_salary > 0 and net > employee_salary * 2:
            issues.append(
                f"• Net salary is more than twice the employee's "
                f"monthly salary: {record.employee.full_name}, "
                f"{record.month}/{record.year}\n"
                f"  Payroll net: {format_money(net)}\n"
                f"  Employee monthly salary: "
                f"{format_money(employee_salary)}"
            )

    for key, matching_records in grouped.items():
        if len(matching_records) > 1:
            employee = matching_records[0].employee

            issues.append(
                f"• Duplicate payroll period: {employee.full_name}, "
                f"{key[1]}/{key[2]} — {len(matching_records)} records"
            )

    if not issues:
        return (
            "PAYROLL ANOMALY DETECTION\n\n"
            f"Records Checked: {len(records)}\n"
            "No anomalies were detected by the configured checks.\n\n"
            "This does not guarantee that every payroll record is correct."
        )

    return (
        "PAYROLL ANOMALY DETECTION\n\n"
        f"Records Checked: {len(records)}\n"
        f"Potential Issues Found: {len(issues)}\n\n"
        + "\n\n".join(issues)
        + "\n\nThese are automated review flags, not proof of fraud "
        "or wrongdoing. Verify each item against source payroll records."
    )


def answer_pending_payroll_by_employee():
    records = (
        Payroll.objects
        .filter(status__iexact="Pending")
        .select_related("employee")
        .order_by("employee__full_name", "-year", "-month")
    )

    if not records.exists():
        return "PENDING PAYROLL\n\nThere are no pending payroll records."

    employee_totals = {}

    for record in records:
        employee_id = record.employee_id
        employee_totals.setdefault(
            employee_id,
            {"name": record.employee.full_name, "amount": Decimal("0")}
        )
        employee_totals[employee_id]["amount"] += Decimal(
            str(record.net_salary or 0)
        )

    lines = [
        f"• {item['name']}: {format_money(item['amount'])}"
        for item in employee_totals.values()
    ]

    total_amount = records.aggregate(
        total=Sum("net_salary")
    )["total"] or 0

    return (
        "EMPLOYEES WITH PENDING PAYROLL\n\n"
        f"Pending Records: {records.count()}\n"
        f"Total Pending Amount: {format_money(total_amount)}\n\n"
        + "\n".join(lines)
    )


# ==========================================================
# EMPLOYEE COMPARISON
# ==========================================================

def find_employees_in_question(question):
    normalized = normalize_text(question)
    employees = list(get_employee_queryset())
    matches = []

    for employee in employees:
        full_name = normalize_text(employee.full_name)
        employee_id = normalize_text(employee.employee_id)

        if (
            (full_name and full_name in normalized)
            or (employee_id and employee_id in normalized)
        ):
            matches.append(employee)

    if matches:
        return list({
            employee.id: employee for employee in matches
        }.values())

    ignored = {
        "compare", "comparison", "employee", "employees",
        "salary", "attendance", "payroll", "profile", "details",
        "department", "status", "show", "tell", "give", "between",
        "and", "with", "for", "the", "who", "which", "what",
        "their", "his", "her", "please", "against",
    }

    for employee in employees:
        parts = normalize_text(employee.full_name).split()

        if any(
            len(part) >= 3
            and part not in ignored
            and part in normalized
            for part in parts
        ):
            matches.append(employee)

    return list({
        employee.id: employee for employee in matches
    }.values())


def answer_employee_comparison(question):
    employees = find_employees_in_question(question)

    if len(employees) < 2:
        return (
            "EMPLOYEE COMPARISON\n\n"
            "Please mention at least two employee names or IDs.\n\n"
            "Example: Compare Rahul Sharma and Priya Nair."
        )

    if len(employees) > MAX_COMPARISON_EMPLOYEES:
        return (
            f"Please compare no more than "
            f"{MAX_COMPARISON_EMPLOYEES} employees at a time."
        )

    lines = ["EMPLOYEE COMPARISON", ""]

    for employee in employees:
        records = Attendance.objects.filter(employee=employee)
        total = records.count()
        present = records.filter(status__iexact="Present").count()
        absent = records.filter(status__iexact="Absent").count()

        attendance_rate = (
            (present / total) * 100 if total else None
        )

        pending_count = Payroll.objects.filter(
            employee=employee,
            status__iexact="Pending",
        ).count()

        lines.extend([
            f"{employee.full_name} ({employee.employee_id})",
            f"Department: {employee.department or 'Not specified'}",
            f"Designation: {employee.designation or 'Not specified'}",
            f"Status: {employee.status}",
            f"Monthly Salary: {format_money(employee.monthly_salary)}",
            f"Attendance Records: {total}",
            f"Present: {present}",
            f"Absent: {absent}",
            (
                f"Attendance Rate: {attendance_rate:.1f}%"
                if attendance_rate is not None
                else "Attendance Rate: Not available"
            ),
            f"Pending Payroll Records: {pending_count}",
            "",
            "------------------------------",
            "",
        ])

    lines.append(
        "Comparison uses currently available database records. "
        "Attendance percentages are based only on recorded attendance."
    )

    return "\n".join(lines)


# ==========================================================
# COMPLIANCE RISK SCORING
# ==========================================================

def calculate_document_risk_score(document):
    """
    Transparent internal document-review score.
    Not a legal compliance determination.
    """
    today = get_today()
    score = 0
    reasons = []

    issue_date = document.issue_date
    expiry_date = document.expiry_date
    status = get_document_status(document)

    if status == "Expired":
        score += 70
        reasons.append("Document has expired")
    elif status == "Expiring Soon":
        score += 30
        reasons.append("Document is approaching expiry")
    elif status == "Review Required":
        score += 45
        reasons.append("Document dates require verification")
    elif status == "Pending":
        score += 15
        reasons.append("Expiry date is missing")

    if issue_date and issue_date > today:
        score += 25
        reasons.append("Issue date is in the future")

    if issue_date and expiry_date and expiry_date < issue_date:
        score += 25
        reasons.append("Expiry date is earlier than issue date")

    if not issue_date:
        score += 10
        reasons.append("Issue date is missing")

    if not expiry_date:
        score += 10
        reasons.append("Expiry date is missing")

    score = min(score, 100)

    if score >= 60:
        level = "High"
    elif score >= 30:
        level = "Medium"
    else:
        level = "Low"

    return score, level, reasons


def answer_compliance_risk_scores():
    documents = list(get_compliance_documents())

    if not documents:
        return (
            "COMPLIANCE RISK SCORING\n\n"
            "No compliance documents are available."
        )

    scored_documents = []
    counts = {"High": 0, "Medium": 0, "Low": 0}

    for document in documents:
        score, level, reasons = calculate_document_risk_score(document)
        counts[level] += 1
        scored_documents.append((score, level, document, reasons))

    scored_documents.sort(key=lambda item: item[0], reverse=True)

    lines = [
        "COMPLIANCE RISK SCORING",
        "",
        f"Documents Assessed: {len(documents)}",
        f"High Risk: {counts['High']}",
        f"Medium Risk: {counts['Medium']}",
        f"Low Risk: {counts['Low']}",
        "",
        "DOCUMENT RISK DETAILS",
        "",
    ]

    for score, level, document, reasons in scored_documents:
        lines.extend([
            f"{document.employee.full_name} — "
            f"{document.document_name or document.document_type}",
            f"Risk Score: {score}/100",
            f"Risk Level: {level}",
            f"Calculated Status: {get_document_status(document)}",
            (
                "Reasons: " + "; ".join(reasons)
                if reasons else "Reasons: No major date-related flags"
            ),
            "",
        ])

    lines.extend([
        "SCORING GUIDE",
        "0–29: Low Risk",
        "30–59: Medium Risk",
        "60–100: High Risk",
        "",
        "This is an internal record-review score, not a legal finding. "
        "Check original documents before taking action.",
    ])

    return "\n".join(lines)


# ==========================================================
# COMPANY SUMMARY
# ==========================================================

def answer_company_summary():
    total_employees = Employee.objects.count()
    active_employees = get_active_employees().count()
    today_records = Attendance.objects.filter(date=get_today())

    pending = Payroll.objects.filter(status__iexact="Pending")
    pending_amount = pending.aggregate(
        total=Sum("net_salary")
    )["total"] or 0

    _, compliance = get_compliance_summary()

    return (
        "WORKGUARD AI — COMPANY SUMMARY\n\n"
        f"Total Employees: {total_employees}\n"
        f"Active Employees: {active_employees}\n"
        f"Today's Attendance Records: {today_records.count()}\n"
        f"Pending Payroll Records: {pending.count()}\n"
        f"Pending Payroll Amount: {format_money(pending_amount)}\n\n"
        "COMPLIANCE SUMMARY\n"
        f"Total Documents: {compliance['total']}\n"
        f"Valid: {compliance['Valid']}\n"
        f"Expiring Soon: {compliance['Expiring Soon']}\n"
        f"Expired: {compliance['Expired']}\n"
        f"Pending: {compliance['Pending']}\n"
        f"Review Required: {compliance['Review Required']}\n"
        f"High Risk: {compliance['High']}\n"
        f"Medium Risk: {compliance['Medium']}\n"
        f"Low Risk: {compliance['Low']}"
    )


# ==========================================================
# HR ACTION PRIORITY
# ==========================================================

def answer_hr_action_priority():
    actions = []

    # Compliance review
    for document in get_compliance_documents():
        status = get_document_status(document)
        name = (
            document.document_name
            or document.document_type
            or "Unnamed document"
        )

        if status == "Expired":
            actions.append({
                "priority": 1,
                "category": "COMPLIANCE",
                "employee": document.employee.full_name,
                "action": f"Review expired document: {name}",
            })

        elif status == "Review Required":
            actions.append({
                "priority": 1,
                "category": "COMPLIANCE",
                "employee": document.employee.full_name,
                "action": f"Verify document dates: {name}",
            })

        elif status == "Expiring Soon":
            actions.append({
                "priority": 2,
                "category": "COMPLIANCE",
                "employee": document.employee.full_name,
                "action": f"Prepare document renewal: {name}",
            })

    # Pending payroll
    pending_payroll = (
        Payroll.objects
        .filter(status__iexact="Pending")
        .select_related("employee")
    )

    for record in pending_payroll:
        actions.append({
            "priority": 2,
            "category": "PAYROLL",
            "employee": record.employee.full_name,
            "action": (
                f"Review pending payroll for "
                f"{record.month}/{record.year} "
                f"({format_money(record.net_salary)})"
            ),
        })

    # Recorded attendance review
    for employee in get_active_employees():
        records = Attendance.objects.filter(employee=employee)
        total = records.count()

        if total >= 3:
            absent = records.filter(status__iexact="Absent").count()
            absence_rate = (absent / total) * 100

            if absence_rate >= 25:
                actions.append({
                    "priority": 2,
                    "category": "ATTENDANCE",
                    "employee": employee.full_name,
                    "action": (
                        f"Review recorded absences: {absent} out of "
                        f"{total} attendance entries "
                        f"({absence_rate:.1f}% absent)"
                    ),
                })

    actions.sort(
        key=lambda item: (
            item["priority"],
            item["category"],
            item["employee"],
        )
    )

    if not actions:
        return (
            "HR ACTION PRIORITY\n\n"
            "No urgent HR actions were identified from the "
            "available records."
        )

    response = [
        "HR ACTION PRIORITY",
        "",
        f"Total Actions: {len(actions)}",
        "",
    ]

    for index, item in enumerate(actions, start=1):
        priority_label = (
            "URGENT" if item["priority"] == 1 else "REVIEW"
        )

        response.append(
            f"{index}. [{priority_label}] {item['category']}\n"
            f"Employee: {item['employee']}\n"
            f"Action: {item['action']}\n"
        )

    response.append(
        "NOTE: These are internal record-review recommendations. "
        "Verify original records before taking action."
    )

    return "\n".join(response)


# ==========================================================
# INTENT DETECTION
# ==========================================================

def is_company_summary_question(question):
    return contains_any(question, [
        "company summary", "company overview", "workforce summary",
        "workforce overview", "overall summary",
        "organization summary", "organisation summary",
        "business summary",
    ])


def is_hr_insights_question(question):
    return contains_any(question, [
        "hr insights", "hr insight", "workforce insights",
        "workforce insight", "recommendation", "recommendations",
        "what needs attention", "what needs improvement",
        "identify issues", "identify problems", "any issues",
        "any problems", "what should hr review",
    ])


def is_labour_law_question(question):
    return contains_any(question, [
        "labour law", "labor law", "labour code", "labor code",
        "indian labour", "indian labor", "labour compliance",
        "labor compliance", "minimum wage", "minimum wages",
        "minimum pay", "overtime", "working hours", "work hours",
        "workplace safety", "appointment letter",
        "employment contract", "leave entitlement", "leave policy",
    ])


def is_company_employee_list_question(question):
    return contains_any(question, [
        "employee count", "number of employees", "how many employees",
        "total employees", "active employees", "inactive employees",
        "employee list", "list employees", "show employees",
        "employee overview", "overview of employees",
        "employee breakdown", "workforce count",
    ])


def is_comparison_question(question):
    return contains_any(question, [
        "compare", "comparison", "difference between employees",
        "compare employees", "compare employee",
    ])


def is_hr_priority_question(question):
    return contains_any(question, [
        "hr action priority", "priority actions", "action priority",
        "what should hr do", "what actions are needed",
        "hr action list", "pending hr actions",
    ])


# ==========================================================
# MAIN QUESTION HANDLER
# ==========================================================

def answer_question(question, role=None):
    original_question = str(question or "").strip()
    normalized = normalize_text(original_question)

    if not normalized:
        return "Please enter a question."

    # Managers can use the assistant for workforce operations, but not for
    # salary, payroll, compensation, or compliance information.
    if role == "Manager":
        restricted_terms = [
            "salary", "payroll", "compensation", "remuneration", "earn", "bonus", "commission", "stipend", "gross pay", "net pay", "take home", "cost to company", "payroll cost", "staff cost", "wage rate", "salary range",
            "wage", "wages", "earning", "earnings", "income",
            "payment", "payments", "paid", "payslip", "pay slip", "pay package", "compensation package",
            "deduction", "deductions", "ctc", "highest paid",
            "salary expense", "payroll anomaly", "payroll anomalies",
            "compliance", "document expiry", "expired document",
            "expiring document", "renewal reminder",
        ]
        if (
            contains_any(normalized, restricted_terms)
            or has_word(normalized, "pay")
            or is_compliance_question(normalized)
            or is_hr_priority_question(normalized)
        ):
            return (
                "Your Manager role does not have access to salary, payroll, "
                "or compliance information. Please contact the business Owner."
            )
        # These company-wide summaries include payroll and compliance metrics.
        if (
            is_hr_insights_question(normalized)
            or is_company_summary_question(normalized)
            or is_comparison_question(normalized)
        ):
            return (
                "This company-wide summary may include restricted financial "
                "or compliance information. Please contact the business Owner."
            )

    # HR action priorities
    if is_hr_priority_question(normalized):
        return answer_hr_action_priority()

    # Labour law overview
    if contains_any(normalized, [
        "what is labour compliance", "what is labor compliance",
        "explain labour compliance", "explain labor compliance",
        "labour law", "labor law", "labour codes", "labor codes",
        "indian labour", "indian labor",
    ]):
        return answer_labour_compliance_basics()

    # EPF and ESI
    has_epf = (
        contains_any(normalized, ["provident fund", "epfo"])
        or has_word(normalized, "epf")
        or has_word(normalized, "pf")
    )

    has_esi = (
        contains_any(normalized, ["esic", "employee state insurance"])
        or has_word(normalized, "esi")
    )

    if has_epf and has_esi:
        return answer_epf_esi_comparison()

    if has_epf:
        return answer_epf_guidance()

    if has_esi:
        return answer_esi_guidance()

    if is_labour_law_question(normalized):
        return answer_indian_compliance_topics(normalized)

    # Employee comparison before single employee matching
    if is_comparison_question(normalized):
        return answer_employee_comparison(normalized)

    # Payroll anomaly detection
    if contains_any(normalized, [
        "payroll anomaly", "payroll anomalies",
        "payroll error", "payroll errors",
        "detect payroll", "check payroll errors",
        "suspicious payroll", "incorrect payroll",
        "payroll irregularities",
    ]):
        return answer_payroll_anomalies()

    # Compliance risk scores
    if contains_any(normalized, [
        "risk score", "risk scores", "score documents",
        "compliance scoring", "compliance score",
        "score compliance", "document risk score",
    ]):
        return answer_compliance_risk_scores()

    # Low attendance
    if contains_any(normalized, [
        "poor attendance", "low attendance",
        "bad attendance", "attendance below",
        "attendance percentage", "lowest attendance",
    ]):
        return answer_poor_attendance()

    # HR insights and company summary
    if is_hr_insights_question(normalized):
        return answer_hr_insights()

    if is_company_summary_question(normalized):
        return answer_company_summary()

    # Employee-specific questions
    employee = get_employee_from_question(normalized)

    if employee:
        return answer_employee_question(
            employee,
            normalized,
            include_salary=(role != "Manager"),
        )

    # Compliance risk and reminders
    if contains_any(normalized, [
        "risk level", "risk assessment", "high risk",
        "medium risk", "low risk", "compliance risk",
    ]):
        return answer_compliance_risk()

    if contains_any(normalized, [
        "reminder", "reminders", "renewal reminder",
        "renewal reminders", "due date",
    ]):
        return answer_expiry_reminders()

    if contains_any(normalized, [
        "records requiring review", "review required",
        "future issue date", "incorrect date",
        "documents needing review", "date verification",
    ]):
        return answer_review_records()

    if contains_any(normalized, [
        "what should i do", "how to renew",
        "how to handle expired", "how to fix",
        "recommended steps", "next steps",
        "what do i do", "how should i handle",
    ]):
        return answer_compliance_action_question()

    if is_compliance_question(normalized):
        return answer_compliance_question(normalized)

    # Salary analysis
    if contains_any(normalized, [
        "highest salary", "highest paid", "highest earning",
        "most salary", "maximum salary", "top salary",
    ]):
        return answer_highest_salary()

    if contains_any(normalized, [
        "total salary", "salary expense", "salary expenses",
        "company salary", "monthly salary expense",
        "total monthly salary",
    ]):
        return answer_total_salary_expense()

    # Department-specific employee questions must be handled before general employee counts.
    department_answer = answer_department_employees(normalized)
    if department_answer is not None:
        return department_answer

    # Employee lists and counts
    if is_company_employee_list_question(normalized):
        return answer_employee_statistics(normalized)

    # Pending payroll employee summary
    if contains_any(normalized, [
        "which employees have pending payroll",
        "employees with pending payroll",
        "who has pending payroll",
        "list pending payroll",
        "show pending payroll",
        "pending payroll employees",
    ]):
        return answer_pending_payroll_by_employee()

    # Attendance and payroll
    if contains_any(normalized, [
        "attendance", "absent", "present", "who missed",
    ]):
        return answer_attendance_question(normalized)

    if contains_any(normalized, [
        "payroll", "salary", "payment", "pending", "paid",
    ]):
        return answer_payroll_question(normalized)

    # Do not classify every question mentioning an employee as a request
    # for employee statistics. General HR questions such as "improve employee
    # productivity" must reach the generic-help / Groq path instead.
    if contains_any(normalized, [
        "employees", "staff", "workforce", "team",
    ]):
        return answer_employee_statistics(normalized)

    # Role-specific help prevents suggesting features the Manager cannot use.
    if role == "Manager":
        return (
            "HELLO! I'M WORKGUARD AI\n\n"
            "As a Manager, I can help with your assigned employees, "
            "attendance, leave and workforce operations.\n\n"
            "TRY ASKING:\n"
            "• Show my assigned employees.\n"
            "• Show Rahul Sharma's employee profile.\n"
            "• Show attendance for today.\n"
            "• Which assigned employees were absent today?\n"
            "• Show pending leave requests.\n\n"
            "Salary, payroll, compliance documents, inventory and "
            "sales information are restricted to the business Owner."
        )

    # Default help response
    return (
        "HELLO! I'M WORKGUARD AI\n\n"
        "I can answer questions using employee, attendance, payroll "
        "and compliance records stored in your WorkGuard AI database. "
        "I also provide programmed HR insights and general labour "
        "compliance guidance.\n\n"
        "EMPLOYEE MANAGEMENT\n"
        "• Show Rahul Sharma's profile.\n"
        "• Compare Rahul Sharma and Priya Nair.\n"
        "• Who has the highest salary?\n"
        "• Show all active employees.\n\n"
        "ATTENDANCE\n"
        "• Who was absent today?\n"
        "• Show employees with poor attendance.\n"
        "• Show Rahul Sharma's attendance.\n\n"
        "PAYROLL\n"
        "• Who has pending payroll?\n"
        "• Show Rahul Sharma's payroll history.\n"
        "• Detect payroll anomalies.\n"
        "• What is the monthly salary expense?\n\n"
        "COMPLIANCE\n"
        "• Show expired documents.\n"
        "• Which documents are expiring soon?\n"
        "• Give me a compliance risk assessment.\n"
        "• Calculate compliance risk scores.\n"
        "• Show records requiring review.\n\n"
        "HR INSIGHTS\n"
        "• Give me HR insights.\n"
        "• What needs HR attention?\n"
        "• Give me a company summary.\n"
        "• Show HR action priorities.\n\n"
        "LABOUR GUIDANCE\n"
        "• Explain Indian labour codes.\n"
        "• Explain EPF requirements.\n"
        "• Explain ESI requirements.\n"
        "• Compare EPF and ESI.\n\n"
        "Note: Answers use programmed rules and current database "
        "records. This is not a generative AI model. Legal guidance "
        "and payroll flags require human verification."
    )


# ==========================================================
# API ENDPOINT
# ==========================================================

@csrf_exempt
@require_POST
def assistant_ask(request):
    """
    JSON endpoint for the WorkGuard AI assistant.

    IMPORTANT:
    Keep this endpoint behind the project's existing authentication,
    rate-limiting and tenant-isolation middleware.
    """

    try:
        if not request.body:
            return JsonResponse({
                "success": False,
                "error": "Request body is empty.",
            }, status=400)

        try:
            body = json.loads(request.body.decode("utf-8"))
        except (json.JSONDecodeError, UnicodeDecodeError):
            return JsonResponse({
                "success": False,
                "error": "Invalid JSON request.",
            }, status=400)

        if not isinstance(body, dict):
            return JsonResponse({
                "success": False,
                "error": "Invalid request format. Send a JSON object.",
            }, status=400)

        question = body.get("question", "")
        requested_language = body.get("language", "en")
        supported_languages = {"en", "kn", "hi", "te", "ta", "ml"}
        language = (
            requested_language
            if isinstance(requested_language, str) and requested_language in supported_languages
            else "en"
        )

        if not isinstance(question, str):
            return JsonResponse({
                "success": False,
                "error": "Question must be text.",
            }, status=400)

        question = question.strip()

        if not question:
            return JsonResponse({
                "success": False,
                "error": "Please enter a question.",
            }, status=400)

        if len(question) > MAX_QUESTION_LENGTH:
            return JsonResponse({
                "success": False,
                "error": (
                    f"Please keep your question under "
                    f"{MAX_QUESTION_LENGTH} characters."
                ),
            }, status=400)

        role = getattr(request, "company_role", None)
        answer = answer_question(question, role=role)
        ai_mode = "rules"

        # Employee access remains on the existing self-scoped deterministic
        # assistant. Managers are never allowed to send restricted questions
        # or answers to an external AI provider.
        restricted_manager_answer = (
            role == "Manager"
            and (
                "does not have access" in answer.lower()
                or "please contact the business owner" in answer.lower()
            )
        )
        # Never let a general-purpose model replace a database-backed answer
        # unless the organization explicitly opted in to sharing the authorized,
        # tenant-scoped rules-engine response. Without opt-in, Groq is used only
        # for the generic help response (which contains no company records).
        import os
        share_context = os.environ.get(
            "WORKGUARD_AI_SHARE_COMPANY_CONTEXT", "false"
        ).strip().lower() == "true"
        generic_help = answer.startswith("HELLO! I'M WORKGUARD AI")
        may_use_external_ai = share_context or generic_help

        if (
            role in ("Owner", "Manager")
            and not restricted_manager_answer
            and may_use_external_ai
        ):
            try:
                generated = generate_answer(
                    question=question,
                    factual_context=answer if share_context else "No company records were shared.",
                    role=role,
                    company_name=getattr(
                        getattr(request, "company", None), "name", "WorkGuard workspace"
                    ) if share_context else "WorkGuard workspace",
                    language=language,
                )
                if generated:
                    answer = generated
                    ai_mode = "groq"
            except Exception:
                ai_mode = "rules"

        return JsonResponse({
            "success": True,
            "answer": answer,
            "ai_mode": ai_mode,
        })

    except Exception:
        traceback.print_exc()

        return JsonResponse({
            "success": False,
            "error": (
                "Something went wrong while processing your question."
            ),
        }, status=500)
