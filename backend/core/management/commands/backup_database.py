
import os
import sqlite3
from datetime import datetime, timedelta

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError


class Command(BaseCommand):
    help = "Create a SQLite database backup and remove backups older than 30 days."

    def handle(self, *args, **options):
        database_settings = settings.DATABASES["default"]

        if database_settings["ENGINE"] != "django.db.backends.sqlite3":
            raise CommandError("This command currently supports SQLite only.")

        database_path = str(database_settings["NAME"])

        if not os.path.isfile(database_path):
            raise CommandError(f"Database not found: {database_path}")

        backup_dir = os.path.join(settings.BASE_DIR, "backups")
        os.makedirs(backup_dir, exist_ok=True)

        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup_path = os.path.join(
            backup_dir,
            f"workguard_backup_{timestamp}.sqlite3",
        )

        try:
            source = sqlite3.connect(database_path)
            destination = sqlite3.connect(backup_path)

            with destination:
                source.backup(destination)

            destination.close()
            source.close()

        except Exception as error:
            raise CommandError(f"Backup failed: {error}")

        self.stdout.write(
            self.style.SUCCESS(f"Backup created: {backup_path}")
        )

        cutoff = datetime.now().timestamp() - timedelta(days=30).total_seconds()
        deleted = 0

        for filename in os.listdir(backup_dir):
            if not filename.startswith("workguard_backup_"):
                continue

            path = os.path.join(backup_dir, filename)

            if os.path.isfile(path) and os.path.getmtime(path) < cutoff:
                os.remove(path)
                deleted += 1

        self.stdout.write(
            self.style.SUCCESS(f"Old backups removed: {deleted}")
        )
