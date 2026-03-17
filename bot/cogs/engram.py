# bot/cogs/engram.py
from __future__ import annotations

import asyncio
import logging

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.embeds import engram_query_embed, engram_status_embed

logger = logging.getLogger("engram-bot.engram")


class EngramCog(commands.Cog):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._forge = None

    def _get_forge(self):
        if self._forge is None:
            from engram_ai.forge import Forge
            self._forge = Forge(
                anthropic_api_key=self.bot.config.anthropic_api_key,
                storage_path=self.bot.config.engram_storage_path,
                enable_policies=True,
            )
        return self._forge

    @app_commands.command(name="query", description="Search Engram-AI experiences")
    @app_commands.describe(topic="The topic to search for")
    async def query_command(self, interaction: discord.Interaction, topic: str) -> None:
        await self._handle_query(interaction, topic)

    async def _handle_query(self, interaction: discord.Interaction, topic: str) -> None:
        await interaction.response.defer()
        forge = self._get_forge()
        try:
            result = await asyncio.to_thread(forge.query, topic, k=5)
            items = []
            # QueryResult.best and .avoid are list[tuple[Experience, float]]
            for exp, _score in result.best:
                items.append({"action": exp.action, "outcome": exp.outcome, "valence": exp.valence})
            for exp, _score in result.avoid:
                items.append({"action": exp.action, "outcome": exp.outcome, "valence": exp.valence})
            embed = engram_query_embed(topic, items)
        except Exception as e:
            logger.error("Query failed: %s", e, exc_info=True)
            embed = discord.Embed(
                title="Query Error", description=str(e), color=discord.Color.red(),
            )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="status", description="Show Engram-AI status")
    async def status_command(self, interaction: discord.Interaction) -> None:
        await self._handle_status(interaction)

    async def _handle_status(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        forge = self._get_forge()
        try:
            # Forge.status() returns: {total_experiences, total_skills, unapplied_skills}
            stats = await asyncio.to_thread(forge.status)
            embed = engram_status_embed(stats)
        except Exception as e:
            logger.error("Status failed: %s", e, exc_info=True)
            embed = discord.Embed(
                title="Status Error", description=str(e), color=discord.Color.red(),
            )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="crystallize", description="Crystallize skills from experiences")
    async def crystallize_command(self, interaction: discord.Interaction) -> None:
        await self._handle_crystallize(interaction)

    async def _handle_crystallize(self, interaction: discord.Interaction) -> None:
        await interaction.response.defer()
        forge = self._get_forge()
        try:
            skills = await asyncio.to_thread(forge.crystallize)
            if not skills:
                embed = discord.Embed(
                    title="Crystallize", description="No new skills found.",
                    color=discord.Color.greyple(),
                )
            else:
                lines = []
                for s in skills:
                    lines.append(
                        f"**{s.rule}**\n"
                        f"Confidence: {s.confidence:.0%} | Evidence: {s.evidence_count}"
                    )
                embed = discord.Embed(
                    title=f"Crystallized {len(skills)} skill(s)",
                    description="\n\n".join(lines),
                    color=discord.Color.gold(),
                )
        except Exception as e:
            logger.error("Crystallize failed: %s", e, exc_info=True)
            embed = discord.Embed(
                title="Crystallize Error", description=str(e), color=discord.Color.red(),
            )
        await interaction.followup.send(embed=embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(EngramCog(bot))
