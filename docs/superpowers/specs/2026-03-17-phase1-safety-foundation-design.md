# Phase 1: Safety Foundation — Design Spec

## Goal

Add safety and onboarding features to the Engram-AI Discord Bot: rule agreement gate with button-based verification, bilingual channel descriptions, auto-generated rules, spam/word filtering, and detailed audit logging.

## Context

The bot already has: server setup (`!setup`), welcome messages, reaction roles, GitHub webhooks, and Engram-AI slash commands. 58 tests pass. This phase adds the safety layer required before making the server public.

---

## 0. State Management Pattern

**Critical:** `BotConfig.save_state()` overwrites the entire `config.json`. All cogs MUST use read-modify-write:

```python
state = self.bot.config.load_state()
state["new_key"] = value
self.bot.config.save_state(state)
```

Never call `save_state({...})` with a partial dict. This pattern is already used in `moderation.py` and must be followed by all new cogs.

---

## 1. Verification Gate (Button-Based)

### Overview

New members see only the WELCOME category. They must click an "I Agree" button in `#rules` to receive the Verified role, which unlocks all other channels.

### New Role: Verified

Added to the `ROLES` list in `setup.py`, positioned between Tester and Community:

```
Admin > Core Dev > Contributor > Tester > Verified > Community
```

```python
{"name": "Verified", "color": discord.Color.teal(), "permissions": discord.Permissions(send_messages=True, add_reactions=True, read_message_history=True)}
```

- **Verified**: Granted upon rule agreement. Required to see channels outside WELCOME.
- **Community**: Still assigned alongside Verified on button press (backwards compatibility with existing role-select system).

### Permission Changes — `_build_overwrites` Rewrite

The entire `_build_overwrites` function must be updated. "Hidden" means `read_messages=False` explicitly set on `@everyone`. The Verified role gets `read_messages=True` for categories it can access.

```python
def _build_overwrites(category_name, roles, default_role):
    # Default: @everyone cannot see anything
    overwrites = {default_role: discord.PermissionOverwrite(read_messages=False)}

    if category_name == "WELCOME":
        # Everyone can view, but only roles can post in specific channels
        overwrites[default_role] = _view_only()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "DEVELOPMENT":
        # Verified can view, Contributor+ can post
        overwrites[roles["Verified"]] = _view_only()
        for name in ("Admin", "Core Dev", "Contributor"):
            overwrites[roles[name]] = _can_post()
        for name in ("Tester",):
            overwrites[roles[name]] = _view_only()
    elif category_name == "REPORTS":
        # Verified can post
        overwrites[roles["Verified"]] = _can_post()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "ANNOUNCEMENTS":
        # Verified can view, Admin/Core Dev can post
        overwrites[roles["Verified"]] = _view_only()
        for name in ("Admin", "Core Dev"):
            overwrites[roles[name]] = _can_post()
        for name in ("Contributor", "Tester"):
            overwrites[roles[name]] = _view_only()
    elif category_name == "BOT & CI":
        # Verified can view
        overwrites[roles["Verified"]] = _view_only()
        for r in roles.values():
            overwrites[r] = _view_only()
    elif category_name == "COMMUNITY":
        # Verified can post
        overwrites[roles["Verified"]] = _can_post()
        for r in roles.values():
            overwrites[r] = _can_post()
    elif category_name == "INTERNAL":
        # Admin/Core Dev only
        for name in ("Admin", "Core Dev"):
            overwrites[roles[name]] = _can_post()
    elif category_name == "VOICE":
        # Verified can connect
        overwrites[roles["Verified"]] = discord.PermissionOverwrite(connect=True, read_messages=True)
        for r in roles.values():
            overwrites[r] = discord.PermissionOverwrite(connect=True, read_messages=True)
    return overwrites
```

### Permission Table Summary

| Category | @everyone | Verified | Higher roles |
|----------|-----------|----------|-------------|
| WELCOME | `read_messages=True, send_messages=False` | can post | can post |
| DEVELOPMENT | `read_messages=False` | view only | Contributor+ can post |
| REPORTS | `read_messages=False` | can post | can post |
| ANNOUNCEMENTS | `read_messages=False` | view only | Admin/Core Dev can post |
| BOT & CI | `read_messages=False` | view only | view only |
| COMMUNITY | `read_messages=False` | can post | can post |
| INTERNAL | `read_messages=False` | hidden | Admin/Core Dev only |
| VOICE | `read_messages=False` | connect | connect |

### Button Interaction

- `bot/cogs/verification.py` — new Cog
- Uses `discord.ui.View` with a persistent `discord.ui.Button` (custom_id="verify_agree")
- `!postrules` command with `@commands.has_permissions(administrator=True)`: posts the rules embed + button to `#rules`
- On button press:
  - Check if user already has Verified role (ignore if yes, respond ephemeral "Already verified")
  - Add Verified + Community roles
  - Send welcome embed to `#welcome` (moved from `on_member_join`)
  - DM the user a brief welcome message (catch `discord.Forbidden` silently if DMs are closed)
- `rules_message_id` saved to `config.json` state via read-modify-write pattern

### Persistent View Registration

In `bot/main.py` `setup_hook`, BEFORE loading cogs:

```python
from bot.cogs.verification import VerifyView
self.add_view(VerifyView())  # Re-attaches to any message with custom_id="verify_agree"
```

Discord.py persistent views don't need the message ID — they match by `custom_id`. The `rules_message_id` in state is for validation only (checking if the message still exists on startup, same pattern as `role_select_message_id`).

### Welcome Flow Change

Current `on_member_join` in `welcome.py`:
1. Assigns Community role immediately
2. Sends welcome embed to `#welcome`

New flow:
1. `on_member_join`: Send a short DM directing them to read `#rules` (catch `discord.Forbidden` silently). No role assignment. No public welcome message.
2. User clicks "I Agree" button in `#rules`
3. Bot assigns Verified + Community roles
4. Bot sends welcome embed to `#welcome`

---

## 2. Bilingual Channel Descriptions & Rules

### Channel Description Embeds

After `!setup` creates all channels (not during — all channels must exist first for cross-references), it iterates through the channel_ids dict and posts a pinned embed in each text channel.

New file: `bot/content/channels.py` — dictionary mapping channel names to bilingual descriptions, plus a helper function.

```python
# bot/content/channels.py
from __future__ import annotations
import discord

CHANNEL_DESCRIPTIONS = {
    "rules": {
        "ja": "サーバールールを確認し、同意ボタンを押してください。",
        "en": "Read the server rules and click the agree button.",
    },
    "welcome": {
        "ja": "新メンバーの挨拶チャンネルです。",
        "en": "Welcome channel for new members.",
    },
    "dev-general": {
        "ja": "開発全般の議論",
        "en": "General development discussion",
    },
    # ... entries for ALL channels in CATEGORIES
}

def build_description_embed(channel_name: str) -> discord.Embed | None:
    desc = CHANNEL_DESCRIPTIONS.get(channel_name)
    if not desc:
        return None
    return discord.Embed(
        title=f"#{channel_name}",
        description=f"🇯🇵 {desc['ja']}\n🇬🇧 {desc['en']}",
        color=discord.Color.blurple(),
    )
```

Called from `setup.py` `_create_categories` after all channels are created:

```python
from bot.content.channels import build_description_embed

# After channel creation loop:
for ch_name, ch_id in channel_ids.items():
    ch = self.bot.get_channel(ch_id)
    if ch and isinstance(ch, discord.TextChannel):
        embed = build_description_embed(ch_name)
        if embed:
            msg = await ch.send(embed=embed)
            await msg.pin()
```

### Rules Content

New file: `bot/content/rules.py` — bilingual rules text.

Rules are posted as **multiple embeds** (not one embed with 6 fields) to stay within Discord's 6000 character limit per embed. Structure:

1. **Main rules embed** — About Engram-AI, Code of Conduct, Channel Guide, Language policy (split into 2 embeds if needed for character budget — each embed under 4000 chars)
2. **Violations embed** — Warning → Timeout → Ban
3. Button attached to the last embed via View

```python
# bot/content/rules.py
from __future__ import annotations
import discord

def build_rules_embeds() -> list[discord.Embed]:
    """Return list of rule embeds in both Japanese and English."""
    # Returns 2-3 embeds, each under 4000 chars
    ...
```

Called from `verification.py` `!postrules` command:

```python
from bot.content.rules import build_rules_embeds

embeds = build_rules_embeds()
view = VerifyView()
msg = await ctx.send(embeds=embeds, view=view)
# Save message ID
state = self.bot.config.load_state()
state["rules_message_id"] = msg.id
self.bot.config.save_state(state)
```

---

## 3. Spam Filter

### Implementation: `bot/cogs/content_filter.py`

Combined Cog handling both spam detection and NGword filtering.

### Spam Rules

All checks happen in `on_message` listener:

| Rule | Trigger | Action |
|------|---------|--------|
| Flood | Same user, 5+ messages in 5 seconds | Delete messages, 5min timeout |
| Mass mention | 5+ user mentions in one message | Delete message |
| Invite links | Discord invite URLs (except own server) | Delete message |

### Exemptions

Admin and Core Dev roles are exempt from ALL spam and filter checks. The exemption check is the FIRST thing in `on_message`:

```python
if any(r.name in ("Admin", "Core Dev") for r in message.author.roles):
    return
```

Bot messages are also ignored (`if message.author.bot: return`).

### Flood Detection

- Per-user message timestamp deque (maxlen=5) stored as `dict[int, deque]` on the Cog
- If newest - oldest < 5 seconds → trigger
- Clear deque after trigger
- Use `member.timeout(timedelta(minutes=5))` for timeout

### Invite Link Detection

- Regex: `discord\.gg/|discord\.com/invite/|discordapp\.com/invite/`
- Whitelist own server's vanity URL if set
- Applies to all non-exempt members (both Verified and unverified)

### Logging

All triggers send an embed to `#bot-logs`:
- Red embed for flood/invite/mention
- Fields: Username, Channel, Trigger reason, Action taken

---

## 4. NGWord Filter

### Part of `bot/cogs/content_filter.py`

### Commands (Admin only, slash commands)

- `/filter add <word>` — Add word to filter list. Uses `@app_commands.checks.has_permissions(administrator=True)`.
- `/filter remove <word>` — Remove word from filter list
- `/filter list` — Show current filter list (ephemeral response)

### Storage

Read-modify-write pattern on `config.json`:

```python
state = self.bot.config.load_state()
words = state.get("filter_words", [])  # Default to empty list
words.append(word.lower())
state["filter_words"] = words
self.bot.config.save_state(state)
```

### Matching

- Case-insensitive
- Word-boundary matching: `re.search(r'\b' + re.escape(word) + r'\b', text, re.IGNORECASE)` — uses `re.escape()` to handle special chars
- Checked in `on_message` listener after spam checks

### Actions

1. Delete the message
2. DM the user: "Your message was removed because it contained a filtered word." (catch `discord.Forbidden` silently)
3. Log to `#bot-logs` with yellow embed (word redacted in log, only channel + user shown)

### Exemptions

Admin and Core Dev roles are exempt (same check as spam filter).

---

## 5. Audit Log

### Implementation: `bot/cogs/audit_log.py`

### Events Tracked

| Event | Discord Event | Embed Color |
|-------|--------------|-------------|
| Message deleted | `on_message_delete` | Red |
| Message edited | `on_message_edit` | Yellow |
| Member banned | `on_member_ban` | Dark red |
| Member unbanned | `on_member_unban` | Green |
| Role changed | `on_member_update` (roles diff) | Blue |
| Channel created | `on_guild_channel_create` | Green |
| Channel deleted | `on_guild_channel_delete` | Red |
| Invite created | `on_invite_create` | Blurple |

**Note:** Kick detection removed from scope. `on_member_remove` fires for kicks, bans, AND voluntary leaves, and distinguishing kicks requires an audit log race-condition-prone lookup. Bans are reliably detected via `on_member_ban`. Kicks can be reviewed in Discord's native audit log.

### Embed Format

Each event produces a compact embed sent to `#bot-logs`:
```
[Color] [Icon] Event Type
User: @username (ID: 123)
Channel: #channel-name
Details: {event-specific info}
Timestamp: 2026-03-17 15:30:00 UTC
```

### Message Delete/Edit Details

- Show message content (truncated to 1000 chars)
- Show author of the deleted/edited message
- For edits: show before/after content

### Bot Message Exclusion

Skip events where `message.author.id == self.bot.user.id` (i.e., ignore deletion/edits of bot's own messages). This avoids logging when the bot deletes a filtered message. We do NOT attempt to detect "who deleted a message" — that would require audit log lookups for every delete event.

### Member Screening (Discord Built-in)

**Removed from scope.** Discord's Membership Screening API is not reliably exposed in discord.py 2.x stable. The button-based verification gate provides equivalent functionality. Can be revisited in a future phase if discord.py adds first-class support.

---

## 6. File Structure

### New Files

```
bot/
├── content/
│   ├── __init__.py
│   ├── rules.py          # build_rules_embeds() -> list[Embed]
│   └── channels.py       # CHANNEL_DESCRIPTIONS dict + build_description_embed()
├── cogs/
│   ├── verification.py   # VerifyView, VerificationCog, !postrules
│   ├── content_filter.py # ContentFilterCog: spam + NGword in on_message
│   └── audit_log.py      # AuditLogCog: event listeners -> #bot-logs
tests/
├── test_verification.py
├── test_content_filter.py
├── test_audit_log.py
├── test_rules_content.py
└── test_channel_descriptions.py
```

### Modified Files

```
bot/cogs/setup.py         # Add Verified to ROLES, rewrite _build_overwrites, post channel descriptions
bot/cogs/welcome.py       # Remove auto-role from on_member_join, send DM instead
bot/utils/embeds.py       # Add audit_log_embed(), filter_log_embed() builders
bot/main.py               # Import VerifyView, call self.add_view() in setup_hook, load new cogs
tests/test_setup_cog.py   # Add "Verified" to roles_map fixture, update overwrite assertions
tests/test_welcome_cog.py # Update: assert no role assignment, assert DM sent
```

---

## 7. Data Model Changes

`config.json` additions (via read-modify-write, never overwrite):

```json
{
    "channel_ids": { "...existing..." },
    "role_ids": { "...existing...", "Verified": 123 },
    "rules_message_id": 456,
    "role_select_message_id": 789,
    "filter_words": []
}
```

`filter_words` defaults to `[]` when missing. All reads use `state.get("filter_words", [])`.

---

## 8. Testing Strategy

- **verification.py**: Test button callback (role assignment, duplicate click ignores, `discord.Forbidden` on DM), test `!postrules` posts embeds + saves state
- **content_filter.py**: Test flood detection (timestamp deque logic), mention count check, invite regex (match + own-server whitelist), NGword matching (case-insensitive, word boundary, `re.escape` for special chars), admin exemption skips all checks
- **audit_log.py**: Test embed generation for each event type, test bot-message exclusion (`message.author.id == bot.user.id`)
- **setup.py changes**: Test ROLES list has 6 entries including Verified, test `_build_overwrites` sets `read_messages=False` on `@everyone` for non-WELCOME categories, test channel description posting
- **welcome.py changes**: Test that `on_member_join` does NOT assign roles, test that DM is sent
- **content/rules.py**: Test `build_rules_embeds()` returns non-empty list, each embed under 4000 chars, both languages present
- **content/channels.py**: Test that every channel name in CATEGORIES has a matching entry in CHANNEL_DESCRIPTIONS

All tests use mocks — no live Discord connection needed. Existing 58 tests must continue to pass (update fixtures where needed).
