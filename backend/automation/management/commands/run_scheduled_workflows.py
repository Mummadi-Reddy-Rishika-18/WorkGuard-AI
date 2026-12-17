from django.core.management.base import BaseCommand
from django.utils import timezone

from automation.models import WorkflowDefinition
from automation.services import execute_workflow


class Command(BaseCommand):
    help = "Execute active WorkGuard workflows whose next run is due."

    def handle(self, *args, **options):
        due = WorkflowDefinition.objects.filter(
            is_active=True,
            interval_minutes__isnull=False,
            next_run_at__lte=timezone.now(),
        ).select_related("company")
        count = 0
        for workflow in due.iterator():
            run = execute_workflow(workflow)
            count += 1
            self.stdout.write(f"Workflow {workflow.pk}: {run.status}")
        self.stdout.write(self.style.SUCCESS(f"Processed {count} scheduled workflow(s)."))
