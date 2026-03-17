import pytest
import discord
from unittest.mock import AsyncMock, MagicMock, patch
from bot.main import EngramBot


class TestEngramBot:
    def test_intents_configured(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        assert bot.intents.members is True
        assert bot.intents.message_content is True
        assert bot.intents.guilds is True
        assert bot.intents.reactions is True

    def test_command_prefix(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        assert bot.command_prefix == "!"

    def test_config_stored(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        assert bot.config is cfg

    @pytest.mark.asyncio
    async def test_setup_hook_registers_verify_view(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        bot.add_view = MagicMock()
        bot.add_cog = AsyncMock()
        mock_tree = MagicMock()
        mock_tree.copy_global_to = MagicMock()
        mock_tree.sync = AsyncMock()

        with patch.object(type(bot), "tree", new_callable=lambda: property(lambda self: mock_tree)):
            await bot.setup_hook()

        bot.add_view.assert_called_once()
        from bot.cogs.verification import VerifyView
        assert isinstance(bot.add_view.call_args[0][0], VerifyView)

    @pytest.mark.asyncio
    async def test_setup_hook_loads_all_eight_cogs(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        bot.add_view = MagicMock()
        bot.add_cog = AsyncMock()
        mock_tree = MagicMock()
        mock_tree.copy_global_to = MagicMock()
        mock_tree.sync = AsyncMock()

        with patch.object(type(bot), "tree", new_callable=lambda: property(lambda self: mock_tree)):
            await bot.setup_hook()

        assert bot.add_cog.call_count == 8

    @pytest.mark.asyncio
    async def test_validate_state_warns_on_missing_rules_message(self):
        cfg = MagicMock()
        cfg.guild_id = 123
        bot = EngramBot(config=cfg)
        bot.config.load_state = MagicMock(return_value={
            "rules_message_id": 999,
            "channel_ids": {"rules": 300},
        })
        rules_ch = MagicMock()
        rules_ch.fetch_message = AsyncMock(side_effect=discord.NotFound(MagicMock(), "Not found"))
        bot.get_channel = MagicMock(return_value=rules_ch)
        log_ch = MagicMock()
        log_ch.send = AsyncMock()

        await bot._validate_state(log_ch)

        log_ch.send.assert_called()
        embed = log_ch.send.call_args.kwargs["embed"]
        assert "rules_message_id" in embed.description
