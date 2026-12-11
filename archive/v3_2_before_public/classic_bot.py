"""Restore Jolly Bot's chat personality without taking over its Netlify game.

This client listens to messages and adds reactions. Discord continues delivering
slash commands and game buttons to the existing HTTP interactions endpoint.
There is deliberately no command-tree sync, scoring code or seasonal scheduler.
"""

from __future__ import annotations

from dataclasses import dataclass
import logging
import math
import os
from pathlib import Path
import random
import sys
import time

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
    return Settings(token, guild_id, channel, flag("REACT_TO_MESSAGES", True),
                    flag("STARTUP_GREETING", True), cooldown, channels)


def game_buttons() -> discord.ui.View:
    # These IDs are already handled by the existing Netlify application.
    view = discord.ui.View(timeout=None)
    for label, action, emoji, style in [
        ("Start a game", "play", "🌡️", discord.ButtonStyle.success),
        ("My progress", "progress", "🧦", discord.ButtonStyle.secondary),
        ("Hints", "hints", "🔎", discord.ButtonStyle.secondary),
        ("Share card", "share", "🎨", discord.ButtonStyle.secondary),
        ("How to play", "rules", "📜", discord.ButtonStyle.secondary),
    ]:
        custom_id = "jolly:play:v3" if action == "play" else f"jolly:{action}:v2"
        view.add_item(discord.ui.Button(label=label, emoji=emoji, style=style, custom_id=custom_id))
    return view


HELP = (
    "You ready to get Jolly?! HO HO HO\n"
    "🎄 Say `jolly` for one of my original replies.\n"
    "🎄 Send 🎄, 🎅, 🤶 or 😉 and see what I have to say.\n"
    "🎄 Use `!generatejollyimage` or `!generatejolly` for a classic picture.\n"
    "🎄 Say `jolly update`, `ho ho ho`, or ask `are you the jolliest of them all?`\n"
    "🎄 Say `jolly secret` or use `!jollyart` for a little extra chaos.\n"
    "🎄 Use `/play` or `!play` for a fresh word game whenever you want.\n"
    "🎄 Five guesses per round. Follow the hot/cold feedback; `/hint` gives a free clue.\n"
    "🎄 Use `/guess` to reopen your current round, or `/play` to start another.\n"
    "🎄 Use `/jollyscore` or `!jollyscore` to open your game progress.\n"
    "🎄 Prefix a supported text command with `?` for a DM.\n"
    "🎄 Find my secrets... HO HO HO\n"
    "Only the guessing game earns board points. Chat and reactions never use guesses."
)


class ClassicJollyBot(discord.Client):
    def __init__(self, settings: Settings):
        intents = discord.Intents.default()
        intents.message_content = True
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none(),
                         activity=discord.Game(name="🎄 Being jolly · /play"))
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
        LOG.info("Classic Jolly Bot connected as %s. Netlify still owns /play and scores.", self.user)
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
                "Use `/play` whenever you want a word game. Five guesses per round!"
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

    async def reply(self, message: discord.Message, private: bool, content: str, *, image=None, view=None) -> None:
        destination = message.author if private else message.channel
        kwargs = {}
        if image is not None:
            kwargs["file"] = discord.File(image)
        if view is not None and message.guild is not None and not private:
            kwargs["view"] = view
        elif view is not None:
            content += "\nUse `/play` inside your Discord server to play the game privately."
        try:
            await destination.send(content, **kwargs)
        except discord.Forbidden:
            if private:
                try:
                    await message.channel.send("I couldn't DM you. Try the same command here, or use a slash command for a private game reply.")
                except discord.HTTPException:
                    LOG.warning("Neither the DM nor the fallback message could be sent.")
            else:
                LOG.warning("Cannot send a chat reply in this channel.")
        except discord.HTTPException:
            LOG.warning("A chat reply could not be sent.")
        finally:
            if "file" in kwargs:
                kwargs["file"].close()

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

        view, image = None, None
        if lowered in {"!generatejolly", "!generatejollyimage"}:
            content, image = "Remember to be Jolly!", random.choice(self.images)
        elif lowered in {"!play", "!guessathon"}:
            content, view = "🎄 Fancy a word game? Use `/play` or Start a game below. Five guesses per round; play whenever you want!", game_buttons()
        elif lowered == "!guess" or lowered.startswith("!guess "):
            content, view = "Keep your guesses secret! Use `/play`, `/guess`, or Make a guess below. Typing a guess in chat never spends an attempt.", game_buttons()
        elif lowered.startswith("!jollyscore") or lowered in {"!score", "!leaderboard"}:
            content, view = "🏆 Use My progress below or `/jollyscore` for your private game points. The public board opens December 25. Ordinary chat adds zero points.", game_buttons()
        elif lowered.startswith("!advent"):
            content, view = "📦 The old Advent activity is archived. Scheduled posts are just the Christmas countdown. Use `/play` whenever you want a guessing game!", game_buttons()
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
        await self.reply(message, private, content, image=image, view=view)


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
