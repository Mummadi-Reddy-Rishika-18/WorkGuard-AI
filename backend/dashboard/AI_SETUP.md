# Generative assistant setup

The WorkGuard backend can call an OpenAI-compatible Chat Completions API. The API key must stay on the backend; never put it in `frontend/.env`, React code, GitHub source, or a browser request.

## Windows PowerShell local setup

Open the same PowerShell window that will run Django and set:

```powershell
$env:WORKGUARD_AI_API_KEY = "YOUR_PROVIDER_API_KEY"
$env:WORKGUARD_AI_MODEL = "openai/gpt-oss-120b"
$env:WORKGUARD_AI_BASE_URL = "https://api.groq.com/openai/v1"
$env:WORKGUARD_AI_TIMEOUT = "18"
# Optional, only after your organization approves sharing the authorized rules-engine answer:
$env:WORKGUARD_AI_SHARE_COMPANY_CONTEXT = "true"
```

Then start the backend in that same window:

```powershell
cd C:\Users\krche\WorkGuard-AI\backend
.\venv\Scripts\Activate.ps1
python manage.py runserver
```

The PowerShell variables apply only to that terminal session. For persistent local setup, use private machine environment configuration and never commit secrets.

## Groq setup

For Groq, use `https://api.groq.com/openai/v1` and model `openai/gpt-oss-120b`. Keep `WORKGUARD_AI_API_KEY` only in the Render backend environment. Never expose it in Vite variables.

## Other compatible providers

Set `WORKGUARD_AI_BASE_URL` to the provider's OpenAI-compatible API base URL and `WORKGUARD_AI_MODEL` to a supported model. The backend appends `/chat/completions`.

If no key is configured or the provider is unavailable, WorkGuard falls back to its deterministic assistant. The API response identifies the active mode as `groq` or `rules`.

## Privacy and roles

- The key never leaves the backend.
- By default, the external model receives only the question for generic help; company records and company name are not shared. Database-backed answers remain deterministic and are not replaced by an external model unless the organization opts in.
- Set `WORKGUARD_AI_SHARE_COMPANY_CONTEXT=true` only after explicit organizational approval. When enabled, the model receives the already-authorized answer from WorkGuard's tenant-scoped rules engine, not raw database tables or uploaded files.
- Employee accounts continue to use the self-scoped deterministic assistant.
- Manager questions blocked by existing payroll/compliance restrictions are not sent to the model.
- Generated responses are not legal, tax, payroll, or compliance determinations.
