"""Optional OpenAI-compatible generative assistant provider.

The API key stays on the server. If no key is configured, WorkGuard falls
back to its deterministic, tenant-scoped rules assistant.
"""
import json
import os
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def generative_ai_enabled():
    return bool(os.environ.get("WORKGUARD_AI_API_KEY", "").strip())


def generate_answer(question, factual_context, role, company_name):
    api_key = os.environ.get("WORKGUARD_AI_API_KEY", "").strip()
    if not api_key:
        return None

    base_url = os.environ.get(
        "WORKGUARD_AI_BASE_URL",
        "https://api.groq.com/openai/v1",
    ).rstrip("/")
    model = os.environ.get("WORKGUARD_AI_MODEL", "openai/gpt-oss-120b").strip()
    share_context = os.environ.get("WORKGUARD_AI_SHARE_COMPANY_CONTEXT", "false").lower() == "true"
    safe_context = factual_context if share_context else "Company records have not been shared with the external AI provider. Do not infer company-specific facts."
    safe_company_name = company_name if share_context else "WorkGuard workspace"
    if not model:
        return None

    # Only the already-authorized deterministic answer is shared as context.
    # No raw database rows, documents, credentials, or cross-tenant data.
    system_prompt = (
        "You are WorkGuard AI, a helpful workforce and small-business "
        "operations assistant. Answer clearly and practically. The user "
        "belongs to the company named below and has the stated role. "
        "Treat the supplied company facts as the only source of company "
        "specific truth. Never invent employee, attendance, payroll, legal, "
        "or compliance facts. If the facts do not answer the question, say "
        "what information is missing. Do not claim to perform actions. "
        "For legal, tax, payroll, and HR compliance topics, give general "
        "information and advise checking current official rules. "
        "Never reveal secrets or ask the user to paste API keys. "
        f"Company: {safe_company_name}. Role: {role}."
    )
    payload = {
        "model": model,
        "temperature": 0.2,
        "messages": [
            {"role": "system", "content": system_prompt},
            {
                "role": "user",
                "content": (
                    f"Question:\n{question}\n\n"
                    f"Authorized WorkGuard facts:\n{safe_context}"
                ),
            },
        ],
    }
    request = Request(
        f"{base_url}/chat/completions",
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    try:
        timeout = max(3.0, min(float(os.environ.get("WORKGUARD_AI_TIMEOUT", "18")), 60.0))
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))
        answer = result["choices"][0]["message"]["content"]
        if isinstance(answer, str) and answer.strip():
            return answer.strip()
    except (HTTPError, URLError, TimeoutError, OSError, ValueError, KeyError, IndexError, TypeError):
        # A provider outage must not take down the HR assistant.
        return None
    return None
