# tests/test_github_cog.py
import json
import hashlib
import hmac

import discord
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bot.cogs.github import GitHubCog, _calc_duration


def _sign(secret: str, body: bytes) -> str:
    mac = hmac.new(secret.encode(), body, hashlib.sha256)
    return f"sha256={mac.hexdigest()}"


class TestGitHubCog:
    def _make_cog(self, mock_bot):
        mock_bot.config.github_webhook_secret = "test-secret"
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {
                "github-feed": 200, "issue-tracker": 201,
                "ci-cd": 202, "changelog": 203,
            }
        })
        feed_ch = MagicMock()
        feed_ch.send = AsyncMock()
        issue_ch = MagicMock()
        issue_ch.send = AsyncMock()
        ci_ch = MagicMock()
        ci_ch.send = AsyncMock()
        changelog_ch = MagicMock()
        changelog_ch.send = AsyncMock()

        def get_ch(cid):
            return {200: feed_ch, 201: issue_ch, 202: ci_ch, 203: changelog_ch}.get(cid)

        mock_bot.get_channel = MagicMock(side_effect=get_ch)
        cog = GitHubCog(mock_bot)
        cog._feed_channel = feed_ch
        cog._issue_channel = issue_ch
        cog._ci_channel = ci_ch
        cog._changelog_channel = changelog_ch
        cog._queue.put = AsyncMock()
        return cog

    @pytest.mark.asyncio
    async def test_push_event_enqueues_to_feed(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "ref": "refs/heads/main",
            "pusher": {"name": "alice"},
            "commits": [
                {"id": "abc1234567", "message": "fix: bug", "url": "https://example.com/abc"},
            ],
            "compare": "https://example.com/compare",
        }
        await cog._handle_event("push", payload)
        cog._queue.put.assert_called_once()
        key, event = cog._queue.put.call_args.args
        assert key == "feed"
        assert event["embed"] is not None

    @pytest.mark.asyncio
    async def test_issue_event_enqueues_to_issue(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "action": "opened",
            "issue": {
                "title": "Bug found",
                "html_url": "https://github.com/org/repo/issues/1",
                "user": {"login": "bob"},
                "body": "Steps to reproduce...",
            },
        }
        await cog._handle_event("issues", payload)
        cog._queue.put.assert_called_once()
        key, _ = cog._queue.put.call_args.args
        assert key == "issue"

    @pytest.mark.asyncio
    async def test_pr_event_enqueues_to_feed(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "action": "opened",
            "pull_request": {
                "title": "Add feature",
                "html_url": "https://github.com/org/repo/pull/1",
                "user": {"login": "carol"},
                "body": "New feature",
            },
        }
        await cog._handle_event("pull_request", payload)
        cog._queue.put.assert_called_once()
        key, _ = cog._queue.put.call_args.args
        assert key == "feed"

    @pytest.mark.asyncio
    async def test_workflow_run_success(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "action": "completed",
            "workflow_run": {
                "name": "Tests",
                "conclusion": "success",
                "head_branch": "main",
                "html_url": "https://github.com/actions/runs/1",
                "run_started_at": "2026-03-17T10:00:00Z",
                "updated_at": "2026-03-17T10:02:30Z",
            },
        }
        await cog._handle_event("workflow_run", payload)
        cog._queue.put.assert_called_once()
        key, event = cog._queue.put.call_args.args
        assert key == "ci"
        assert event["embed"].color == discord.Color.green()

    @pytest.mark.asyncio
    async def test_workflow_run_failure(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "action": "completed",
            "workflow_run": {
                "name": "Tests",
                "conclusion": "failure",
                "head_branch": "feature/x",
                "html_url": "https://github.com/actions/runs/2",
                "run_started_at": "2026-03-17T10:00:00Z",
                "updated_at": "2026-03-17T10:01:10Z",
            },
        }
        await cog._handle_event("workflow_run", payload)
        cog._queue.put.assert_called_once()
        key, event = cog._queue.put.call_args.args
        assert key == "ci"
        assert event["embed"].color == discord.Color.red()

    @pytest.mark.asyncio
    async def test_workflow_run_ignores_non_completed(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {"action": "requested", "workflow_run": {"name": "Tests"}}
        await cog._handle_event("workflow_run", payload)
        cog._queue.put.assert_not_called()

    @pytest.mark.asyncio
    async def test_release_event_enqueues_to_changelog(self, mock_bot):
        cog = self._make_cog(mock_bot)
        payload = {
            "action": "published",
            "release": {
                "tag_name": "v0.2.0",
                "name": "v0.2.0 Release",
                "html_url": "https://github.com/org/repo/releases/tag/v0.2.0",
                "body": "What's new...",
            },
        }
        await cog._handle_event("release", payload)
        cog._queue.put.assert_called_once()
        key, _ = cog._queue.put.call_args.args
        assert key == "changelog"

    def test_invalid_signature(self, mock_bot):
        cog = self._make_cog(mock_bot)
        assert cog._verify(b'{"test": true}', "sha256=invalid") is False

    def test_valid_signature(self, mock_bot):
        cog = self._make_cog(mock_bot)
        body = b'{"test": true}'
        sig = _sign("test-secret", body)
        assert cog._verify(body, sig) is True


class TestCalcDuration:
    def test_normal(self):
        assert _calc_duration("2026-03-17T10:00:00Z", "2026-03-17T10:02:30Z") == "2m 30s"

    def test_invalid_format(self):
        assert _calc_duration("bad", "data") == "unknown"


class TestWebhookHandler:
    """Test the aiohttp handle_webhook HTTP handler directly."""

    @pytest.mark.asyncio
    async def test_valid_push_returns_200(self, mock_bot):
        mock_bot.config.github_webhook_secret = "secret"
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {}})
        cog = GitHubCog(mock_bot)
        cog._queue.put = AsyncMock()

        body = json.dumps({"ref": "refs/heads/main", "pusher": {"name": "a"}, "commits": [], "compare": ""}).encode()
        sig = _sign("secret", body)
        request = MagicMock()
        request.read = AsyncMock(return_value=body)
        request.headers = {"X-Hub-Signature-256": sig, "X-GitHub-Event": "push"}

        resp = await cog.handle_webhook(request)
        assert resp.status == 200

    @pytest.mark.asyncio
    async def test_invalid_sig_returns_403(self, mock_bot):
        mock_bot.config.github_webhook_secret = "secret"
        cog = GitHubCog(mock_bot)

        request = MagicMock()
        request.read = AsyncMock(return_value=b'{}')
        request.headers = {"X-Hub-Signature-256": "sha256=wrong", "X-GitHub-Event": "push"}

        resp = await cog.handle_webhook(request)
        assert resp.status == 403

    @pytest.mark.asyncio
    async def test_bad_json_returns_400(self, mock_bot):
        mock_bot.config.github_webhook_secret = "secret"
        cog = GitHubCog(mock_bot)

        body = b'not json'
        sig = _sign("secret", body)
        request = MagicMock()
        request.read = AsyncMock(return_value=body)
        request.headers = {"X-Hub-Signature-256": sig, "X-GitHub-Event": "push"}

        resp = await cog.handle_webhook(request)
        assert resp.status == 400
