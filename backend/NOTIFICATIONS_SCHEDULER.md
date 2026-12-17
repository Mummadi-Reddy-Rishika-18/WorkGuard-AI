# Local daily notifications

WorkGuard AI generates persistent alerts for products at or below their reorder level and compliance documents that are expired or expire within 30 days.

## Run once manually

From PowerShell:

```powershell
cd C:\Users\krche\WorkGuard-AI\backend
.\venv\Scripts\Activate.ps1
python manage.py generate_notifications
```

## Run automatically every day on Windows

1. Open **Task Scheduler** and choose **Create Basic Task**.
2. Name it `WorkGuard AI daily notifications`.
3. Choose **Daily** and select a convenient time when the computer is usually on.
4. For **Start a program**, browse to `C:\Users\krche\WorkGuard-AI\backend\run_daily_notifications.bat`.
5. Finish and verify the task by right-clicking it and choosing **Run**.

The computer must be on at the scheduled time. The command is safe to run repeatedly: it updates the same active alert instead of creating duplicates. Alerts appear in the app's **Notification History** after the daily command runs.
