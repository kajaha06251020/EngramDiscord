# bot/cogs/github.py
from __future__ import annotations

import asyncio
import json
import logging
from datetime import datetime

import discord
from aiohttp import web
from discord.ext import commands

from bot.utils.embeds import (
    github_pr_embed, github_push_embed, github_issue_embed,
    ci_result_embed, github_release_embed,
)
from bot.utils.webhook import verify_github_signature
from bot.utils.queue import EventQueue

logger = logging.getLogger("engram-bot.github")

_CHANNEL_MAP = {
    "feed": "_feed_channel",
    "issue": "_issue_channel",
    "ci": "_ci_channel",
    "changelog": "_changelog_channel",
}


def _calc_duration(started: str, ended: str) -> str:
    try:
        fmt = "%Y-%m-%dT%H:%M:%SZ"
        start = datetime.strptime(started, fmt)
        end = datetime.strptime(ended, fmt)
        delta = end - start
        minutes, seconds = divmod(int(delta.total_seconds()), 60)
        return f"{minutes}m {seconds}s"
    except (ValueError, TypeError):
        return "unknown"


class GitHubCog(commands.Cog, name="GitHub"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._feed_channel: discord.TextChannel | None = None
        self._issue_channel: discord.TextChannel | None = None
        self._ci_channel: discord.TextChannel | None = None
        self._changelog_channel: discord.TextChannel | None = None
        self._queue = EventQueue(callback=self._send_embed, interval=1.2)
        self._queue_task: asyncio.Task | None = None

    async def _send_embed(self, channel_key: str, event: dict) -> None:
        attr = _CHANNEL_MAP.get(channel_key)
        channel = getattr(self, attr, None) if attr else None
        if channel:
            try:
                await channel.send(embed=event["embed"])
            except discord.HTTPException as e:
                logger.error("Failed to send to %s: %s", channel_key, e)

    @commands.Cog.listener()
    async def on_ready(self) -> None:
        state = self.bot.config.load_state()
        ch_ids = state.get("channel_ids", {})
        self._feed_channel = self.bot.get_channel(ch_ids.get("github-feed"))
        self._issue_channel = self.bot.get_channel(ch_ids.get("issue-tracker"))
        self._ci_channel = self.bot.get_channel(ch_ids.get("ci-cd"))
        self._changelog_channel = self.bot.get_channel(ch_ids.get("changelog"))

        # Register single webhook route for all GitHub events
        if hasattr(self.bot, "_webhook_app"):
            self.bot._webhook_app.router.add_post("/webhook/github", self.handle_webhook)

        # Start the rate-limited queue consumer
        self._queue_task = asyncio.create_task(self._queue.start())

    def _verify(self, body: bytes, signature: str) -> bool:
        return verify_github_signature(
            self.bot.config.github_webhook_secret, body, signature,
        )

    async def handle_webhook(self, request: web.Request) -> web.Response:
        body = await request.read()
        signature = request.headers.get("X-Hub-Signature-256", "")

        if not self._verify(body, signature):
            logger.warning("Invalid webhook signature")
            return web.Response(status=403, text="Invalid signature")

        event_type = request.headers.get("X-GitHub-Event", "")
        try:
            payload = json.loads(body)
        except json.JSONDecodeError:
            return web.Response(status=400, text="Invalid JSON")

        await self._handle_event(event_type, payload)
        return web.Response(status=200, text="OK")

    async def _handle_event(self, event_type: str, payload: dict) -> None:
        if event_type == "push":
            await self._on_push(payload)
        elif event_type == "pull_request":
            await self._on_pr(payload)
        elif event_type == "issues":
            await self._on_issue(payload)
        elif event_type == "workflow_run":
            await self._on_workflow_run(payload)
        elif event_type == "release":
            await self._on_release(payload)

    async def _on_push(self, payload: dict) -> None:
        if not self._feed_channel:
            return
        branch = payload.get("ref", "").replace("refs/heads/", "")
        embed = github_push_embed(
            branch=branch,
            pusher=payload.get("pusher", {}).get("name", "unknown"),
            commits=payload.get("commits", []),
            compare_url=payload.get("compare", ""),
        )
        await self._queue.put("feed", {"embed": embed})

    async def _on_pr(self, payload: dict) -> None:
        if not self._feed_channel:
            return
        pr = payload.get("pull_request", {})
        embed = github_pr_embed(
            action=payload.get("action", ""),
            title=pr.get("title", ""),
            url=pr.get("html_url", ""),
            user=pr.get("user", {}).get("login", "unknown"),
            body=pr.get("body"),
        )
        await self._queue.put("feed", {"embed": embed})

    async def _on_issue(self, payload: dict) -> None:
        if not self._issue_channel:
            return
        issue = payload.get("issue", {})
        embed = github_issue_embed(
            action=payload.get("action", ""),
            title=issue.get("title", ""),
            url=issue.get("html_url", ""),
            user=issue.get("user", {}).get("login", "unknown"),
            body=issue.get("body"),
        )
        await self._queue.put("issue", {"embed": embed})

    async def _on_workflow_run(self, payload: dict) -> None:
        if payload.get("action") != "completed":
            return
        if not self._ci_channel:
            return
        run = payload.get("workflow_run", {})
        duration = _calc_duration(
            run.get("run_started_at", ""),
            run.get("updated_at", ""),
        )
        embed = ci_result_embed(
            workflow=run.get("name", "Unknown"),
            status=run.get("conclusion", "unknown"),
            branch=run.get("head_branch", "unknown"),
            url=run.get("html_url", ""),
            duration=duration,
        )
        await self._queue.put("ci", {"embed": embed})

    async def _on_release(self, payload: dict) -> None:
        if payload.get("action") != "published":
            return
        if not self._changelog_channel:
            return
        release = payload.get("release", {})
        embed = github_release_embed(
            tag=release.get("tag_name", ""),
            name=release.get("name", ""),
            url=release.get("html_url", ""),
            body=release.get("body"),
        )
        await self._queue.put("changelog", {"embed": embed})

    async def cog_unload(self) -> None:
        self._queue.stop()
        if self._queue_task:
            self._queue_task.cancel()


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(GitHubCog(bot))
