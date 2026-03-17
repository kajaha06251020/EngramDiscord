from __future__ import annotations

import logging

import discord
from discord.ext import commands

from bot.content.rules import build_rules_embeds

logger = logging.getLogger("engram-bot.verification")


class VerifyView(discord.ui.View):
    def __init__(self) -> None:
        super().__init__(timeout=None)

    @discord.ui.button(
        label="✅ I Agree / 同意します",
        style=discord.ButtonStyle.green,
        custom_id="verify_agree",
    )
    async def agree_button(
        self, interaction: discord.Interaction, button: discord.ui.Button
    ) -> None:
        member = interaction.user
        if not isinstance(member, discord.Member):
            return

        if any(r.name == "Verified" for r in member.roles):
            await interaction.response.send_message(
                "既に認証済みです / Already verified!", ephemeral=True
            )
            return

        verified_role = discord.utils.get(interaction.guild.roles, name="Verified")
        community_role = discord.utils.get(interaction.guild.roles, name="Community")

        if not verified_role:
            await interaction.response.send_message(
                "Error: Verified role not found. Contact an admin.", ephemeral=True
            )
            return

        roles_to_add = [r for r in (verified_role, community_role) if r]
        await member.add_roles(*roles_to_add)

        await interaction.response.send_message(
            "✅ 認証完了！チャンネルが表示されます。\n"
            "Verified! You can now access all channels.",
            ephemeral=True,
        )

        # Post welcome embed to #welcome
        bot = interaction.client
        state = bot.config.load_state()
        welcome_ch_id = state.get("channel_ids", {}).get("welcome")
        if welcome_ch_id:
            welcome_ch = bot.get_channel(welcome_ch_id)
            if welcome_ch:
                intro_id = state.get("channel_ids", {}).get("self-introduction", "")
                roles_id = state.get("channel_ids", {}).get("role-select", "")
                embed = discord.Embed(
                    title=f"Welcome, {member.display_name}!",
                    description=(
                        f"Welcome to **Engram-AI** Discord server!\n\n"
                        f"Please introduce yourself in <#{intro_id}> "
                        f"and pick your roles in <#{roles_id}>."
                    ),
                    color=discord.Color.green(),
                )
                if member.display_avatar:
                    embed.set_thumbnail(url=member.display_avatar.url)
                await welcome_ch.send(embed=embed)

        # DM welcome (silently fail if DMs closed)
        try:
            await member.send(
                f"Welcome to **{interaction.guild.name}**! "
                f"You are now verified and can access all channels.\n\n"
                f"**{interaction.guild.name}**へようこそ！"
                f"認証が完了し、全チャンネルにアクセスできます。"
            )
        except discord.Forbidden:
            pass

        logger.info("Verified member: %s (ID: %d)", member, member.id)


class VerificationCog(commands.Cog, name="Verification"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        # Bind the cog reference so commands work when called directly in tests
        for cmd in self.get_commands():
            cmd.cog = self

    @commands.command(name="postrules")
    @commands.has_permissions(administrator=True)
    async def postrules(self, ctx: commands.Context) -> None:
        embeds = build_rules_embeds()
        view = VerifyView()
        msg = await ctx.send(embeds=embeds, view=view)

        state = self.bot.config.load_state()
        state["rules_message_id"] = msg.id
        self.bot.config.save_state(state)

        logger.info("Rules posted (message ID: %d)", msg.id)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(VerificationCog(bot))
