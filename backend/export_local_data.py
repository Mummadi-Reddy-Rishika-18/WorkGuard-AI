
import os
import sys
import io
import json
import getpass
import urllib.request
import urllib.error

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))

os.environ.setdefault(
    "DJANGO_SETTINGS_MODULE",
    "config.settings"
)

import django
django.setup()

from django.core.management import call_command


API_URL = (
    "https://workguard-ai.onrender.com"
    "/api/auth/import-local-data/"
)

OUTPUT_FILE = Path.home() / "workguard_transfer.json"


def main():

    print("Preparing your local WorkGuard database export...")

    output = io.StringIO()

    try:
        call_command(
            "dumpdata",
            "--all",
            "--exclude=contenttypes",
            "--exclude=auth.permission",
            "--exclude=auth.group",
            "--exclude=admin.logentry",
            "--exclude=sessions",
            "--exclude=authtoken",
            "--indent=2",
            stdout=output,
        )

        exported_data = output.getvalue()
        records = json.loads(exported_data)

    except Exception as error:
        print("Export failed:", str(error))
        return

    if not records:
        print("No database records found. Export cancelled.")
        return

    from django.contrib.auth import get_user_model

    User = get_user_model()

    if not User.objects.exists():
        print("No existing user account found.")
        return

    OUTPUT_FILE.write_text(
        exported_data,
        encoding="utf-8"
    )

    print("\nLocal backup created successfully.")
    print("Backup location:", OUTPUT_FILE)
    print("Records exported:", len(records))

    secret = Path.home().joinpath(
    "workguard_secret.txt"
	).read_text(encoding="utf-8").strip()

    if not secret:
        print("Secret missing. Upload cancelled.")
        return

    request = urllib.request.Request(
        API_URL,
        data=exported_data.encode("utf-8"),
        headers={
            "Content-Type": "application/json",
            "X-WorkGuard-Import-Key": secret,
        },
        method="POST",
    )

    print("\nUploading data to Render...")

    try:
        with urllib.request.urlopen(
            request,
            timeout=180
        ) as response:

            result = json.loads(
                response.read().decode("utf-8")
            )

            print("\nTRANSFER RESULT")
            print(json.dumps(result, indent=2))

    except urllib.error.HTTPError as error:
        print("\nTransfer rejected:", error.code)
        print(error.read().decode("utf-8"))

    except Exception as error:
        print("\nTransfer failed:", str(error))
        print("Your local database remains untouched.")


if __name__ == "__main__":
    main()
