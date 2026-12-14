"""Jolly Bot chat, reactions and public prefix commands.

The persistent worker listens to Discord; the game API saves rounds and points.
"""

from __future__ import annotations

from dataclasses import dataclass
import asyncio
import hashlib
import hmac
import json
import logging
import math
import os
from pathlib import Path
import random
import sys
import time
from urllib.parse import urlsplit

import aiohttp

import discord
from dotenv import load_dotenv

from data_loader import load_json
from responses import get_response

ROOT = Path(__file__).resolve().parent
DEFAULT_CHANNEL = 1395104693847326941
LOG = logging.getLogger("jolly.classic")


def flag(name: str, default: bool) -> bool:
    value = os.getenv(name, str(default)).strip().lower()
    if value not in {"true", "false", "yes", "no", "1", "0"}:
        raise ValueError(f"{name} must be true or false.")
    return value in {"true", "yes", "1"}


@dataclass(frozen=True)
class Settings:
    token: str
    guild_id: int | None = None
    announcement_channel: int = DEFAULT_CHANNEL
    react: bool = True
    greeting: bool = True
    cooldown: float = 0.0
    channel_ids: frozenset[int] = frozenset()
    game_site: str = "https://dainty-brigadeiros-d17499.netlify.app"


def load_settings(require_token: bool = True) -> Settings:
    load_dotenv(ROOT / ".env", override=False)
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if require_token and (not token or token == "YOUR_BOT_TOKEN_HERE"):
        raise ValueError("Set DISCORD_TOKEN in your environment or the local .env file.")
    raw_guild = os.getenv("GUILD_ID", "").strip()
    guild_id = int(raw_guild) if raw_guild and raw_guild != "0" else None
    channel = int(os.getenv("ANNOUNCEMENT_CHANNEL_ID", str(DEFAULT_CHANNEL)))
    channels = frozenset(int(v.strip()) for v in os.getenv("CHAT_CHANNEL_IDS", "").split(",") if v.strip())
    cooldown = float(os.getenv("CHAT_COOLDOWN_SECONDS", "0"))
    if not math.isfinite(cooldown) or cooldown < 0:
        raise ValueError("CHAT_COOLDOWN_SECONDS must be a finite, nonnegative number.")
    if channel <= 0 or guild_id is not None and guild_id <= 0 or any(c <= 0 for c in channels):
        raise ValueError("Discord IDs must be positive integers.")
    game_site = os.getenv("GAME_SITE_URL", "https://dainty-brigadeiros-d17499.netlify.app").strip().rstrip("/")
    url = urlsplit(game_site)
    if url.scheme != "https" or not url.netloc or url.username or url.password or url.query or url.fragment or url.path:
        raise ValueError("GAME_SITE_URL must be your HTTPS site address without a path.")
    return Settings(token, guild_id, channel, flag("REACT_TO_MESSAGES", True),
                    flag("STARTUP_GREETING", True), cooldown, channels, game_site)



HELP = (
    "You ready to get Jolly?! HO HO HO\n"
    "- 🎄 Say `jolly` for one of my original replies.\n"
    "- 🎄 Send 🎄, 🎅, 🤶 or 😉 and see what I have to say.\n"
    "- 🎄 Use `!generatejollyimage` or `!generatejolly` for a classic picture.\n"
    "- 🎄 Say `jolly update`, `ho ho ho`, or ask `are you the jolliest of them all?`\n"
    "- 🎄 Say `jolly secret` or use `!jollyart` for a little extra chaos.\n"
    "- 🎄 Use `!play` for a fresh public game from 100 Christmas words.\n"
    "  - Use `!guess` to reopen a paused game with the same word and remaining guesses.\n"
    "  - Use `!guess your word` or the Make a guess button to submit.\n"
    "  - Five guesses per round. Use `!hint` for one free clue. Follow the hot/cold feedback. Play whenever you like.\n"
    "- 🎄 Use `!jollyscore` for progress, `!share` for a color card, or `!lastgame` for your last result.\n"
    "- 🎄 Use `!leaderboard` for the Christmas board, opening December 25.\n"
    "- 🎄 Prefix a supported non-game text command with `?` for a DM.\n"
    "- 🎄 Find my secrets... HO HO HO\n"
    "Games and guesses are public. Only you can use your game's buttons.\n"
    "Only the guessing game earns board points. Chat and reactions never use guesses."
)


class ClassicJollyBot(discord.Client):
    def __init__(self, settings: Settings):
        intents = discord.Intents.none()
        intents.guilds = True
        intents.messages = True
        intents.message_content = True
        super().__init__(intents=intents, max_messages=None,
                         member_cache_flags=discord.MemberCacheFlags.none(),
                         allowed_mentions=discord.AllowedMentions.none(),
                         activity=discord.Game(name="🎄 Being jolly · !play"))
        self.settings = settings
        self.chat_guild_id = settings.guild_id
        self.greeted = False
        self.reply_times: dict[tuple[int, int], float] = {}
        self.fun = load_json("fun.json")
        self.images = []
        for relative in load_json("santa_images.json"):
            path = ROOT / relative
            if not path.is_file():
                path = next(iter(sorted((ROOT / "images").glob(path.stem + ".*"))), path)
            if path.is_file():
                self.images.append(path)
        if not self.images:
            raise ValueError("No classic images found. Keep the images/ directory with the bot.")

    async def on_ready(self) -> None:
        LOG.info("Jolly Bot connected as %s. Public games start with !play.", self.user)
        channel = self.get_channel(self.settings.announcement_channel)
        if channel is None:
            try:
                channel = await self.fetch_channel(self.settings.announcement_channel)
            except discord.HTTPException:
                LOG.warning("Cannot access the announcement channel. Check its ID and bot permissions.")
                return
        guild = getattr(channel, "guild", None)
        if guild is None or self.chat_guild_id is not None and guild.id != self.chat_guild_id:
            LOG.error("The announcement channel must belong to GUILD_ID.")
            return
        self.chat_guild_id = guild.id
        if self.greeted or not self.settings.greeting:
            return
        self.greeted = True
        try:
            await channel.send(
                "The Jolliest Possible Bot is Ready for your Use! 🎄🤶🎅\n\n"
                "The original chat replies and 🎄 reactions are back. Say `help` for commands.\n"
                "Use `!play` for a public word game, or `!guess` to reopen yours. Five guesses per round!"
            )
        except discord.HTTPException:
            LOG.warning("Could not send the startup greeting. Chat features remain available.")

    def accepts(self, message: discord.Message) -> bool:
        if message.author.bot or getattr(message, "webhook_id", None):
            return False
        if message.guild is None:
            return True
        if self.chat_guild_id is None or message.guild.id != self.chat_guild_id:
            return False
        return not self.settings.channel_ids or message.channel.id in self.settings.channel_ids

    async def react(self, message: discord.Message) -> None:
        if not self.settings.react:
            return
        try:
            await message.add_reaction("🎄")
        except discord.HTTPException:
            LOG.debug("Could not react to a message; check Add Reactions and Read Message History.")

    async def reply(self, message: discord.Message, private: bool, content: str, *, image=None) -> None:
        destination = message.author if private else message.channel
        kwargs = {}
        if image is not None:
            kwargs["file"] = discord.File(image)
        try:
            await destination.send(content, **kwargs)
        except discord.Forbidden:
            if private:
                try:
                    await message.channel.send("I couldn't DM you. Try the same command here.")
                except discord.HTTPException:
                    LOG.warning("Neither the DM nor the fallback message could be sent.")
            else:
                LOG.warning("Cannot send a chat reply in this channel.")
        except discord.HTTPException:
            LOG.warning("A chat reply could not be sent.")
        finally:
            if "file" in kwargs:
                kwargs["file"].close()

    async def game_command(self, message: discord.Message, action: str, word: str = "") -> None:
        payload = {"action": action, "guildId": str(message.guild.id),
                   "channelId": str(message.channel.id), "userId": str(message.author.id),
                   "userName": str(message.author.display_name)[:80], "messageId": str(message.id)}
        if action == "guess":
            payload["word"] = word
        body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        url = self.settings.game_site + "/.netlify/functions/chat-game"
        try:
            async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=45)) as session:
                for attempt in range(2):
                    timestamp = str(int(time.time()))
                    signature = hmac.new(self.settings.token.encode(), timestamp.encode() + b"." + body,
                                         hashlib.sha256).hexdigest()
                    async with session.post(url, data=body, headers={
                        "Content-Type": "application/json", "x-jolly-chat-timestamp": timestamp,
                        "x-jolly-chat-signature": signature,
                    }, allow_redirects=False) as response:
                        result = await response.json(content_type=None)
                        if response.status == 200 and result.get("ok"):
                            return
                        if response.status < 500:
                            break
                    if attempt == 0:
                        await asyncio.sleep(2)
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            # The command message ID stays the same on retries; a guess is never charged twice.
            LOG.warning("The game API could not confirm a chat command. Check GAME_SITE_URL and the shared token.")
        await self.reply(message, False, "The workshop couldn't confirm that reply. Type `!guess` to reopen your saved game. "
                         "The host should check the game deployment, GAME_SITE_URL and the shared DISCORD_TOKEN.")

    async def on_message(self, message: discord.Message) -> None:
        if not self.accepts(message):
            return
        # React even to plain conversation or image-only messages, like the original.
        await self.react(message)
        original = message.content.strip()
        private = original.startswith("?")
        text = original[1:].strip() if private else original
        lowered = text.casefold()
        if not text:
            return

        # Recognize the command first: a game word such as "help" cannot trigger chat.
        parts = text.split(maxsplit=1)
        command, argument = parts[0], parts[1] if len(parts) > 1 else ""
        game_actions = {"!play": "play", "!guess": "guess" if argument.strip() else "resume",
                        "!jollyscore": "jollyscore", "!score": "jollyscore",
                        "!hint": "hint", "!leaderboard": "leaderboard", "!share": "share", "!lastgame": "lastgame"}
        if command.casefold() in game_actions:
            if private or message.guild is None:
                await self.reply(message, private, "Games are public. Type `!play` or `!guess` inside your Discord server.")
                return
            if command.casefold() == "!play" and argument.strip():
                await self.reply(message, False, "Type `!play` by itself for a fresh game. Use `!guess your word` to guess.")
                return
            await self.game_command(message, game_actions[command.casefold()], argument.strip())
            return

        image = None
        if lowered in {"!generatejolly", "!generatejollyimage"}:
            content, image = "Remember to be Jolly!", random.choice(self.images)
        elif lowered.startswith("!advent"):
            content = "📦 The old Advent activity is archived. Scheduled posts are just the Christmas countdown. Use `!play` whenever you want a guessing game!"
        elif "help" in lowered:
            content = HELP
        elif lowered in {"jolly secret", "!secret", "elf radio", "cookie audit", "sudo jolly", "north pole confidential"}:
            content = random.choice(self.fun["secrets"])
        elif lowered in {"!jollyart", "jolly art", "show me the tree"}:
            content = random.choice(list(self.fun["art"].values()))
        elif lowered.startswith("!jollyart "):
            content = self.fun["art"].get(lowered.split(maxsplit=1)[1], self.fun["art"]["tree"])
        else:
            content = get_response(text)
        if content is None:
            return
        now = time.monotonic()
        key = (message.channel.id, message.author.id)
        if now - self.reply_times.get(key, -math.inf) < self.settings.cooldown:
            return
        if self.settings.cooldown:
            self.reply_times[key] = now
            if len(self.reply_times) > 2000:
                self.reply_times = {k: t for k, t in self.reply_times.items() if now - t < 600}
        await self.reply(message, private, content, image=image)


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        client = ClassicJollyBot(load_settings())
    except (OSError, ValueError, KeyError) as exc:
        print(f"Jolly Bot setup needs attention: {exc}", file=sys.stderr)
        return 1
    try:
        client.run(client.settings.token, log_handler=None)
    except discord.PrivilegedIntentsRequired:
        print("Enable Message Content Intent in Discord Developer Portal > Bot, then start again.", file=sys.stderr)
        return 1
    except discord.LoginFailure:
        print("The bot token was rejected. Use the same valid DISCORD_TOKEN as your Netlify project.", file=sys.stderr)
        return 1
    return 0
