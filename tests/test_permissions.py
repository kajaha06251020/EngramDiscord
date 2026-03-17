import pytest
from unittest.mock import AsyncMock, MagicMock
from bot.utils.permissions import require_role


class TestRequireRole:
    @pytest.mark.asyncio
    async def test_allows_matching_role(self):
        ctx = MagicMock()
        admin_role = MagicMock()
        admin_role.name = "Admin"
        ctx.author.roles = [admin_role]
        ctx.send = AsyncMock()
        called = False

        @require_role("Admin")
        async def my_command(self_cog, ctx_arg):
            nonlocal called
            called = True

        await my_command(None, ctx)
        assert called

    @pytest.mark.asyncio
    async def test_rejects_missing_role(self):
        ctx = MagicMock()
        ctx.author.roles = []
        ctx.send = AsyncMock()
        called = False

        @require_role("Admin")
        async def my_command(self_cog, ctx_arg):
            nonlocal called
            called = True

        await my_command(None, ctx)
        assert not called
        ctx.send.assert_called_once()
