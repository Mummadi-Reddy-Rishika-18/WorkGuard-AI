"""Optional OpenAI-compatible generative assistant provider.

The API key stays on the server. If no key is configured, WorkGuard falls
back to its deterministic, tenant-scoped rules assistant.
"""
import json
import logging
import os
import re
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

logger = logging.getLogger(__name__)


def generative_ai_enabled():
    return bool(os.environ.get("WORKGUARD_AI_API_KEY", "").strip())


def _safe_provider_error(exc):
    """Extract a short, sanitized provider error without logging credentials."""
    try:
        body = exc.read(4096).decode("utf-8", errors="replace").strip()
        message = ""
        if body:
            try:
                data = json.loads(body)
                error = data.get("error", {}) if isinstance(data, dict) else {}
                message = error.get("message", "") if isinstance(error, dict) else ""
            except ValueError:
                # Some gateways return HTML or plain text instead of Groq JSON.
                message = re.sub(r"(?is)<(script|style)[^>]*>.*?</\\1>", " ", body)
                message = re.sub(r"(?s)<[^>]+>", " ", message)
                message = message.replace("&nbsp;", " ").replace("&amp;", "&")
                message = re.sub(r"\\s+", " ", message).strip()
        if not isinstance(message, str):
            message = ""
        message = re.sub(r"(?i)bearer\\s+\\S+", "Bearer [REDACTED]", message)
        message = re.sub(r"gsk_[A-Za-z0-9_-]+", "[REDACTED_KEY]", message)
        message = re.sub(r"(?i)(api[_ -]?key\\s*[:=]\\s*)\\S+", r"\\1[REDACTED]", message)
        message = re.sub(r"\\s+", " ", message).strip()
        if message:
            return message[:240]
        content_type = exc.headers.get("Content-Type", "unknown") if exc.headers else "unknown"
        server = exc.headers.get("Server", "unknown") if exc.headers else "unknown"
        return f"No readable response body (content-type={content_type}, server={server})."
    except Exception:
        return "The provider response could not be read.";


def generate_answer(question, factual_context, role, company_name, language="en"):
    api_key = os.environ.get("WORKGUARD_AI_API_KEY", "").strip()
    if not api_key:
        logger.error("WorkGuard generative AI is not configured: API key is missing.")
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
        logger.error("WorkGuard generative AI is not configured: model name is empty.")
        return None

    # Only the already-authorized deterministic answer is shared as context.
    # No raw database rows, documents, credentials, or cross-tenant data.
    language_names = {
        "en": "English",
        "kn": "Kannada",
        "hi": "Hindi",
        "te": "Telugu",
        "ta": "Tamil",
        "ml": "Malayalam",
    }
    response_language = language_names.get(language, "English")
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
        f"Respond in {response_language}. Use natural, simple language suitable "
        "for a non-technical worker. Keep names, employee IDs, dates, amounts, "
        "and official product labels unchanged. Do not switch to English unless "
        "the user explicitly asks. "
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
            "Accept": "application/json",
            "User-Agent": "WorkGuard-AI/1.0",
        },
        method="POST",
    )
    try:
        timeout = max(3.0, min(float(os.environ.get("WORKGUARD_AI_TIMEOUT", "18")), 60.0))
        with urlopen(request, timeout=timeout) as response:
            result = json.loads(response.read().decode("utf-8"))

        answer = result["choices"][0]["message"]["content"]
        if isinstance(answer, str) and answer.strip():
            logger.info("WorkGuard generative AI request succeeded (model=%s).", model)
            return answer.strip()

        logger.error("Groq returned a response without usable message content (model=%s).", model)
    except HTTPError as exc:
        safe_message = _safe_provider_error(exc)
        logger.error("Groq API rejected the request (HTTP %s): %s", exc.code, safe_message)
    except URLError as exc:
        logger.error("Could not connect to Groq API (reason_type=%s).", type(exc.reason).__name__)
    except (TimeoutError, OSError) as exc:
        logger.error("Groq API request failed due to a network or timeout error (error_type=%s).", type(exc).__name__)
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.error("Groq API returned an invalid or unexpected response (error_type=%s).", type(exc).__name__)

    return None
