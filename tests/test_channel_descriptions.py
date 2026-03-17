from __future__ import annotations

import discord
import pytest

from bot.cogs.setup import CATEGORIES
from bot.content.channels import CHANNEL_DESCRIPTIONS, build_description_embed


class TestChannelDescriptions:
    def test_all_text_channels_have_descriptions(self):
        """Every text/forum channel in CATEGORIES must have a CHANNEL_DESCRIPTIONS entry."""
        for cat in CATEGORIES:
            for ch in cat["channels"]:
                if ch["type"] in ("text", "forum"):
                    assert ch["name"] in CHANNEL_DESCRIPTIONS, (
                        f"Missing description for channel: {ch['name']}"
                    )

    def test_descriptions_are_bilingual(self):
        for name, desc in CHANNEL_DESCRIPTIONS.items():
            assert "ja" in desc, f"{name} missing 'ja'"
            assert "en" in desc, f"{name} missing 'en'"
            assert len(desc["ja"]) > 0
            assert len(desc["en"]) > 0

    def test_build_description_embed_returns_embed(self):
        embed = build_description_embed("rules")
        assert isinstance(embed, discord.Embed)
        assert "rules" in embed.title
        assert "🇯🇵" in embed.description
        assert "🇬🇧" in embed.description

    def test_build_description_embed_unknown_channel(self):
        result = build_description_embed("nonexistent-channel")
        assert result is None
