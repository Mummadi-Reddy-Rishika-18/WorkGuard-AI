
import json
import os
import secrets
import tempfile

from pathlib import Path

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt


@csrf_exempt
def import_local_data(request):

    if request.method != "POST":
        return JsonResponse(
            {"error": "POST method required."},
            status=405
        )

    expected_secret = os.environ.get(
        "WORKGUARD_IMPORT_SECRET", ""
    )

    supplied_secret = request.headers.get(
        "X-WorkGuard-Import-Key", ""
    )

    if not expected_secret or not secrets.compare_digest(
        expected_secret, supplied_secret
    ):
        return JsonResponse(
            {"error": "Unauthorized."},
            status=403
        )

    if len(request.body) > 20 * 1024 * 1024:
        return JsonResponse(
            {"error": "Transfer file is too large."},
            status=413
        )

    try:
        fixture = json.loads(
            request.body.decode("utf-8")
        )
    except (UnicodeDecodeError, json.JSONDecodeError):
        return JsonResponse(
            {"error": "Invalid JSON file."},
            status=400
        )

    if not isinstance(fixture, list) or not fixture:
        return JsonResponse(
            {"error": "Empty or invalid transfer file."},
            status=400
        )

    allowed_apps = {
        "auth",
        "accounts",
        "employees",
        "attendance",
        "payroll",
        "compliance",
        "leave_management",
        "reports",
        "core",
    }

    for item in fixture:
        if not isinstance(item, dict):
            return JsonResponse(
                {"error": "Invalid fixture record."},
                status=400
            )

        model_label = item.get("model", "")

        if "." not in model_label:
            return JsonResponse(
                {"error": "Invalid model in fixture."},
                status=400
            )

        app_label, model_name = model_label.split(".", 1)

        if app_label not in allowed_apps:
            return JsonResponse(
                {"error": "Unexpected application in fixture."},
                status=400
            )

        if (
            app_label == "auth"
            and model_name.lower() != "user"
        ):
            return JsonResponse(
                {"error": "Unexpected authentication model."},
                status=400
            )

    User = get_user_model()
    Company = apps.get_model("accounts", "Company")
    Employee = apps.get_model("employees", "Employee")

    # Protect existing Render database records.
    if (
        User.objects.using("default").exists()
        or Company.objects.using("default").exists()
        or Employee.objects.using("default").exists()
    ):
        return JsonResponse(
            {
                "error": (
                    "Cloud database already contains account "
                    "or workforce records. Import cancelled "
                    "to protect existing data."
                )
            },
            status=409
        )

    try:
        with tempfile.TemporaryDirectory() as temp_dir:

            fixture_path = Path(temp_dir) / "transfer.json"

            fixture_path.write_text(
                json.dumps(fixture),
                encoding="utf-8"
            )

            with transaction.atomic(using="default"):

                call_command(
                    "loaddata",
                    str(fixture_path),
                    database="default",
                    verbosity=0
                )

        return JsonResponse({
            "success": True,
            "message": "Local account data imported successfully.",
            "users_imported": User.objects.count(),
            "companies_imported": Company.objects.count(),
            "employees_imported": Employee.objects.count(),
        })

    except Exception:
        return JsonResponse(
            {
                "error": (
                    "Import failed. Check Render logs. "
                    "The database transaction was rolled back."
                )
            },
            status=400
        )
