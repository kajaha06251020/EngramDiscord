from __future__ import annotations

import discord
import pytest

from bot.content.rules import build_rules_embeds


class TestRulesContent:
    def test_returns_non_empty_list(self):
        embeds = build_rules_embeds()
        assert isinstance(embeds, list)
        assert len(embeds) >= 2

    def test_each_embed_under_4000_chars(self):
        for embed in build_rules_embeds():
            total = len(embed.title or "") + len(embed.description or "")
            for field in embed.fields:
                total += len(field.name) + len(field.value)
            assert total < 4000, f"Embed '{embed.title}' exceeds 4000 chars: {total}"

    def test_both_languages_present(self):
        embeds = build_rules_embeds()
        full_text = ""
        for embed in embeds:
            full_text += (embed.title or "") + (embed.description or "")
            for field in embed.fields:
                full_text += field.name + field.value
        assert any("\u3000" <= ch <= "\u9fff" or "\u30a0" <= ch <= "\u30ff" for ch in full_text), \
            "No Japanese text found in rules"
        assert "engram" in full_text.lower() or "rule" in full_text.lower(), \
            "No English text found in rules"

    def test_embeds_are_discord_embeds(self):
        for embed in build_rules_embeds():
            assert isinstance(embed, discord.Embed)
