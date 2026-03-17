from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class BotConfig:
    discord_token: str
    guild_id: int
    github_webhook_secret: str
    anthropic_api_key: str
    engram_storage_path: str = "./data"
    webhook_host: str = "127.0.0.1"
    webhook_port: int = 8080
    state_path: str = "config.json"

    @classmethod
    def from_env(cls) -> BotConfig:
        token = os.environ.get("DISCORD_TOKEN")
        if not token:
            raise ValueError("DISCORD_TOKEN environment variable is required")
        guild_id = os.environ.get("DISCORD_GUILD_ID")
        if not guild_id:
            raise ValueError("DISCORD_GUILD_ID environment variable is required")
        secret = os.environ.get("GITHUB_WEBHOOK_SECRET")
        if not secret:
            raise ValueError("GITHUB_WEBHOOK_SECRET environment variable is required")
        api_key = os.environ.get("ANTHROPIC_API_KEY")
        if not api_key:
            raise ValueError("ANTHROPIC_API_KEY environment variable is required")

        return cls(
            discord_token=token,
            guild_id=int(guild_id),
            github_webhook_secret=secret,
            anthropic_api_key=api_key,
            engram_storage_path=os.environ.get("ENGRAM_STORAGE_PATH", "./data"),
            webhook_host=os.environ.get("WEBHOOK_HOST", "127.0.0.1"),
            webhook_port=int(os.environ.get("WEBHOOK_PORT", "8080")),
        )

    def save_state(self, state: dict) -> None:
        Path(self.state_path).write_text(json.dumps(state, indent=2))

    def load_state(self) -> dict:
        path = Path(self.state_path)
        if not path.exists():
            return {}
        return json.loads(path.read_text())
