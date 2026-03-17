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
        # No role assignment — verification gate handles Verified + Community roles.
        # Send DM directing user to #rules.
        state = self.bot.config.load_state()
        rules_id = state.get("channel_ids", {}).get("rules", "")
        try:
            await member.send(
                f"**{member.guild.name}**へようこそ！\n"
                f"サーバールールを確認して同意ボタンを押してください: <#{rules_id}>\n\n"
                f"Welcome to **{member.guild.name}**!\n"
                f"Please read the rules and click the agree button: <#{rules_id}>"
            )
        except discord.Forbidden:
            pass


async def setup(bot):
    await bot.add_cog(WelcomeCog(bot))
