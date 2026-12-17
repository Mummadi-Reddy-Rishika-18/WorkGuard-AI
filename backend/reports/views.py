
import json
from io import BytesIO
from decimal import Decimal
from xml.sax.saxutils import escape

from django.http import HttpResponse, JsonResponse
from django.utils import timezone

from employees.models import Employee
from attendance.models import Attendance
from leave_management.models import LeaveRequest
from payroll.models import Payroll
from compliance.models import ComplianceDocument

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Table,
    TableStyle,
)


# =========================================================
# 1. FETCH INDIVIDUAL REPORT DATA
# =========================================================

def get_report_data(report_type, request):
    """
    Fetch report information from the database.
    Returns title, column headings and rows.
    """

    if report_type == "employees":

        records = Employee.objects.all().order_by("employee_id")

        headers = [
            "Employee ID",
            "Full Name",
            "Email",
            "Phone",
            "Department",
            "Designation",
            "Joining Date",
            "Monthly Salary",
            "Status",
        ]

        rows = [
            [
                employee.employee_id,
                employee.full_name,
                employee.email,
                employee.phone,
                employee.department,
                employee.designation,
                employee.joining_date,
                employee.monthly_salary,
                employee.status,
            ]
            for employee in records
        ]

        title = "Employee Register"

    elif report_type == "attendance":

        records = Attendance.objects.select_related(
            "employee"
        ).all().order_by("-date", "employee__full_name")
        if request.company_role == "Manager":
            records = records.filter(employee__manager=request.user)

        headers = [
            "Employee ID",
            "Employee Name",
            "Date",
            "Check In",
            "Check Out",
            "Status",
            "Remarks",
        ]

        rows = [
            [
                record.employee.employee_id,
                record.employee.full_name,
                record.date,
                record.check_in or "-",
                record.check_out or "-",
                record.status,
                record.remarks or "-",
            ]
            for record in records
        ]

        title = "Attendance Register"

    elif report_type == "leaves":

        records = LeaveRequest.objects.select_related(
            "employee"
        ).all().order_by("-created_at")
        if request.company_role == "Manager":
            records = records.filter(employee__manager=request.user)

        headers = [
            "Employee ID",
            "Employee Name",
            "Leave Type",
            "Start Date",
            "End Date",
            "Total Days",
            "Status",
            "Reason",
            "Manager Remarks",
        ]

        rows = [
            [
                record.employee.employee_id,
                record.employee.full_name,
                record.leave_type,
                record.start_date,
                record.end_date,
                record.total_days,
                record.status,
                record.reason,
                record.manager_remarks or "-",
            ]
            for record in records
        ]

        title = "Leave Register"

    elif report_type == "payroll":

        records = Payroll.objects.select_related(
            "employee"
        ).all().order_by("-year", "-month")

        headers = [
            "Employee ID",
            "Employee Name",
            "Month",
            "Year",
            "Basic Salary",
            "Allowances",
            "Deductions",
            "Net Salary",
            "Status",
        ]

        rows = [
            [
                record.employee.employee_id,
                record.employee.full_name,
                record.month,
                record.year,
                record.basic_salary,
                record.allowances,
                record.deductions,
                record.net_salary,
                record.status,
            ]
            for record in records
        ]

        title = "Payroll Register"

    elif report_type == "compliance":

        records = ComplianceDocument.objects.select_related(
            "employee"
        ).all().order_by("expiry_date")

        headers = [
            "Employee ID",
            "Employee Name",
            "Document Type",
            "Document Name",
            "Issue Date",
            "Expiry Date",
            "Status",
            "Notes",
        ]

        rows = [
            [
                record.employee.employee_id,
                record.employee.full_name,
                record.document_type,
                record.document_name,
                record.issue_date or "-",
                record.expiry_date or "-",
                record.status,
                record.notes or "-",
            ]
            for record in records
        ]

        title = "Compliance Documents Report"

    else:
        return None, None, None

    return title, headers, rows


# =========================================================
# EXCEL EXPORT SAFETY
# =========================================================

def safe_excel_value(value):
    """Keep user-controlled text from being interpreted as an Excel formula."""
    text = str(value) if value is not None else "-"
    if text.lstrip(" \\t\\r\\n").startswith(("=", "+", "-", "@")):
        return "'" + text
    return text


# =========================================================
# 2. GENERATE INDIVIDUAL EXCEL REPORT
# =========================================================

def generate_excel(title, headers, rows):
    """Generate a formatted Excel workbook."""

    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = title[:31]

    worksheet.merge_cells(
        start_row=1,
        start_column=1,
        end_row=1,
        end_column=len(headers),
    )

    title_cell = worksheet.cell(
        row=1,
        column=1,
        value=title,
    )

    title_cell.font = Font(
        name="Arial",
        size=16,
        bold=True,
        color="FFFFFF",
    )

    title_cell.fill = PatternFill(
        fill_type="solid",
        fgColor="17365D",
    )

    title_cell.alignment = Alignment(horizontal="center")
    worksheet.row_dimensions[1].height = 30

    generated_cell = worksheet.cell(
        row=2,
        column=1,
        value=f"Generated: {timezone.localtime().strftime('%d-%m-%Y %I:%M %p')}",
    )

    generated_cell.font = Font(
        italic=True,
        color="666666",
    )

    header_row = 4

    for column, heading in enumerate(headers, start=1):

        cell = worksheet.cell(
            row=header_row,
            column=column,
            value=heading,
        )

        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="2874A6",
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    for row_index, record in enumerate(rows, start=header_row + 1):

        for column_index, value in enumerate(record, start=1):

            cell = worksheet.cell(
                row=row_index,
                column=column_index,
                value=safe_excel_value(value),
            )

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

            if row_index % 2 == 0:

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="EAF2F8",
                )

    if not rows:

        worksheet.cell(
            row=header_row + 1,
            column=1,
            value="No records found",
        )

    thin_border = Border(
        bottom=Side(
            style="thin",
            color="D5D8DC",
        )
    )

    for row in worksheet.iter_rows(
        min_row=header_row,
        max_row=worksheet.max_row,
        max_col=len(headers),
    ):

        for cell in row:
            cell.border = thin_border

    worksheet.freeze_panes = "A5"

    worksheet.auto_filter.ref = (
        f"A{header_row}:"
        f"{get_column_letter(len(headers))}"
        f"{max(header_row, worksheet.max_row)}"
    )

    for column_index, heading in enumerate(headers, start=1):

        values = [
            str(
                worksheet.cell(
                    row=row_index,
                    column=column_index,
                ).value or ""
            )
            for row_index in range(
                header_row,
                worksheet.max_row + 1,
            )
        ]

        max_length = max(
            [len(str(heading))] + [
                len(value) for value in values
            ]
        )

        worksheet.column_dimensions[
            get_column_letter(column_index)
        ].width = min(max(max_length + 3, 14), 35)

    output = BytesIO()
    workbook.save(output)
    output.seek(0)

    return output.getvalue()


# =========================================================
# 3. GENERATE INDIVIDUAL PDF REPORT
# =========================================================

def generate_pdf(title, headers, rows):
    """Generate a formatted landscape PDF report."""

    output = BytesIO()

    document = SimpleDocTemplate(
        output,
        pagesize=landscape(A4),
        rightMargin=12 * mm,
        leftMargin=12 * mm,
        topMargin=15 * mm,
        bottomMargin=15 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=17,
        leading=21,
        textColor=colors.HexColor("#17365D"),
        alignment=TA_CENTER,
        spaceAfter=8,
    )

    subtitle_style = ParagraphStyle(
        "ReportSubtitle",
        parent=styles["Normal"],
        fontSize=8,
        textColor=colors.HexColor("#666666"),
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    cell_style = ParagraphStyle(
        "ReportCell",
        parent=styles["Normal"],
        fontSize=6.5,
        leading=8,
        wordWrap="CJK",
    )

    header_style = ParagraphStyle(
        "ReportHeader",
        parent=cell_style,
        fontName="Helvetica-Bold",
        textColor=colors.white,
        alignment=TA_CENTER,
    )

    story = [
        Paragraph(escape(title), title_style),
        Paragraph(
            "Generated on "
            + timezone.localtime().strftime("%d-%m-%Y %I:%M %p"),
            subtitle_style,
        ),
    ]

    table_data = [
        [
            Paragraph(escape(str(heading)), header_style)
            for heading in headers
        ]
    ]

    for record in rows:

        table_data.append(
            [
                Paragraph(
                    escape(
                        str(value if value is not None else "-")
                    ).replace("\n", "<br/>"),
                    cell_style,
                )
                for value in record
            ]
        )

    if not rows:

        table_data.append(
            [
                Paragraph("No records found", cell_style)
            ] + [
                ""
                for _ in range(len(headers) - 1)
            ]
        )

    available_width = (
        landscape(A4)[0]
        - document.leftMargin
        - document.rightMargin
    )

    column_width = available_width / len(headers)

    table = Table(
        table_data,
        colWidths=[column_width] * len(headers),
        repeatRows=1,
        hAlign="LEFT",
    )

    table.setStyle(
        TableStyle([
            (
                "BACKGROUND",
                (0, 0),
                (-1, 0),
                colors.HexColor("#17365D"),
            ),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            (
                "GRID",
                (0, 0),
                (-1, -1),
                0.4,
                colors.HexColor("#D5D8DC"),
            ),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("LEFTPADDING", (0, 0), (-1, -1), 4),
            ("RIGHTPADDING", (0, 0), (-1, -1), 4),
            ("TOPPADDING", (0, 0), (-1, -1), 5),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            (
                "ROWBACKGROUNDS",
                (0, 1),
                (-1, -1),
                [
                    colors.white,
                    colors.HexColor("#EAF2F8"),
                ],
            ),
        ])
    )

    story.append(table)

    document.build(story)

    output.seek(0)

    return output.getvalue()


# =========================================================
# 4. RISK DETECTION
# =========================================================

def risk_detection(request):
    """
    Detect incomplete or unusual workforce records.
    Findings require human review and are not legal conclusions.
    """

    if request.method != "GET":

        return JsonResponse(
            {"error": "Only GET requests are allowed."},
            status=405,
        )

    risks = []

    def add_risk(
        category,
        employee,
        severity,
        title,
        description,
        recommendation,
    ):

        risks.append({
            "id": len(risks) + 1,
            "category": category,
            "employee_id": employee.employee_id,
            "employee_name": employee.full_name,
            "severity": severity,
            "title": title,
            "description": description,
            "recommendation": recommendation,
        })

    # Employee checks
    for employee in Employee.objects.all():

        required_fields = {
            "Email": employee.email,
            "Phone": employee.phone,
            "Department": employee.department,
            "Designation": employee.designation,
        }

        for field_name, value in required_fields.items():

            if not value or not str(value).strip():

                add_risk(
                    "Employee",
                    employee,
                    "Medium",
                    f"Missing {field_name}",
                    f"{field_name} is missing from the employee record.",
                    f"Update the employee's {field_name.lower()}.",
                )

        salary = employee.monthly_salary

        if salary is None or salary <= 0:

            add_risk(
                "Employee",
                employee,
                "High",
                "Invalid Monthly Salary",
                "The employee has a zero, negative or missing monthly salary.",
                "Verify the employee's salary details.",
            )

    # Attendance checks
    for record in Attendance.objects.select_related("employee").all():

        if record.status == "Present":

            if not record.check_in:

                add_risk(
                    "Attendance",
                    record.employee,
                    "Medium",
                    "Missing Check-in",
                    f"Attendance for {record.date} has no check-in time.",
                    "Review and complete the attendance record.",
                )

            if not record.check_out:

                add_risk(
                    "Attendance",
                    record.employee,
                    "Medium",
                    "Missing Check-out",
                    f"Attendance for {record.date} has no check-out time.",
                    "Review and complete the attendance record.",
                )

        if record.check_in and record.check_out:

            if record.check_out <= record.check_in:

                add_risk(
                    "Attendance",
                    record.employee,
                    "High",
                    "Invalid Attendance Times",
                    f"Check-out is not later than check-in on {record.date}.",
                    "Verify the recorded attendance times.",
                )

    # Payroll checks
    for record in Payroll.objects.select_related("employee").all():

        basic_salary = record.basic_salary or Decimal("0")
        allowances = record.allowances or Decimal("0")
        deductions = record.deductions or Decimal("0")
        net_salary = record.net_salary or Decimal("0")

        amounts = {
            "Basic Salary": basic_salary,
            "Allowances": allowances,
            "Deductions": deductions,
            "Net Salary": net_salary,
        }

        for amount_name, amount in amounts.items():

            if amount < Decimal("0"):

                add_risk(
                    "Payroll",
                    record.employee,
                    "High",
                    f"Invalid {amount_name}",
                    f"{amount_name} is negative for {record.month}/{record.year}.",
                    "Verify the payroll amounts before processing.",
                )

        expected_net = (
            basic_salary + allowances - deductions
        )

        if net_salary != expected_net:

            add_risk(
                "Payroll",
                record.employee,
                "High",
                "Net Salary Mismatch",
                f"Stored net salary does not match the expected calculation for {record.month}/{record.year}.",
                "Review the payroll calculation.",
            )

        if deductions > (basic_salary + allowances):

            add_risk(
                "Payroll",
                record.employee,
                "High",
                "Unusually High Deductions",
                f"Deductions exceed gross salary for {record.month}/{record.year}.",
                "Verify the deduction entries.",
            )

    # Compliance checks
    today = timezone.localdate()

    for document in ComplianceDocument.objects.select_related("employee").all():

        if not document.document_file:

            add_risk(
                "Compliance",
                document.employee,
                "Medium",
                "Missing Document File",
                f"{document.document_name} has no uploaded file.",
                "Upload and verify the required document.",
            )

        if not document.expiry_date:

            add_risk(
                "Compliance",
                document.employee,
                "Low",
                "Missing Expiry Date",
                f"{document.document_name} has no expiry date.",
                "Check whether an expiry date applies and update the record.",
            )

        elif document.expiry_date < today:

            add_risk(
                "Compliance",
                document.employee,
                "High",
                "Expired Document",
                f"{document.document_name} expired on {document.expiry_date}.",
                "Review and upload a current document if required.",
            )

        elif (document.expiry_date - today).days <= 30:

            add_risk(
                "Compliance",
                document.employee,
                "Medium",
                "Document Expiring Soon",
                f"{document.document_name} expires on {document.expiry_date}.",
                "Review the document and arrange renewal if needed.",
            )

    high_count = sum(
        1 for risk in risks
        if risk["severity"] == "High"
    )

    medium_count = sum(
        1 for risk in risks
        if risk["severity"] == "Medium"
    )

    low_count = sum(
        1 for risk in risks
        if risk["severity"] == "Low"
    )

    return JsonResponse({
        "success": True,
        "summary": {
            "total_risks": len(risks),
            "high": high_count,
            "medium": medium_count,
            "low": low_count,
        },
        "risks": risks,
        "message": (
            "Risk detection completed. All findings require human review."
        ),
    })


# =========================================================
# 5. COMBINED WORKFORCE EXCEL REPORT
# =========================================================

def generate_workforce_excel(request):
    """
    Generate a combined Excel workbook with:
    Summary, Employees, Attendance, Payroll,
    Compliance, Leave Records and Risk Detection.
    """

    workbook = Workbook()

    # -----------------------------------------------------
    # SUMMARY SHEET
    # -----------------------------------------------------

    summary = workbook.active
    summary.title = "Workforce Summary"

    summary.merge_cells("A1:D1")

    summary["A1"] = "WORKGUARD AI - WORKFORCE REPORT"

    summary["A1"].font = Font(
        name="Arial",
        size=16,
        bold=True,
        color="FFFFFF",
    )

    summary["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor="17365D",
    )

    summary["A1"].alignment = Alignment(
        horizontal="center",
    )

    summary.row_dimensions[1].height = 30

    summary["A3"] = "Report Generated"
    summary["B3"] = timezone.localtime().strftime(
        "%d-%m-%Y %I:%M %p"
    )

    summary["A5"] = "Report Section"
    summary["B5"] = "Total Records"

    report_types = [
        ("employees", "Employees"),
        ("attendance", "Attendance"),
        ("payroll", "Payroll"),
        ("compliance", "Compliance"),
        ("leaves", "Leave Records"),
    ]

    # -----------------------------------------------------
    # CREATE INDIVIDUAL WORKSHEETS
    # -----------------------------------------------------

    for report_type, sheet_name in report_types:

        title, headers, rows = get_report_data(report_type, request)

        if title is None:
            continue

        worksheet = workbook.create_sheet(
            title=sheet_name,
        )

        worksheet.merge_cells(
            start_row=1,
            start_column=1,
            end_row=1,
            end_column=len(headers),
        )

        title_cell = worksheet.cell(
            row=1,
            column=1,
            value=title,
        )

        title_cell.font = Font(
            name="Arial",
            size=15,
            bold=True,
            color="FFFFFF",
        )

        title_cell.fill = PatternFill(
            fill_type="solid",
            fgColor="17365D",
        )

        title_cell.alignment = Alignment(
            horizontal="center",
        )

        worksheet.row_dimensions[1].height = 28

        worksheet.cell(
            row=2,
            column=1,
            value=(
                "Generated: "
                + timezone.localtime().strftime("%d-%m-%Y %I:%M %p")
            ),
        )

        header_row = 4

        for column, heading in enumerate(headers, start=1):

            cell = worksheet.cell(
                row=header_row,
                column=column,
                value=heading,
            )

            cell.font = Font(
                bold=True,
                color="FFFFFF",
            )

            cell.fill = PatternFill(
                fill_type="solid",
                fgColor="2874A6",
            )

            cell.alignment = Alignment(
                horizontal="center",
                vertical="center",
                wrap_text=True,
            )

        for row_index, record in enumerate(
            rows,
            start=header_row + 1,
        ):

            for column_index, value in enumerate(
                record,
                start=1,
            ):

                cell = worksheet.cell(
                    row=row_index,
                    column=column_index,
                    value=safe_excel_value(value),
                )

                cell.alignment = Alignment(
                    vertical="top",
                    wrap_text=True,
                )

                if row_index % 2 == 0:

                    cell.fill = PatternFill(
                        fill_type="solid",
                        fgColor="EAF2F8",
                    )

        if not rows:

            worksheet.cell(
                row=header_row + 1,
                column=1,
                value="No records found",
            )

        worksheet.freeze_panes = "A5"

        worksheet.auto_filter.ref = (
            f"A{header_row}:"
            f"{get_column_letter(len(headers))}"
            f"{max(header_row, worksheet.max_row)}"
        )

        for column_index, heading in enumerate(
            headers,
            start=1,
        ):

            values = [
                str(
                    worksheet.cell(
                        row=row_index,
                        column=column_index,
                    ).value or ""
                )
                for row_index in range(
                    header_row,
                    worksheet.max_row + 1,
                )
            ]

            max_length = max(
                [len(str(heading))]
                + [len(value) for value in values]
            )

            worksheet.column_dimensions[
                get_column_letter(column_index)
            ].width = min(
                max(max_length + 3, 14),
                35,
            )

        summary.append([
            sheet_name,
            len(rows),
        ])

    # -----------------------------------------------------
    # RISK DETECTION WORKSHEET
    # -----------------------------------------------------

    risk_response = risk_detection(request)

    risk_data = json.loads(
        risk_response.content.decode("utf-8")
    )

    risk_summary = risk_data.get("summary", {})
    risks = risk_data.get("risks", [])

    risk_sheet = workbook.create_sheet(
        title="Risk Detection",
    )

    risk_headers = [
        "Risk ID",
        "Category",
        "Employee ID",
        "Employee Name",
        "Severity",
        "Title",
        "Description",
        "Recommendation",
    ]

    risk_sheet.merge_cells("A1:H1")

    risk_sheet["A1"] = "WORKFORCE RECORD-RISK DETECTION"

    risk_sheet["A1"].font = Font(
        size=15,
        bold=True,
        color="FFFFFF",
    )

    risk_sheet["A1"].fill = PatternFill(
        fill_type="solid",
        fgColor="17365D",
    )

    risk_sheet["A1"].alignment = Alignment(
        horizontal="center",
    )

    risk_sheet["A3"] = "Total Risks"
    risk_sheet["B3"] = risk_summary.get("total_risks", 0)

    risk_sheet["C3"] = "High"
    risk_sheet["D3"] = risk_summary.get("high", 0)

    risk_sheet["E3"] = "Medium"
    risk_sheet["F3"] = risk_summary.get("medium", 0)

    risk_sheet["G3"] = "Low"
    risk_sheet["H3"] = risk_summary.get("low", 0)

    for column, heading in enumerate(
        risk_headers,
        start=1,
    ):

        cell = risk_sheet.cell(
            row=5,
            column=column,
            value=heading,
        )

        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="2874A6",
        )

        cell.alignment = Alignment(
            horizontal="center",
            vertical="center",
            wrap_text=True,
        )

    for row_index, risk in enumerate(
        risks,
        start=6,
    ):

        values = [
            risk.get("id", ""),
            risk.get("category", ""),
            risk.get("employee_id", ""),
            risk.get("employee_name", ""),
            risk.get("severity", ""),
            risk.get("title", ""),
            risk.get("description", ""),
            risk.get("recommendation", ""),
        ]

        for column_index, value in enumerate(
            values,
            start=1,
        ):

            cell = risk_sheet.cell(
                row=row_index,
                column=column_index,
                value=safe_excel_value(value),
            )

            cell.alignment = Alignment(
                vertical="top",
                wrap_text=True,
            )

            if row_index % 2 == 0:

                cell.fill = PatternFill(
                    fill_type="solid",
                    fgColor="EAF2F8",
                )

    if not risks:

        risk_sheet.cell(
            row=6,
            column=1,
            value="No risks detected",
        )

    risk_sheet.freeze_panes = "A6"

    risk_sheet.auto_filter.ref = (
        f"A5:H{max(5, risk_sheet.max_row)}"
    )

    risk_widths = [
        12, 16, 16, 22, 14, 28, 45, 45
    ]

    for column_index, width in enumerate(
        risk_widths,
        start=1,
    ):

        risk_sheet.column_dimensions[
            get_column_letter(column_index)
        ].width = width

    # -----------------------------------------------------
    # FORMAT SUMMARY WORKSHEET
    # -----------------------------------------------------

    for cell in summary[5]:

        cell.font = Font(
            bold=True,
            color="FFFFFF",
        )

        cell.fill = PatternFill(
            fill_type="solid",
            fgColor="2874A6",
        )

    summary.column_dimensions["A"].width = 25
    summary.column_dimensions["B"].width = 22

    for row in summary.iter_rows(min_row=6):

        for cell in row:

            cell.alignment = Alignment(
                vertical="center",
            )

    summary.freeze_panes = "A6"

    # -----------------------------------------------------
    # SAVE WORKBOOK TO MEMORY
    # -----------------------------------------------------

    output = BytesIO()

    workbook.save(output)
    output.seek(0)

    return output.getvalue()


# =========================================================
# 6. DOWNLOAD INDIVIDUAL OR COMBINED REPORTS
# =========================================================

def report_download(request, report_type, file_format):
    """Download individual or combined workforce reports."""

    if request.method != "GET":

        return JsonResponse(
            {"error": "Only GET requests are allowed."},
            status=405,
        )

    # Combined workforce report
    if report_type == "workforce":

        if file_format != "excel":

            return JsonResponse(
                {
                    "error": (
                        "Combined workforce report currently "
                        "supports Excel only."
                    )
                },
                status=400,
            )

        content = generate_workforce_excel(request)

        response = HttpResponse(
            content,
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
        )

        response["Content-Disposition"] = (
            'attachment; filename="workguard_complete_workforce_report.xlsx"'
        )

        return response

    # Existing individual reports
    title, headers, rows = get_report_data(report_type, request)

    if title is None:

        return JsonResponse(
            {"error": "Invalid report type."},
            status=400,
        )

    if file_format == "excel":

        content = generate_excel(
            title,
            headers,
            rows,
        )

        response = HttpResponse(
            content,
            content_type=(
                "application/vnd.openxmlformats-officedocument."
                "spreadsheetml.sheet"
            ),
        )

        extension = "xlsx"

    elif file_format == "pdf":

        content = generate_pdf(
            title,
            headers,
            rows,
        )

        response = HttpResponse(
            content,
            content_type="application/pdf",
        )

        extension = "pdf"

    else:

        return JsonResponse(
            {"error": "Format must be pdf or excel."},
            status=400,
        )

    filename = f"{report_type}_register.{extension}"

    response["Content-Disposition"] = (
        f'attachment; filename="{filename}"'
    )

    return response
