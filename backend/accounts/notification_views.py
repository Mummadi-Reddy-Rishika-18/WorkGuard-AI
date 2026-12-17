import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import BusinessNotification
from .permissions import has_module_permission



def visible_notifications(request):
    """Return only alerts appropriate for the authenticated company role."""
    rows = BusinessNotification.objects.filter(
        company=request.company,
        is_active=True,
    )
    if request.company_role == "Owner":
        return rows
    if (
        request.company_role == "Manager"
        and has_module_permission(request, "inventory.view")
    ):
        # Managers may see stock alerts only when the Owner granted inventory access.
        return rows.filter(category__in=("inventory", "low_stock"))
    return rows.none()


@csrf_exempt
def notifications(request):
    if request.method == "GET":
        rows = visible_notifications(request)
        return JsonResponse({"notifications": [{
            "id": row.id, "category": row.category, "severity": row.severity,
            "title": row.title, "message": row.message, "is_read": row.is_read,
            "created_at": row.created_at.isoformat(),
        } for row in rows[:200]]})
    if request.method == "POST":
        try:
            data = json.loads(request.body or "{}")
            ids = data.get("ids", [])
            if not isinstance(ids, list):
                return JsonResponse({"detail": "ids must be a list."}, status=400)
            visible_notifications(request).filter(id__in=ids).update(is_read=True)
            return JsonResponse({"message": "Notifications marked as read."})
        except (ValueError, TypeError):
            return JsonResponse({"detail": "Invalid request."}, status=400)
    return JsonResponse({"detail": "Method not allowed."}, status=405)
