import asyncio
import json
from pathlib import Path
import shutil
import subprocess
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock

import aiohttp
import discord

from classic_bot import ClassicJollyBot, Settings, ROOT


class HostingTests(unittest.IsolatedAsyncioTestCase):
    async def test_minimal_intents_keep_chat_and_reactions_without_retaining_message_history(self):
        bot = ClassicJollyBot(Settings(token="test-only-token"))
        try:
            self.assertTrue(bot.intents.guilds)
            self.assertTrue(bot.intents.guild_messages)
            self.assertTrue(bot.intents.dm_messages)
            self.assertTrue(bot.intents.message_content)
            self.assertFalse(bot.intents.members)
            self.assertFalse(bot.intents.voice_states)
            self.assertFalse(bot.intents.typing)
            self.assertEqual(list(bot.cached_messages), [])
            self.assertIsNone(bot._connection._messages)
        finally:
            await bot.close()

    async def test_real_python_http_client_reaches_signed_node_game_and_preserves_resume(self):
        self.assertIsNotNone(shutil.which("node"), "Install Node 22+ to run the HTTP integration fixture.")
        process = subprocess.Popen(["node", str(ROOT / "tests" / "prefix-server.mjs")],
                                   cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
        bot = None
        try:
            line = await asyncio.wait_for(asyncio.to_thread(process.stdout.readline), timeout=15)
            self.assertTrue(line.strip(), "The local game fixture did not start.")
            port = json.loads(line)["port"]
            site = "http://127.0.0.1:" + str(port)
            bot = ClassicJollyBot(Settings(token="test-only-token", guild_id=222222222222222222,
                                          greeting=False, game_site=site))
            bot.react = AsyncMock()
            channel = SimpleNamespace(id=1395104693847326941, send=AsyncMock())
            author = SimpleNamespace(id=333333333333333333, bot=False, display_name="Player")
            async def command(text, number):
                await bot.on_message(SimpleNamespace(
                    id=888888888888888888 + number, author=author, channel=channel,
                    guild=SimpleNamespace(id=222222222222222222), content=text, webhook_id=None))
            async def state():
                async with aiohttp.ClientSession() as session:
                    async with session.get(site + "/_test/state") as response:
                        return await response.json()
            await command("!play", 0)
            initial = await state()
            await command("!guess holly", 1)
            await command("!guess", 2)
            resumed = await state()
            self.assertEqual(resumed["player"]["active"]["id"], initial["player"]["active"]["id"])
            self.assertEqual(len(resumed["player"]["active"]["guesses"]), 1)
            self.assertEqual(resumed["player"]["roundsStarted"], 1)
            await command("!guess mistletoe", 3)
            solved = await state()
            self.assertTrue(solved["player"]["active"]["solved"])
            self.assertEqual(solved["player"]["ledger"]["1"]["points"], 1500)
            self.assertTrue(solved["sent"][-1]["data"]["embeds"][1]["image"]["url"].endswith("/Tsq5.gif"))
            await command("!play", 4)
            restarted = await state()
            self.assertNotEqual(restarted["player"]["active"]["id"], initial["player"]["active"]["id"])
            self.assertEqual(len(restarted["player"]["active"]["guesses"]), 0)
            self.assertEqual(restarted["player"]["ledger"]["1"]["points"], 1500)
            self.assertEqual(len(restarted["sent"]), 5)
            channel.send.assert_not_awaited()
        finally:
            if bot:
                await bot.close()
            process.terminate()
            await asyncio.to_thread(process.communicate, timeout=10)


if __name__ == "__main__":
    unittest.main()
