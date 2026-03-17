from __future__ import annotations

import hashlib
import hmac


def verify_github_signature(secret: str, body: bytes, signature: str) -> bool:
    if not signature.startswith("sha256="):
        return False
    expected = hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()
    received = signature[7:]
    return hmac.compare_digest(expected, received)
