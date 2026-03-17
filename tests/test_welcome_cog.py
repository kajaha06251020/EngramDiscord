import pytest
from unittest.mock import AsyncMock, MagicMock

import discord
from bot.cogs.welcome import WelcomeCog


class TestWelcomeCog:
    @pytest.mark.asyncio
    async def test_does_not_assign_roles(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"rules": 300}
        })
        mock_member.guild = MagicMock()
        mock_member.guild.name = "Engram-AI"
        mock_member.guild.roles = []

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        mock_member.add_roles.assert_not_called()

    @pytest.mark.asyncio
    async def test_sends_dm_with_rules_link(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"rules": 300}
        })
        mock_member.guild = MagicMock()
        mock_member.guild.name = "Engram-AI"

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        mock_member.send.assert_called_once()
        dm_text = mock_member.send.call_args[0][0]
        assert "300" in dm_text  # rules channel ID
        assert "Engram-AI" in dm_text

    @pytest.mark.asyncio
    async def test_dm_failure_handled_silently(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"rules": 300}
        })
        mock_member.guild = MagicMock()
        mock_member.guild.name = "Engram-AI"
        mock_member.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(), "DMs closed"))

        cog = WelcomeCog(mock_bot)
        # Should not raise
        await cog.on_member_join(mock_member)

    @pytest.mark.asyncio
    async def test_ignores_bots(self, mock_bot, mock_member):
        mock_member.bot = True
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {}})

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        mock_member.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_no_welcome_embed_posted(self, mock_bot, mock_member):
        """Welcome embed is now posted by VerifyView, not on_member_join."""
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"welcome": 200, "rules": 300}
        })
        welcome_channel = MagicMock()
        welcome_channel.send = AsyncMock()
        mock_bot.get_channel = MagicMock(return_value=welcome_channel)
        mock_member.guild = MagicMock()
        mock_member.guild.name = "Engram-AI"

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        welcome_channel.send.assert_not_called()
