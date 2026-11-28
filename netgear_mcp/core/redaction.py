"""Secret redaction for router output (single source of the secret-key regex)."""

import re

SECRET_KEY = re.compile(r"key|passphrase|password|configfile|psk|secret|pwd|token", re.I)
REDACTED = "<redacted>"


def redact(value, reveal: bool):
    """Recursively replace values under secret-looking keys unless `reveal`."""
    if reveal:
        return value
    if isinstance(value, dict):
        return {
            k: REDACTED if isinstance(k, str) and SECRET_KEY.search(k) else redact(v, reveal)
            for k, v in value.items()
        }
    if isinstance(value, list):
        return [redact(v, reveal) for v in value]
    return value
