from __future__ import annotations

import discord
import pytest
from unittest.mock import AsyncMock, MagicMock

from bot.cogs.audit_log import AuditLogCog


class TestAuditLogCog:
    @pytest.fixture
    def cog_with_log_channel(self, mock_bot):
        log_channel = MagicMock(spec=discord.TextChannel)
        log_channel.send = AsyncMock()
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={
            "channel_ids": {"bot-logs": 200}
        })
        mock_bot.get_channel = MagicMock(return_value=log_channel)
        mock_bot.user = MagicMock()
        mock_bot.user.id = 100
        cog = AuditLogCog(mock_bot)
        return cog, log_channel

    @pytest.mark.asyncio
    async def test_message_delete_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        message = MagicMock(spec=discord.Message)
        message.author = MagicMock()
        message.author.id = 300
        message.author.bot = False
        message.content = "deleted message"
        message.channel = MagicMock()
        message.channel.name = "general"
        await cog.on_message_delete(message)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.red()

    @pytest.mark.asyncio
    async def test_message_edit_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        before = MagicMock(spec=discord.Message)
        before.author = MagicMock()
        before.author.id = 300
        before.author.bot = False
        before.content = "before text"
        before.channel = MagicMock()
        before.channel.name = "general"
        after = MagicMock(spec=discord.Message)
        after.content = "after text"
        after.channel = before.channel
        await cog.on_message_edit(before, after)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.yellow()

    @pytest.mark.asyncio
    async def test_edit_same_content_ignored(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        before = MagicMock(spec=discord.Message)
        before.author = MagicMock()
        before.author.id = 300
        before.author.bot = False
        before.content = "same"
        before.channel = MagicMock()
        after = MagicMock(spec=discord.Message)
        after.content = "same"
        after.channel = before.channel
        await cog.on_message_edit(before, after)
        log_ch.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_bot_messages_excluded(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        message = MagicMock(spec=discord.Message)
        message.author = MagicMock()
        message.author.id = 100
        message.content = "bot message"
        message.channel = MagicMock()
        await cog.on_message_delete(message)
        log_ch.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_member_ban_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        guild = MagicMock(spec=discord.Guild)
        user = MagicMock(spec=discord.User)
        user.id = 400
        user.name = "BannedUser"
        await cog.on_member_ban(guild, user)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.dark_red()

    @pytest.mark.asyncio
    async def test_member_unban_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        guild = MagicMock(spec=discord.Guild)
        user = MagicMock(spec=discord.User)
        user.id = 400
        user.name = "UnbannedUser"
        await cog.on_member_unban(guild, user)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.green()

    @pytest.mark.asyncio
    async def test_role_change_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        role_a = MagicMock()
        role_a.name = "Verified"
        before = MagicMock(spec=discord.Member)
        before.roles = []
        before.id = 300
        before.name = "TestUser"
        after = MagicMock(spec=discord.Member)
        after.roles = [role_a]
        after.id = 300
        after.name = "TestUser"
        await cog.on_member_update(before, after)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.blue()

    @pytest.mark.asyncio
    async def test_no_role_change_ignored(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        role_a = MagicMock()
        before = MagicMock(spec=discord.Member)
        before.roles = [role_a]
        after = MagicMock(spec=discord.Member)
        after.roles = [role_a]
        await cog.on_member_update(before, after)
        log_ch.send.assert_not_called()

    @pytest.mark.asyncio
    async def test_channel_create_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        channel = MagicMock(spec=discord.TextChannel)
        channel.name = "new-channel"
        channel.id = 999
        await cog.on_guild_channel_create(channel)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.green()

    @pytest.mark.asyncio
    async def test_channel_delete_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        channel = MagicMock(spec=discord.TextChannel)
        channel.name = "deleted-channel"
        channel.id = 999
        await cog.on_guild_channel_delete(channel)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.red()

    @pytest.mark.asyncio
    async def test_invite_create_logged(self, cog_with_log_channel):
        cog, log_ch = cog_with_log_channel
        invite = MagicMock(spec=discord.Invite)
        invite.inviter = MagicMock()
        invite.inviter.name = "Inviter"
        invite.inviter.id = 500
        invite.code = "abc123"
        invite.channel = MagicMock()
        invite.channel.name = "general"
        await cog.on_invite_create(invite)
        log_ch.send.assert_called_once()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert embed.color == discord.Color.blurple()
