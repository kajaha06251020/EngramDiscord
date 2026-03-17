from __future__ import annotations

import asyncio
from collections import deque
from datetime import datetime, timedelta

import discord
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.cogs.content_filter import ContentFilterCog


def _make_message(author_id=1, content="hello", bot=False, roles=None):
    msg = MagicMock(spec=discord.Message)
    msg.author = MagicMock(spec=discord.Member)
    msg.author.id = author_id
    msg.author.bot = bot
    msg.author.roles = roles or []
    msg.author.timeout = AsyncMock()
    msg.author.send = AsyncMock()
    msg.content = content
    msg.mentions = []
    msg.channel = MagicMock()
    msg.channel.name = "general"
    msg.delete = AsyncMock()
    msg.guild = MagicMock()
    msg.guild.vanity_url_code = None
    return msg


class TestAdminExemption:
    @pytest.mark.asyncio
    async def test_admin_exempt_from_all_checks(self, mock_bot):
        admin_role = MagicMock()
        admin_role.name = "Admin"
        msg = _make_message(roles=[admin_role], content="discord.gg/spam")
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["spam"]})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        await cog.on_message(msg)
        msg.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_core_dev_exempt(self, mock_bot):
        core_dev_role = MagicMock()
        core_dev_role.name = "Core Dev"
        msg = _make_message(roles=[core_dev_role], content="discord.gg/spam")
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": []})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        await cog.on_message(msg)
        msg.delete.assert_not_called()


class TestBotExemption:
    @pytest.mark.asyncio
    async def test_bot_messages_ignored(self, mock_bot):
        msg = _make_message(bot=True)
        mock_bot.config = MagicMock()
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100

        cog = ContentFilterCog(mock_bot)
        await cog.on_message(msg)
        msg.delete.assert_not_called()


class TestFloodDetection:
    @pytest.mark.asyncio
    async def test_flood_triggers_on_five_messages(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": [], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        now = datetime.utcnow()
        cog._timestamps[42] = deque(
            [now - timedelta(seconds=i) for i in range(4, 0, -1)],
            maxlen=5,
        )
        msg = _make_message(author_id=42, content="spam")
        await cog.on_message(msg)
        msg.author.timeout.assert_called_once()

    @pytest.mark.asyncio
    async def test_no_flood_under_threshold(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": [], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        now = datetime.utcnow()
        cog._timestamps[42] = deque([now - timedelta(seconds=1)], maxlen=5)
        msg = _make_message(author_id=42, content="hello")
        await cog.on_message(msg)
        msg.author.timeout.assert_not_called()


class TestMassMention:
    @pytest.mark.asyncio
    async def test_mass_mention_deletes(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": [], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="hey everyone")
        msg.mentions = [MagicMock() for _ in range(6)]
        await cog.on_message(msg)
        msg.delete.assert_called_once()


class TestInviteLinks:
    @pytest.mark.asyncio
    async def test_invite_link_deleted(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": [], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="Join my server discord.gg/abc123")
        msg.guild.vanity_url_code = None
        await cog.on_message(msg)
        msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_own_server_invite_allowed(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": [], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="Our link: discord.gg/engram-ai")
        msg.guild.vanity_url_code = "engram-ai"
        await cog.on_message(msg)
        msg.delete.assert_not_called()


class TestNGWordFilter:
    @pytest.mark.asyncio
    async def test_filtered_word_deletes_message(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="This is a badword here")
        await cog.on_message(msg)
        msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_case_insensitive(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="This is BADWORD")
        await cog.on_message(msg)
        msg.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_word_boundary_matching(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["bad"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg_match = _make_message(content="that is bad")
        await cog.on_message(msg_match)
        msg_match.delete.assert_called_once()

    @pytest.mark.asyncio
    async def test_word_boundary_no_match(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["bad"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="badge is fine")
        await cog.on_message(msg)
        msg.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_special_chars_escaped(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["bad.word"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg_no_match = _make_message(content="badXword")
        await cog.on_message(msg_no_match)
        msg_no_match.delete.assert_not_called()

    @pytest.mark.asyncio
    async def test_dm_sent_on_filter(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="badword")
        await cog.on_message(msg)
        msg.author.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_dm_failure_handled(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"], "channel_ids": {}})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = ContentFilterCog(mock_bot)
        msg = _make_message(content="badword")
        msg.author.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(), "DMs closed"))
        await cog.on_message(msg)
        msg.delete.assert_called_once()


class TestFilterSlashCommands:
    @pytest.mark.asyncio
    async def test_filter_add(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": []})
        mock_bot.config.save_state = MagicMock()
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_add.callback(cog, interaction, word="BadWord")
        mock_bot.config.save_state.assert_called_once()
        saved = mock_bot.config.save_state.call_args[0][0]
        assert "badword" in saved["filter_words"]

    @pytest.mark.asyncio
    async def test_filter_add_duplicate(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"]})
        mock_bot.config.save_state = MagicMock()
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_add.callback(cog, interaction, word="BadWord")
        mock_bot.config.save_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_filter_remove(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["badword"]})
        mock_bot.config.save_state = MagicMock()
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_remove.callback(cog, interaction, word="badword")
        mock_bot.config.save_state.assert_called_once()
        saved = mock_bot.config.save_state.call_args[0][0]
        assert "badword" not in saved["filter_words"]

    @pytest.mark.asyncio
    async def test_filter_remove_nonexistent(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": []})
        mock_bot.config.save_state = MagicMock()
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_remove.callback(cog, interaction, word="nope")
        mock_bot.config.save_state.assert_not_called()

    @pytest.mark.asyncio
    async def test_filter_list_shows_words(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": ["a", "b"]})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_list.callback(cog, interaction)
        interaction.response.send_message.assert_called_once()
        call_text = str(interaction.response.send_message.call_args)
        assert "a" in call_text and "b" in call_text

    @pytest.mark.asyncio
    async def test_filter_list_empty(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"filter_words": []})
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        cog = ContentFilterCog(mock_bot)
        await cog.filter_list.callback(cog, interaction)
        call_text = str(interaction.response.send_message.call_args)
        assert "empty" in call_text.lower()
