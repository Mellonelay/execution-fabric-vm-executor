from __future__ import annotations

import copy
import re
from typing import Any


SECRET_KEY_RE = re.compile(r"(token|secret|password|api[_-]?key|private[_-]?key|bearer|credential)", re.IGNORECASE)
SECRET_VALUE_RE = re.compile(r"^(?:sk-[A-Za-z0-9_-]{8,}|[A-Za-z0-9/+]{32,}={0,2}|.{0,2}-----BEGIN .+-----)", re.IGNORECASE)


def _mask(value: Any) -> str:
    return "[REDACTED]" if value is not None else ""


def redact_payload(value: Any) -> Any:
    if isinstance(value, dict):
        redacted: dict[str, Any] = {}
        for key, item in value.items():
            if isinstance(key, str) and SECRET_KEY_RE.search(key):
                redacted[key] = _mask(item)
            else:
                redacted[key] = redact_payload(item)
        return redacted
    if isinstance(value, list):
        return [redact_payload(item) for item in value]
    if isinstance(value, str) and SECRET_VALUE_RE.match(value.strip()):
        return "[REDACTED]"
    return copy.deepcopy(value)
