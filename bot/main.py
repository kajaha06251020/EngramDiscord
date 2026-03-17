from __future__ import annotations

import asyncio
import logging

import discord
from aiohttp import web
from discord.ext import commands

from bot.config import BotConfig
from bot.utils.embeds import log_embed

logger = logging.getLogger("engram-bot")


class EngramBot(commands.Bot):
    def __init__(self, config: BotConfig) -> None:
        intents = discord.Intents.default()
        intents.members = True
        intents.message_content = True
        intents.guilds = True
        intents.reactions = True

        super().__init__(command_prefix="!", intents=intents)
        self.config = config

    async def setup_hook(self) -> None:
        # Register persistent views BEFORE loading cogs
        from bot.cogs.verification import VerifyView
        self.add_view(VerifyView())

        from bot.cogs.setup import SetupCog
        from bot.cogs.welcome import WelcomeCog
        from bot.cogs.moderation import ModerationCog
        from bot.cogs.engram import EngramCog
        from bot.cogs.github import GitHubCog
        from bot.cogs.verification import VerificationCog
        from bot.cogs.content_filter import ContentFilterCog
        from bot.cogs.audit_log import AuditLogCog

        await self.add_cog(SetupCog(self))
        await self.add_cog(WelcomeCog(self))
        await self.add_cog(ModerationCog(self))
        await self.add_cog(EngramCog(self))
        await self.add_cog(GitHubCog(self))
        await self.add_cog(VerificationCog(self))
        await self.add_cog(ContentFilterCog(self))
        await self.add_cog(AuditLogCog(self))

        guild = discord.Object(id=self.config.guild_id)
        self.tree.copy_global_to(guild=guild)
        await self.tree.sync(guild=guild)

    async def on_ready(self) -> None:
        logger.info("Bot ready as %s", self.user)
        channel = self._get_log_channel()
        if channel:
            cog_names = [c for c in self.cogs]
            embed = log_embed(
                "INFO", "Bot Started",
                f"**User:** {self.user}\n**Cogs:** {', '.join(cog_names)}\n"
                f"**Webhook Port:** {self.config.webhook_port}",
            )
            await channel.send(embed=embed)
        await self._validate_state(channel)

    async def _validate_state(self, log_channel) -> None:
        state = self.config.load_state()
        msg_id = state.get("role_select_message_id")
        if msg_id:
            ch_id = state.get("channel_ids", {}).get("role-select")
            ch = self.get_channel(ch_id) if ch_id else None
            if ch:
                try:
                    await ch.fetch_message(msg_id)
                except discord.NotFound:
                    if log_channel:
                        embed = log_embed(
                            "WARN", "State Inconsistency",
                            "role_select_message_id references a deleted message. "
                            "Run `!roles` in #role-select to recreate.",
                        )
                        await log_channel.send(embed=embed)

        rules_msg_id = state.get("rules_message_id")
        if rules_msg_id:
            rules_ch_id = state.get("channel_ids", {}).get("rules")
            rules_ch = self.get_channel(rules_ch_id) if rules_ch_id else None
            if rules_ch:
                try:
                    await rules_ch.fetch_message(rules_msg_id)
                except discord.NotFound:
                    if log_channel:
                        embed = log_embed(
                            "WARN", "State Inconsistency",
                            "rules_message_id references a deleted message. "
                            "Run `!postrules` in #rules to recreate.",
                        )
                        await log_channel.send(embed=embed)

    def _get_log_channel(self) -> discord.TextChannel | None:
        state = self.config.load_state()
        channel_id = state.get("channel_ids", {}).get("bot-logs")
        if channel_id:
            return self.get_channel(channel_id)
        return None


def create_webhook_app(bot: EngramBot) -> web.Application:
    app = web.Application()

    async def health(request: web.Request) -> web.Response:
        return web.Response(text="OK")

    app.router.add_get("/health", health)
    bot._webhook_app = app
    return app


async def run_bot(config: BotConfig) -> None:
    bot = EngramBot(config)
    app = create_webhook_app(bot)

    runner = web.AppRunner(app)
    await runner.setup()
    site = web.TCPSite(runner, config.webhook_host, config.webhook_port)

    try:
        await asyncio.gather(bot.start(config.discord_token), site.start())
    finally:
        await runner.cleanup()
        await bot.close()


def main() -> None:
    from dotenv import load_dotenv
    load_dotenv()
    config = BotConfig.from_env()
    asyncio.run(run_bot(config))


if __name__ == "__main__":
    main()
