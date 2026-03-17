import pytest
import discord
from unittest.mock import AsyncMock, MagicMock
from bot.cogs.setup import SetupCog, ROLES, CATEGORIES, _build_overwrites, _can_post


class TestSetupCogDefinitions:
    def test_roles_defined(self):
        names = [r["name"] for r in ROLES]
        assert "Admin" in names
        assert "Core Dev" in names
        assert "Contributor" in names
        assert "Tester" in names
        assert "Verified" in names
        assert "Community" in names

    def test_roles_count(self):
        assert len(ROLES) == 6

    def test_verified_position(self):
        names = [r["name"] for r in ROLES]
        assert names.index("Verified") < names.index("Community")
        assert names.index("Tester") < names.index("Verified")

    def test_categories_defined(self):
        cat_names = [c["name"] for c in CATEGORIES]
        for expected in ["WELCOME", "DEVELOPMENT", "REPORTS", "ANNOUNCEMENTS", "BOT & CI", "COMMUNITY", "INTERNAL", "VOICE"]:
            assert expected in cat_names


class TestBuildOverwrites:
    @pytest.fixture
    def roles_and_default(self):
        default_role = MagicMock(name="@everyone")
        roles = {}
        for name in ["Admin", "Core Dev", "Contributor", "Tester", "Verified", "Community"]:
            r = MagicMock()
            r.name = name
            roles[name] = r
        return roles, default_role

    def test_welcome_everyone_can_view(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("WELCOME", roles, default_role)
        assert ow[default_role].read_messages is True
        assert ow[default_role].send_messages is False

    def test_development_everyone_hidden(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("DEVELOPMENT", roles, default_role)
        assert ow[default_role].read_messages is False

    def test_development_verified_view_only(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("DEVELOPMENT", roles, default_role)
        assert ow[roles["Verified"]].read_messages is True
        assert ow[roles["Verified"]].send_messages is False

    def test_community_everyone_hidden(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("COMMUNITY", roles, default_role)
        assert ow[default_role].read_messages is False

    def test_community_verified_can_post(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("COMMUNITY", roles, default_role)
        assert ow[roles["Verified"]].read_messages is True
        assert ow[roles["Verified"]].send_messages is True

    def test_internal_verified_not_present(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("INTERNAL", roles, default_role)
        assert roles["Verified"] not in ow

    def test_reports_everyone_hidden(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("REPORTS", roles, default_role)
        assert ow[default_role].read_messages is False

    def test_reports_verified_can_post(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("REPORTS", roles, default_role)
        assert ow[roles["Verified"]].read_messages is True
        assert ow[roles["Verified"]].send_messages is True

    def test_announcements_everyone_hidden(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("ANNOUNCEMENTS", roles, default_role)
        assert ow[default_role].read_messages is False

    def test_announcements_verified_view_only(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("ANNOUNCEMENTS", roles, default_role)
        assert ow[roles["Verified"]].read_messages is True
        assert ow[roles["Verified"]].send_messages is False

    def test_voice_verified_can_connect(self, roles_and_default):
        roles, default_role = roles_and_default
        ow = _build_overwrites("VOICE", roles, default_role)
        assert ow[roles["Verified"]].connect is True
        assert ow[roles["Verified"]].read_messages is True


class TestSetupCogExecution:
    @pytest.mark.asyncio
    async def test_creates_roles(self, mock_bot, mock_guild):
        mock_bot.config = MagicMock()
        mock_bot.config.save_state = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={})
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
        mock_channel = MagicMock(spec=discord.TextChannel)
        mock_channel.id = 700
        mock_channel.send = AsyncMock(return_value=MagicMock(pin=AsyncMock()))
        mock_category.create_text_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_voice_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_forum = AsyncMock(return_value=mock_channel)
        mock_guild.create_category = AsyncMock(return_value=mock_category)
        mock_guild.default_role = MagicMock()
        mock_bot.get_channel = MagicMock(return_value=mock_channel)
        cog = SetupCog(mock_bot)
        roles_map = {name: MagicMock() for name in ["Admin", "Core Dev", "Contributor", "Tester", "Verified", "Community"]}
        await cog._create_categories(mock_guild, roles_map)
        assert mock_guild.create_category.call_count == len(CATEGORIES)

    @pytest.mark.asyncio
    async def test_posts_channel_descriptions(self, mock_bot, mock_guild):
        mock_bot.config = MagicMock()
        mock_category = MagicMock()
        mock_category.id = 600
        mock_msg = MagicMock()
        mock_msg.pin = AsyncMock()
        mock_channel = MagicMock(spec=discord.TextChannel)
        mock_channel.id = 700
        mock_channel.send = AsyncMock(return_value=mock_msg)
        mock_category.create_text_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_voice_channel = AsyncMock(return_value=mock_channel)
        mock_category.create_forum = AsyncMock(return_value=mock_channel)
        mock_guild.create_category = AsyncMock(return_value=mock_category)
        mock_guild.default_role = MagicMock()
        mock_bot.get_channel = MagicMock(return_value=mock_channel)
        cog = SetupCog(mock_bot)
        roles_map = {name: MagicMock() for name in ["Admin", "Core Dev", "Contributor", "Tester", "Verified", "Community"]}
        await cog._create_categories(mock_guild, roles_map)
        embed_calls = [c for c in mock_channel.send.call_args_list if c.kwargs.get("embed")]
        assert len(embed_calls) > 0, "No channel description embeds were posted"
        mock_msg.pin.assert_called()
