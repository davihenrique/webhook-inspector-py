import json
import re
from typing import Any
from urllib.parse import parse_qs

CREDENTIAL_KEY_PATTERN = re.compile(
    r"(token|secret|key|password|credential|auth|client|consumer|signature|bearer|api|passwd|pwd)",
    re.IGNORECASE,
)

SENSITIVE_HEADER_NAMES = {
    "authorization",
    "proxy-authorization",
    "x-api-key",
    "x-auth-token",
    "x-access-token",
    "x-client-id",
    "x-client-secret",
    "api-key",
    "apikey",
    "token",
    "client-id",
    "client-secret",
    "oauth-token",
    "oauth-signature",
}


def is_credential_key(key: str) -> bool:
    return bool(CREDENTIAL_KEY_PATTERN.search(key))


def is_sensitive_header(name: str) -> bool:
    normalized = name.lower().replace("_", "-")
    if normalized in SENSITIVE_HEADER_NAMES:
        return True
    return is_credential_key(name)


def extract_from_headers(headers: Any) -> dict[str, str]:
    found: dict[str, str] = {}
    for name, value in headers.items():
        if is_sensitive_header(name):
            found[f"header.{name}"] = value
    return found


def extract_from_query(query_string: str) -> dict[str, str]:
    if not query_string:
        return {}

    found: dict[str, str] = {}
    for key, values in parse_qs(query_string, keep_blank_values=True).items():
        if not is_credential_key(key):
            continue
        found[f"query.{key}"] = values[-1] if values else ""
    return found


def _collect_from_json(value: Any, prefix: str, found: dict[str, str]) -> None:
    if isinstance(value, dict):
        for key, nested in value.items():
            path = f"{prefix}.{key}" if prefix else key
            if isinstance(nested, (dict, list)):
                _collect_from_json(nested, path, found)
            elif is_credential_key(key):
                found[f"body.{path}"] = _stringify(nested)
        return

    if isinstance(value, list):
        for index, item in enumerate(value):
            _collect_from_json(item, f"{prefix}[{index}]", found)


def extract_from_body(body_text: str, content_type: str | None) -> dict[str, str]:
    if not body_text.strip():
        return {}

    content_type = (content_type or "").split(";")[0].strip().lower()
    found: dict[str, str] = {}

    if content_type == "application/x-www-form-urlencoded":
        for key, values in parse_qs(body_text, keep_blank_values=True).items():
            if is_credential_key(key):
                found[f"body.{key}"] = values[-1] if values else ""
        return found

    parsed: Any | None = None
    if content_type == "application/json" or body_text.lstrip().startswith(("{", "[")):
        try:
            parsed = json.loads(body_text)
        except json.JSONDecodeError:
            parsed = None

    if parsed is not None:
        _collect_from_json(parsed, "", found)
        return found

    for match in re.finditer(
        r'"([^"]*(?:token|secret|key|password|credential|auth|client)[^"]*)"\s*:\s*"([^"]*)"',
        body_text,
        re.IGNORECASE,
    ):
        found[f"body.{match.group(1)}"] = match.group(2)

    return found


def _stringify(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, (dict, list)):
        return json.dumps(value, ensure_ascii=False)
    return str(value)


def format_credentials(credentials: dict[str, str]) -> str:
    if not credentials:
        return "(nenhuma credencial ou chave identificada)\n"

    lines = [f"{key}: {value}" for key, value in sorted(credentials.items())]
    return "\n".join(lines) + "\n"


def extract_all(headers: Any, query_string: str, body_text: str, content_type: str | None) -> dict[str, str]:
    credentials: dict[str, str] = {}
    credentials.update(extract_from_headers(headers))
    credentials.update(extract_from_query(query_string))
    credentials.update(extract_from_body(body_text, content_type))
    return credentials
