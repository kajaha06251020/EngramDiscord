from __future__ import annotations

import discord
from discord.ext import commands


REACTION_ROLES = {
    "\U0001f528": "Contributor",
    "\U0001f41b": "Tester",
    "\U0001f4bb": "Core Dev",
}


class ModerationCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.command(name="roles")
    @commands.has_permissions(administrator=True)
    async def post_role_select(self, ctx):
        lines = [f"{emoji} -> **{role}**" for emoji, role in REACTION_ROLES.items()]
        embed = discord.Embed(
            title="Role Selection",
            description="React to get your role!\n\n" + "\n".join(lines),
            color=discord.Color.blurple(),
        )
        msg = await ctx.send(embed=embed)
        for emoji in REACTION_ROLES:
            await msg.add_reaction(emoji)
        state = self.bot.config.load_state()
        state["role_select_message_id"] = msg.id
        self.bot.config.save_state(state)

    @commands.Cog.listener()
    async def on_raw_reaction_add(self, payload):
        state = self.bot.config.load_state()
        if payload.message_id != state.get("role_select_message_id"):
            return
        if payload.member is None or payload.member.bot:
            return
        emoji_str = str(payload.emoji)
        role_name = REACTION_ROLES.get(emoji_str)
        if not role_name:
            return
        role = discord.utils.get(payload.member.guild.roles, name=role_name)
        if role:
            await payload.member.add_roles(role)

    @commands.Cog.listener()
    async def on_raw_reaction_remove(self, payload):
        state = self.bot.config.load_state()
        if payload.message_id != state.get("role_select_message_id"):
            return
        guild = self.bot.get_guild(payload.guild_id)
        if not guild:
            return
        member = guild.get_member(payload.user_id)
        if not member or member.bot:
            return
        emoji_str = str(payload.emoji)
        role_name = REACTION_ROLES.get(emoji_str)
        if not role_name:
            return
        role = discord.utils.get(guild.roles, name=role_name)
        if role:
            await member.remove_roles(role)

    @commands.command(name="automod")
    @commands.has_permissions(administrator=True)
    async def setup_automod(self, ctx):
        rule = await ctx.guild.create_automod_rule(
            name="Anti-Spam",
            event_type=discord.AutoModRuleEventType.message_send,
            trigger=discord.AutoModTrigger(type=discord.AutoModRuleTriggerType.spam),
            actions=[discord.AutoModRuleAction(type=discord.AutoModRuleActionType.block_message)],
            enabled=True,
        )
        await ctx.send(f"AutoMod rule '{rule.name}' created.")


async def setup(bot):
    await bot.add_cog(ModerationCog(bot))
