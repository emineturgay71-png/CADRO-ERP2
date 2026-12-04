"""Structured, secret-sanitized audit events for the CADRO control plane."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import Any

SENSITIVE_PARTS = ("password", "secret", "token", "signature", "api_key", "private_key", "authorization")


def sanitize(value: Any) -> Any:
    """Return JSON-safe audit data without credentials or tokens."""
    if isinstance(value, Mapping):
        return {
            str(key): "[REDACTED]" if any(part in str(key).lower() for part in SENSITIVE_PARTS) else sanitize(item)
            for key, item in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [sanitize(item) for item in value]
    if isinstance(value, (str, int, float, bool)) or value is None:
        return value
    return str(value)


def serialize_details(details: Mapping[str, Any] | None) -> str:
    """Serialize sanitized details deterministically for storage and inspection."""
    return json.dumps(sanitize(details or {}), ensure_ascii=False, sort_keys=True, separators=(",", ":"))
