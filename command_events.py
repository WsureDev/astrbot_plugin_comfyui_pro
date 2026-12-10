"""Consume matched chat commands after their replies have passed through AstrBot."""
from contextlib import aclosing
from functools import wraps

from .qq_reply import capture_reply


def consume_command(handler):
    @wraps(handler)
    async def wrapped(self, event, *args, **kwargs):
        capture_reply(event)
        try:
            async with aclosing(handler(self, event, *args, **kwargs)) as replies:
                async for result in replies:
                    yield result
        finally:
            event.stop_event()

    return wrapped
