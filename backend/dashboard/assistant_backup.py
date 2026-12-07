import json
import re
import traceback
from datetime import timedelta

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_POST
from django.utils import timezone
from django.db.models import Sum

from employees.models import Employee
from attendance.models import Attendance
from payroll.models import Payroll
from compliance.models import ComplianceDocument


# ==========================================================
# CONSTANTS
# ==========================================================

MINISTRY_URL = (
    "https://www.labour.gov.in/offerings/schemes-and-services/"
    "details/labour-codes-gzNzQzMtQWa"
)
EPFO_URL = "https://www.epfindia.gov.in/"
ESIC_URL = "https://www.esic.gov.in/"

EPF_WAGE_CEILING = 25000
ESI_WAGE_CEILING = 21000
ESI_DISABILITY_WAGE_CEILING = 25000

EPF_EMPLOYEE_RATE = 12.0
EPF_EMPLOYER_RATE = 12.0
ESI_EMPLOYEE_RATE = 0.75
ESI_EMPLOYER_RATE = 3.25


# ==========================================================
# GENERAL HELPERS
# ==========================================================

def normalize_text(text):
    """Normalize questions for reliable keyword matching."""
    text = str(text or "").lower()
    text = re.sub(r"[^a-z0-9\s]", " ", text)
    return " ".join(text.split())


def contains_any(text, phrases):
    """Check whether a question contains any supplied phrase."""
    return any(phrase in text for phrase in phrases)


def format_money(amount):
    return f"₹{(amount or 0):,.2f}"


def format_date(value):
    return value.strftime("%d %b %Y") if value else "Not specified"


def format_percentage(value):
    return f"{value:g}%"


def get_today():
    return timezone.localdate()


def get_employee_queryset():
    return Employee.objects.all().order_by("full_name")


def get_employee_from_question(question):
    """
    Identify an employee using their full name, employee ID,
    or an unambiguous name component.
    """
    question = normalize_text(question)
    employees = list(get_employee_queryset())

    # Prefer exact full-name or employee-ID matches.
    for employee in employees:
        full_name = normalize_text(employee.full_name)
        employee_id = normalize_text(employee.employee_id)

        if full_name and full_name in question:
            return employee

        if employee_id and employee_id in question:
            return employee

    ignored = {
        "show", "give", "tell", "what", "where", "when", "who",
        "which", "employee", "employees", "salary", "payroll",
        "details", "attendance", "present", "absent", "status",
        "paid", "pending", "about", "information", "please",
        "find", "get", "the", "for", "and", "his", "her",
        "their", "document", "documents", "compliance",
        "expired", "expiring", "agreement", "certificate",
        "all", "list", "me", "today", "month", "record",
        "records", "department", "designation", "profile",
        "report", "summary", "overview", "employee"
    }

    matches = []

    for employee in employees:
        parts = normalize_text(employee.full_name).split()

        for part in parts:
            if len(part) >= 3 and part not in ignored:
                if part in question:
                    matches.append(employee)
                    break

    return matches[0] if len(matches) == 1 else None


def get_employee_list(queryset):
    employees = list(queryset)

    if not employees:
        return "No matching employees were found."

    return "\n".join(
        f"• {employee.full_name} "
        f"({employee.employee_id}) — {employee.status}"
        for employee in employees
    )


def section(title, content):
    return f"{title}\n\n{content}"


# ==========================================================
# COMPLIANCE HELPERS
# ==========================================================

def get_document_status(document):
    today = get_today()
    issue = document.issue_date
    expiry = document.expiry_date

    if issue and issue > today:
        return "Review Required"

    if issue and expiry and expiry < issue:
        return "Review Required"

    if not expiry:
        return "Pending"

    if expiry < today:
        return "Expired"

    if expiry <= today + timedelta(days=30):
        return "Expiring Soon"

    return "Valid"


def get_risk_level(status):
    if status in ["Expired", "Review Required"]:
        return "High"

    if status in ["Expiring Soon", "Pending"]:
        return "Medium"

    return "Low"


def get_compliance_documents():
    return ComplianceDocument.objects.select_related(
        "employee"
    ).all().order_by("expiry_date", "id")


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

    return (
        f"Document: {document.document_name or document.document_type}\n"
        f"Type: {document.document_type}\n"
        f"Employee: {document.employee.full_name}\n"
        f"Employee ID: {document.employee.employee_id}\n"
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
        "records requiring review"
    ])


def answer_employee_compliance(employee, question):
    documents = list(
        get_compliance_documents().filter(employee=employee)
    )

    if not documents:
        return (
            f"Compliance Records for {employee.full_name}\n\n"
            "No compliance documents are currently recorded."
        )

    question = normalize_text(question)

    filters = {
        "expired": "Expired",
        "expiring": "Expiring Soon",
        "valid": "Valid",
        "pending": "Pending",
        "review": "Review Required",
    }

    selected_status = None

    for keyword, status in filters.items():
        if keyword in question:
            selected_status = status
            break

    if selected_status:
        selected = [
            document for document in documents
            if get_document_status(document) == selected_status
        ]
        heading = selected_status + " Documents"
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
    question = normalize_text(question)
    documents, summary = get_compliance_summary()

    filters = {
        "expired": "Expired",
        "expiring": "Expiring Soon",
        "valid": "Valid",
        "pending": "Pending",
        "review": "Review Required",
    }

    selected_status = None

    for keyword, status in filters.items():
        if keyword in question:
            selected_status = status
            break

    if selected_status:
        selected = [
            document for document in documents
            if get_document_status(document) == selected_status
        ]
        heading = selected_status + " Compliance Documents"

    elif contains_any(question, [
        "list", "show", "which", "all documents", "register"
    ]):
        selected = documents
        heading = "Compliance Document Register"

    else:
        return (
            "Compliance Overview\n\n"
            f"Total Documents: {summary['total']}\n"
            f"Valid Documents: {summary['Valid']}\n"
            f"Expiring Soon: {summary['Expiring Soon']}\n"
            f"Expired Documents: {summary['Expired']}\n"
            f"Pending Documents: {summary['Pending']}\n"
            f"Review Required: {summary['Review Required']}\n\n"
            "Risk Overview\n"
            f"High Risk: {summary['High']}\n"
            f"Medium Risk: {summary['Medium']}\n"
            f"Low Risk: {summary['Low']}"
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
            "Records Requiring Review\n\n"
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
        "Compliance Risk Assessment",
        "",
        f"High Risk: {summary['High']}",
        f"Medium Risk: {summary['Medium']}",
        f"Low Risk: {summary['Low']}",
    ]

    for risk in ["High", "Medium", "Low"]:
        lines.extend(["", f"{risk.upper()} RISK RECORDS"])
        lines.extend(groups[risk] or ["No records in this category."])

    lines.extend([
        "",
        "Risk levels are internal record-review priorities, "
        "not legal findings."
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
        for threshold in [30, 15, 7, 1]
        if days <= threshold
    ]

    return reminders or ["Next reminder at 30 days before expiry"]


def answer_expiry_reminders():
    documents = list(get_compliance_documents())
    lines = []

    for document in documents:
        status = get_document_status(document)

        if status not in ["Expired", "Expiring Soon"]:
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
            "Document Renewal Reminders\n\n"
            "There are currently no expired or soon-expiring "
            "documents in the records."
        )

    return (
        f"Document Renewal Reminders ({format_date(get_today())})\n\n"
        + "\n\n".join(lines)
        + "\n\nThese are calculated in-app reminders. "
        "No email or WhatsApp notification has been sent."
    )


def answer_compliance_action_question():
    return (
        "Recommended Compliance Review Steps\n\n"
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
        "\n\nImportant:\n"
        "This is general labour-compliance information, not a legal "
        "opinion or a determination that your organization complies "
        "with the law. Actual applicability depends on establishment "
        "type, employee count, location, employee category, wage "
        "definition and current notifications.\n\n"
        "WorkGuard AI may use stored company records, but those "
        "records may not contain all information needed for a "
        "statutory compliance assessment."
    )


def answer_labour_compliance_basics():
    return (
        "INDIAN LABOUR-COMPLIANCE OVERVIEW\n\n"
        "India's labour framework includes four Labour Codes:\n\n"
        "1. Code on Wages, 2019\n"
        "   Covers wage-related matters including minimum wages "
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
        "The four Codes came into effect from 21 November 2025. "
        "Central Rules and state-level rules and notifications "
        "must also be considered.\n\n"
        f"Official Ministry source:\n{MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_epf_guidance():
    return (
        "EPF COMPLIANCE REVIEW\n\n"
        "1. ESTABLISHMENT COVERAGE\n"
        "Check the applicable establishment coverage provisions, "
        "employee count, coverage history and notifications.\n\n"
        "2. WAGE CEILING\n"
        f"The configured guidance value is "
        f"{format_money(EPF_WAGE_CEILING)} per month. "
        "Verify the current official notification before relying "
        "on this value.\n\n"
        "3. EMPLOYEE ELIGIBILITY\n"
        "Check statutory wages, previous EPF membership, joining "
        "details and applicable membership rules. Do not determine "
        "eligibility using gross salary alone.\n\n"
        "4. COMMON CONTRIBUTION RATES\n"
        f"Employee: {format_percentage(EPF_EMPLOYEE_RATE)}\n"
        f"Employer: {format_percentage(EPF_EMPLOYER_RATE)}\n"
        "Applicable exceptions and statutory allocations must "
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
        "covered or notified under the applicable ESI provisions.\n\n"
        "2. WAGE CEILING\n"
        f"Configured standard guidance value: "
        f"{format_money(ESI_WAGE_CEILING)} per month.\n"
        f"A separate configured value of "
        f"{format_money(ESI_DISABILITY_WAGE_CEILING)} may apply "
        "to eligible employees with disabilities. Verify current "
        "notifications and employee categories.\n\n"
        "3. EMPLOYEE ELIGIBILITY\n"
        "Check statutory wages, employee category and establishment "
        "coverage. Applicable continuation rules must also be checked.\n\n"
        "4. COMMON CONTRIBUTION RATES\n"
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
        f"Configured wage ceiling: {format_money(EPF_WAGE_CEILING)}\n"
        f"Common employee rate: {format_percentage(EPF_EMPLOYEE_RATE)}\n"
        f"Common employer rate: {format_percentage(EPF_EMPLOYER_RATE)}\n\n"
        "ESI\n"
        f"Configured standard wage ceiling: "
        f"{format_money(ESI_WAGE_CEILING)}\n"
        f"Common employee rate: {format_percentage(ESI_EMPLOYEE_RATE)}\n"
        f"Common employer rate: {format_percentage(ESI_EMPLOYER_RATE)}\n\n"
        "IMPORTANT\n"
        "Wage ceilings and contribution rates must be checked "
        "against current official notifications and the employee's "
        "specific circumstances. They are not automatically the "
        "contribution calculation base for every employee.\n\n"
        f"EPFO: {EPFO_URL}\n"
        f"ESIC: {ESIC_URL}\n"
        f"Ministry: {MINISTRY_URL}"
        + legal_guidance_disclaimer()
    )


def answer_indian_compliance_topics(question):
    question = normalize_text(question)
    topics = []

    if contains_any(question, [
        "wage", "salary", "minimum pay", "minimum wage"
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
        "working hours", "overtime", "shift", "work hours"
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
        "appointment", "employment contract", "appointment letter"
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

def answer_employee_profile(employee):
    return (
        f"EMPLOYEE PROFILE — {employee.full_name}\n\n"
        f"Employee ID: {employee.employee_id}\n"
        f"Department: {employee.department}\n"
        f"Designation: {employee.designation}\n"
        f"Email: {employee.email}\n"
        f"Phone: {employee.phone}\n"
        f"Joining Date: {format_date(employee.joining_date)}\n"
        f"Employment Status: {employee.status}\n"
        f"Monthly Salary: {format_money(employee.monthly_salary)}"
    )


def answer_employee_payroll(employee, question):
    records = Payroll.objects.filter(
        employee=employee
    ).order_by("-year", "-month")

    if not records.exists():
        return (
            f"Payroll Details for {employee.full_name}\n\n"
            "No payroll records were found.\n"
            f"Monthly Salary: {format_money(employee.monthly_salary)}"
        )

    question = normalize_text(question)

    if "pending" in question:
        records = records.filter(status__iexact="Pending")
    elif "paid" in question:
        records = records.filter(status__iexact="Paid")

    if not records.exists():
        return (
            f"No matching payroll records were found for "
            f"{employee.full_name}."
        )

    lines = []

    for record in records[:12]:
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
        f"Records Found: {records.count()}\n\n"
        + "\n\n--------------------\n\n".join(lines)
    )


def answer_employee_attendance(employee, question):
    records = Attendance.objects.filter(employee=employee)
    question = normalize_text(question)

    today = get_today()

    if "today" in question:
        records = records.filter(date=today)
        heading = f"Today's Attendance — {format_date(today)}"
    elif "yesterday" in question:
        yesterday = today - timedelta(days=1)
        records = records.filter(date=yesterday)
        heading = f"Yesterday's Attendance — {format_date(yesterday)}"
    else:
        heading = "Attendance Summary"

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
        lines.extend([
            "",
            "Recent Attendance Records:"
        ])

        for record in records.order_by("-date", "-id")[:5]:
            lines.append(
                f"• {format_date(record.date)} — {record.status}"
            )

    else:
        lines.append("No attendance records were found.")

    return heading + "\n\n" + "\n".join(lines)


def answer_employee_question(employee, question):
    question = normalize_text(question)

    if is_compliance_question(question):
        return answer_employee_compliance(employee, question)

    if contains_any(question, [
        "attendance", "present", "absent", "attended",
        "check in", "check out"
    ]):
        return answer_employee_attendance(employee, question)

    if contains_any(question, [
        "salary", "payroll", "earning", "income",
        "wage", "payment", "paid", "pay", "deduction"
    ]):
        return answer_employee_payroll(employee, question)

    if contains_any(question, [
        "profile", "details", "information", "designation",
        "department", "joining", "email", "phone", "who is"
    ]):
        return answer_employee_profile(employee)

    return answer_employee_profile(employee)


# ==========================================================
# EMPLOYEE STATISTICS AND HR INSIGHTS
# ==========================================================

def answer_employee_statistics(question):
    question = normalize_text(question)

    total = Employee.objects.count()
    active = Employee.objects.filter(status__iexact="Active").count()
    inactive = Employee.objects.filter(status__iexact="Inactive").count()

    if "inactive" in question:
        return (
            f"Inactive Employees: {inactive}\n\n"
            + get_employee_list(
                Employee.objects.filter(status__iexact="Inactive")
            )
        )

    if "active" in question:
        return (
            f"Active Employees: {active}\n\n"
            + get_employee_list(
                Employee.objects.filter(status__iexact="Active")
            )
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
        "Employees by Department\n"
        + ("\n".join(department_lines) if department_lines
           else "No department data available.")
    )


def answer_highest_salary():
    employee = Employee.objects.order_by("-monthly_salary").first()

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
    total = Employee.objects.filter(
        status__iexact="Active"
    ).aggregate(total=Sum("monthly_salary"))["total"] or 0

    return (
        "MONTHLY SALARY EXPENSE\n\n"
        f"Active Employee Salary Expense: {format_money(total)}\n\n"
        "This figure uses the monthly_salary field of active "
        "employee records. It is not a statutory payroll calculation."
    )


def answer_hr_insights():
    total = Employee.objects.count()
    active = Employee.objects.filter(status__iexact="Active").count()
    inactive = Employee.objects.filter(status__iexact="Inactive").count()

    salary_total = Employee.objects.filter(
        status__iexact="Active"
    ).aggregate(total=Sum("monthly_salary"))["total"] or 0

    today_records = Attendance.objects.filter(date=get_today())
    present = today_records.filter(status__iexact="Present").count()
    absent = today_records.filter(status__iexact="Absent").count()

    pending = Payroll.objects.filter(status__iexact="Pending")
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

    if pending.count():
        insights.append(
            f"• {pending.count()} payroll record(s) are pending "
            f"payment, totaling {format_money(pending_amount)}."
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
        f"Pending Payroll: {pending.count()} record(s)\n"
        f"Pending Payroll Amount: {format_money(pending_amount)}\n"
        f"Expired Documents: {compliance['Expired']}\n"
        f"Documents Requiring Review: {compliance['Review Required']}\n\n"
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

    if contains_any(question, ["absent", "who missed", "not present"]):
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
        "present employees", "names of present"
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
        "pending employees", "which payroll is pending"
    ]):
        records = pending.select_related("employee").order_by(
            "employee__full_name"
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
        "paid employees", "which payroll is paid"
    ]):
        records = paid.select_related("employee").order_by(
            "employee__full_name"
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


# ==========================================================
# COMPANY SUMMARY
# ==========================================================

def answer_company_summary():
    total_employees = Employee.objects.count()

    active_employees = Employee.objects.filter(
        status__iexact="Active"
    ).count()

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
        f"High Risk: {compliance['High']}"
    )


# ==========================================================
# QUESTION INTENT DETECTION
# ==========================================================

def is_labour_law_question(question):
    return contains_any(question, [
        "labour law", "labor law", "labour code", "labor code",
        "indian labour", "indian labor", "labour compliance",
        "labor compliance", "minimum wage", "minimum wages",
        "minimum pay", "overtime", "working hours",
        "work hours", "workplace safety", "appointment letter",
        "employment contract", "leave entitlement", "leave policy"
    ])


def is_company_summary_question(question):
    return contains_any(question, [
        "company summary", "company overview", "workforce summary",
        "workforce overview", "overall summary",
        "organization summary", "organisation summary",
        "business summary"
    ])


def is_hr_insights_question(question):
    return contains_any(question, [
        "hr insights", "hr insight", "workforce insights",
        "workforce insight", "recommendation", "recommendations",
        "what needs attention", "what needs improvement",
        "identify issues", "identify problems",
        "any issues", "any problems", "what should hr review"
    ])


# ==========================================================
# MAIN QUESTION HANDLER
# ==========================================================

def answer_question(question):
    original_question = str(question or "").strip()
    question = normalize_text(original_question)

    if not question:
        return "Please enter a question."

    # ------------------------------------------------------
    # 1. Labour-law guidance
    # ------------------------------------------------------

    if contains_any(question, [
        "what is labour compliance",
        "what is labor compliance",
        "explain labour compliance",
        "explain labor compliance",
        "labour law", "labor law", "labour codes",
        "labor codes", "indian labour", "indian labor"
    ]):
        return answer_labour_compliance_basics()

    has_epf = contains_any(question, [
        "epf", "provident fund", "pf", "epfo"
    ])
    has_esi = contains_any(question, [
        "esi", "esic", "employee state insurance"
    ])

    if has_epf and has_esi:
        return answer_epf_esi_comparison()

    if has_epf:
        return answer_epf_guidance()

    if has_esi:
        return answer_esi_guidance()

    if is_labour_law_question(question):
        return answer_indian_compliance_topics(question)

    # ------------------------------------------------------
    # 2. Company-wide HR insights and summaries
    # ------------------------------------------------------

    if is_hr_insights_question(question):
        return answer_hr_insights()

    if is_company_summary_question(question):
        return answer_company_summary()

    # ------------------------------------------------------
    # 3. Employee-specific questions
    # ------------------------------------------------------

    employee = get_employee_from_question(question)

    if employee:
        return answer_employee_question(employee, question)

    # ------------------------------------------------------
    # 4. Compliance risk and reminders
    # ------------------------------------------------------

    if contains_any(question, [
        "risk level", "risk assessment", "high risk",
        "medium risk", "low risk", "compliance risk"
    ]):
        return answer_compliance_risk()

    if contains_any(question, [
        "reminder", "reminders", "renewal reminder",
        "renewal reminders", "due date"
    ]):
        return answer_expiry_reminders()

    if contains_any(question, [
        "records requiring review", "review required",
        "future issue date", "incorrect date",
        "documents needing review"
    ]):
        return answer_review_records()

    if contains_any(question, [
        "what should i do", "how to renew",
        "how to handle expired", "how to fix",
        "recommended steps", "next steps",
        "what do i do", "how should i handle"
    ]):
        return answer_compliance_action_question()

    if is_compliance_question(question):
        return answer_compliance_question(question)

    # ------------------------------------------------------
    # 5. Workforce statistics and salary insights
    # ------------------------------------------------------

    if contains_any(question, [
        "highest salary", "highest paid", "highest earning",
        "most salary", "maximum salary", "top salary"
    ]):
        return answer_highest_salary()

    if contains_any(question, [
        "total salary", "salary expense", "salary expenses",
        "company salary", "monthly salary expense",
        "total monthly salary"
    ]):
        return answer_total_salary_expense()

    if contains_any(question, [
        "employee count", "number of employees",
        "how many employees", "total employees",
        "active employees", "inactive employees",
        "employee list", "list employees", "show employees",
        "workforce count"
    ]):
        return answer_employee_statistics(question)

    # ------------------------------------------------------
    # 6. Attendance and payroll
    # ------------------------------------------------------

    if contains_any(question, [
        "attendance", "absent", "present", "who missed"
    ]):
        return answer_attendance_question(question)

    if contains_any(question, [
        "payroll", "salary", "payment", "pending", "paid"
    ]):
        return answer_payroll_question(question)

    if contains_any(question, [
        "employee", "employees", "staff", "workforce", "team"
    ]):
        return answer_employee_statistics(question)

    # ------------------------------------------------------
    # 7. Friendly fallback
    # ------------------------------------------------------

    return (
        "Hello! I'm the WorkGuard AI Workforce Assistant.\n\n"
        "I can help you understand employee, attendance, payroll "
        "and compliance records stored in WorkGuard AI.\n\n"
        "TRY ASKING:\n\n"
        "EMPLOYEES\n"
        "• Show all employees.\n"
        "• How many employees are active?\n"
        "• Show Rahul Sharma's profile.\n"
        "• Who has the highest salary?\n\n"
        "ATTENDANCE\n"
        "• Who was absent today?\n"
        "• Who is present today?\n"
        "• Show Rahul Sharma's attendance.\n\n"
        "PAYROLL\n"
        "• Give me the payroll overview.\n"
        "• Who has pending payroll?\n"
        "• Show Rahul Sharma's salary details.\n"
        "• What is the monthly salary expense?\n\n"
        "COMPLIANCE\n"
        "• Show all expired documents.\n"
        "• Which documents are expiring soon?\n"
        "• Show records requiring review.\n"
        "• Give me a compliance risk assessment.\n"
        "• What should I do about expired documents?\n\n"
        "HR INSIGHTS\n"
        "• Give me HR insights.\n"
        "• What needs HR attention?\n"
        "• Give me a company summary.\n\n"
        "LABOUR GUIDANCE\n"
        "• Explain Indian labour codes.\n"
        "• Explain EPF requirements.\n"
        "• Explain ESI requirements.\n"
        "• Compare EPF and ESI.\n\n"
        "Note: Answers are based on stored records and programmed "
        "rules. Legal guidance is general information and must be "
        "checked against current applicable rules."
    )


# ==========================================================
# API ENDPOINT
# ==========================================================

@csrf_exempt
@require_POST
def assistant_ask(request):
    try:
        body = json.loads(request.body)

        if not isinstance(body, dict):
            return JsonResponse({
                "success": False,
                "error": "Invalid request format."
            }, status=400)

        question = body.get("question", "")

        if not isinstance(question, str):
            return JsonResponse({
                "success": False,
                "error": "Question must be text."
            }, status=400)

        question = question.strip()

        if not question:
            return JsonResponse({
                "success": False,
                "error": "Please enter a question."
            }, status=400)

        if len(question) > 500:
            return JsonResponse({
                "success": False,
                "error": "Please keep your question under 500 characters."
            }, status=400)

        answer = answer_question(question)

        return JsonResponse({
            "success": True,
            "answer": answer
        })

    except json.JSONDecodeError:
        return JsonResponse({
            "success": False,
            "error": "Invalid JSON request."
        }, status=400)

    except Exception:
        traceback.print_exc()

        return JsonResponse({
            "success": False,
            "error": (
                "Something went wrong while processing your question."
            )
        }, status=500)