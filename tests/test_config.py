import os
import json
import pytest
from unittest.mock import patch
from bot.config import BotConfig


class TestBotConfig:
    def test_loads_from_env(self):
        env = {
            "DISCORD_TOKEN": "test-token",
            "DISCORD_GUILD_ID": "123456",
            "GITHUB_WEBHOOK_SECRET": "secret",
            "ANTHROPIC_API_KEY": "sk-test",
            "ENGRAM_STORAGE_PATH": "./test-data",
            "WEBHOOK_PORT": "9090",
        }
        with patch.dict(os.environ, env, clear=False):
            cfg = BotConfig.from_env()
        assert cfg.discord_token == "test-token"
        assert cfg.guild_id == 123456
        assert cfg.github_webhook_secret == "secret"
        assert cfg.anthropic_api_key == "sk-test"
        assert cfg.engram_storage_path == "./test-data"
        assert cfg.webhook_port == 9090

    def test_defaults(self):
        env = {
            "DISCORD_TOKEN": "t",
            "DISCORD_GUILD_ID": "1",
            "GITHUB_WEBHOOK_SECRET": "s",
            "ANTHROPIC_API_KEY": "k",
        }
        with patch.dict(os.environ, env, clear=False):
            cfg = BotConfig.from_env()
        assert cfg.engram_storage_path == "./data"
        assert cfg.webhook_port == 8080

    def test_missing_required_raises(self):
        with patch.dict(os.environ, {}, clear=True):
            with pytest.raises(ValueError, match="DISCORD_TOKEN"):
                BotConfig.from_env()

    def test_state_save_and_load(self, tmp_path):
        state_file = tmp_path / "config.json"
        cfg = BotConfig(
            discord_token="t", guild_id=1,
            github_webhook_secret="s", anthropic_api_key="k",
            state_path=str(state_file),
        )
        cfg.save_state({"role_select_message_id": 999, "channel_ids": {"general": 111}})
        loaded = cfg.load_state()
        assert loaded["role_select_message_id"] == 999
        assert loaded["channel_ids"]["general"] == 111

    def test_load_state_missing_file(self, tmp_path):
        cfg = BotConfig(
            discord_token="t", guild_id=1,
            github_webhook_secret="s", anthropic_api_key="k",
            state_path=str(tmp_path / "nonexistent.json"),
        )
        assert cfg.load_state() == {}
