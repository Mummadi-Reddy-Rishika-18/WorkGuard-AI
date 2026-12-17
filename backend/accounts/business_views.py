
import json
import re

from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt

from .models import Company, CompanyMembership


AVAILABLE_MODULES = {
    "workforce": "Workforce Management",
    "inventory": "Inventory",
    "sales": "Sales & Billing",
}


def normalize_business_type(value):
    business_type = str(value or "").strip().lower()

    if business_type == "general":
        business_type = "other"

    valid_business_types = {
        value for value, label in Company.BUSINESS_TYPES
    }

    if business_type not in valid_business_types:
        raise ValueError(
            f"Invalid business type: {business_type}. "
            f"Allowed values: "
            f"{', '.join(sorted(valid_business_types))}"
        )

    return business_type


def company_data(company):
    business_type = company.business_type or "other"

    if business_type == "general":
        business_type = "other"

    return {
        "id": company.id,
        "name": company.name,
        "business_type": business_type,
        "address": company.address or "",
        "phone": company.phone or "",
        "email": company.email or "",
        "gstin": company.gstin or "",
        "enabled_modules": (
            company.enabled_modules or ["workforce"]
        ),
    }


@csrf_exempt
def business_settings(request):
    company = request.company

    # GET: Return business settings
    if request.method == "GET":
        return JsonResponse({
            "company": company_data(company),
            "business_types": [
                {
                    "value": value,
                    "label": label,
                }
                for value, label in Company.BUSINESS_TYPES
            ],
            "available_modules": [
                {
                    "key": key,
                    "label": label,
                }
                for key, label in AVAILABLE_MODULES.items()
            ],
        })

    # Only GET and PATCH are supported
    if request.method != "PATCH":
        return JsonResponse(
            {"detail": "Method not allowed."},
            status=405,
        )

    # Only Admin can update settings
    if request.company_role != CompanyMembership.ROLE_ADMIN:
        return JsonResponse(
            {
                "detail": (
                    "Only the business owner or Admin "
                    "can change business settings."
                )
            },
            status=403,
        )

    try:
        data = json.loads(request.body or "{}")

        if not isinstance(data, dict):
            raise ValueError("Invalid request data.")

        update_fields = []

        # Update business name
        if "name" in data:
            name = str(data["name"]).strip()

            if not name or len(name) > 150:
                raise ValueError("Invalid company name.")

            company.name = name
            update_fields.append("name")

        # Update business type
        if "business_type" in data:
            company.business_type = normalize_business_type(
                data["business_type"]
            )
            update_fields.append("business_type")

        # Update business address
        if "address" in data:
            address = str(data["address"] or "").strip()

            if len(address) > 10000:
                raise ValueError("Business address is too long.")

            company.address = address
            update_fields.append("address")

        # Update phone number
        if "phone" in data:
            phone = str(data["phone"] or "").strip()

            if len(phone) > 20:
                raise ValueError("Phone number must not exceed 20 characters.")

            if phone and not re.fullmatch(r"[+0-9()\- ]{7,20}", phone):
                raise ValueError("Enter a valid phone number.")

            company.phone = phone
            update_fields.append("phone")

        # Update business email
        if "email" in data:
            email = str(data["email"] or "").strip()

            if len(email) > 254:
                raise ValueError("Business email is too long.")

            if email:
                from django.core.validators import validate_email
                from django.core.exceptions import ValidationError

                try:
                    validate_email(email)
                except ValidationError:
                    raise ValueError("Enter a valid business email.")

            company.email = email
            update_fields.append("email")

        # Update GSTIN (optional)
        if "gstin" in data:
            gstin = str(data["gstin"] or "").strip().upper()

            if gstin and not re.fullmatch(
                r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]",
                gstin
            ):
                raise ValueError("Enter a valid 15-character GSTIN.")

            company.gstin = gstin
            update_fields.append("gstin")

        # Update enabled modules
        if "enabled_modules" in data:
            modules = data["enabled_modules"]

            if not isinstance(modules, list):
                raise ValueError("Modules must be a list.")

            if any(
                not isinstance(module, str)
                or module not in AVAILABLE_MODULES
                for module in modules
            ):
                raise ValueError("Invalid modules selected.")

            selected_modules = set(modules)

            # Workforce is always enabled
            selected_modules.add("workforce")

            # Sales requires Inventory
            if "sales" in selected_modules:
                selected_modules.add("inventory")

            company.enabled_modules = sorted(selected_modules)
            update_fields.append("enabled_modules")

        # Save only updated fields
        if update_fields:
            company.save(update_fields=list(set(update_fields)))

        return JsonResponse({
            "message": "Business settings saved successfully.",
            "company": company_data(company),
        })

    except json.JSONDecodeError:
        return JsonResponse(
            {"detail": "Invalid JSON request."},
            status=400,
        )

    except (ValueError, TypeError, KeyError) as error:
        return JsonResponse(
            {"detail": str(error)},
            status=400,
        )

    except Exception:
        return JsonResponse(
            {"detail": "Unable to save business settings."},
            status=500,
        )
