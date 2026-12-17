# WorkGuard automation

Workflows are stored per company in the database. The API validates workflow graphs, rejects cycles and unsupported steps, persists run history, and creates real review tasks.

## Scheduled execution

Django does not start a hidden scheduler inside the web process. Configure two scheduled tasks to run every 5 minutes.

From PowerShell:

```powershell
cd C:\Users\krche\WorkGuard-AI\backend
.\venv\Scripts\python.exe manage.py run_scheduled_workflows
.\venv\Scripts\python.exe manage.py dispatch_workguard_notifications
```

For Windows Task Scheduler, create one task per command:
- Program: `C:\Users\krche\WorkGuard-AI\backend\venv\Scripts\python.exe`
- Arguments: `manage.py run_scheduled_workflows` (first task) or `manage.py dispatch_workguard_notifications` (second task)
- Start in: `C:\Users\krche\WorkGuard-AI\backend`
- Trigger: repeat every 5 minutes.

For production, run both commands from a cron/worker process against the persistent production database. Do not use a disposable SQLite database on an ephemeral host.

## Notifications

The notification worker creates deduplicated in-app alerts for expired/soon-expiring compliance documents and low inventory. Configure `EMAIL_HOST`, `EMAIL_PORT`, `EMAIL_HOST_USER`, `EMAIL_HOST_PASSWORD`, `EMAIL_USE_TLS`, and `DEFAULT_FROM_EMAIL` for SMTP. Without SMTP, in-app alerts still work but email is not sent. SMTP acceptance is not a guarantee of inbox delivery.
