import pytest
from unittest.mock import AsyncMock, MagicMock
from bot.cogs.welcome import WelcomeCog


class TestWelcomeCog:
    @pytest.mark.asyncio
    async def test_sends_welcome_message(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {"welcome": 200}})
        welcome_channel = MagicMock()
        welcome_channel.send = AsyncMock()
        mock_bot.get_channel = MagicMock(return_value=welcome_channel)
        mock_member.guild = MagicMock()
        mock_member.guild.roles = []

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        welcome_channel.send.assert_called_once()
        assert welcome_channel.send.call_args.kwargs.get("embed") is not None

    @pytest.mark.asyncio
    async def test_assigns_community_role(self, mock_bot, mock_member):
        community_role = MagicMock()
        community_role.name = "Community"
        guild = MagicMock()
        guild.roles = [community_role]
        mock_member.guild = guild
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {}})
        mock_bot.get_channel = MagicMock(return_value=None)

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        mock_member.add_roles.assert_called_once_with(community_role)

    @pytest.mark.asyncio
    async def test_ignores_bots(self, mock_bot, mock_member):
        mock_member.bot = True
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {}})

        cog = WelcomeCog(mock_bot)
        await cog.on_member_join(mock_member)
        mock_member.add_roles.assert_not_called()
