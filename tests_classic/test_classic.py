from dataclasses import replace
import hashlib
import hmac
import json
import os
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import AsyncMock, Mock, patch

import discord

from classic_bot import ClassicJollyBot, Settings, ROOT, HELP, load_settings
from responses import JOLLY_PHRASES


def forbidden():
    return discord.Forbidden(SimpleNamespace(status=403, reason="Forbidden"), {"code": 50013, "message": "Missing permissions"})


class ClassicTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.settings = Settings(token="test-token", guild_id=100)
        self.bot = ClassicJollyBot(self.settings)
        self.channel = SimpleNamespace(id=1395104693847326941, guild=SimpleNamespace(id=100), send=AsyncMock())
        self.author = SimpleNamespace(id=200, bot=False, display_name="Player", send=AsyncMock())
        self.scores_path = ROOT / "data" / "jolly_scores.json"
        self.scores_hash = hashlib.sha256(self.scores_path.read_bytes()).hexdigest()

    async def asyncTearDown(self):
        self.assertEqual(hashlib.sha256(self.scores_path.read_bytes()).hexdigest(), self.scores_hash)
        await self.bot.close()

    def message(self, content="ordinary chat", **extra):
        values = dict(author=self.author, guild=SimpleNamespace(id=100), channel=self.channel,
                      content=content, id=888888888888888888, webhook_id=None, add_reaction=AsyncMock())
        values.update(extra)
        return SimpleNamespace(**values)

    async def test_ordinary_messages_get_tree_reactions_without_text_replies(self):
        message = self.message()
        await self.bot.on_message(message)
        message.add_reaction.assert_awaited_once_with("🎄")
        self.channel.send.assert_not_awaited()

    async def test_image_only_messages_also_get_reactions(self):
        message = self.message("")
        await self.bot.on_message(message)
        message.add_reaction.assert_awaited_once_with("🎄")

    async def test_jolly_uses_the_original_phrase_list(self):
        await self.bot.on_message(self.message("jolly"))
        self.assertIn(self.channel.send.call_args.args[0], JOLLY_PHRASES)

    async def test_original_personality_and_specific_responses_are_unchanged(self):
        pairs = {"🎄": "Ugly ass tree bro 🎄", "🎅": "the big man himself",
                 "🤶": "she is quite jolly I would say myself", "rudolph": "An old friend of mine...",
                 "ho ho ho": "I can see you being super jolly!", "jolly update": "Yup I updated... again...",
                 "are you the jolliest of them all?": "Only the jolliest of them all",
                 "merry christmas!": "Merry Christmas to you too! 🎄"}
        for text, expected in pairs.items():
            with self.subTest(text=text):
                await self.bot.on_message(self.message(text))
                self.assertEqual(self.channel.send.call_args.args[0], expected)

    async def test_help_mentions_anytime_play_five_per_round_and_no_daily_reset(self):
        await self.bot.on_message(self.message("help"))
        content = self.channel.send.call_args.args[0]
        self.assertIn("!play", content)
        self.assertNotIn("/play", content)
        self.assertNotIn("/guess", content)
        self.assertNotIn("hint", content.casefold())
        self.assertIn("\n  - Use `!guess` to reopen a paused game", content)
        self.assertIn("whenever", content)
        self.assertIn("Five guesses per round", content)
        self.assertIn("!generatejolly", content)
        self.assertNotIn("per day", content)

    async def test_both_original_image_commands_still_send_real_images(self):
        for text in ["!generatejolly", "!generatejollyimage"]:
            await self.bot.on_message(self.message(text))
            self.assertEqual(self.channel.send.call_args.args[0], "Remember to be Jolly!")
            self.assertIn("file", self.channel.send.call_args.kwargs)

    async def test_stale_33_jpg_path_is_repaired_to_the_original_jpeg(self):
        from data_loader import load_json
        with patch("classic_bot.load_json", side_effect=lambda name: ["images/33.jpg"] if name == "santa_images.json" else load_json(name)):
            bot = ClassicJollyBot(self.settings)
        self.assertEqual(bot.images[0].name, "33.jpeg")
        await bot.close()

    async def test_question_prefix_still_sends_a_private_dm(self):
        await self.bot.on_message(self.message("?rudolph"))
        self.author.send.assert_awaited_once_with("An old friend of mine...")
        self.channel.send.assert_not_awaited()

    async def test_blocked_dm_gets_a_clear_fallback(self):
        self.author.send.side_effect = forbidden()
        await self.bot.on_message(self.message("?rudolph"))
        self.assertIn("couldn't DM", self.channel.send.call_args.args[0])

    async def test_bot_and_webhook_messages_are_ignored_to_avoid_loops(self):
        for message in [self.message(author=SimpleNamespace(id=201, bot=True)), self.message(webhook_id=42)]:
            await self.bot.on_message(message)
            message.add_reaction.assert_not_awaited()
        self.channel.send.assert_not_awaited()

    async def test_other_servers_are_ignored(self):
        message = self.message("jolly", guild=SimpleNamespace(id=101))
        await self.bot.on_message(message)
        message.add_reaction.assert_not_awaited()
        self.channel.send.assert_not_awaited()

    async def test_all_accessible_channels_in_the_configured_server_work(self):
        message = self.message("rudolph", channel=SimpleNamespace(id=444, send=AsyncMock()))
        await self.bot.on_message(message)
        message.channel.send.assert_awaited_once_with("An old friend of mine...")

    async def test_optional_channel_allowlist_is_respected(self):
        self.bot.settings = replace(self.settings, channel_ids=frozenset({555}))
        message = self.message("jolly")
        await self.bot.on_message(message)
        message.add_reaction.assert_not_awaited()

    async def test_reaction_permission_failures_do_not_break_chat_replies(self):
        message = self.message("rudolph")
        message.add_reaction.side_effect = forbidden()
        await self.bot.on_message(message)
        self.channel.send.assert_awaited_once_with("An old friend of mine...")

    async def test_reactions_can_be_disabled_without_disabling_replies(self):
        self.bot.settings = replace(self.settings, react=False)
        message = self.message("rudolph")
        await self.bot.on_message(message)
        message.add_reaction.assert_not_awaited()
        self.channel.send.assert_awaited_once()

    async def test_default_has_no_chat_reply_cooldown_like_the_original(self):
        await self.bot.on_message(self.message("rudolph"))
        await self.bot.on_message(self.message("rudolph"))
        self.assertEqual(self.channel.send.await_count, 2)

    async def test_optional_cooldown_does_not_stop_message_reactions(self):
        self.bot.settings = replace(self.settings, cooldown=8)
        messages = [self.message("rudolph"), self.message("rudolph")]
        for message in messages:
            await self.bot.on_message(message)
            message.add_reaction.assert_awaited_once()
        self.assertEqual(self.channel.send.await_count, 1)

    async def test_play_starts_through_the_signed_api_without_a_duplicate_chat_reply(self):
        self.bot.game_command = AsyncMock()
        message = self.message("!play")
        await self.bot.on_message(message)
        self.bot.game_command.assert_awaited_once_with(message, "play", "")
        self.channel.send.assert_not_awaited()

    async def test_guess_without_an_argument_reopens_instead_of_restarting(self):
        self.bot.game_command = AsyncMock()
        message = self.message("!guess")
        await self.bot.on_message(message)
        self.bot.game_command.assert_awaited_once_with(message, "resume", "")

    async def test_guess_words_do_not_trigger_the_original_chat_handlers(self):
        self.bot.game_command = AsyncMock()
        for word in ["help", "jolly", "rudolph", "ho ho ho"]:
            message = self.message("!guess " + word)
            await self.bot.on_message(message)
            self.bot.game_command.assert_awaited_with(message, "guess", word)
        self.channel.send.assert_not_awaited()

    async def test_game_commands_are_public_and_cannot_start_from_a_dm(self):
        self.bot.game_command = AsyncMock()
        await self.bot.on_message(self.message("?!play"))
        self.bot.game_command.assert_not_awaited()
        self.assertIn("public", self.author.send.call_args.args[0])
        await self.bot.on_message(self.message("!play", guild=None))
        self.bot.game_command.assert_not_awaited()

    async def test_score_command_uses_the_same_game_ledger(self):
        self.bot.game_command = AsyncMock()
        message = self.message("!jollyscore")
        await self.bot.on_message(message)
        self.bot.game_command.assert_awaited_once_with(message, "jollyscore", "")

    async def test_signed_bridge_uses_string_ids_and_escapes_no_secret_into_chat(self):
        calls = []
        class Response:
            status = 200
            async def __aenter__(self): return self
            async def __aexit__(self, *_): pass
            async def json(self, **_): return {"ok": True}
        class Session:
            def __init__(self, **_): pass
            async def __aenter__(self): return self
            async def __aexit__(self, *_): pass
            def post(self, url, **kwargs):
                calls.append((url, kwargs))
                return Response()
        with patch("classic_bot.aiohttp.ClientSession", Session), patch("classic_bot.time.time", return_value=1797012000):
            await self.bot.game_command(self.message("!guess holly"), "guess", "holly")
        url, kwargs = calls[0]
        self.assertTrue(url.endswith("/.netlify/functions/chat-game"))
        payload = json.loads(kwargs["data"])
        self.assertEqual(payload["messageId"], "888888888888888888")
        self.assertIsInstance(payload["userId"], str)
        self.assertEqual(payload["word"], "holly")
        timestamp = kwargs["headers"]["x-jolly-chat-timestamp"]
        expected = hmac.new(b"test-token", timestamp.encode() + b"." + kwargs["data"], hashlib.sha256).hexdigest()
        self.assertEqual(expected, kwargs["headers"]["x-jolly-chat-signature"])
        self.assertFalse(kwargs["allow_redirects"])
        self.channel.send.assert_not_awaited()

    async def test_old_advent_activity_stays_archived(self):
        await self.bot.on_message(self.message("!advent"))
        content = self.channel.send.call_args.args[0]
        self.assertIn("archived", content)
        self.assertIn("just the Christmas countdown", content)
        self.assertNotIn("file", self.channel.send.call_args.kwargs)

    async def test_secrets_and_text_art_are_available_in_normal_chat(self):
        await self.bot.on_message(self.message("jolly secret"))
        self.assertIn(self.channel.send.call_args.args[0], self.bot.fun["secrets"])
        await self.bot.on_message(self.message("!jollyart tree"))
        self.assertEqual(self.channel.send.call_args.args[0], self.bot.fun["art"]["tree"])

    async def test_startup_greeting_runs_once_not_on_every_reconnect(self):
        self.bot.get_channel = Mock(return_value=self.channel)
        await self.bot.on_ready()
        await self.bot.on_ready()
        self.assertEqual(self.channel.send.await_count, 1)
        self.assertNotIn("daily", self.channel.send.call_args.args[0])

    async def test_message_content_intent_is_enabled_for_old_chat_triggers(self):
        self.assertTrue(self.bot.intents.message_content)

    async def test_missing_guild_id_can_be_resolved_from_the_announcement_channel(self):
        self.bot.chat_guild_id = None
        self.bot.get_channel = Mock(return_value=self.channel)
        await self.bot.on_ready()
        self.assertEqual(self.bot.chat_guild_id, 100)

    async def test_existing_netlify_environment_settings_can_be_reused(self):
        with patch.dict(os.environ, {"DISCORD_TOKEN": "existing-token", "GUILD_ID": "123456789012345678", "ANNOUNCEMENT_CHANNEL_ID": "1395104693847326941"}, clear=True):
            settings = load_settings()
        self.assertEqual(settings.token, "existing-token")
        self.assertTrue(settings.react)
        self.assertEqual(settings.cooldown, 0)
        self.assertEqual(settings.game_site, "https://dainty-brigadeiros-d17499.netlify.app")


if __name__ == "__main__":
    unittest.main()
