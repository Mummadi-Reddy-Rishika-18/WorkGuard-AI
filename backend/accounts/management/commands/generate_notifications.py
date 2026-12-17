from datetime import timedelta
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db.models import F
from accounts.models import Company, BusinessNotification
from accounts.tenant import set_current_company_id, reset_current_company_id
from inventory.models import Product
from compliance.models import ComplianceDocument


class Command(BaseCommand):
    help = "Generate idempotent low-stock and document-expiry notifications."

    def handle(self, *args, **options):
        today = timezone.localdate()
        created = 0
        for company in Company.objects.all():
            token = set_current_company_id(company.pk)
            try:
                BusinessNotification.objects.filter(
                    company=company, category__in=["low_stock", "document_expiry"]
                ).update(is_active=False)
                for product in Product.objects.filter(company=company, is_active=True, quantity__lte=F("reorder_level")):
                    _, was_created = BusinessNotification.objects.update_or_create(
                        company=company, dedup_key=f"low-stock:{product.pk}",
                        defaults={"category":"low_stock","severity":"warning",
                                  "title":f"Low stock: {product.name}",
                                  "message":f"{product.name} has {product.quantity} {product.unit} remaining; reorder level is {product.reorder_level}.",
                                  "is_active":True},
                    )
                    created += int(was_created)
                documents = ComplianceDocument.objects.filter(employee__company=company, expiry_date__isnull=False, expiry_date__lte=today + timedelta(days=30))
                for doc in documents.select_related("employee"):
                    expired = doc.expiry_date < today
                    _, was_created = BusinessNotification.objects.update_or_create(
                        company=company, dedup_key=f"document-expiry:{doc.pk}:{doc.expiry_date.isoformat()}",
                        defaults={"category":"document_expiry","severity":"danger" if expired else "warning",
                                  "title":f"{'Expired' if expired else 'Expiring soon'}: {doc.document_name}",
                                  "message":f"{doc.document_name} for {doc.employee.full_name} {'expired' if expired else 'expires'} on {doc.expiry_date.isoformat()}.",
                                  "is_active":True},
                    )
                    created += int(was_created)
            finally:
                reset_current_company_id(token)
        self.stdout.write(self.style.SUCCESS(f"Notification scan completed. {created} new notifications created."))
