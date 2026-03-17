from __future__ import annotations

import functools
from typing import Callable


def require_role(role_name: str) -> Callable:
    def decorator(func: Callable) -> Callable:
        @functools.wraps(func)
        async def wrapper(self, ctx, *args, **kwargs):
            if any(r.name == role_name for r in ctx.author.roles):
                return await func(self, ctx, *args, **kwargs)
            await ctx.send(f"Permission denied. Requires **{role_name}** role.")
        return wrapper
    return decorator
