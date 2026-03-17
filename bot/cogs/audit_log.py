from __future__ import annotations

import logging

import discord
from discord.ext import commands

from bot.utils.embeds import audit_log_embed

logger = logging.getLogger("engram-bot.audit-log")


class AuditLogCog(commands.Cog, name="AuditLog"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot

    def _get_log_channel(self) -> discord.TextChannel | None:
        state = self.bot.config.load_state()
        ch_id = state.get("channel_ids", {}).get("bot-logs")
        if ch_id:
            return self.bot.get_channel(ch_id)
        return None

    async def _send_log(self, embed: discord.Embed) -> None:
        channel = self._get_log_channel()
        if channel:
            try:
                await channel.send(embed=embed)
            except discord.HTTPException:
                pass

    @commands.Cog.listener()
    async def on_message_delete(self, message: discord.Message) -> None:
        if message.author.id == self.bot.user.id:
            return
        embed = audit_log_embed(
            event_type="Message Deleted",
            color=discord.Color.red(),
            user=f"{message.author} (ID: {message.author.id})",
            channel=f"#{message.channel.name}",
            details=message.content[:1000] if message.content else "(no content)",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_message_edit(self, before: discord.Message, after: discord.Message) -> None:
        if before.author.id == self.bot.user.id:
            return
        if before.content == after.content:
            return
        embed = audit_log_embed(
            event_type="Message Edited",
            color=discord.Color.yellow(),
            user=f"{before.author} (ID: {before.author.id})",
            channel=f"#{before.channel.name}",
            details=f"**Before:** {before.content[:500]}\n**After:** {after.content[:500]}",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_member_ban(self, guild: discord.Guild, user: discord.User) -> None:
        embed = audit_log_embed(
            event_type="Member Banned",
            color=discord.Color.dark_red(),
            user=f"{user.name} (ID: {user.id})",
            channel="N/A",
            details=f"Banned from {guild.name}",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_member_unban(self, guild: discord.Guild, user: discord.User) -> None:
        embed = audit_log_embed(
            event_type="Member Unbanned",
            color=discord.Color.green(),
            user=f"{user.name} (ID: {user.id})",
            channel="N/A",
            details=f"Unbanned from {guild.name}",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_member_update(self, before: discord.Member, after: discord.Member) -> None:
        before_roles = set(before.roles)
        after_roles = set(after.roles)
        if before_roles == after_roles:
            return
        added = after_roles - before_roles
        removed = before_roles - after_roles
        details_parts = []
        if added:
            details_parts.append(f"**Added:** {', '.join(r.name for r in added)}")
        if removed:
            details_parts.append(f"**Removed:** {', '.join(r.name for r in removed)}")
        embed = audit_log_embed(
            event_type="Role Changed",
            color=discord.Color.blue(),
            user=f"{after.name} (ID: {after.id})",
            channel="N/A",
            details="\n".join(details_parts),
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_guild_channel_create(self, channel: discord.abc.GuildChannel) -> None:
        embed = audit_log_embed(
            event_type="Channel Created",
            color=discord.Color.green(),
            user="N/A",
            channel=f"#{channel.name} (ID: {channel.id})",
            details="New channel created",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_guild_channel_delete(self, channel: discord.abc.GuildChannel) -> None:
        embed = audit_log_embed(
            event_type="Channel Deleted",
            color=discord.Color.red(),
            user="N/A",
            channel=f"#{channel.name} (ID: {channel.id})",
            details="Channel deleted",
        )
        await self._send_log(embed)

    @commands.Cog.listener()
    async def on_invite_create(self, invite: discord.Invite) -> None:
        inviter = invite.inviter
        user_str = f"{inviter.name} (ID: {inviter.id})" if inviter else "Unknown"
        embed = audit_log_embed(
            event_type="Invite Created",
            color=discord.Color.blurple(),
            user=user_str,
            channel=f"#{invite.channel.name}",
            details=f"Code: {invite.code}",
        )
        await self._send_log(embed)


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(AuditLogCog(bot))
