
import json
import os

from django.core import signing
from django.core.files.storage import default_storage
from django.http import JsonResponse, FileResponse, Http404
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.db.models import Q

from employees.models import Employee
from .models import ComplianceDocument


OWNER = "Owner"
EMPLOYEE = "Employee"


def get_company_employee(request, employee_identifier):
    """
    Find an employee using either:
    - Employee code, e.g. WG003
    - Database ID, e.g. 7

    Only employees belonging to the current company are returned.
    """
    if employee_identifier is None:
        return None

    identifier = str(employee_identifier).strip()

    if not identifier:
        return None

    employee_filter = Q(employee_id=identifier)

    if identifier.isdigit():
        employee_filter |= Q(pk=int(identifier))

    return Employee.objects.filter(
        company=request.company
    ).filter(employee_filter).first()


def company_documents(request):
    documents = ComplianceDocument.objects.select_related(
        "employee"
    ).filter(
        employee__company=request.company
    )

    if request.company_role == EMPLOYEE:
        documents = documents.filter(
            employee=request.employee
        )

    return documents


def document_file_url(request, document):
    if not document.document_file:
        return ""

    signature = signing.dumps(
        {
            "document_id": document.pk,
            "company_id": request.company.pk,
            "employee_id": document.employee_id,
        },
        salt="workguard-private-document",
    )

    path = reverse(
        "compliance_document_file",
        kwargs={"document_id": document.pk},
    )

    return request.build_absolute_uri(
        f"{path}?sig={signature}"
    )


def compliance_list(request):
    if request.method != "GET":
        return JsonResponse(
            {"error": "Only GET method is allowed."},
            status=405
        )

    data = []

    for doc in company_documents(request):
        data.append({
            "id": doc.id,
            "employee_id": doc.employee.employee_id,
            "employee_name": doc.employee.full_name,
            "document_type": doc.document_type,
            "document_name": doc.document_name,
            "document_file": document_file_url(request, doc),
            "issue_date": (
                doc.issue_date.isoformat()
                if doc.issue_date else ""
            ),
            "expiry_date": (
                doc.expiry_date.isoformat()
                if doc.expiry_date else ""
            ),
            "status": doc.status,
            "notes": doc.notes,
        })

    return JsonResponse({"documents": data})


@csrf_exempt
def compliance_create(request):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST method is allowed."},
            status=405
        )

    employee_id = request.POST.get("employee_id")

    if not employee_id:
        return JsonResponse(
            {"error": "Employee ID is required."},
            status=400
        )

    # Accept both database ID and employee code.
    employee = get_company_employee(
        request,
        employee_id
    )

    if employee is None:
        return JsonResponse(
            {"error": "Employee not found in this company."},
            status=404
        )

    document = ComplianceDocument(
        employee=employee,
        document_type=request.POST.get("document_type"),
        document_name=request.POST.get("document_name"),
        issue_date=request.POST.get("issue_date") or None,
        expiry_date=request.POST.get("expiry_date") or None,
        notes=request.POST.get("notes", ""),
        document_file=request.FILES.get("document_file"),
    )

    try:
        document.full_clean()
        document.save()

    except Exception as error:
        return JsonResponse(
            {"error": str(error)},
            status=400
        )

    return JsonResponse({
        "message": "Compliance document uploaded successfully.",
        "id": document.id,
        "status": document.status,
    }, status=201)


@csrf_exempt
def compliance_update(request, document_id):
    if request.method != "POST":
        return JsonResponse(
            {"error": "Only POST method is allowed."},
            status=405
        )

    document = company_documents(request).filter(
        pk=document_id
    ).first()

    if document is None:
        return JsonResponse(
            {"error": "Document not found."},
            status=404
        )

    employee_id = request.POST.get("employee_id")

    if employee_id:
        employee = get_company_employee(
            request,
            employee_id
        )

        if employee is None:
            return JsonResponse(
                {"error": "Employee not found in this company."},
                status=404
            )

        document.employee = employee

    for field in (
        "document_type",
        "document_name",
        "notes"
    ):
        if field in request.POST:
            setattr(
                document,
                field,
                request.POST.get(field)
            )

    if "issue_date" in request.POST:
        document.issue_date = (
            request.POST.get("issue_date") or None
        )

    if "expiry_date" in request.POST:
        document.expiry_date = (
            request.POST.get("expiry_date") or None
        )

    new_file = request.FILES.get("document_file")

    if new_file:
        if document.document_file:
            default_storage.delete(
                document.document_file.name
            )

        document.document_file = new_file

    try:
        document.full_clean()
        document.save()

    except Exception as error:
        return JsonResponse(
            {"error": str(error)},
            status=400
        )

    return JsonResponse({
        "message": "Document updated successfully.",
        "status": document.status,
    })


@csrf_exempt
def compliance_delete(request, document_id):
    if request.method != "DELETE":
        return JsonResponse(
            {"error": "Only DELETE method is allowed."},
            status=405
        )

    document = company_documents(request).filter(
        pk=document_id
    ).first()

    if document is None:
        return JsonResponse(
            {"error": "Document not found."},
            status=404
        )

    if document.document_file:
        default_storage.delete(
            document.document_file.name
        )

    document.delete()

    return JsonResponse({
        "message": "Document deleted successfully."
    })


def compliance_document_file(request, document_id):
    """
    Serve a short-lived signed document URL
    bound to its company and employee.
    """

    signature = request.GET.get("sig", "")

    try:
        payload = signing.loads(
            signature,
            salt="workguard-private-document",
            max_age=10 * 60,
        )

        signed_document_id = int(
            payload.get("document_id")
        )

        company_id = int(
            payload.get("company_id")
        )

        employee_id = int(
            payload.get("employee_id")
        )

        if signed_document_id != int(document_id):
            raise signing.BadSignature(
                "Document mismatch"
            )

    except (
        signing.BadSignature,
        signing.SignatureExpired,
        TypeError,
        ValueError
    ):
        raise Http404(
            "Document link is invalid or expired."
        )

    document = ComplianceDocument._base_manager.filter(
        pk=document_id,
        employee__company_id=company_id,
        employee_id=employee_id,
    ).select_related("employee").first()

    if document is None or not document.document_file:
        raise Http404("Document not found.")

    try:
        document.document_file.open("rb")

    except (FileNotFoundError, OSError):
        raise Http404(
            "Document file is unavailable."
        )

    response = FileResponse(
        document.document_file,
        content_type="application/octet-stream",
    )

    response["Content-Disposition"] = (
        f'inline; filename="{os.path.basename(document.document_file.name)}"'
    )

    response["X-Content-Type-Options"] = "nosniff"
    response["Cache-Control"] = "private, no-store"

    return response
