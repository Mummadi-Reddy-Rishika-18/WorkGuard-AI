import json
from decimal import Decimal, InvalidOperation
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from django.db import transaction, IntegrityError
from inventory.models import Product, StockMovement
from .models import Sale, SaleItem

def sale_data(s):
    return {"id": s.id, "invoice_number": s.invoice_number, "customer_name": s.customer_name, "subtotal": str(s.subtotal), "discount": str(s.discount), "tax": str(s.tax), "total": str(s.total), "payment_status": s.payment_status, "created_at": s.created_at.isoformat(), "items": [{"product_id": i.product_id, "product_name": i.product_name, "quantity": str(i.quantity), "unit_price": str(i.unit_price), "line_total": str(i.line_total)} for i in s.items.all()]}

@csrf_exempt
def sales(request):
    if request.method == "GET":
        qs = Sale.objects.filter(company=request.company).prefetch_related("items")
        return JsonResponse({"sales": [sale_data(s) for s in qs]})
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    try:
        data = json.loads(request.body or "{}")
        lines = data.get("items", [])
        if not lines:
            return JsonResponse({"detail": "Add at least one product to the sale."}, status=400)
        with transaction.atomic():
            subtotal = Decimal("0.00")
            prepared = []
            for line in lines:
                product = Product.objects.select_for_update().get(pk=line["product_id"], company=request.company, is_active=True)
                qty = Decimal(str(line["quantity"]))
                if qty <= 0 or product.quantity < qty:
                    return JsonResponse({"detail": f"Insufficient stock for {product.name}."}, status=409)
                price = Decimal(str(line.get("unit_price", product.selling_price)))
                if price < 0:
                    raise ValueError
                amount = qty * price
                subtotal += amount
                prepared.append((product, qty, price, amount))
            discount = Decimal(str(data.get("discount", 0)))
            tax = Decimal(str(data.get("tax", 0)))
            if discount < 0 or tax < 0 or discount > subtotal:
                raise ValueError
            total = subtotal - discount + tax
            sale = Sale.objects.create(company=request.company, invoice_number=(data.get("invoice_number") or f"INV-{request.company_id}-{Sale.objects.filter(company=request.company).count()+1:06d}"), customer_name=data.get("customer_name", ""), subtotal=subtotal, discount=discount, tax=tax, total=total, payment_status=data.get("payment_status", "Paid"))
            for product, qty, price, amount in prepared:
                product.quantity -= qty
                product.save(update_fields=["quantity", "updated_at"])
                SaleItem.objects.create(sale=sale, product=product, product_name=product.name, quantity=qty, unit_price=price, line_total=amount)
                StockMovement.objects.create(company=request.company, product=product, movement_type=StockMovement.OUT, quantity=qty, reference=sale.invoice_number, notes="Sale stock deduction")
        return JsonResponse(sale_data(sale), status=201)
    except Product.DoesNotExist:
        return JsonResponse({"detail": "One or more products were not found for this business."}, status=404)
    except IntegrityError:
        return JsonResponse({"detail": "Invoice number already exists."}, status=409)
    except (KeyError, ValueError, InvalidOperation, TypeError):
        return JsonResponse({"detail": "Invalid sale details. Check quantities, prices, discount and tax."}, status=400)
