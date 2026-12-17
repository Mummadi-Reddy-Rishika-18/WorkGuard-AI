MODULE_PERMISSION_LABELS = {
    "inventory.view": "View inventory and stock levels",
    "inventory.manage_products": "Add products and maintain product details",
    "inventory.stock_update": "Record stock in, stock out and adjustments",
    "inventory.manage_suppliers": "View and manage suppliers",
    "sales.view": "View invoices and sales transactions",
    "sales.create_invoice": "Create customer invoices",
    "sales.view_analytics": "View revenue and sales analytics",
    "sales.override_price": "Override product selling prices on invoices",
    "sales.refund": "Request and review invoice refunds",
}


def has_module_permission(request, permission):
    if getattr(request, "company_role", None) == "Owner":
        return True
    membership = getattr(request, "company_membership", None)
    granted = getattr(membership, "module_permissions", None) or []
    return permission in granted


def audit_event(request, action, entity_type, entity_id="", details=None):
    from .models import AuditLog
    ip = request.META.get("REMOTE_ADDR")
    AuditLog.objects.create(
        company=request.company,
        actor=getattr(request, "user", None),
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id or ""),
        details=details or {},
        ip_address=ip if ip and len(ip) <= 45 else None,
    )
