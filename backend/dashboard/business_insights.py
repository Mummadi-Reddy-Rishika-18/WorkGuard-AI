from datetime import timedelta
from decimal import Decimal

from django.db.models import Sum, F
from django.http import JsonResponse
from django.utils import timezone

from attendance.models import Attendance
from compliance.models import ComplianceDocument
from inventory.models import Product
from payroll.models import Payroll
from sales.models import Sale


def business_insights(request):
    """Return explainable, company-scoped operational insights for the owner."""
    if request.company_role != "Owner":
        return JsonResponse({"detail": "Only the business owner can view consolidated business insights."}, status=403)

    today = timezone.localdate()
    start = today - timedelta(days=29)
    previous_start = start - timedelta(days=30)
    previous_end = start - timedelta(days=1)
    company = request.company

    products = Product.objects.filter(company=company, is_active=True)
    low_stock = products.filter(quantity__lte=F("reorder_level"))
    expiring_products = products.filter(
        expiry_date__isnull=False,
        expiry_date__gte=today,
        expiry_date__lte=today + timedelta(days=30),
    )
    expired_products = products.filter(expiry_date__lt=today)

    current_sales = Sale.objects.filter(
        company=company, created_at__date__gte=start, created_at__date__lte=today
    )
    previous_sales = Sale.objects.filter(
        company=company, created_at__date__gte=previous_start, created_at__date__lte=previous_end
    )
    current_revenue = current_sales.aggregate(total=Sum("total"))["total"] or Decimal("0")
    previous_revenue = previous_sales.aggregate(total=Sum("total"))["total"] or Decimal("0")

    attendance = Attendance.objects.filter(
        employee__company=company, date__gte=start, date__lte=today
    )
    present = attendance.filter(status="Present").count()
    absent = attendance.filter(status="Absent").count()
    half_day = attendance.filter(status="Half Day").count()
    attendance_total = present + absent + half_day
    attendance_rate = round((present + (half_day * 0.5)) * 100 / attendance_total, 1) if attendance_total else None

    compliance = ComplianceDocument.objects.filter(employee__company=company)
    expired_documents = compliance.filter(status="Expired").count()
    expiring_documents = compliance.filter(status="Expiring Soon").count()
    pending_payroll = Payroll.objects.filter(
        employee__company=company, status="Pending"
    )
    pending_payroll_amount = pending_payroll.aggregate(total=Sum("net_salary"))["total"] or Decimal("0")

    insights = []
    if low_stock.exists():
        names = list(low_stock.order_by("quantity").values_list("name", flat=True)[:3])
        insights.append({
            "category": "Inventory",
            "severity": "warning",
            "title": f"{low_stock.count()} product(s) need restocking",
            "detail": "Low-stock items: " + ", ".join(names) + ".",
            "recommendation": "Review stock levels and record replenishment before accepting more orders.",
        })
    if expired_products.exists():
        insights.append({
            "category": "Inventory",
            "severity": "critical",
            "title": f"{expired_products.count()} product(s) are past expiry",
            "detail": "Expired items are included in the active inventory.",
            "recommendation": "Verify these items and remove or quarantine them before sale.",
        })
    if expiring_products.exists():
        insights.append({
            "category": "Inventory",
            "severity": "warning",
            "title": f"{expiring_products.count()} product(s) expire within 30 days",
            "detail": "Check the listed product expiry dates before fulfilment.",
            "recommendation": "Prioritise safe, eligible stock and plan replenishment where needed.",
        })
    if expired_documents or expiring_documents:
        insights.append({
            "category": "Compliance",
            "severity": "critical" if expired_documents else "warning",
            "title": f"{expired_documents} expired and {expiring_documents} expiring document(s)",
            "detail": "Employee compliance records need review.",
            "recommendation": "Contact the relevant employees and update documents before their deadlines.",
        })
    if pending_payroll.exists():
        insights.append({
            "category": "Payroll",
            "severity": "info",
            "title": f"{pending_payroll.count()} payroll record(s) are pending",
            "detail": f"Pending net payroll total: ₹{pending_payroll_amount:,.2f}.",
            "recommendation": "Review pending payroll records and mark them paid after settlement.",
        })
    if attendance_rate is not None and attendance_rate < 85:
        insights.append({
            "category": "Workforce",
            "severity": "warning",
            "title": f"Attendance rate is {attendance_rate}%",
            "detail": f"Based on {attendance_total} recorded attendance entries over the last 30 days.",
            "recommendation": "Review absence patterns with managers before making staffing decisions.",
        })
    if not insights:
        insights.append({
            "category": "Overview",
            "severity": "success",
            "title": "No urgent operational issues detected",
            "detail": "The available inventory, compliance and payroll checks did not identify an active alert.",
            "recommendation": "Continue reviewing these indicators as new business activity is recorded.",
        })

    revenue_change = None
    if previous_revenue:
        revenue_change = round(float((current_revenue - previous_revenue) * 100 / previous_revenue), 1)

    return JsonResponse({
        "period": {"from": start.isoformat(), "to": today.isoformat(), "days": 30},
        "metrics": {
            "active_products": products.count(),
            "low_stock_products": low_stock.count(),
            "expiring_products": expiring_products.count(),
            "expired_products": expired_products.count(),
            "revenue_30_days": float(current_revenue),
            "previous_revenue_30_days": float(previous_revenue),
            "revenue_change_percent": revenue_change,
            "invoices_30_days": current_sales.count(),
            "attendance_rate_percent": attendance_rate,
            "attendance_records": attendance_total,
            "expired_documents": expired_documents,
            "expiring_documents": expiring_documents,
            "pending_payroll_records": pending_payroll.count(),
            "pending_payroll_amount": float(pending_payroll_amount),
        },
        "insights": insights,
        "generated_at": timezone.now().isoformat(),
    })
