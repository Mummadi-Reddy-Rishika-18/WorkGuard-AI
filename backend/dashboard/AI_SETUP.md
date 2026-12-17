# Generative assistant setup

The WorkGuard backend calls an OpenAI-compatible Chat Completions API. The API key must be configured on the backend only; never put it in `frontend/.env`, React code, GitHub source, or a browser request.

## Windows PowerShell local setup

Open the same PowerShell window that will run Django and set:

```powershell
$env:WORKGUARD_AI_API_KEY = "YOUR_PROVIDER_API_KEY"
$env:WORKGUARD_AI_MODEL = "gpt-4o-mini"
$env:WORKGUARD_AI_BASE_URL = "https://api.openai.com/v1"
$env:WORKGUARD_AI_TIMEOUT = "18"
```

Then start the backend in that same window:

```powershell
cd C:\Users\krche\WorkGuard-AI\backend
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

$env:WORKGUARD_AI_SHARE_COMPANY_CONTEXT = "true"  # Optional: explicitly allow the provider to receive the authorized WorkGuard facts. Default is false.

The PowerShell environment variables apply only to that terminal session. For a persistent local setup, use your private machine environment configuration and do not commit secrets.

## Other compatible providers

Set `WORKGUARD_AI_BASE_URL` to the provider's OpenAI-compatible API base URL and `WORKGUARD_AI_MODEL` to a model supported by that provider. The backend appends `/chat/completions`.

If no key is configured or the provider is unavailable, WorkGuard falls back to its existing deterministic assistant. The API response identifies the active mode as `generative` or `rules`.

## Privacy and roles

- The key never leaves the backend.
- The model receives the user's question and the answer already produced by WorkGuard's tenant-scoped rules engine, not raw database tables or uploaded files.
- Employee accounts continue to use the self-scoped rules assistant.
- Manager questions blocked by existing payroll/compliance restrictions are not sent to the model.
- Do not use generated responses as legal, tax, payroll, or compliance determinations.
