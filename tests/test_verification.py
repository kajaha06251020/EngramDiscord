from __future__ import annotations

import discord
import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from bot.cogs.verification import VerificationCog, VerifyView


class TestVerifyView:
    @pytest.mark.asyncio
    async def test_button_assigns_roles(self):
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        member = MagicMock(spec=discord.Member)
        member.roles = []
        member.add_roles = AsyncMock()
        member.send = AsyncMock()
        member.display_name = "TestUser"
        member.display_avatar = None
        interaction.user = member

        guild = MagicMock()
        guild.name = "Engram-AI"
        verified_role = MagicMock()
        verified_role.name = "Verified"
        community_role = MagicMock()
        community_role.name = "Community"
        guild.roles = [verified_role, community_role]
        interaction.guild = guild

        bot = MagicMock()
        bot.config = MagicMock()
        bot.config.load_state = MagicMock(return_value={"channel_ids": {}})
        bot.get_channel = MagicMock(return_value=None)
        interaction.client = bot

        view = VerifyView()
        button = view.children[0]
        await button.callback(interaction)

        member.add_roles.assert_called_once_with(verified_role, community_role)
        interaction.response.send_message.assert_called_once()
        assert interaction.response.send_message.call_args.kwargs.get("ephemeral") is True

    @pytest.mark.asyncio
    async def test_already_verified_user(self):
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        verified_role = MagicMock()
        verified_role.name = "Verified"
        member = MagicMock(spec=discord.Member)
        member.roles = [verified_role]
        interaction.user = member
        interaction.guild = MagicMock()
        interaction.guild.roles = [verified_role]

        view = VerifyView()
        button = view.children[0]
        await button.callback(interaction)

        member.add_roles.assert_not_called()
        interaction.response.send_message.assert_called_once()

    @pytest.mark.asyncio
    async def test_dm_failure_handled_silently(self):
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        member = MagicMock(spec=discord.Member)
        member.roles = []
        member.add_roles = AsyncMock()
        member.send = AsyncMock(side_effect=discord.Forbidden(MagicMock(), "Cannot send"))
        member.display_name = "TestUser"
        member.display_avatar = None
        interaction.user = member

        guild = MagicMock()
        guild.name = "Engram-AI"
        verified_role = MagicMock()
        verified_role.name = "Verified"
        community_role = MagicMock()
        community_role.name = "Community"
        guild.roles = [verified_role, community_role]
        interaction.guild = guild

        bot = MagicMock()
        bot.config = MagicMock()
        bot.config.load_state = MagicMock(return_value={"channel_ids": {}})
        bot.get_channel = MagicMock(return_value=None)
        interaction.client = bot

        view = VerifyView()
        button = view.children[0]
        await button.callback(interaction)
        member.add_roles.assert_called_once()


class TestVerifyViewWelcomeEmbed:
    @pytest.mark.asyncio
    async def test_welcome_embed_posted_on_verify(self):
        interaction = MagicMock()
        interaction.response = MagicMock()
        interaction.response.send_message = AsyncMock()
        member = MagicMock(spec=discord.Member)
        member.roles = []
        member.add_roles = AsyncMock()
        member.send = AsyncMock()
        member.display_name = "NewUser"
        member.display_avatar = MagicMock()
        member.display_avatar.url = "https://example.com/avatar.png"
        interaction.user = member

        guild = MagicMock()
        guild.name = "Engram-AI"
        verified_role = MagicMock()
        verified_role.name = "Verified"
        community_role = MagicMock()
        community_role.name = "Community"
        guild.roles = [verified_role, community_role]
        interaction.guild = guild

        welcome_channel = MagicMock()
        welcome_channel.send = AsyncMock()
        bot = MagicMock()
        bot.config = MagicMock()
        bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"welcome": 200, "self-introduction": 201, "role-select": 202}
        })
        bot.get_channel = MagicMock(return_value=welcome_channel)
        interaction.client = bot

        view = VerifyView()
        button = view.children[0]
        await button.callback(interaction)

        welcome_channel.send.assert_called_once()
        embed = welcome_channel.send.call_args.kwargs["embed"]
        assert "NewUser" in embed.title


class TestVerificationCog:
    @pytest.mark.asyncio
    async def test_postrules_sends_embeds(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={})
        mock_bot.config.save_state = MagicMock()

        ctx = MagicMock()
        ctx.send = AsyncMock(return_value=MagicMock(id=12345))

        cog = VerificationCog(mock_bot)
        await cog.postrules(ctx)
        ctx.send.assert_called_once()
        call_kwargs = ctx.send.call_args.kwargs
        assert "embeds" in call_kwargs
        assert "view" in call_kwargs

    @pytest.mark.asyncio
    async def test_postrules_saves_message_id(self, mock_bot):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"channel_ids": {"rules": 100}})
        mock_bot.config.save_state = MagicMock()

        msg = MagicMock()
        msg.id = 99999
        ctx = MagicMock()
        ctx.send = AsyncMock(return_value=msg)

        cog = VerificationCog(mock_bot)
        await cog.postrules(ctx)

        mock_bot.config.save_state.assert_called_once()
        saved = mock_bot.config.save_state.call_args[0][0]
        assert saved["rules_message_id"] == 99999
