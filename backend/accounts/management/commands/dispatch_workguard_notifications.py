from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.core.mail import send_mail
from django.utils import timezone
from django.db.models import F

from accounts.models import Company, BusinessNotification
from compliance.models import ComplianceDocument
from inventory.models import Product


class Command(BaseCommand):
    help = "Create deduplicated in-app alerts and email owners about expiring documents and low stock."

    def handle(self, *args, **options):
        today = timezone.localdate()
        created_count = 0
        email_count = 0
        failed_count = 0

        for company in Company._base_manager.all().iterator():
            alerts = []
            documents = ComplianceDocument._base_manager.filter(
                employee__company=company,
                expiry_date__isnull=False,
                expiry_date__lte=today + timedelta(days=30),
            ).select_related("employee")

            for document in documents:
                days = (document.expiry_date - today).days
                status = "Expired" if days < 0 else "Expiring Soon"
                severity = "critical" if days < 0 else "warning"
                key = f"compliance-{document.pk}-{document.expiry_date}-{status.lower().replace(' ', '-')}"
                alerts.append({
                    "key": key,
                    "category": "compliance",
                    "severity": severity,
                    "title": f"{status}: {document.document_type}",
                    "message": (
                        f"{document.employee.full_name}: "
                        f"{document.document_name or document.document_type} "
                        f"{'expired' if days < 0 else 'expires in ' + str(days) + ' days'}."
                    ),
                })

            products = Product._base_manager.filter(
                company=company, is_active=True,
                quantity__lte=F('reorder_level'),
            )
            for product in products:
                key = f"stock-out-{product.pk}-{product.quantity}"
                alerts.append({
                    "key": key,
                    "category": "inventory",
                    "severity": "critical" if product.quantity <= 0 else "warning",
                    "title": f"Low stock: {product.name}",
                    "message": f"{product.name} (SKU {product.sku}) has {product.quantity} {product.unit} remaining; reorder level is {product.reorder_level}.",
                })

            for alert in alerts:
                notification, created = BusinessNotification.objects.get_or_create(
                    company=company,
                    dedup_key=alert["key"],
                    defaults={
                        "category": alert["category"],
                        "severity": alert["severity"],
                        "title": alert["title"],
                        "message": alert["message"],
                    },
                )
                if not created:
                    continue
                created_count += 1
                recipients = []
                owner_email = getattr(company.owner, "email", "")
                if company.email:
                    recipients.append(company.email)
                if owner_email and owner_email not in recipients:
                    recipients.append(owner_email)
                if not recipients:
                    self.stdout.write(self.style.WARNING(
                        f"Created in-app alert {notification.pk}; no owner email is configured."
                    ))
                    continue
                if not settings.EMAIL_HOST_USER or not settings.EMAIL_HOST_PASSWORD:
                    self.stdout.write(self.style.WARNING(
                        f\"Created in-app alert {notification.pk}; SMTP is not configured, so no email was sent.\"
                    ))
                    continue
                try:
                    sent = send_mail(
                        f"WorkGuard AI alert: {alert['title']}",
                        f"{company.name}\n\n{alert['message']}\n\nOpen WorkGuard AI to review this alert.",
                        settings.DEFAULT_FROM_EMAIL,
                        recipients,
                        fail_silently=False,
                    )
                    if sent:
                        email_count += sent
                    else:
                        failed_count += 1
                        self.stderr.write(f"Email backend did not confirm delivery for notification {notification.pk}.")
                except Exception as exc:
                    failed_count += 1
                    self.stderr.write(f"Email failed for notification {notification.pk}: {exc}")

        self.stdout.write(self.style.SUCCESS(
            f"Created {created_count} new in-app alerts; email backend accepted {email_count}; failures {failed_count}."
        ))
