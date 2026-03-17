from __future__ import annotations

import discord


_LEVEL_CONFIG = {
    "INFO":  {"color": discord.Color.green(),  "icon": "\U0001f7e2"},
    "WARN":  {"color": discord.Color.yellow(), "icon": "\U0001f7e1"},
    "ERROR": {"color": discord.Color.red(),    "icon": "\U0001f534"},
}


def log_embed(level: str, title: str, description: str) -> discord.Embed:
    cfg = _LEVEL_CONFIG.get(level, _LEVEL_CONFIG["INFO"])
    return discord.Embed(
        title=f"{cfg['icon']} {level}: {title}",
        description=description,
        color=cfg["color"],
    )


def github_pr_embed(action: str, title: str, url: str, user: str, body: str | None = None) -> discord.Embed:
    action_icons = {"opened": "\U0001f7e2", "closed": "\U0001f534", "merged": "\U0001f7e3"}
    icon = action_icons.get(action, "\U0001f535")
    desc = f"**{user}** {action} PR\n"
    if body:
        desc += f"\n{body[:200]}"
    return discord.Embed(title=f"{icon} PR: {title}", description=desc, url=url, color=discord.Color.blurple())


def github_push_embed(branch: str, pusher: str, commits: list[dict], compare_url: str) -> discord.Embed:
    lines = []
    for c in commits[:10]:
        short = c["id"][:7]
        msg = c["message"].split("\n")[0][:60]
        lines.append(f"[`{short}`]({c['url']}) {msg}")
    return discord.Embed(
        title=f"\U0001f4e6 Push to {branch} ({len(commits)} commits)",
        description="\n".join(lines),
        url=compare_url,
        color=discord.Color.blurple(),
    ).set_footer(text=f"Pushed by {pusher}")


def github_issue_embed(action: str, title: str, url: str, user: str, body: str | None = None) -> discord.Embed:
    desc = f"**{user}** {action} issue\n"
    if body:
        desc += f"\n{body[:200]}"
    return discord.Embed(title=f"\U0001f41b Issue: {title}", description=desc, url=url, color=discord.Color.orange())


def ci_result_embed(workflow: str, status: str, branch: str, url: str, duration: str) -> discord.Embed:
    is_success = status == "success"
    icon = "\u2705" if is_success else "\u274c"
    color = discord.Color.green() if is_success else discord.Color.red()
    return discord.Embed(
        title=f"{icon} {workflow} — {status}",
        description=f"**Branch:** {branch}\n**Duration:** {duration}",
        url=url, color=color,
    )


def github_release_embed(tag: str, name: str, url: str, body: str | None = None) -> discord.Embed:
    desc = f"**{name}**\n\n{(body or 'No description')[:500]}"
    return discord.Embed(
        title=f"\U0001f389 Release: {tag}",
        description=desc,
        url=url,
        color=discord.Color.gold(),
    )


def engram_query_embed(topic: str, results: list[dict]) -> discord.Embed:
    lines = []
    for r in results[:5]:
        valence = r.get("valence", 0)
        icon = "\u2705" if valence >= 0 else "\u26a0\ufe0f"
        lines.append(f"{icon} **{r['action']}** → {r['outcome']} (valence: {valence:.1f})")
    return discord.Embed(
        title=f"\U0001f50d Query: {topic}",
        description="\n".join(lines) if lines else "No results found.",
        color=discord.Color.blurple(),
    )


def engram_status_embed(stats: dict) -> discord.Embed:
    lines = [f"**{k.replace('_', ' ').title()}:** {v}" for k, v in stats.items()]
    return discord.Embed(title="\U0001f4ca Engram-AI Status", description="\n".join(lines), color=discord.Color.blurple())


def audit_log_embed(
    event_type: str,
    color: discord.Color,
    user: str,
    channel: str,
    details: str,
) -> discord.Embed:
    truncated = details[:1000] if len(details) > 1000 else details
    return discord.Embed(
        title=f"📋 {event_type}",
        description=(
            f"**User:** {user}\n"
            f"**Channel:** {channel}\n"
            f"**Details:** {truncated}"
        ),
        color=color,
    )


def filter_log_embed(
    trigger: str,
    user: str,
    channel: str,
    action: str,
    color: discord.Color = discord.Color.red(),
) -> discord.Embed:
    return discord.Embed(
        title=f"🛡️ {trigger}",
        description=(
            f"**User:** {user}\n"
            f"**Channel:** {channel}\n"
            f"**Action:** {action}"
        ),
        color=color,
    )
