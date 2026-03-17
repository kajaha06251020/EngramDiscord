from __future__ import annotations

import discord
from discord.ext import commands


class WelcomeCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.bot:
            return
        community_role = discord.utils.get(member.guild.roles, name="Community")
        if community_role:
            await member.add_roles(community_role)
        state = self.bot.config.load_state()
        channel_id = state.get("channel_ids", {}).get("welcome")
        if channel_id:
            channel = self.bot.get_channel(channel_id)
            if channel:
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
                await channel.send(embed=embed)


async def setup(bot):
    await bot.add_cog(WelcomeCog(bot))
