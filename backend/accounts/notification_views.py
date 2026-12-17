import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from .models import BusinessNotification


@csrf_exempt
def notifications(request):
    if request.method == "GET":
        rows = BusinessNotification.objects.filter(company=request.company, is_active=True)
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
            BusinessNotification.objects.filter(company=request.company, id__in=ids).update(is_read=True)
            return JsonResponse({"message": "Notifications marked as read."})
        except (ValueError, TypeError):
            return JsonResponse({"detail": "Invalid request."}, status=400)
    return JsonResponse({"detail": "Method not allowed."}, status=405)
