from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock

import discord
import pytest


@pytest.fixture
def mock_bot():
    bot = MagicMock()
    bot.user = MagicMock()
    bot.user.name = "EngramBot"
    bot.user.id = 100
    bot.guilds = []
    bot.get_channel = MagicMock(return_value=None)
    bot.wait_until_ready = AsyncMock()
    bot.tree = MagicMock()
    bot.tree.sync = AsyncMock()
    return bot


@pytest.fixture
def mock_guild():
    guild = MagicMock(spec=discord.Guild)
    guild.id = 123456
    guild.name = "Engram-AI"
    guild.categories = []
    guild.roles = [MagicMock(name="@everyone", id=0)]
    guild.create_category = AsyncMock()
    guild.create_role = AsyncMock()
    guild.me = MagicMock()
    guild.me.guild_permissions = discord.Permissions.all()
    return guild


@pytest.fixture
def mock_text_channel():
    channel = MagicMock(spec=discord.TextChannel)
    channel.id = 200
    channel.name = "bot-logs"
    channel.send = AsyncMock()
    return channel


@pytest.fixture
def mock_member():
    member = MagicMock(spec=discord.Member)
    member.id = 300
    member.name = "TestUser"
    member.display_name = "TestUser"
    member.add_roles = AsyncMock()
    member.remove_roles = AsyncMock()
    member.bot = False
    return member
