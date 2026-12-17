
import json

from django.core import signing
from django.http import JsonResponse, FileResponse, Http404
from django.urls import reverse
from django.views.decorators.csrf import csrf_exempt
from django.core.files.storage import default_storage

from employees.models import Employee
from .models import ComplianceDocument


def compliance_list(request):
    documents = ComplianceDocument.objects.select_related('employee').all()
    if request.company_role == 'Employee':
        documents = documents.filter(employee=request.employee)

    data = []

    for doc in documents:
        data.append({
            'id': doc.id,
            'employee_id': doc.employee.employee_id,
            'employee_name': doc.employee.full_name,
            'document_type': doc.document_type,
            'document_name': doc.document_name,
            'document_file': (
                request.build_absolute_uri(
                    reverse('compliance_document_file', kwargs={'document_id': doc.id})
                    + '?sig='
                    + signing.dumps(
                        {'document_id': doc.id, 'company_id': request.company.id},
                        salt='workguard-private-document',
                    )
                ) if doc.document_file else ''
            ),
            'issue_date': doc.issue_date.isoformat() if doc.issue_date else '',
            'expiry_date': doc.expiry_date.isoformat() if doc.expiry_date else '',
            'status': doc.status,
            'notes': doc.notes,
        })

    return JsonResponse({'documents': data})


@csrf_exempt
def compliance_create(request):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method is allowed'}, status=405)

    try:
        employee = Employee.objects.get(
            employee_id=request.POST.get('employee_id')
        )

        document = ComplianceDocument(
            employee=employee,
            document_type=request.POST.get('document_type'),
            document_name=request.POST.get('document_name'),
            issue_date=request.POST.get('issue_date') or None,
            expiry_date=request.POST.get('expiry_date') or None,
            notes=request.POST.get('notes', ''),
            document_file=request.FILES.get('document_file')
        )

        document.save()

        return JsonResponse({
            'message': 'Compliance document uploaded successfully',
            'id': document.id,
            'status': document.status
        }, status=201)

    except Employee.DoesNotExist:
        return JsonResponse({'error': 'Employee not found'}, status=404)

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)


@csrf_exempt
def compliance_update(request, document_id):
    if request.method != 'POST':
        return JsonResponse({'error': 'Only POST method is allowed'}, status=405)

    try:
        document = ComplianceDocument.objects.get(id=document_id)

        employee_id = request.POST.get('employee_id')
        if employee_id:
            document.employee = Employee.objects.get(employee_id=employee_id)

        if 'document_type' in request.POST:
            document.document_type = request.POST.get('document_type')

        if 'document_name' in request.POST:
            document.document_name = request.POST.get('document_name')

        if 'issue_date' in request.POST:
            document.issue_date = request.POST.get('issue_date') or None

        if 'expiry_date' in request.POST:
            document.expiry_date = request.POST.get('expiry_date') or None

        if 'notes' in request.POST:
            document.notes = request.POST.get('notes')

        new_file = request.FILES.get('document_file')

        if new_file:
            if document.document_file:
                default_storage.delete(document.document_file.name)

            document.document_file = new_file

        document.save()

        return JsonResponse({
            'message': 'Document updated successfully',
            'status': document.status
        })

    except ComplianceDocument.DoesNotExist:
        return JsonResponse({'error': 'Document not found'}, status=404)

    except Employee.DoesNotExist:
        return JsonResponse({'error': 'Employee not found'}, status=404)

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)


@csrf_exempt
def compliance_delete(request, document_id):
    if request.method != 'DELETE':
        return JsonResponse({'error': 'Only DELETE method is allowed'}, status=405)

    try:
        document = ComplianceDocument.objects.get(id=document_id)

        if document.document_file:
            default_storage.delete(document.document_file.name)

        document.delete()

        return JsonResponse({
            'message': 'Document deleted successfully'
        })

    except ComplianceDocument.DoesNotExist:
        return JsonResponse({'error': 'Document not found'}, status=404)

    except Exception as error:
        return JsonResponse({'error': str(error)}, status=400)



def compliance_document_file(request, document_id):
    """
    Serve a compliance file only through a signed, short-lived URL.
    The signature binds the document to the company that requested the link.
    """
    signature = request.GET.get("sig", "")
    try:
        payload = signing.loads(
            signature,
            salt="workguard-private-document",
            max_age=10 * 60,
        )
        if int(payload.get("document_id")) != int(document_id):
            raise signing.BadSignature("Document mismatch")
        company_id = int(payload.get("company_id"))
    except (signing.BadSignature, signing.SignatureExpired, TypeError, ValueError):
        raise Http404("Document link is invalid or expired.")

    document = ComplianceDocument._base_manager.filter(
        pk=document_id,
        employee__company_id=company_id,
    ).select_related("employee").first()

    if document is None or not document.document_file:
        raise Http404("Document not found.")

    try:
        document.document_file.open("rb")
    except (FileNotFoundError, OSError):
        raise Http404("Document file is unavailable.")

    response = FileResponse(
        document.document_file,
        content_type="application/octet-stream",
    )
    response["Content-Disposition"] = (
        f'inline; filename="{document.document_file.name.split("/")[-1]}"'
    )
    response["X-Content-Type-Options"] = "nosniff"
    return response
