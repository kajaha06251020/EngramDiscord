from __future__ import annotations

import logging
import re
from collections import deque
from datetime import datetime, timedelta

import discord
from discord import app_commands
from discord.ext import commands

from bot.utils.embeds import filter_log_embed

logger = logging.getLogger("engram-bot.content-filter")

_INVITE_RE = re.compile(
    r"discord\.gg/|discord\.com/invite/|discordapp\.com/invite/", re.IGNORECASE
)
_INVITE_CODE_RE = re.compile(
    r"(?:discord\.gg|discord\.com/invite|discordapp\.com/invite)/(\S+)", re.IGNORECASE
)


class ContentFilterCog(commands.Cog, name="ContentFilter"):
    def __init__(self, bot: commands.Bot) -> None:
        self.bot = bot
        self._timestamps: dict[int, deque] = {}

    def _is_exempt(self, member: discord.Member) -> bool:
        return any(r.name in ("Admin", "Core Dev") for r in member.roles)

    def _get_log_channel(self) -> discord.TextChannel | None:
        state = self.bot.config.load_state()
        ch_id = state.get("channel_ids", {}).get("bot-logs")
        if ch_id:
            return self.bot.get_channel(ch_id)
        return None

    async def _log_action(
        self, trigger: str, user: str, channel: str, action: str,
        color: discord.Color = discord.Color.red(),
    ) -> None:
        log_ch = self._get_log_channel()
        if log_ch:
            embed = filter_log_embed(trigger=trigger, user=user, channel=channel, action=action, color=color)
            try:
                await log_ch.send(embed=embed)
            except discord.HTTPException:
                pass

    @commands.Cog.listener()
    async def on_message(self, message: discord.Message) -> None:
        if message.author.bot:
            return
        if not isinstance(message.author, discord.Member):
            return
        if self._is_exempt(message.author):
            return

        uid = message.author.id
        now = datetime.utcnow()
        if uid not in self._timestamps:
            self._timestamps[uid] = deque(maxlen=5)
        self._timestamps[uid].append(now)

        if len(self._timestamps[uid]) == 5:
            oldest = self._timestamps[uid][0]
            if (now - oldest).total_seconds() < 5:
                try:
                    await message.author.timeout(timedelta(minutes=5))
                except discord.HTTPException:
                    pass
                self._timestamps[uid].clear()
                user_str = f"{message.author} (ID: {message.author.id})"
                await self._log_action("Flood", user_str, f"#{message.channel.name}", "5min timeout")
                return

        if len(message.mentions) >= 5:
            await message.delete()
            user_str = f"{message.author} (ID: {message.author.id})"
            await self._log_action("Mass mention", user_str, f"#{message.channel.name}", "Message deleted")
            return

        if _INVITE_RE.search(message.content):
            vanity = getattr(message.guild, "vanity_url_code", None)
            is_own = False
            if vanity:
                match = _INVITE_CODE_RE.search(message.content)
                if match and match.group(1) == vanity:
                    is_own = True
            if not is_own:
                await message.delete()
                user_str = f"{message.author} (ID: {message.author.id})"
                await self._log_action("Invite link", user_str, f"#{message.channel.name}", "Message deleted")
                return

        state = self.bot.config.load_state()
        filter_words = state.get("filter_words", [])
        for word in filter_words:
            pattern = r"\b" + re.escape(word) + r"\b"
            if re.search(pattern, message.content, re.IGNORECASE):
                await message.delete()
                try:
                    await message.author.send(
                        "Your message was removed because it contained a filtered word.\n"
                        "フィルタリングされた単語が含まれていたため、メッセージが削除されました。"
                    )
                except discord.Forbidden:
                    pass
                user_str = f"{message.author} (ID: {message.author.id})"
                await self._log_action(
                    "Filtered word", user_str, f"#{message.channel.name}",
                    "Message deleted", color=discord.Color.yellow(),
                )
                return

    filter_group = app_commands.Group(name="filter", description="Manage word filter")

    @filter_group.command(name="add", description="Add a word to the filter list")
    @app_commands.checks.has_permissions(administrator=True)
    async def filter_add(self, interaction: discord.Interaction, word: str) -> None:
        state = self.bot.config.load_state()
        words = state.get("filter_words", [])
        lower_word = word.lower()
        if lower_word in words:
            await interaction.response.send_message(
                f"`{word}` is already in the filter list.", ephemeral=True
            )
            return
        words.append(lower_word)
        state["filter_words"] = words
        self.bot.config.save_state(state)
        await interaction.response.send_message(
            f"Added `{word}` to the filter list.", ephemeral=True
        )

    @filter_group.command(name="remove", description="Remove a word from the filter list")
    @app_commands.checks.has_permissions(administrator=True)
    async def filter_remove(self, interaction: discord.Interaction, word: str) -> None:
        state = self.bot.config.load_state()
        words = state.get("filter_words", [])
        lower_word = word.lower()
        if lower_word not in words:
            await interaction.response.send_message(
                f"`{word}` is not in the filter list.", ephemeral=True
            )
            return
        words.remove(lower_word)
        state["filter_words"] = words
        self.bot.config.save_state(state)
        await interaction.response.send_message(
            f"Removed `{word}` from the filter list.", ephemeral=True
        )

    @filter_group.command(name="list", description="Show current filter list")
    @app_commands.checks.has_permissions(administrator=True)
    async def filter_list(self, interaction: discord.Interaction) -> None:
        state = self.bot.config.load_state()
        words = state.get("filter_words", [])
        if not words:
            await interaction.response.send_message("Filter list is empty.", ephemeral=True)
            return
        await interaction.response.send_message(
            f"**Filter words:** {', '.join(f'`{w}`' for w in words)}", ephemeral=True
        )


async def setup(bot: commands.Bot) -> None:
    await bot.add_cog(ContentFilterCog(bot))
