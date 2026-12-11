"""Measure local RSS while processing synthetic Discord messages. No bot login."""
from __future__ import annotations

import asyncio
import gc
import json
from pathlib import Path
import resource
import sys
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from classic_bot import ClassicJollyBot, Settings

async def run():
    bot = ClassicJollyBot(Settings(token="test-only-token", guild_id=222222222222222222, greeting=False))
    count = 0
    async def react(message):
        nonlocal count
        count += 1
    bot.react = react
    async with bot:
        # Real discord.py model parsing and dispatch, with no REST calls.
        payload = {"id": "888888888888888888", "channel_id": "1395104693847326941",
                   "author": {"id": "333333333333333333", "username": "Player", "global_name": "Player",
                              "discriminator": "0", "avatar": None, "bot": False, "public_flags": 0},
                   "content": "ordinary conversation " + "x" * 1800, "timestamp": "2026-12-11T18:00:00+00:00",
                   "edited_timestamp": None, "tts": False, "mention_everyone": False,
                   "mentions": [], "mention_roles": [], "attachments": [], "embeds": [],
                   "pinned": False, "type": 0, "flags": 0, "components": []}
        startup = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        for i in range(20000):
            payload["id"] = str(888888888888888888 + i)
            payload["author"]["id"] = str(333333333333333333 + i % 500)
            bot._connection.parse_message_create(payload)
            if i % 50 == 49:
                await asyncio.sleep(0)
        await asyncio.sleep(0)
        gc.collect()
        assert count == 20000
        assert not list(bot.cached_messages)
        # Exercise real File objects and streamed reads of original images.
        image_replies = 0
        async def send(content, **kwargs):
            nonlocal image_replies
            file = kwargs.get("file")
            if file:
                while file.fp.read(65536):
                    pass
                image_replies += 1
        channel = SimpleNamespace(id=1395104693847326941, send=send)
        author = SimpleNamespace(id=333333333333333333, bot=False)
        for i in range(40):
            await bot.on_message(SimpleNamespace(id=i, content="!generatejolly", guild=SimpleNamespace(id=222222222222222222),
                                                channel=channel, author=author, webhook_id=None))
        assert image_replies == 40
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024
        result = {"python": sys.version.split()[0], "messages": 20000, "image_replies": image_replies,
                  "cached_messages": len(bot.cached_messages), "startup_rss_bytes": startup,
                  "peak_rss_bytes": peak, "free_plan_budget_bytes": 100000000}
        print(json.dumps(result))
        if peak >= 85000000:
            raise SystemExit("Local RSS leaves too little headroom for a 100 MB host.")
asyncio.run(run())
