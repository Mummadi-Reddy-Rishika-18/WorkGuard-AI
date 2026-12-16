import json
from datetime import datetime
from decimal import Decimal, InvalidOperation

from django.db import transaction
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt
from django.views.decorators.http import require_http_methods

from accounts.models import CompanyMembership
from inventory.models import Product
from .models import Sale


def _context(request):
    company = getattr(request, "company", None)
    if company is None:
        return None, JsonResponse({"detail": "Company workspace not found."}, status=403)
    if "sales" not in (company.enabled_modules or []):
        return None, JsonResponse({"detail": "Sales is not enabled for this workspace. Ask your Admin to enable it in Workspace Settings."}, status=403)
    if getattr(request, "company_role", None) not in (CompanyMembership.ROLE_ADMIN, CompanyMembership.ROLE_HR):
        return None, JsonResponse({"detail": "Only Admin and HR Manager accounts can access sales management."}, status=403)
    return company, None


def _payload(request):
    try:
        value = json.loads(request.body or b"{}")
        return value if isinstance(value, dict) else None
    except (json.JSONDecodeError, UnicodeDecodeError):
        return None


def _serialize(sale):
    return {"id": sale.pk, "product": sale.product_id, "product_name": sale.product_name, "sku": sale.sku,
            "quantity": sale.quantity, "unit_price": str(sale.unit_price), "total_amount": str(sale.total_amount),
            "customer_name": sale.customer_name, "notes": sale.notes, "sale_date": sale.sale_date.isoformat(),
            "created_at": sale.created_at.isoformat()}


@csrf_exempt
@require_http_methods(["GET", "POST"])
def sale_list(request):
    company, error = _context(request)
    if error:
        return error
    if request.method == "GET":
        records = list(Sale.objects.filter(company=company).select_related("product"))
        revenue = sum((item.total_amount for item in records), Decimal("0.00"))
        return JsonResponse({"sales": [_serialize(item) for item in records], "total": len(records), "total_revenue": str(revenue)})
    data = _payload(request)
    if data is None:
        return JsonResponse({"detail": "Send a valid JSON object."}, status=400)
    try:
        product_id = int(data.get("product_id"))
        raw_quantity = Decimal(str(data.get("quantity")))
        if not raw_quantity.is_finite() or raw_quantity != raw_quantity.to_integral_value():
            raise ValueError("Quantity must be a whole number.")
        quantity = int(raw_quantity)
        unit_price = Decimal(str(data.get("unit_price", "")))
        sale_date = datetime.strptime(str(data.get("sale_date") or timezone.localdate().isoformat()), "%Y-%m-%d").date()
    except (TypeError, ValueError, InvalidOperation):
        return JsonResponse({"detail": "Choose a product and enter valid quantity, price and date."}, status=400)
    if quantity <= 0 or unit_price < 0 or not unit_price.is_finite():
        return JsonResponse({"detail": "Quantity must be positive and price cannot be negative."}, status=400)
    with transaction.atomic():
        product = Product.objects.select_for_update().filter(company=company, pk=product_id).first()
        if product is None:
            return JsonResponse({"detail": "Product not found in this workspace's inventory."}, status=404)
        if product.quantity < quantity:
            return JsonResponse({"detail": f"Insufficient stock. Available quantity: {product.quantity}."}, status=400)
        total = (unit_price * quantity).quantize(Decimal("0.01"))
        sale = Sale.objects.create(company=company, product=product, product_name=product.name, sku=product.sku,
            quantity=quantity, unit_price=unit_price, total_amount=total,
            customer_name=str(data.get("customer_name", "")).strip()[:150], notes=str(data.get("notes", "")).strip(),
            sale_date=sale_date, created_by=request.user)
        product.quantity -= quantity
        product.save(update_fields=["quantity", "updated_at"])
    return JsonResponse({"message": "Sale recorded and inventory stock updated.", "sale": _serialize(sale), "remaining_stock": product.quantity}, status=201)
