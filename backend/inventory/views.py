import json
from decimal import Decimal, InvalidOperation
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import IntegrityError, transaction
from .models import Product, StockMovement


def product_data(p):
    return {"id": p.id, "name": p.name, "sku": p.sku, "category": p.category, "description": p.description, "unit": p.unit, "quantity": str(p.quantity), "reorder_level": str(p.reorder_level), "cost_price": str(p.cost_price), "selling_price": str(p.selling_price), "is_low_stock": p.is_low_stock, "is_active": p.is_active}

@csrf_exempt
def products(request):
    company = request.company
    if request.method == "GET":
        qs = Product.objects.filter(company=company, is_active=True)
        return JsonResponse({"products": [product_data(p) for p in qs], "low_stock_count": qs.filter(quantity__lte=models_f("reorder_level")).count()})
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        p = Product.objects.create(company=company, name=data["name"].strip(), sku=data["sku"].strip(), category=data.get("category", ""), description=data.get("description", ""), unit=data.get("unit", "piece"), quantity=Decimal(str(data.get("quantity", 0))), reorder_level=Decimal(str(data.get("reorder_level", 5))), cost_price=Decimal(str(data.get("cost_price", 0))), selling_price=Decimal(str(data.get("selling_price", 0))))
        return JsonResponse(product_data(p), status=201)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Provide a product name, SKU and valid numeric stock/prices."}, status=400)
    except IntegrityError:
        return JsonResponse({"detail": "A product with this SKU already exists."}, status=409)

from django.db.models import F as models_f

@csrf_exempt
def stock_movement(request):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        with transaction.atomic():
            product = Product.objects.select_for_update().get(pk=data["product_id"], company=request.company, is_active=True)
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
            StockMovement.objects.create(company=request.company, product=product, movement_type=kind, quantity=qty, reference=data.get("reference", ""), notes=data.get("notes", ""))
        return JsonResponse(product_data(product))
    except Product.DoesNotExist:
        return JsonResponse({"detail": "Product not found."}, status=404)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Invalid stock movement details."}, status=400)
