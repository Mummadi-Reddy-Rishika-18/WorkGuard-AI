# WorkGuard automation

Workflows are stored per company in the database. The API validates graphs, rejects cycles, persists runs and creates review tasks for high-priority findings.

## Scheduled execution

Django does not start a hidden scheduler in the web process. Run this command every 5 minutes from Windows Task Scheduler or a production cron/worker:

```powershell
cd C:\Users\krche\WorkGuard-AI\backend
.\venv\Scripts\python.exe manage.py run_scheduled_workflows
  .\\venv\\Scripts\\python.exe manage.py dispatch_workguard_notifications
```

On Windows, set Program to `C:\Users\krche\WorkGuard-AI\backend\venv\Scripts\python.exe`, Arguments to `manage.py run_scheduled_workflows`, and Start in to `C:\Users\krche\WorkGuard-AI\backend`.

For production, run the same command against the persistent production database. Do not use a disposable SQLite database on an ephemeral host.

## Notifications

Run `python manage.py dispatch_workguard_notifications` on a schedule to create deduplicated in-app alerts for expired/soon-expiring compliance documents and out-of-stock inventory. Configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL` for SMTP. Without SMTP, in-app alerts still work but email is not delivered. SMTP acceptance is not a guarantee of inbox delivery.
