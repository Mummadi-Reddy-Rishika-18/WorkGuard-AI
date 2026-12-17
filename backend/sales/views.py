
import json
import os
from io import BytesIO
from decimal import Decimal, InvalidOperation

from django.db import transaction, IntegrityError
from django.db.models import Sum
from django.http import JsonResponse, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils.html import escape
from django.views.decorators.csrf import csrf_exempt

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER, TA_RIGHT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable,
)

from inventory.models import Product, StockMovement
from accounts.permissions import has_module_permission, audit_event
from .models import Sale, SaleItem


def sale_data(s):
    return {
        "id": s.id,
        "invoice_number": s.invoice_number,
        "customer_name": s.customer_name,
        "subtotal": str(s.subtotal),
        "discount": str(s.discount),
        "tax": str(s.tax),
        "total": str(s.total),
        "payment_status": s.payment_status,
        "created_at": s.created_at.isoformat(),
        "items": [
            {
                "product_id": i.product_id,
                "product_name": i.product_name,
                "quantity": str(i.quantity),
                "unit_price": str(i.unit_price),
                "line_total": str(i.line_total),
            }
            for i in s.items.all()
        ],
    }


def register_invoice_fonts():
    """
    Register a Unicode font so the PDF can display the ₹ symbol.
    Windows users normally have Arial installed.
    """
    font_candidates = [
        (
            "C:/Windows/Fonts/arial.ttf",
            "InvoiceFont",
        ),
        (
            "C:/Windows/Fonts/ARIAL.TTF",
            "InvoiceFont",
        ),
    ]

    for font_path, font_name in font_candidates:
        if os.path.exists(font_path):
            try:
                if font_name not in pdfmetrics.getRegisteredFontNames():
                    pdfmetrics.registerFont(
                        TTFont(font_name, font_path)
                    )
                return font_name
            except Exception:
                pass

    return "Helvetica"


def get_company_detail(company, *field_names):
    """
    Safely retrieve optional company contact fields.
    """
    for field_name in field_names:
        value = getattr(company, field_name, None)

        if value:
            return str(value).strip()

    return ""


def format_money(value, font_available=True):
    amount = Decimal(str(value or 0))

    formatted = f"{amount:,.2f}"

    if font_available:
        return f"₹{formatted}"

    return f"Rs. {formatted}"


def sale_invoice_pdf(request, sale_id):
    sale = get_object_or_404(
        Sale.objects.prefetch_related("items"),
        pk=sale_id,
        company=request.company,
    )

    company = request.company

    company_name = (
        get_company_detail(company, "name")
        or "My Business"
    )

    company_address = get_company_detail(
        company,
        "address",
        "business_address",
    )

    company_phone = get_company_detail(
        company,
        "phone",
        "phone_number",
        "contact_number",
    )

    company_email = get_company_detail(
        company,
        "email",
        "business_email",
    )

    company_website = get_company_detail(
        company,
        "website",
    )

    company_gstin = get_company_detail(
        company,
        "gstin",
        "gst_number",
    )

    buffer = BytesIO()

    font_name = register_invoice_fonts()
    rupee_available = font_name != "Helvetica"

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"Invoice {sale.invoice_number}",
        author=company_name,
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="BusinessTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=26,
            textColor=colors.HexColor("#173B72"),
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="InvoiceTitle",
            parent=styles["Heading1"],
            fontName="Helvetica-Bold",
            fontSize=19,
            alignment=TA_RIGHT,
            textColor=colors.HexColor("#173B72"),
        )
    )

    styles.add(
        ParagraphStyle(
            name="SmallDetails",
            parent=styles["Normal"],
            fontName=font_name,
            fontSize=9,
            leading=14,
            textColor=colors.HexColor("#555555"),
        )
    )

    styles.add(
        ParagraphStyle(
            name="SectionHeading",
            parent=styles["Normal"],
            fontName="Helvetica-Bold",
            fontSize=10,
            textColor=colors.HexColor("#173B72"),
            spaceAfter=5,
        )
    )

    styles.add(
        ParagraphStyle(
            name="TotalText",
            parent=styles["Normal"],
            fontName=font_name,
            fontSize=12,
            leading=16,
            textColor=colors.white,
        )
    )

    styles.add(
        ParagraphStyle(
            name="FooterText",
            parent=styles["Normal"],
            fontName="Helvetica",
            fontSize=9,
            alignment=TA_CENTER,
            textColor=colors.HexColor("#666666"),
        )
    )

    story = []

    # Business header
    business_details = [
        Paragraph(
            escape(company_name),
            styles["BusinessTitle"],
        )
    ]

    if company_address:
        business_details.append(
            Paragraph(
                escape(company_address),
                styles["SmallDetails"],
            )
        )

    contact_parts = []

    if company_phone:
        contact_parts.append(
            f"Phone: {escape(company_phone)}"
        )

    if company_email:
        contact_parts.append(
            f"Email: {escape(company_email)}"
        )

    if contact_parts:
        business_details.append(
            Paragraph(
                " | ".join(contact_parts),
                styles["SmallDetails"],
            )
        )

    if company_website:
        business_details.append(
            Paragraph(
                f"Website: {escape(company_website)}",
                styles["SmallDetails"],
            )
        )

    if company_gstin:
        business_details.append(
            Paragraph(
                f"GSTIN: {escape(company_gstin)}",
                styles["SmallDetails"],
            )
        )

    header = Table(
        [
            [
                business_details,
                Paragraph(
                    "TAX INVOICE",
                    styles["InvoiceTitle"],
                ),
            ]
        ],
        colWidths=[110 * mm, 65 * mm],
    )

    header.setStyle(
        TableStyle(
            [
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 12),
                ("LEFTPADDING", (0, 0), (-1, -1), 0),
                ("RIGHTPADDING", (0, 0), (-1, -1), 0),
            ]
        )
    )

    story.append(header)

    story.append(
        HRFlowable(
            width="100%",
            thickness=1.5,
            color=colors.HexColor("#2563EB"),
            spaceAfter=16,
        )
    )

    # Invoice and customer information
    invoice_date = sale.created_at.strftime("%d/%m/%Y")

    customer_name = (
        sale.customer_name or "Walk-in Customer"
    )

    invoice_info = [
        [
            Paragraph(
                "<b>Invoice Number</b>",
                styles["SmallDetails"],
            ),
            Paragraph(
                escape(sale.invoice_number),
                styles["Normal"],
            ),
            Paragraph(
                "<b>Invoice Date</b>",
                styles["SmallDetails"],
            ),
            Paragraph(
                invoice_date,
                styles["Normal"],
            ),
        ],
        [
            Paragraph(
                "<b>Bill To</b>",
                styles["SmallDetails"],
            ),
            Paragraph(
                escape(customer_name),
                styles["Normal"],
            ),
            Paragraph(
                "<b>Payment Status</b>",
                styles["SmallDetails"],
            ),
            Paragraph(
                escape(sale.payment_status),
                styles["Normal"],
            ),
        ],
    ]

    info_table = Table(
        invoice_info,
        colWidths=[32 * mm, 55 * mm, 32 * mm, 56 * mm],
    )

    info_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#F3F6FB"),
                ),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#DCE3ED")),
                ("INNERGRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#DCE3ED")),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )

    story.append(info_table)
    story.append(Spacer(1, 20))

    story.append(
        Paragraph(
            "ITEM DETAILS",
            styles["SectionHeading"],
        )
    )

    # Product table
    table_data = [
        [
            "Description",
            "Quantity",
            "Unit Price",
            "Amount",
        ]
    ]

    for item in sale.items.all():
        table_data.append(
            [
                Paragraph(
                    escape(item.product_name),
                    styles["Normal"],
                ),
                str(item.quantity),
                format_money(
                    item.unit_price,
                    rupee_available,
                ),
                format_money(
                    item.line_total,
                    rupee_available,
                ),
            ]
        )

    item_table = Table(
        table_data,
        colWidths=[78 * mm, 27 * mm, 35 * mm, 35 * mm],
        repeatRows=1,
    )

    item_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, 0),
                    colors.HexColor("#173B72"),
                ),
                (
                    "TEXTCOLOR",
                    (0, 0),
                    (-1, 0),
                    colors.white,
                ),
                (
                    "FONTNAME",
                    (0, 0),
                    (-1, 0),
                    "Helvetica-Bold",
                ),
                (
                    "FONTNAME",
                    (0, 1),
                    (-1, -1),
                    font_name,
                ),
                ("FONTSIZE", (0, 0), (-1, -1), 9),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ALIGN", (1, 1), (-1, -1), "RIGHT"),
                ("ALIGN", (1, 0), (-1, 0), "RIGHT"),
                (
                    "ROWBACKGROUNDS",
                    (0, 1),
                    (-1, -1),
                    [
                        colors.white,
                        colors.HexColor("#F7F9FC"),
                    ],
                ),
                (
                    "GRID",
                    (0, 0),
                    (-1, -1),
                    0.4,
                    colors.HexColor("#DCE3ED"),
                ),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 10),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 10),
            ]
        )
    )

    story.append(item_table)
    story.append(Spacer(1, 18))

    # Totals
    totals_data = [
        [
            "Subtotal",
            format_money(sale.subtotal, rupee_available),
        ],
        [
            "Discount",
            format_money(sale.discount, rupee_available),
        ],
        [
            "Tax",
            format_money(sale.tax, rupee_available),
        ],
    ]

    totals_table = Table(
        totals_data,
        colWidths=[45 * mm, 40 * mm],
        hAlign="RIGHT",
    )

    totals_table.setStyle(
        TableStyle(
            [
                ("FONTNAME", (0, 0), (-1, -1), font_name),
                ("FONTSIZE", (0, 0), (-1, -1), 10),
                ("ALIGN", (1, 0), (1, -1), "RIGHT"),
                ("LINEBELOW", (0, -1), (-1, -1), 0.7, colors.HexColor("#DCE3ED")),
                ("TOPPADDING", (0, 0), (-1, -1), 7),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 7),
            ]
        )
    )

    story.append(totals_table)
    story.append(Spacer(1, 5))

    grand_total_table = Table(
        [
            [
                Paragraph(
                    "<b>GRAND TOTAL</b>",
                    styles["TotalText"],
                ),
                Paragraph(
                    f"<b>{format_money(sale.total, rupee_available)}</b>",
                    styles["TotalText"],
                ),
            ]
        ],
        colWidths=[45 * mm, 40 * mm],
        hAlign="RIGHT",
    )

    grand_total_table.setStyle(
        TableStyle(
            [
                (
                    "BACKGROUND",
                    (0, 0),
                    (-1, -1),
                    colors.HexColor("#173B72"),
                ),
                ("ALIGN", (1, 0), (1, 0), "RIGHT"),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 11),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 11),
            ]
        )
    )

    story.append(grand_total_table)
    story.append(Spacer(1, 35))

    story.append(
        HRFlowable(
            width="100%",
            thickness=0.7,
            color=colors.HexColor("#DCE3ED"),
            spaceAfter=12,
        )
    )

    story.append(
        Paragraph(
            "<b>Thank you for your business!</b><br/>"
            "This is a computer-generated invoice.",
            styles["FooterText"],
        )
    )

    document.build(story)

    pdf = buffer.getvalue()
    buffer.close()

    response = HttpResponse(
        pdf,
        content_type="application/pdf",
    )

    response["Content-Disposition"] = (
        f'attachment; filename="{sale.invoice_number}.pdf"'
    )

    return response


@csrf_exempt
def sales(request):
    if request.method == "GET":
        qs = (
            Sale.objects
            .filter(company=request.company)
            .prefetch_related("items")
        )

        return JsonResponse(
            {"sales": [sale_data(s) for s in qs]}
        )

    if request.method != "POST":
        return JsonResponse(
            {"detail": "Method not allowed."},
            status=405,
        )

    try:
        data = json.loads(request.body or "{}")
        lines = data.get("items", [])

        if not lines:
            return JsonResponse(
                {"detail": "Add at least one product to the sale."},
                status=400,
            )

        with transaction.atomic():
            subtotal = Decimal("0.00")
            prepared = []

            for line in lines:
                product = (
                    Product.objects
                    .select_for_update()
                    .get(
                        pk=line["product_id"],
                        company=request.company,
                        is_active=True,
                    )
                )

                qty = Decimal(str(line["quantity"]))

                if qty <= 0 or product.quantity < qty:
                    return JsonResponse(
                        {
                            "detail": (
                                f"Insufficient stock for {product.name}."
                            )
                        },
                        status=409,
                    )

                price = Decimal(str(line.get("unit_price", product.selling_price)))
                if price < 0:
                    raise ValueError
                if price != product.selling_price and not has_module_permission(request, "sales.override_price"):
                    return JsonResponse({"detail": "You are not authorized to override product selling prices."}, status=403)
                if price != product.selling_price:
                    audit_event(request, "SALES_PRICE_OVERRIDE", "Product", product.pk, {
                        "sku": product.sku,
                        "standard_price": str(product.selling_price),
                        "invoice_price": str(price),
                    })

                amount = qty * price
                subtotal += amount

                prepared.append(
                    (product, qty, price, amount)
                )

            discount = Decimal(
                str(data.get("discount", 0))
            )

            tax = Decimal(
                str(data.get("tax", 0))
            )

            if (
                discount < 0
                or tax < 0
                or discount > subtotal
            ):
                raise ValueError

            total = subtotal - discount + tax

            sale = Sale.objects.create(
                company=request.company,
                invoice_number=(
                    data.get("invoice_number")
                    or (
                        f"INV-{request.company.pk}-"
                        f"{Sale.objects.filter(company=request.company).count() + 1:06d}"
                    )
                ),
                customer_name=data.get(
                    "customer_name",
                    "",
                ),
                subtotal=subtotal,
                discount=discount,
                tax=tax,
                total=total,
                payment_status=data.get(
                    "payment_status",
                    "Paid",
                ),
            )

            for product, qty, price, amount in prepared:
                product.quantity -= qty

                product.save(
                    update_fields=[
                        "quantity",
                        "updated_at",
                    ]
                )

                SaleItem.objects.create(
                    sale=sale,
                    product=product,
                    product_name=product.name,
                    quantity=qty,
                    unit_price=price,
                    line_total=amount,
                )

                StockMovement.objects.create(
                    company=request.company,
                    product=product,
                    movement_type=StockMovement.OUT,
                    quantity=qty,
                    reference=sale.invoice_number,
                    notes="Sale stock deduction",
                )
                audit_event(request, "STOCK_MOVEMENT_RECORDED", "Product", product.pk, {"movement_type": "OUT", "quantity": str(qty), "reference": sale.invoice_number, "reason": "invoice"})

        audit_event(request, "SALES_INVOICE_CREATED", "Sale", sale.pk, {"invoice_number": sale.invoice_number, "total": str(sale.total), "payment_status": sale.payment_status, "items": [{"product_id": p.pk, "quantity": str(q), "unit_price": str(price)} for p, q, price, amount in prepared]})
        return JsonResponse(sale_data(sale), status=201)

    except Product.DoesNotExist:
        return JsonResponse(
            {
                "detail": (
                    "One or more products were not found for this business."
                )
            },
            status=404,
        )

    except IntegrityError:
        return JsonResponse(
            {"detail": "Invoice number already exists."},
            status=409,
        )

    except (
        KeyError,
        ValueError,
        InvalidOperation,
        TypeError,
    ):
        return JsonResponse(
            {
                "detail": (
                    "Invalid sale details. Check quantities, prices, "
                    "discount and tax."
                )
            },
            status=400,
        )

def sales_analytics(request):
    if request.method != "GET":
        return JsonResponse({"detail": "Method not allowed."}, status=405)

    from datetime import timedelta
    from django.utils import timezone

    today = timezone.localdate()
    month_start = today.replace(day=1)
    records = Sale.objects.filter(company=request.company)
    month_records = records.filter(created_at__date__gte=month_start, created_at__date__lte=today)

    daily = []
    for offset in range(6, -1, -1):
        day = today - timedelta(days=offset)
        day_sales = records.filter(created_at__date=day)
        daily.append({
            "date": day.isoformat(),
            "total": str(sum((sale.total for sale in day_sales), Decimal("0.00"))),
            "invoices": day_sales.count(),
        })

    product_totals = {}
    for item in SaleItem.objects.filter(sale__company=request.company, sale__created_at__date__gte=month_start, sale__created_at__date__lte=today):
        product_totals[item.product_name] = product_totals.get(item.product_name, Decimal("0.00")) + item.line_total

    top_products = [
        {"product_name": name, "sales": str(amount)}
        for name, amount in sorted(product_totals.items(), key=lambda pair: pair[1], reverse=True)[:5]
    ]

    return JsonResponse({
        "today_sales": str(records.filter(created_at__date=today).aggregate(total=Sum("total"))["total"] or Decimal("0.00")),
        "month_sales": str(month_records.aggregate(total=Sum("total"))["total"] or Decimal("0.00")),
        "month_invoice_count": month_records.count(),
        "daily_sales": daily,
        "top_products": top_products,
    })


@csrf_exempt
def refund_sale(request, sale_id):
    if request.method != "POST":
        return JsonResponse({"detail": "Method not allowed."}, status=405)
    if not has_module_permission(request, "sales.refund"):
        return JsonResponse({"detail": "You are not authorized to refund invoices."}, status=403)
    try:
        with transaction.atomic():
            sale = Sale.objects.select_for_update().filter(company=request.company, pk=sale_id).first()
            if sale is None:
                return JsonResponse({"detail": "Invoice not found."}, status=404)
            if sale.payment_status == "Refunded":
                return JsonResponse({"detail": "This invoice has already been refunded."}, status=409)
            if sale.payment_status != "Paid":
                return JsonResponse({"detail": "Only fully paid invoices can be refunded. Pending or partial payments must be reconciled first."}, status=409)
            items = list(sale.items.select_related("product"))
            for item in items:
                product = Product.objects.select_for_update().get(pk=item.product_id, company=request.company)
                product.quantity += item.quantity
                product.save(update_fields=["quantity", "updated_at"])
                StockMovement.objects.create(company=request.company, product=product, movement_type=StockMovement.IN, quantity=item.quantity, reference=sale.invoice_number, notes="Stock restored for invoice refund")
                audit_event(request, "STOCK_MOVEMENT_RECORDED", "Product", product.pk, {"movement_type": "IN", "quantity": str(item.quantity), "reference": sale.invoice_number, "reason": "refund"})
            sale.payment_status = "Refunded"
            sale.save(update_fields=["payment_status"])
            audit_event(request, "SALES_INVOICE_REFUNDED", "Sale", sale.pk, {
                "invoice_number": sale.invoice_number,
                "refund_total": str(sale.total),
                "stock_restored": [{"product_id": item.product_id, "quantity": str(item.quantity)} for item in items],
            })
        return JsonResponse({"message": "Invoice refunded and stock restored.", "sale": sale_data(sale)})
    except Exception:
        return JsonResponse({"detail": "Unable to process refund."}, status=400)
