import discord
import pytest
from bot.utils.embeds import (
    log_embed, github_pr_embed, github_push_embed, github_issue_embed,
    ci_result_embed, github_release_embed, engram_query_embed, engram_status_embed,
)


class TestLogEmbed:
    def test_info_level(self):
        embed = log_embed("INFO", "Bot started", "All cogs loaded")
        assert embed.color == discord.Color.green()
        assert "INFO" in embed.title
        assert "Bot started" in embed.title
        assert embed.description == "All cogs loaded"

    def test_warn_level(self):
        embed = log_embed("WARN", "Rate limit", "Approaching limit")
        assert embed.color == discord.Color.yellow()

    def test_error_level(self):
        embed = log_embed("ERROR", "Connection failed", "Timeout")
        assert embed.color == discord.Color.red()


class TestGitHubEmbeds:
    def test_pr_embed_opened(self):
        embed = github_pr_embed(action="opened", title="Add feature X", url="https://github.com/org/repo/pull/1", user="alice", body="Description here")
        assert embed.url == "https://github.com/org/repo/pull/1"
        assert "alice" in embed.description

    def test_push_embed(self):
        commits = [{"id": "abc1234", "message": "fix: bug", "url": "https://github.com/commit/abc1234"}]
        embed = github_push_embed(branch="main", pusher="bob", commits=commits, compare_url="https://github.com/compare")
        assert "main" in embed.title
        assert "fix: bug" in embed.description

    def test_issue_embed(self):
        embed = github_issue_embed(action="opened", title="Bug report", url="https://github.com/org/repo/issues/5", user="carol", body="Steps to reproduce...")
        assert "carol" in embed.description


    def test_release_embed(self):
        embed = github_release_embed(tag="v0.2.0", name="v0.2.0 Release", url="https://github.com/org/repo/releases/tag/v0.2.0", body="What's new...")
        assert embed.color == discord.Color.gold()
        assert "v0.2.0" in embed.title


class TestCIEmbed:
    def test_success(self):
        embed = ci_result_embed(workflow="Tests", status="success", branch="main", url="https://github.com/actions/runs/1", duration="2m 30s")
        assert embed.color == discord.Color.green()

    def test_failure(self):
        embed = ci_result_embed(workflow="Tests", status="failure", branch="main", url="https://github.com/actions/runs/2", duration="1m 10s")
        assert embed.color == discord.Color.red()


class TestEngramEmbeds:
    def test_query_embed(self):
        results = [{"action": "used pytest", "outcome": "tests passed", "valence": 0.8}, {"action": "skipped tests", "outcome": "bug in prod", "valence": -0.7}]
        embed = engram_query_embed("testing", results)
        assert "testing" in embed.title.lower()

    def test_status_embed(self):
        stats = {"total_experiences": 42, "total_skills": 7, "unapplied_skills": 2}
        embed = engram_status_embed(stats)
        assert "42" in embed.description


from bot.utils.embeds import audit_log_embed, filter_log_embed


class TestAuditLogEmbed:
    def test_returns_embed_with_correct_color(self):
        embed = audit_log_embed(
            event_type="Message Deleted",
            color=discord.Color.red(),
            user="TestUser (ID: 123)",
            channel="#general",
            details="Message content here",
        )
        assert isinstance(embed, discord.Embed)
        assert embed.color == discord.Color.red()
        assert "Message Deleted" in embed.title
        assert "TestUser" in embed.description

    def test_truncates_long_details(self):
        long_details = "x" * 1500
        embed = audit_log_embed(
            event_type="Message Edited",
            color=discord.Color.yellow(),
            user="TestUser (ID: 123)",
            channel="#general",
            details=long_details,
        )
        assert len(embed.description) < 1200


class TestFilterLogEmbed:
    def test_spam_log(self):
        embed = filter_log_embed(
            trigger="Flood",
            user="Spammer (ID: 456)",
            channel="#general",
            action="5min timeout",
        )
        assert isinstance(embed, discord.Embed)
        assert embed.color == discord.Color.red()
        assert "Flood" in embed.title or "Flood" in embed.description

    def test_ngword_log(self):
        embed = filter_log_embed(
            trigger="Filtered word",
            user="User (ID: 789)",
            channel="#help",
            action="Message deleted",
            color=discord.Color.yellow(),
        )
        assert isinstance(embed, discord.Embed)
        assert embed.color == discord.Color.yellow()
