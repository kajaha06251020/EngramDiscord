import hashlib
import hmac
import pytest
from bot.utils.webhook import verify_github_signature


class TestVerifyGitHubSignature:
    def _sign(self, secret: str, body: bytes) -> str:
        mac = hmac.new(secret.encode(), body, hashlib.sha256)
        return f"sha256={mac.hexdigest()}"

    def test_valid_signature(self):
        secret = "test-secret"
        body = b'{"action": "opened"}'
        sig = self._sign(secret, body)
        assert verify_github_signature(secret, body, sig) is True

    def test_invalid_signature(self):
        assert verify_github_signature("secret", b"body", "sha256=invalid") is False

    def test_missing_prefix(self):
        assert verify_github_signature("secret", b"body", "nope") is False

    def test_empty_signature(self):
        assert verify_github_signature("secret", b"body", "") is False
