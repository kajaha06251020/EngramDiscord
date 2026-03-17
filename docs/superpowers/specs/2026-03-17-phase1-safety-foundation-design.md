# Phase 1: Safety Foundation — Design Spec

## Goal

Add safety and onboarding features to the Engram-AI Discord Bot: rule agreement gate with button-based verification, bilingual channel descriptions, auto-generated rules, spam/word filtering, and detailed audit logging.

## Context

The bot already has: server setup (`!setup`), welcome messages, reaction roles, GitHub webhooks, and Engram-AI slash commands. 58 tests pass. This phase adds the safety layer required before making the server public.

---

## 1. Verification Gate (Button-Based)

### Overview

New members see only the WELCOME category. They must click an "I Agree" button in `#rules` to receive the Verified role, which unlocks all other channels.

### New Role: Verified

Added to the `ROLES` list in `setup.py`, positioned between Community and Tester:

```
Admin > Core Dev > Contributor > Tester > Verified > Community
```

- **Verified**: Granted upon rule agreement. Required to see channels outside WELCOME.
- **Community**: Still assigned alongside Verified on button press (backwards compatibility with existing role-select system).

### Permission Changes

Current: `@everyone` can see WELCOME, COMMUNITY, REPORTS categories.
New: `@everyone` can see only WELCOME category. Verified role required for all others.

| Category | @everyone | Verified |
|----------|-----------|----------|
| WELCOME | view only | view + post (self-introduction, role-select) |
| DEVELOPMENT | hidden | Contributor+ can post, Verified can view |
| REPORTS | hidden | Verified can post |
| ANNOUNCEMENTS | hidden | Verified can view |
| BOT & CI | hidden | Verified can view |
| COMMUNITY | hidden | Verified can post |
| INTERNAL | hidden | Admin/Core Dev only |
| VOICE | hidden | Verified can connect |

### Button Interaction

- `bot/cogs/verification.py` — new Cog
- Uses `discord.ui.View` with a persistent `discord.ui.Button` (custom_id="verify_agree")
- `!postrules` command (Admin only): posts the rules embed + button to `#rules`
- On button press:
  - Check if user already has Verified role (ignore if yes)
  - Add Verified + Community roles
  - Send welcome embed to `#welcome` (moved from `on_member_join`)
  - DM the user a brief welcome message (silently fail if DMs are closed)
- `rules_message_id` saved to `config.json` state
- Persistent view registered in `setup_hook` so button survives bot restarts

### Welcome Flow Change

Current `on_member_join` in `welcome.py`:
1. Assigns Community role immediately
2. Sends welcome embed to `#welcome`

New flow:
1. `on_member_join`: Send a short DM directing them to read `#rules` (silently fail if DMs closed). No role assignment. No public welcome message.
2. User clicks "I Agree" button in `#rules`
3. Bot assigns Verified + Community roles
4. Bot sends welcome embed to `#welcome`

---

## 2. Bilingual Channel Descriptions & Rules

### Channel Description Embeds

After `!setup` creates channels, it auto-posts a pinned embed in each text channel explaining its purpose in Japanese + English.

New file: `bot/content/channels.py` — dictionary mapping channel names to bilingual descriptions.

```python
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
    # ... all channels
}
```

Each embed format:
```
[Channel Name]
🇯🇵 {ja description}
🇬🇧 {en description}
```

Posted and pinned automatically during `!setup`. Stored in a helper function in `bot/content/channels.py`.

### Rules Content

New file: `bot/content/rules.py` — bilingual rules text.

Rules structure (single embed, sections as fields):
1. **About Engram-AI** — Project overview
2. **Code of Conduct** — Respect, no spam, no NSFW, no harassment
3. **Channel Guide** — Brief explanation of each category
4. **Language** — Japanese and English are both welcome
5. **Violations** — Warning → Timeout → Ban
6. **Agreement** — Click button below to agree

The rules embed is posted by `!postrules` command with the persistent "I Agree" button attached.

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

### Flood Detection

- Per-user message timestamp deque (maxlen=5)
- If newest - oldest < 5 seconds → trigger
- Clear deque after trigger
- Use `member.timeout(timedelta(minutes=5))` for timeout

### Invite Link Detection

- Regex: `discord\.gg/|discord\.com/invite/|discordapp\.com/invite/`
- Whitelist own server's vanity URL if set
- Check requires Verified role — Admin/Core Dev messages are exempt

### Logging

All triggers send an embed to `#bot-logs`:
- Red embed for flood/invite
- Username, channel, trigger reason, action taken

### Exemptions

Admin and Core Dev roles are exempt from all spam filters.

---

## 4. NGWord Filter

### Part of `bot/cogs/content_filter.py`

### Commands (Admin only, slash commands)

- `/filter add <word>` — Add word to filter list
- `/filter remove <word>` — Remove word from filter list
- `/filter list` — Show current filter list (ephemeral response)

### Storage

`config.json` state gets a new key:
```json
{
    "filter_words": ["word1", "word2"]
}
```

### Matching

- Case-insensitive
- Word-boundary matching (regex `\b{word}\b`) to avoid false positives
- Checked in `on_message` listener (same as spam filter, runs after spam check)

### Actions

1. Delete the message
2. DM the user: "Your message was removed because it contained a filtered word." (silently fail if DMs closed)
3. Log to `#bot-logs` with yellow embed (word redacted in log, only channel + user shown)

### Exemptions

Admin and Core Dev roles are exempt.

---

## 5. Audit Log

### Implementation: `bot/cogs/audit_log.py`

### Events Tracked

| Event | Discord Event | Embed Color |
|-------|--------------|-------------|
| Message deleted | `on_message_delete` | Red |
| Message edited | `on_message_edit` | Yellow |
| Member banned | `on_member_ban` | Dark red |
| Member kicked | `on_member_remove` + audit log check | Orange |
| Member unbanned | `on_member_unban` | Green |
| Role changed | `on_member_update` (roles diff) | Blue |
| Channel created | `on_guild_channel_create` | Green |
| Channel deleted | `on_guild_channel_delete` | Red |
| Invite created | `on_invite_create` | Blurple |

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
- Show author (not the deleter — we can check audit log for that)
- For edits: show before/after

### Bot Message Exclusion

Ignore events caused by the bot itself (e.g., bot deleting filtered messages should not trigger a delete log).

### Member Screening (Discord Built-in)

- `!screening` command (Admin only) enables Discord's native Membership Screening via the API
- This is a supplementary defense alongside the button verification

---

## 6. File Structure

### New Files

```
bot/
├── content/
│   ├── __init__.py
│   ├── rules.py          # Bilingual rules text
│   └── channels.py       # Bilingual channel descriptions
├── cogs/
│   ├── verification.py   # Button verification gate + !postrules
│   ├── content_filter.py # Spam filter + NGword filter
│   └── audit_log.py      # Audit log events
tests/
├── test_verification.py
├── test_content_filter.py
├── test_audit_log.py
├── test_rules_content.py
└── test_channel_descriptions.py
```

### Modified Files

```
bot/cogs/setup.py        # Add Verified role, update permissions, post channel descriptions
bot/cogs/welcome.py      # Remove auto-role, change to DM-only on join
bot/utils/embeds.py      # Add audit/filter embed builders
bot/main.py              # Register new cogs, add persistent view in setup_hook
tests/test_setup_cog.py  # Update for new role and permission changes
tests/test_welcome_cog.py # Update for new welcome flow
```

---

## 7. Data Model Changes

`config.json` additions:

```json
{
    "channel_ids": { ... },
    "role_ids": { ..., "Verified": 123 },
    "rules_message_id": 456,
    "filter_words": []
}
```

---

## 8. Testing Strategy

- **verification.py**: Test button callback (role assignment, duplicate click, DM failure)
- **content_filter.py**: Test flood detection (timestamp deque), mention count, invite regex, NGword matching (case, boundary), admin exemption
- **audit_log.py**: Test embed generation for each event type, bot-message exclusion
- **setup.py changes**: Test Verified role creation, new permission overwrites, channel description posting
- **welcome.py changes**: Test that `on_member_join` no longer assigns roles
- **content/rules.py**: Test that rules text is non-empty for both languages
- **content/channels.py**: Test that all channel names in CATEGORIES have descriptions

All tests use mocks — no live Discord connection needed.
