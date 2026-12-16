import json
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from accounts.models import CompanyMembership
from .models import Product


def _company(request):
    company = getattr(request, "company", None)
    if company is None:
        return None, JsonResponse({"detail": "Company workspace not found."}, status=403)
    if "inventory" not in (company.enabled_modules or []):
        return None, JsonResponse({"detail": "Inventory is not enabled for this workspace. Ask your Admin to enable it in Workspace Settings."}, status=403)
    return company, None


def _manager(request):
    return getattr(request, "company_role", None) in (CompanyMembership.ROLE_ADMIN, CompanyMembership.ROLE_HR)


def _payload(request):
    try:
        value = json.loads(request.body or b"{}")
        return value if isinstance(value, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _serialize(product):
    return {
        "id": product.pk, "name": product.name, "sku": product.sku,
        "description": product.description, "quantity": product.quantity,
        "unit_price": str(product.unit_price), "reorder_level": product.reorder_level,
        "low_stock": product.quantity <= product.reorder_level,
        "created_at": product.created_at.isoformat(), "updated_at": product.updated_at.isoformat(),
    }


def _values(data, existing=None):
    name = str(data.get("name", existing.name if existing else "")).strip()
    sku = str(data.get("sku", existing.sku if existing else "")).strip()
    description = str(data.get("description", existing.description if existing else "")).strip()
    try:
        raw_quantity = Decimal(str(data.get("quantity", existing.quantity if existing else 0)))
        raw_reorder = Decimal(str(data.get("reorder_level", existing.reorder_level if existing else 5)))
        if not raw_quantity.is_finite() or raw_quantity != raw_quantity.to_integral_value():
            raise ValueError("Quantity must be a whole number.")
        if not raw_reorder.is_finite() or raw_reorder != raw_reorder.to_integral_value():
            raise ValueError("Reorder level must be a whole number.")
        quantity = int(raw_quantity)
        reorder = int(raw_reorder)
        price = Decimal(str(data.get("unit_price", existing.unit_price if existing else "0")))
    except (TypeError, ValueError, InvalidOperation):
        raise ValueError("Quantity, reorder level and unit price must be valid numbers.")
    if not name or len(name) > 150 or not sku or len(sku) > 60:
        raise ValueError("Product name and SKU are required (maximum 150 and 60 characters).")
    if quantity < 0 or reorder < 0 or price < 0 or not price.is_finite():
        raise ValueError("Quantity, reorder level and price cannot be negative.")
    return {"name": name, "sku": sku, "description": description, "quantity": quantity, "unit_price": price, "reorder_level": reorder}


@csrf_exempt
@require_http_methods(["GET", "POST"])
def product_list(request):
    company, error = _company(request)
    if error:
        return error
    if request.method == "GET":
        products = Product.objects.filter(company=company)
        return JsonResponse({"products": [_serialize(p) for p in products], "total": products.count()})
    if not _manager(request):
        return JsonResponse({"detail": "Only Admin and HR Manager accounts can manage inventory."}, status=403)
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        product = Product.objects.create(company=company, **_values(data))
    except ValueError as exc:
        return JsonResponse({"detail": str(exc)}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "A product with this SKU already exists."}, status=400)
    return JsonResponse({"message": "Product created successfully.", "product": _serialize(product)}, status=201)


@csrf_exempt
@require_http_methods(["PUT", "DELETE"])
def product_detail(request, product_id):
    company, error = _company(request)
    if error:
        return error
    if not _manager(request):
        return JsonResponse({"detail": "Only Admin and HR Manager accounts can manage inventory."}, status=403)
    product = Product.objects.filter(company=company, pk=product_id).first()
    if product is None:
        return JsonResponse({"detail": "Product not found."}, status=404)
    if request.method == "DELETE":
        if product.sales_records.exists():
            return JsonResponse({"detail": "This product has sales history and cannot be deleted. Keep it for audit records."}, status=409)
        product.delete()
        return JsonResponse({"message": "Product deleted successfully."})
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        values = _values(data, product)
        for key, value in values.items():
            setattr(product, key, value)
        product.save()
    except ValueError as exc:
        return JsonResponse({"detail": str(exc)}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "A product with this SKU already exists."}, status=400)
    return JsonResponse({"message": "Product updated successfully.", "product": _serialize(product)})


@csrf_exempt
@require_http_methods(["POST"])
def adjust_stock(request, product_id):
    company, error = _company(request)
    if error:
        return error
    if not _manager(request):
        return JsonResponse({"detail": "Only Admin and HR Manager accounts can adjust stock."}, status=403)
    product = Product.objects.filter(company=company, pk=product_id).first()
    if product is None:
        return JsonResponse({"detail": "Product not found."}, status=404)
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        raw_change = Decimal(str(data.get("change")))
        if not raw_change.is_finite() or raw_change != raw_change.to_integral_value():
            raise ValueError
        change = int(raw_change)
    except (TypeError, ValueError, InvalidOperation):
        return JsonResponse({"detail": "Stock change must be a whole number."}, status=400)
    with transaction.atomic():
        product = Product.objects.select_for_update().filter(company=company, pk=product_id).first()
        if product is None:
            return JsonResponse({"detail": "Product not found."}, status=404)
        if product.quantity + change < 0:
            return JsonResponse({"detail": "Stock cannot become negative."}, status=400)
        product.quantity += change
        product.save(update_fields=["quantity", "updated_at"])
    return JsonResponse({"message": "Stock updated successfully.", "product": _serialize(product)})
