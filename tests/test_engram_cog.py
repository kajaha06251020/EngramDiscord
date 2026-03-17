# tests/test_engram_cog.py
import pytest
from unittest.mock import AsyncMock, MagicMock, patch
from bot.cogs.engram import EngramCog


class TestEngramCog:
    def _make_cog(self):
        bot = MagicMock()
        bot.config = MagicMock()
        bot.config.anthropic_api_key = "sk-test"
        bot.config.engram_storage_path = "./test-data"
        return EngramCog(bot)

    @pytest.mark.asyncio
    async def test_query_returns_results(self):
        cog = self._make_cog()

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
            call_kwargs = interaction.followup.send.call_args
            embed = call_kwargs.kwargs.get("embed") or call_kwargs.args[0]
            assert embed is not None

    @pytest.mark.asyncio
    async def test_status_returns_embed(self):
        cog = self._make_cog()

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
    async def test_crystallize_returns_skills(self):
        cog = self._make_cog()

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
