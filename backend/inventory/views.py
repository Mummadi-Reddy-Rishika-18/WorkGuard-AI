import json
from datetime import datetime, timedelta
from decimal import Decimal, InvalidOperation

from django.db import IntegrityError, transaction
from django.db.models import F
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from .models import Product, StockMovement, Supplier
from accounts.permissions import audit_event


def supplier_data(supplier):
    return {
        "id": supplier.id,
        "name": supplier.name,
        "contact_person": supplier.contact_person,
        "phone": supplier.phone,
        "email": supplier.email,
        "address": supplier.address,
    }


def parse_expiry_date(value):
    """Accept ISO dates from HTML date inputs and common day-first business dates."""
    if value in (None, ""):
        return None
    if hasattr(value, "year") and hasattr(value, "month") and hasattr(value, "day"):
        return value
    raw = str(value).strip()
    for date_format in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(raw, date_format).date()
        except ValueError:
            continue
    raise ValueError("Enter a valid expiry date.")


def non_negative_amount(value):
    amount = Decimal(str(value))
    if (
        not amount.is_finite()
        or amount < 0
        or max(0, -amount.as_tuple().exponent) > 2
        or amount.adjusted() >= 10
    ):
        raise ValueError("Amounts must be non-negative and have at most 10 integer and 2 decimal digits.")
    return amount


def product_data(product, include_cost=False):
    today = timezone.localdate()
    expiry_status = "No expiry date"
    if product.expiry_date:
        if product.expiry_date < today:
            expiry_status = "Expired"
        elif product.expiry_date <= today + timedelta(days=30):
            expiry_status = "Expiring soon"
        else:
            expiry_status = "Valid"
    return {
        "id": product.id,
        "name": product.name,
        "sku": product.sku,
        "category": product.category,
        "description": product.description,
        "unit": product.unit,
        "quantity": str(product.quantity),
        "reorder_level": str(product.reorder_level),
        "cost_price": str(product.cost_price) if include_cost else None,
        "selling_price": str(product.selling_price),
        "is_low_stock": product.is_low_stock,
        "is_active": product.is_active,
        "supplier_id": product.supplier_id,
        "supplier_name": product.supplier.name if product.supplier else "",
        "expiry_date": product.expiry_date.isoformat() if product.expiry_date else "",
        "expiry_status": expiry_status,
    }


@csrf_exempt
def products(request):
    company = request.company
    if request.method == "GET":
        qs = Product.objects.filter(company=company, is_active=True).select_related("supplier")
        low_stock_count = qs.filter(quantity__lte=F("reorder_level")).count()
        return JsonResponse({
            "products": [product_data(product, include_cost=request.company_role == "Owner") for product in qs],
            "low_stock_count": low_stock_count,
            "expiry_alert_count": qs.filter(expiry_date__isnull=False, expiry_date__lte=timezone.localdate() + timedelta(days=30)).count(),
        })
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        if not isinstance(data, dict):
            return JsonResponse({"detail": "Send a valid JSON object."}, status=400)

        name = str(data.get("name") or "").strip()
        sku = str(data.get("sku") or "").strip()
        if not name or len(name) > 160 or not sku or len(sku) > 60:
            return JsonResponse({"detail": "Product name and SKU are required (maximum 160 and 60 characters)."}, status=400)

        supplier = None
        if data.get("supplier_id"):
            supplier = Supplier.objects.get(pk=data["supplier_id"], company=company)

        expiry_date = parse_expiry_date(data.get("expiry_date"))
        product = Product.objects.create(
            company=company,
            supplier=supplier,
            name=name,
            sku=sku,
            category=str(data.get("category") or "").strip(),
            description=str(data.get("description") or "").strip(),
            unit=str(data.get("unit") or "piece").strip(),
            quantity=non_negative_amount(data.get("quantity", 0)),
            reorder_level=non_negative_amount(data.get("reorder_level", 5)),
            cost_price=non_negative_amount(data.get("cost_price", 0)) if request.company_role == "Owner" else Decimal("0.00"),
            selling_price=non_negative_amount(data.get("selling_price", 0)) if request.company_role == "Owner" else Decimal("0.00"),
            expiry_date=expiry_date,
        )
        audit_event(request, "INVENTORY_PRODUCT_CREATED", "Product", product.pk, {"sku": product.sku, "name": product.name})
        if request.company_role == "Owner":
            audit_event(request, "INVENTORY_PRICE_SET", "Product", product.pk, {"cost_price": str(product.cost_price), "selling_price": str(product.selling_price)})
        return JsonResponse(product_data(product, include_cost=request.company_role == "Owner"), status=201)
    except Supplier.DoesNotExist:
        return JsonResponse({"detail": "Supplier not found in this business."}, status=400)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Provide a product name, SKU and valid non-negative stock, prices and expiry date (maximum two decimal places)."}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "A product with this SKU already exists."}, status=409)


@csrf_exempt
def stock_movement(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        with transaction.atomic():
            product = Product.objects.select_for_update(of=("self",)).select_related("supplier").get(
                pk=data["product_id"], company=request.company, is_active=True
            )
            qty = Decimal(str(data["quantity"]))
            if qty <= 0:
                raise ValueError
            kind = data["movement_type"]
            if kind == StockMovement.IN:
                product.quantity += qty
            elif kind == StockMovement.OUT:
                if product.quantity < qty:
                    return JsonResponse({"detail": "Insufficient stock."}, status=409)
                product.quantity -= qty
            elif kind == StockMovement.ADJUSTMENT:
                product.quantity = qty
            else:
                raise ValueError
            product.save(update_fields=["quantity", "updated_at"])
            StockMovement.objects.create(
                company=request.company,
                product=product,
                movement_type=kind,
                quantity=qty,
                reference=data.get("reference", ""),
                notes=data.get("notes", ""),
            )
        audit_event(request, "STOCK_MOVEMENT_RECORDED", "Product", product.pk, {"movement_type": kind, "quantity": str(qty), "new_quantity": str(product.quantity), "reference": data.get("reference", "")})
        return JsonResponse(product_data(product, include_cost=request.company_role == "Owner"))
    except Product.DoesNotExist:
        return JsonResponse({"detail": "Product not found."}, status=404)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Invalid stock movement details."}, status=400)


@csrf_exempt
def suppliers(request):
    if request.method == "GET":
        rows = Supplier.objects.filter(company=request.company)
        return JsonResponse({"suppliers": [supplier_data(item) for item in rows]})
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        name = str(data.get("name", "")).strip()
        if not name:
            return JsonResponse({"detail": "Supplier name is required."}, status=400)
        item = Supplier.objects.create(
            company=request.company,
            name=name,
            contact_person=str(data.get("contact_person", "")).strip(),
            phone=str(data.get("phone", "")).strip(),
            email=str(data.get("email", "")).strip(),
            address=str(data.get("address", "")).strip(),
        )
        audit_event(request, "INVENTORY_SUPPLIER_CREATED", "Supplier", item.pk, {"name": item.name})
        return JsonResponse(supplier_data(item), status=201)
    except IntegrityError:
        return JsonResponse({"detail": "A supplier with this name already exists."}, status=409)
    except (json.JSONDecodeError, TypeError):
        return JsonResponse({"detail": "Invalid supplier details."}, status=400)


@csrf_exempt
def update_product(request, product_id):
    """Update a product without allowing delegated users to change prices."""
    if request.method != "PUT":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        with transaction.atomic():
            product = Product.objects.select_for_update(of=("self",)).select_related("supplier").get(
                pk=product_id, company=request.company
            )
            price_fields = {"cost_price", "selling_price"}
            if request.company_role != "Owner" and price_fields.intersection(data):
                return JsonResponse({"detail": "Only the Owner can change product prices."}, status=403)
            old_prices = {
                "cost_price": str(product.cost_price),
                "selling_price": str(product.selling_price),
            }
            if "supplier_id" in data:
                supplier_id = data.get("supplier_id")
                product.supplier = (
                    Supplier.objects.get(pk=supplier_id, company=request.company)
                    if supplier_id else None
                )
            for field in ("name", "sku", "category", "description", "unit"):
                if field in data:
                    value = str(data[field]).strip()
                    if field in ("name", "sku") and not value:
                        raise ValueError
                    setattr(product, field, value)
            for field in ("quantity", "reorder_level"):
                if field in data:
                    value = Decimal(str(data[field]))
                    if not value.is_finite() or value < 0:
                        raise ValueError
                    setattr(product, field, value)
            if request.company_role == "Owner":
                for field in price_fields:
                    if field in data:
                        value = Decimal(str(data[field]))
                        if not value.is_finite() or value < 0:
                            raise ValueError
                        setattr(product, field, value)
            if "expiry_date" in data:
                product.expiry_date = parse_expiry_date(data.get("expiry_date"))
            if "is_active" in data:
                if request.company_role != "Owner":
                    return JsonResponse({"detail": "Only the Owner can archive or reactivate products."}, status=403)
                product.is_active = bool(data["is_active"])
            product.save()
        audit_event(request, "INVENTORY_PRODUCT_UPDATED", "Product", product.pk, {
            "sku": product.sku,
            "changed_fields": sorted(data.keys()),
        })
        new_prices = {
            "cost_price": str(product.cost_price),
            "selling_price": str(product.selling_price),
        }
        if old_prices != new_prices:
            audit_event(request, "INVENTORY_PRICE_SET", "Product", product.pk, {
                "before": old_prices, "after": new_prices,
            })
        return JsonResponse(product_data(product, include_cost=request.company_role == "Owner"))
    except Product.DoesNotExist:
        return JsonResponse({"detail": "Product not found."}, status=404)
    except Supplier.DoesNotExist:
        return JsonResponse({"detail": "Supplier not found in this business."}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "A product with this SKU already exists."}, status=409)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Invalid product details."}, status=400)
