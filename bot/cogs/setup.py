from __future__ import annotations

import discord
from discord.ext import commands

from bot.content.channels import build_description_embed


ROLES = [
    {"name": "Admin",       "color": discord.Color.red(),       "permissions": discord.Permissions(administrator=True)},
    {"name": "Core Dev",    "color": discord.Color.orange(),    "permissions": discord.Permissions(manage_channels=True, manage_messages=True, manage_webhooks=True)},
    {"name": "Contributor", "color": discord.Color.gold(),      "permissions": discord.Permissions(send_messages=True, attach_files=True, create_public_threads=True, add_reactions=True)},
    {"name": "Tester",      "color": discord.Color.green(),     "permissions": discord.Permissions(send_messages=True, add_reactions=True)},
    {"name": "Verified",    "color": discord.Color.teal(),      "permissions": discord.Permissions(send_messages=True, add_reactions=True, read_message_history=True)},
    {"name": "Community",   "color": discord.Color.blue(),      "permissions": discord.Permissions(send_messages=True, add_reactions=True, read_message_history=True)},
]


def _can_post() -> discord.PermissionOverwrite:
    return discord.PermissionOverwrite(send_messages=True, read_messages=True)


def _view_only() -> discord.PermissionOverwrite:
    return discord.PermissionOverwrite(send_messages=False, read_messages=True)


CATEGORIES = [
    {"name": "WELCOME", "channels": [
        {"name": "rules", "type": "text"}, {"name": "welcome", "type": "text"},
        {"name": "self-introduction", "type": "text"}, {"name": "role-select", "type": "text"},
    ]},
    {"name": "DEVELOPMENT", "channels": [
        {"name": "dev-general", "type": "text"}, {"name": "dev-frontend", "type": "text"},
        {"name": "dev-backend", "type": "text"}, {"name": "dev-v02", "type": "text"},
        {"name": "code-review", "type": "text"},
    ]},
    {"name": "REPORTS", "channels": [
        {"name": "bug-reports", "type": "forum"}, {"name": "feature-requests", "type": "forum"},
        {"name": "issue-tracker", "type": "text"},
    ]},
    {"name": "ANNOUNCEMENTS", "channels": [
        {"name": "announcements", "type": "text"}, {"name": "changelog", "type": "text"},
    ]},
    {"name": "BOT & CI", "channels": [
        {"name": "github-feed", "type": "text"}, {"name": "ci-cd", "type": "text"},
        {"name": "bot-logs", "type": "text"},
    ]},
    {"name": "COMMUNITY", "channels": [
        {"name": "general", "type": "text"}, {"name": "help", "type": "forum"},
        {"name": "showcase", "type": "text"},
    ]},
    {"name": "INTERNAL", "channels": [
        {"name": "core-dev", "type": "text"}, {"name": "planning", "type": "text"},
        {"name": "admin", "type": "text"},
    ]},
    {"name": "VOICE", "channels": [
        {"name": "voice-dev", "type": "voice"}, {"name": "voice-community", "type": "voice"},
    ]},
]


def _build_overwrites(category_name, roles, default_role):
    overwrites = {default_role: discord.PermissionOverwrite(read_messages=False)}

    if category_name == "WELCOME":
        overwrites[default_role] = _view_only()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "DEVELOPMENT":
        overwrites[roles["Verified"]] = _view_only()
        for name in ("Admin", "Core Dev", "Contributor"):
            overwrites[roles[name]] = _can_post()
        for name in ("Tester",):
            overwrites[roles[name]] = _view_only()
    elif category_name == "REPORTS":
        overwrites[roles["Verified"]] = _can_post()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "ANNOUNCEMENTS":
        overwrites[roles["Verified"]] = _view_only()
        for name in ("Admin", "Core Dev"):
            overwrites[roles[name]] = _can_post()
        for name in ("Contributor", "Tester"):
            overwrites[roles[name]] = _view_only()
    elif category_name == "BOT & CI":
        overwrites[roles["Verified"]] = _view_only()
        for r in roles.values():
            overwrites[r] = _view_only()
    elif category_name == "COMMUNITY":
        overwrites[roles["Verified"]] = _can_post()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "INTERNAL":
        for name in ("Admin", "Core Dev"):
            overwrites[roles[name]] = _can_post()
    elif category_name == "VOICE":
        overwrites[roles["Verified"]] = discord.PermissionOverwrite(connect=True, read_messages=True)
        for r in roles.values():
            overwrites[r] = discord.PermissionOverwrite(connect=True, read_messages=True)
    return overwrites


class SetupCog(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def _create_roles(self, guild):
        roles = {}
        for role_def in ROLES:
            role = await guild.create_role(name=role_def["name"], color=role_def["color"], permissions=role_def["permissions"])
            roles[role_def["name"]] = role
        return roles

    async def _create_categories(self, guild, roles):
        channel_ids = {}
        default_role = guild.default_role
        for cat_def in CATEGORIES:
            overwrites = _build_overwrites(cat_def["name"], roles, default_role)
            category = await guild.create_category(cat_def["name"], overwrites=overwrites)
            for ch_def in cat_def["channels"]:
                if ch_def["type"] == "voice":
                    ch = await category.create_voice_channel(ch_def["name"])
                elif ch_def["type"] == "forum":
                    ch = await category.create_forum(ch_def["name"])
                else:
                    ch = await category.create_text_channel(ch_def["name"])
                channel_ids[ch_def["name"]] = ch.id
        # Post and pin bilingual description embeds
        for ch_name, ch_id in channel_ids.items():
            ch = self.bot.get_channel(ch_id)
            if ch and isinstance(ch, discord.TextChannel):
                embed = build_description_embed(ch_name)
                if embed:
                    msg = await ch.send(embed=embed)
                    await msg.pin()
        return channel_ids

    @commands.command(name="setup")
    @commands.has_permissions(administrator=True)
    async def setup_server(self, ctx):
        await ctx.send("Setting up server... This may take a moment.")
        roles = await self._create_roles(ctx.guild)
        channel_ids = await self._create_categories(ctx.guild, roles)
        state = self.bot.config.load_state()
        state["channel_ids"] = channel_ids
        state["role_ids"] = {name: role.id for name, role in roles.items()}
        self.bot.config.save_state(state)
        await ctx.send(f"Setup complete! Created {len(ROLES)} roles and {len(channel_ids)} channels.")

    @commands.command(name="sync")
    @commands.has_permissions(administrator=True)
    async def sync_commands(self, ctx):
        guild = discord.Object(id=self.bot.config.guild_id)
        self.bot.tree.copy_global_to(guild=guild)
        synced = await self.bot.tree.sync(guild=guild)
        await ctx.send(f"Synced {len(synced)} slash commands.")


async def setup(bot):
    await bot.add_cog(SetupCog(bot))
