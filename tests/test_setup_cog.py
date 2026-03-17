import pytest
import discord
from unittest.mock import AsyncMock, MagicMock
from bot.cogs.setup import SetupCog, ROLES, CATEGORIES


class TestSetupCogDefinitions:
    def test_roles_defined(self):
        names = [r["name"] for r in ROLES]
        assert "Admin" in names
        assert "Core Dev" in names
        assert "Contributor" in names
        assert "Tester" in names
        assert "Community" in names

    def test_categories_defined(self):
        cat_names = [c["name"] for c in CATEGORIES]
        for expected in ["WELCOME", "DEVELOPMENT", "REPORTS", "ANNOUNCEMENTS", "BOT & CI", "COMMUNITY", "INTERNAL", "VOICE"]:
            assert expected in cat_names


class TestSetupCogExecution:
    @pytest.mark.asyncio
    async def test_creates_roles(self, mock_bot, mock_guild):
        mock_bot.config = MagicMock()
        mock_bot.config.save_state = MagicMock()
        created_role = MagicMock()
        created_role.id = 500
        mock_guild.create_role = AsyncMock(return_value=created_role)
        cog = SetupCog(mock_bot)
        roles = await cog._create_roles(mock_guild)
        assert mock_guild.create_role.call_count == len(ROLES)

    @pytest.mark.asyncio
    async def test_creates_categories(self, mock_bot, mock_guild):
        mock_bot.config = MagicMock()
        mock_category = MagicMock()
        mock_category.id = 600
        mock_channel = MagicMock()
        mock_channel.id = 700
        mock_category.create_text_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_voice_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_forum = AsyncMock(return_value=mock_channel)
        mock_guild.create_category = AsyncMock(return_value=mock_category)
        mock_guild.default_role = MagicMock()
        cog = SetupCog(mock_bot)
        roles_map = {name: MagicMock() for name in ["Admin", "Core Dev", "Contributor", "Tester", "Community"]}
        await cog._create_categories(mock_guild, roles_map)
        assert mock_guild.create_category.call_count == len(CATEGORIES)
