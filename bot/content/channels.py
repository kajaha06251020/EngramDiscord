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
    "self-introduction": {
        "ja": "自己紹介をしてください。あなたのことを教えてください！",
        "en": "Introduce yourself. Tell us about you!",
    },
    "role-select": {
        "ja": "リアクションでロールを選択してください。",
        "en": "React to select your roles.",
    },
    "dev-general": {
        "ja": "開発全般の議論",
        "en": "General development discussion",
    },
    "dev-frontend": {
        "ja": "フロントエンド開発の議論",
        "en": "Frontend development discussion",
    },
    "dev-backend": {
        "ja": "バックエンド開発の議論",
        "en": "Backend development discussion",
    },
    "dev-v02": {
        "ja": "v0.2 開発に関する議論",
        "en": "Discussion about v0.2 development",
    },
    "code-review": {
        "ja": "コードレビューの依頼と議論",
        "en": "Code review requests and discussion",
    },
    "bug-reports": {
        "ja": "バグ報告はこちらに投稿してください。",
        "en": "Post bug reports here.",
    },
    "feature-requests": {
        "ja": "新機能のリクエストはこちらに投稿してください。",
        "en": "Post feature requests here.",
    },
    "issue-tracker": {
        "ja": "GitHubのIssue通知が表示されます。",
        "en": "GitHub issue notifications appear here.",
    },
    "announcements": {
        "ja": "公式アナウンスチャンネルです。",
        "en": "Official announcements channel.",
    },
    "changelog": {
        "ja": "リリースノートと更新履歴",
        "en": "Release notes and update history",
    },
    "github-feed": {
        "ja": "GitHubのPush・PR通知が表示されます。",
        "en": "GitHub push and PR notifications appear here.",
    },
    "ci-cd": {
        "ja": "CI/CDパイプラインの結果が表示されます。",
        "en": "CI/CD pipeline results appear here.",
    },
    "bot-logs": {
        "ja": "Botのログと監査情報",
        "en": "Bot logs and audit information",
    },
    "general": {
        "ja": "自由に雑談してください。",
        "en": "Free chat for anything.",
    },
    "help": {
        "ja": "質問や助けが必要なときはこちら。",
        "en": "Ask questions and get help here.",
    },
    "showcase": {
        "ja": "あなたの作品やプロジェクトを共有してください。",
        "en": "Share your work and projects.",
    },
    "core-dev": {
        "ja": "コア開発者専用チャンネル",
        "en": "Core developers only channel",
    },
    "planning": {
        "ja": "プロジェクト計画と戦略",
        "en": "Project planning and strategy",
    },
    "admin": {
        "ja": "管理者専用チャンネル",
        "en": "Administrators only channel",
    },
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
