# tests/test_engram_cog.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bot.cogs.engram import EngramCog


def _configure_bot(mock_bot):
    mock_bot.config.anthropic_api_key = "sk-test"
    mock_bot.config.engram_storage_path = "./test-data"
    return mock_bot


class TestEngramCog:
    @pytest.mark.asyncio
    async def test_query_returns_results(self, mock_bot):
        cog = EngramCog(_configure_bot(mock_bot))

        mock_result = MagicMock()
        mock_exp = MagicMock()
        mock_exp.action = "ran pytest"
        mock_exp.outcome = "all passed"
        mock_exp.valence = 0.8
        # QueryResult.best is list[tuple[Experience, float]]
        mock_result.best = [(mock_exp, 0.95)]
        mock_result.avoid = []

        with patch.object(cog, "_forge") as mock_forge:
            mock_forge.query = MagicMock(return_value=mock_result)
            interaction = AsyncMock()
            interaction.response = AsyncMock()
            interaction.followup = AsyncMock()

            await cog._handle_query(interaction, "testing")

            interaction.followup.send.assert_called_once()
            embed = interaction.followup.send.call_args.kwargs["embed"]
            assert embed is not None

    @pytest.mark.asyncio
    async def test_query_error_returns_error_embed(self, mock_bot):
        cog = EngramCog(_configure_bot(mock_bot))

        with patch.object(cog, "_forge") as mock_forge:
            mock_forge.query = MagicMock(side_effect=RuntimeError("API timeout"))
            interaction = AsyncMock()
            interaction.response = AsyncMock()
            interaction.followup = AsyncMock()

            await cog._handle_query(interaction, "testing")

            embed = interaction.followup.send.call_args.kwargs["embed"]
            assert "Error" in embed.title
            assert "API timeout" in embed.description

    @pytest.mark.asyncio
    async def test_status_returns_embed(self, mock_bot):
        cog = EngramCog(_configure_bot(mock_bot))

        with patch.object(cog, "_forge") as mock_forge:
            # Forge.status() returns these exact keys
            mock_forge.status = MagicMock(return_value={
                "total_experiences": 10, "total_skills": 3, "unapplied_skills": 1,
            })
            interaction = AsyncMock()
            interaction.response = AsyncMock()
            interaction.followup = AsyncMock()

            await cog._handle_status(interaction)

            interaction.followup.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_crystallize_returns_skills(self, mock_bot):
        cog = EngramCog(_configure_bot(mock_bot))

        mock_skill = MagicMock()
        mock_skill.rule = "Always run tests"
        mock_skill.confidence = 0.85
        mock_skill.evidence_count = 5

        with patch.object(cog, "_forge") as mock_forge:
            mock_forge.crystallize = MagicMock(return_value=[mock_skill])
            interaction = AsyncMock()
            interaction.response = AsyncMock()
            interaction.followup = AsyncMock()

            await cog._handle_crystallize(interaction)

            interaction.followup.send.assert_called_once()

    @pytest.mark.asyncio
    async def test_crystallize_empty_returns_no_skills_message(self, mock_bot):
        cog = EngramCog(_configure_bot(mock_bot))

        with patch.object(cog, "_forge") as mock_forge:
            mock_forge.crystallize = MagicMock(return_value=[])
            interaction = AsyncMock()
            interaction.response = AsyncMock()
            interaction.followup = AsyncMock()

            await cog._handle_crystallize(interaction)

            embed = interaction.followup.send.call_args.kwargs["embed"]
            assert "No new skills found." in embed.description
