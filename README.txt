WORKGUARD AI - ROLE SEPARATED DASHBOARD UPDATE

This patch contains complete replacement files for the supplied project ZIP.

FILES TO REPLACE / ADD
1. frontend/src/App.tsx                       REPLACE
2. frontend/src/AuthGate.tsx                  REPLACE
3. frontend/src/EmployeeDashboard.tsx         ADD
4. backend/accounts/middleware.py             REPLACE
5. backend/accounts/team_views.py             REPLACE
6. backend/accounts/portal_views.py            ADD
7. backend/config/urls.py                     REPLACE

ROLE BEHAVIOUR
- Admin: existing full workforce dashboard and all management modules.
- HR Manager: workforce dashboard and HR modules; Team Management is available,
  but backend only permits HR Managers to create Employee accounts.
- Employee: separate personal dashboard (profile, own attendance, own payslips,
  own compliance documents, leave application/history, personal alerts).

SECURITY
- Employee API requests are restricted by backend middleware.
- Employee accounts are linked to an Employee record by matching company and
  email address. Team Management already validates this when creating an account.
- Employee tenant context scopes ORM records to that employee.
- Employees can submit leave requests only for their linked employee record.
- Salary slip downloads remain authenticated and are scoped to the employee.
- Team endpoint is no longer repeatedly called by the main App on startup.

APPLY
1. Stop Django and Vite development servers (Ctrl+C in each terminal).
2. Extract this patch ZIP.
3. Copy the included frontend and backend folders into your project root:
   C:\Users\krche\WorkGuard-AI
4. Allow Windows to replace the listed files and add the new files.
5. Do NOT replace db.sqlite3, media, .env, venv, node_modules, or any backup.
6. Start Django:
   cd C:\Users\krche\WorkGuard-AI\backend
   .\venv\Scripts\Activate.ps1
   python manage.py check
   python manage.py test accounts
   python manage.py runserver 127.0.0.1:8000
7. In a second terminal start Vite:
   cd C:\Users\krche\WorkGuard-AI\frontend
   npm run build
   npm run dev
8. Refresh browser, log out, then sign in again with each role.

IMPORTANT TEST
- Admin account: full workforce dashboard.
- HR Manager: workforce dashboard; cannot create another HR Manager.
- Employee account: linked by exact employee email and sees only personal pages.
- Try direct API access as Employee to /api/employees/ and /api/dashboard/stats/;
  both should return HTTP 403.
- /api/employee-portal/ should return only that employee's data.

VALIDATION PERFORMED HERE
- Python syntax compilation passed for changed backend files.
- TypeScript/TSX transpile syntax checks passed for changed frontend files.
- Full Django checks/tests and full Vite build could not be run in this environment
  because Django and the frontend dependencies were not installed here. Run the
  commands above in the local project before pushing to GitHub.
