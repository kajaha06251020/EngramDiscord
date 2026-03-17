import pytest
from unittest.mock import AsyncMock, MagicMock
from bot.cogs.moderation import ModerationCog, REACTION_ROLES


class TestReactionRoles:
    def test_reaction_roles_defined(self):
        assert len(REACTION_ROLES) > 0

    @pytest.mark.asyncio
    async def test_add_role_on_reaction(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"role_select_message_id": 999})
        target_role = MagicMock()
        target_role.name = "Contributor"
        mock_member.guild = MagicMock()
        mock_member.guild.roles = [target_role]
        payload = MagicMock()
        payload.message_id = 999
        payload.member = mock_member
        first_emoji = list(REACTION_ROLES.keys())[0]
        payload.emoji = MagicMock()
        payload.emoji.__str__ = lambda self: first_emoji

        cog = ModerationCog(mock_bot)
        await cog.on_raw_reaction_add(payload)
        mock_member.add_roles.assert_called_once()

    @pytest.mark.asyncio
    async def test_ignores_wrong_message(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"role_select_message_id": 999})
        payload = MagicMock()
        payload.message_id = 111
        payload.member = mock_member
        cog = ModerationCog(mock_bot)
        await cog.on_raw_reaction_add(payload)
        mock_member.add_roles.assert_not_called()

    @pytest.mark.asyncio
    async def test_remove_role_on_reaction_remove(self, mock_bot, mock_member):
        mock_bot.config = MagicMock()
        mock_bot.config.load_state = MagicMock(return_value={"role_select_message_id": 999})
        target_role = MagicMock()
        target_role.name = "Contributor"
        guild = MagicMock()
        guild.roles = [target_role]
        guild.get_member = MagicMock(return_value=mock_member)
        mock_bot.get_guild = MagicMock(return_value=guild)
        payload = MagicMock()
        payload.message_id = 999
        payload.guild_id = 123
        payload.user_id = mock_member.id
        first_emoji = list(REACTION_ROLES.keys())[0]
        payload.emoji = MagicMock()
        payload.emoji.__str__ = lambda self: first_emoji
        cog = ModerationCog(mock_bot)
        await cog.on_raw_reaction_remove(payload)
        mock_member.remove_roles.assert_called_once()
