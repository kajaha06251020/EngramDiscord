from __future__ import annotations

import discord


def build_rules_embeds() -> list[discord.Embed]:
    """Return list of rule embeds in both Japanese and English."""
    embeds = []

    embed1 = discord.Embed(
        title="📜 Engram-AI Server Rules / サーバールール",
        description=(
            "**🇬🇧 About Engram-AI**\n"
            "Engram-AI is an open-source project building experience-driven AI memory systems. "
            "This server is the community hub for development, discussion, and support.\n\n"
            "**🇯🇵 Engram-AIについて**\n"
            "Engram-AIは経験駆動型AIメモリシステムを構築するオープンソースプロジェクトです。"
            "このサーバーは開発・議論・サポートのためのコミュニティハブです。\n\n"
            "---\n\n"
            "**🇬🇧 Code of Conduct**\n"
            "1. **Be respectful** — Treat everyone with courtesy. No harassment, hate speech, or personal attacks.\n"
            "2. **Stay on topic** — Use channels for their intended purpose.\n"
            "3. **No spam** — Avoid flooding, excessive mentions, or unsolicited promotions.\n"
            "4. **No NSFW content** — Keep all content safe for work.\n"
            "5. **English & Japanese** — Both languages are welcome in all channels.\n"
            "6. **No unauthorized bots or ads** — Do not post invite links or promote other servers without permission.\n\n"
            "**🇯🇵 行動規範**\n"
            "1. **敬意を持って接する** — 全員に礼儀正しく。ハラスメント、ヘイトスピーチ、個人攻撃は禁止です。\n"
            "2. **トピックに沿う** — チャンネルの目的に合った内容を投稿してください。\n"
            "3. **スパム禁止** — 連投、大量メンション、無許可の宣伝は禁止です。\n"
            "4. **NSFW禁止** — すべてのコンテンツは全年齢対象にしてください。\n"
            "5. **英語と日本語** — どちらの言語も全チャンネルで歓迎します。\n"
            "6. **無許可のBot・広告禁止** — 招待リンクや他サーバーの宣伝は許可なく投稿しないでください。"
        ),
        color=discord.Color.gold(),
    )
    embeds.append(embed1)

    embed2 = discord.Embed(
        title="📋 Channel Guide & Violations / チャンネルガイド・違反処分",
        description=(
            "**🇬🇧 Channel Guide**\n"
            "• **WELCOME** — Read rules, introduce yourself, select roles\n"
            "• **DEVELOPMENT** — Dev discussion, code review (Contributor+ can post)\n"
            "• **REPORTS** — Bug reports and feature requests\n"
            "• **ANNOUNCEMENTS** — Official updates (read-only for most members)\n"
            "• **COMMUNITY** — General chat, help, showcase your projects\n"
            "• **BOT & CI** — Automated GitHub/CI notifications\n\n"
            "**🇯🇵 チャンネルガイド**\n"
            "• **WELCOME** — ルール確認、自己紹介、ロール選択\n"
            "• **DEVELOPMENT** — 開発議論、コードレビュー（Contributor以上が投稿可能）\n"
            "• **REPORTS** — バグ報告と機能リクエスト\n"
            "• **ANNOUNCEMENTS** — 公式アップデート（ほとんどのメンバーは閲覧のみ）\n"
            "• **COMMUNITY** — 雑談、質問、プロジェクト紹介\n"
            "• **BOT & CI** — GitHub/CI自動通知\n\n"
            "---\n\n"
            "**🇬🇧 Violations**\n"
            "1st offense → **Warning** (DM)\n"
            "2nd offense → **Timeout** (1 hour)\n"
            "3rd offense → **Ban**\n\n"
            "Severe violations (doxxing, NSFW, raids) result in an **immediate ban**.\n\n"
            "**🇯🇵 違反処分**\n"
            "1回目 → **警告**（DM）\n"
            "2回目 → **タイムアウト**（1時間）\n"
            "3回目 → **BAN**\n\n"
            "重大な違反（個人情報暴露、NSFW、荒らし）は**即BAN**となります。\n\n"
            "---\n"
            "✅ **Click the button below to agree and gain access / 下のボタンを押して同意し、アクセスを取得してください**"
        ),
        color=discord.Color.gold(),
    )
    embeds.append(embed2)

    return embeds
