# Engram-AI Discord Bot

Discord bot for Engram-AI server management, GitHub/CI integration, and
Engram-AI slash commands.

## Quick Start

1. Create a Discord Application at https://discord.com/developers/applications
2. Enable privileged intents: Members, Message Content
3. Copy `.env.example` to `.env` and fill in values
4. Install dependencies:

   ```bash
   pip install -e ".[dev]"
   ```

5. Run the bot:

   ```bash
   python -m bot.main
   ```

6. In Discord, run `!setup` (Admin only) to create channels and roles
7. Run `!roles` in #role-select to post the role selection embed

## Environment Variables

| Variable | Description |
|----------|-------------|
| `DISCORD_TOKEN` | Bot token from Discord Developer Portal |
| `DISCORD_GUILD_ID` | Target server ID |
| `GITHUB_WEBHOOK_SECRET` | HMAC secret for GitHub webhook verification |
| `ANTHROPIC_API_KEY` | Anthropic API key for Engram-AI Forge |
| `ENGRAM_STORAGE_PATH` | Path to Engram-AI data directory (default: `./data`) |
| `WEBHOOK_HOST` | Bind address for webhook server (default: `127.0.0.1`) |
| `WEBHOOK_PORT` | Port for aiohttp webhook server (default: `8080`) |

## GitHub Webhook Setup

1. Go to GitHub repo Settings > Webhooks > Add webhook
2. Payload URL: `http://your-server:8080/webhook/github`
3. Content type: `application/json`
4. Secret: same as `GITHUB_WEBHOOK_SECRET` in `.env`
5. Events: Push, Pull requests, Issues, Workflow runs, Releases

## Slash Commands

| Command | Description |
|---------|-------------|
| `/query <topic>` | Search Engram-AI experiences |
| `/status` | Show Engram-AI experience/skill counts |
| `/crystallize` | Extract skills from accumulated experiences |

## Manual Testing Checklist

- [ ] Bot connects and posts startup INFO embed to #bot-logs
- [ ] `!setup` creates all categories, channels, and roles
- [ ] `!sync` syncs slash commands to the guild
- [ ] New member join triggers welcome message + Community role
- [ ] Reaction on #role-select grants/removes roles
- [ ] `/query testing` returns Engram-AI results
- [ ] `/status` shows experience/skill counts
- [ ] `/crystallize` extracts skills (if enough experiences)
- [ ] Push to GitHub > embed appears in #github-feed
- [ ] New issue on GitHub > embed appears in #issue-tracker
- [ ] CI workflow completes > embed appears in #ci-cd
- [ ] New release published > embed appears in #changelog
- [ ] `GET http://localhost:8080/health` returns 200

## Tests

```bash
python -m pytest tests/ -v
```
