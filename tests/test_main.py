import pytest
import discord
from unittest.mock import MagicMock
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
