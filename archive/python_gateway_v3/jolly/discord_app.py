"""Discord adapter: explicit private guesses, persistent buttons and one scheduler."""

from __future__ import annotations

import asyncio
from io import BytesIO
import logging
import random
import time

import discord
from discord import app_commands
from discord.ext import tasks

from . import chat
from .config import Settings
from .game import Game
from .presentation import (
    BLUE, GOLD, board_csv, board_embed, panel_embed, progress_embed,
    receipt_embed, rules_embed, safe, yesterday_embed,
)
from .store import GameError

LOG = logging.getLogger("jolly")


async def private(interaction: discord.Interaction, **kwargs) -> None:
    kwargs["ephemeral"] = True
    kwargs["allowed_mentions"] = discord.AllowedMentions.none()
    if interaction.response.is_done():
        await interaction.followup.send(**kwargs)
    else:
        await interaction.response.send_message(**kwargs)


class GuessModal(discord.ui.Modal):
    word = discord.ui.TextInput(label="Your Christmas word or short phrase", placeholder="One guess only; no lists. You have five per day.", min_length=2, max_length=64)

    def __init__(self, app: "JollyBot", day: int):
        super().__init__(title=f"Christmas Guessathon · Day {day}/15", timeout=300)
        self.app, self.day = app, day

    async def on_submit(self, interaction: discord.Interaction) -> None:
        await self.app.guess(interaction, str(self.word.value), expected_day=self.day)

    async def on_error(self, interaction, error) -> None:
        LOG.error("Guess form failed", exc_info=(type(error), error, error.__traceback__))
        await private(interaction, content="The workshop hit an error. Check My progress before submitting again; a committed guess is saved even if the reply failed.")


class PlayView(discord.ui.View):
    def __init__(self, app: "JollyBot"):
        super().__init__(timeout=None)
        self.app = app

    @discord.ui.button(label="Make a guess", emoji="🌡️", style=discord.ButtonStyle.success, custom_id="jolly:guess:v1")
    async def make_guess(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.app.open_form(interaction)

    @discord.ui.button(label="My progress", emoji="🧦", style=discord.ButtonStyle.secondary, custom_id="jolly:progress:v1")
    async def progress(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.app.show_progress(interaction)

    @discord.ui.button(label="Hints", emoji="🔎", style=discord.ButtonStyle.secondary, custom_id="jolly:hints:v1")
    async def hints(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.app.show_hint(interaction)

    @discord.ui.button(label="Share card", emoji="🎨", style=discord.ButtonStyle.secondary, custom_id="jolly:share:v1")
    async def share(self, interaction: discord.Interaction, button: discord.ui.Button):
        await self.app.show_share(interaction)

    @discord.ui.button(label="How to play", emoji="📜", style=discord.ButtonStyle.secondary, custom_id="jolly:rules:v1")
    async def rules(self, interaction: discord.Interaction, button: discord.ui.Button):
        if await self.app.guard(interaction):
            await private(interaction, embed=rules_embed(self.app.game))

    async def on_error(self, interaction, error, item):
        LOG.error("Panel button failed", exc_info=(type(error), error, error.__traceback__))
        await private(interaction, content="The workshop hit an error. If you just guessed, check My progress before trying again.")


class JollyBot(discord.Client):
    def __init__(self, settings: Settings, game: Game):
        intents = discord.Intents.default()
        intents.message_content = settings.message_content
        super().__init__(intents=intents, allowed_mentions=discord.AllowedMentions.none(),
                         activity=discord.Game(name="🎄 Christmas Guessathon · /play"))
        self.settings, self.game = settings, game
        self.game_guild_id = settings.guild_id
        self.tree = app_commands.CommandTree(self)
        self.post_lock = asyncio.Lock()
        self.chat_times: dict[tuple[int, int], float] = {}
        self.install_commands()

    async def setup_hook(self) -> None:
        self.add_view(PlayView(self))
        if self.settings.guild_id:
            guild = discord.Object(id=self.settings.guild_id)
            self.tree.copy_global_to(guild=guild)
            synced = await self.tree.sync(guild=guild)
        else:
            synced = await self.tree.sync()
        LOG.info("Synced %d application commands", len(synced))
        self.season_tick.start()

    async def close(self) -> None:
        self.season_tick.cancel()
        await super().close()

    async def on_ready(self) -> None:
        # Reconnects do not re-sync commands, restart tasks, or spam startup posts.
        LOG.info("Jolly Bot ready as %s; season=%s", self.user, self.game.season.event_id)

    async def guard(self, interaction: discord.Interaction, admin: bool = False) -> bool:
        if interaction.guild_id is None:
            await private(interaction, content="Play the Guessathon inside the configured Discord server. Guesses still stay private.")
            return False
        channel = self.get_channel(self.settings.game_channel_id)
        expected = self.game_guild_id or getattr(getattr(channel, "guild", None), "id", None)
        if expected is None:
            try:
                channel = await self._channel(self.settings.game_channel_id)
                expected = channel.guild.id
                self.game_guild_id = expected
            except (discord.HTTPException, ValueError):
                expected = None
        if expected is None or interaction.guild_id != expected:
            await private(interaction, content="This server is not the configured Guessathon server, or the bot cannot access its game channel.")
            return False
        if admin and not interaction.permissions.manage_guild:
            await private(interaction, content="Only members with **Manage Server** can use host controls.")
            return False
        return True

    async def open_form(self, interaction: discord.Interaction) -> None:
        if not await self.guard(interaction):
            return
        try:
            day = self.game.active_day()
            if self.game.store.is_paused(self.game.season.event_id, interaction.guild_id):
                raise GameError("paused", "The host has paused the Guessathon. No guess was used.")
            history = self.game.store.history(self.game.season.event_id, interaction.guild_id, interaction.user.id, day)
            if history and history[-1]["solved"]:
                raise GameError("solved", "You already solved today's word! Your points are saved. See you tomorrow.")
            if len(history) >= 5:
                raise GameError("limit", "Your five guesses are used. Your best heat is saved; come back after midnight.")
        except GameError as exc:
            await private(interaction, content=str(exc))
            return
        await interaction.response.send_modal(GuessModal(self, day))

    async def guess(self, interaction: discord.Interaction, word: str, expected_day: int | None = None) -> None:
        if not await self.guard(interaction):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        try:
            # SQLite and scoring happen off the event loop. Interaction IDs make retries idempotent.
            result = await asyncio.to_thread(self.game.submit, guild=interaction.guild_id,
                user=interaction.user.id, name=interaction.user.display_name, text=word,
                request_id=str(interaction.id), expected_day=expected_day)
        except GameError as exc:
            await private(interaction, content=str(exc))
            return
        embed = receipt_embed(self.game, result)
        kwargs = {"embed": embed, "view": PlayView(self)}
        if result.solved and self.settings.winner_gif.is_file():
            kwargs["file"] = discord.File(self.settings.winner_gif, filename="guessathon_win.gif")
            embed.set_image(url="attachment://guessathon_win.gif")
        await private(interaction, **kwargs)

    async def show_progress(self, interaction: discord.Interaction) -> None:
        if await self.guard(interaction):
            await private(interaction, embed=progress_embed(self.game, interaction.guild_id, interaction.user.id))

    async def show_hint(self, interaction: discord.Interaction) -> None:
        if not await self.guard(interaction):
            return
        try:
            hints = self.game.hints()
            day = self.game.active_day()
        except GameError as exc:
            await private(interaction, content=str(exc))
            return
        embed = discord.Embed(title=f"🔎 Day {day}/15 · Shared hints", color=GOLD,
            description="\n".join(f"**{i}.** {hint}" for i, hint in enumerate(hints, 1)))
        embed.set_footer(text="More hints at 08:00 and 16:00 America/Chicago · Hints cost no guesses or points")
        await private(interaction, embed=embed)

    async def show_share(self, interaction: discord.Interaction) -> None:
        if not await self.guard(interaction):
            return
        try:
            card = self.game.share(interaction.guild_id, interaction.user.id)
        except GameError as exc:
            await private(interaction, content=str(exc))
            return
        await private(interaction, content=card + "\n\nCopy this card into chat if you want. It contains no guesses or answers.")

    async def show_board(self, interaction: discord.Interaction, export: bool = False) -> None:
        if not await self.guard(interaction):
            return
        try:
            embed = board_embed(self.game, interaction.guild_id)
            kwargs = {"embed": embed}
            if export:
                kwargs["file"] = discord.File(BytesIO(board_csv(self.game, interaction.guild_id)), filename="jolly_christmas_board.csv")
            await private(interaction, **kwargs)
        except GameError as exc:
            await private(interaction, content=str(exc))

    def install_commands(self) -> None:
        @self.tree.command(name="play", description="Open today's Christmas Guessathon and private play buttons.")
        @app_commands.guild_only()
        async def play(interaction: discord.Interaction):
            if await self.guard(interaction):
                await private(interaction, embed=panel_embed(self.game, interaction.guild_id), view=PlayView(self))

        @self.tree.command(name="guess", description="Guess privately. Five guesses per day; ordinary chat never counts.")
        @app_commands.guild_only()
        @app_commands.describe(word="Optional word or short phrase. Leave blank to open the private form.")
        async def guess(interaction: discord.Interaction, word: str | None = None):
            if word is None:
                await self.open_form(interaction)
            else:
                await self.guess(interaction, word)

        @self.tree.command(name="hint", description="Read all shared hints unlocked so far today. Free and private.")
        @app_commands.guild_only()
        async def hint(interaction: discord.Interaction):
            await self.show_hint(interaction)

        @self.tree.command(name="jollyscore", description="See your own saved game points and today's guess history privately.")
        @app_commands.guild_only()
        async def score(interaction: discord.Interaction):
            await self.show_progress(interaction)

        @self.tree.command(name="leaderboard", description="Christmas Day board. Sealed until December 25; optional full CSV.")
        @app_commands.guild_only()
        async def leaderboard(interaction: discord.Interaction, file: bool = False):
            await self.show_board(interaction, export=file)

        @self.tree.command(name="share", description="Get your spoiler-free color card to copy into chat.")
        @app_commands.guild_only()
        async def share(interaction: discord.Interaction):
            await self.show_share(interaction)

        @self.tree.command(name="yesterday", description="Open the last finished case file. Today's answer stays secret.")
        @app_commands.guild_only()
        async def yesterday(interaction: discord.Interaction):
            if await self.guard(interaction):
                await private(interaction, embed=yesterday_embed(self.game))

        @self.tree.command(name="jollyhelp", description="Guessathon rules and Jolly Bot commands.")
        @app_commands.guild_only()
        async def help_command(interaction: discord.Interaction):
            if await self.guard(interaction):
                await private(interaction, embed=rules_embed(self.game), content="Fun commands: `/jolly`, `/jollyart`, `!generatejolly`, `jolly secret`. They never affect game scores.")

        @self.tree.command(name="jolly", description="A little non-scoring Christmas chaos.")
        @app_commands.guild_only()
        @app_commands.choices(mood=[app_commands.Choice(name="Festive", value="festive"), app_commands.Choice(name="Classified elf memo", value="secret"), app_commands.Choice(name="Random jolly image", value="image")])
        async def jolly(interaction: discord.Interaction, mood: str = "festive"):
            if await self.guard(interaction):
                if mood == "image":
                    images = self.casual_images()
                    if images:
                        await private(interaction, content="Remember to be Jolly! 🎄", file=discord.File(random.choice(images)))
                        return
                await private(interaction, content=random.choice(chat.SECRETS) if mood == "secret" else chat.random_jolly())

        @self.tree.command(name="jollyart", description="Christmas text art. Absolutely no points, maximum jolly.")
        @app_commands.guild_only()
        @app_commands.choices(picture=[app_commands.Choice(name=k.title(), value=k) for k in chat.ART])
        async def art(interaction: discord.Interaction, picture: str = "tree"):
            if await self.guard(interaction):
                await private(interaction, content=chat.ART.get(picture, chat.ART["tree"]))

        host = app_commands.Group(name="jollyadmin", description="Guessathon host controls. Requires Manage Server.",
                                  default_permissions=discord.Permissions(manage_guild=True), guild_only=True)

        @host.command(name="panel", description="Publish or refresh the day's official game panel in the configured channel.")
        async def panel(interaction: discord.Interaction):
            if await self.guard(interaction, admin=True):
                await interaction.response.defer(ephemeral=True, thinking=True)
                await self.publish_current(manual=True)
                await private(interaction, content="Official Guessathon panel refreshed in the configured channel.")

        @host.command(name="status", description="Check time zone, phase, storage and channel configuration.")
        async def status(interaction: discord.Interaction):
            if not await self.guard(interaction, admin=True):
                return
            s, now = self.game.season, self.game.clock()
            embed = discord.Embed(title="🛠️ Guessathon host status", color=BLUE,
                description=f"Season: `{s.event_id}`\nLocal time: `{s.local(now):%Y-%m-%d %H:%M:%S %Z}`\nDay: **{s.day_at(now) or 'closed'} / 15**\nPaused: **{self.game.store.is_paused(s.event_id, interaction.guild_id)}**\nBoard revealed: **{s.revealed(now)}**\nGame channel: <#{self.settings.game_channel_id}>\nFinal channel: <#{self.settings.announcement_channel_id}>\nDatabase: `{self.settings.database.name}`\nSaved game data is separate from archived chat points.")
            await private(interaction, embed=embed)

        @host.command(name="pause", description="Pause new guesses without clearing anyone's saved progress.")
        async def pause(interaction: discord.Interaction):
            if await self.guard(interaction, admin=True):
                self.game.store.set_paused(self.game.season.event_id, interaction.guild_id, True)
                await private(interaction, content="Guessathon paused. Daily deadlines and hint times keep running. Saved points are intact.")

        @host.command(name="resume", description="Resume guesses after a pause. Does not reset attempts.")
        async def resume(interaction: discord.Interaction):
            if await self.guard(interaction, admin=True):
                self.game.store.set_paused(self.game.season.event_id, interaction.guild_id, False)
                await private(interaction, content="Guessathon resumed. Everyone's saved guesses and points are intact.")

        @host.command(name="preview", description="HOST SPOILERS: privately inspect a puzzle and evaluate a sample word; no points.")
        @app_commands.describe(day="Puzzle number 1-15. Host only; contains the answer.", word="Optional sample word to evaluate without recording a guess.")
        async def preview(interaction: discord.Interaction, day: app_commands.Range[int, 1, 15], word: str | None = None):
            if not await self.guard(interaction, admin=True):
                return
            p = self.game.engine.puzzle(day)
            text = f"**HOST SPOILER · Day {day}: {p['answer']}**\n" + "\n".join(p["hints"])
            if word is not None:
                try:
                    result = self.game.engine.evaluate(day, word)
                    text += f"\n\nSample: {safe(word,64)} → **{result.percent}%** · {result.method}\n{result.feedback}"
                except ValueError as exc:
                    text += f"\n\n{exc}"
            await private(interaction, content=text + "\n\nPreview changes no scores or attempts. Keep the answer pack off public channels.")

        @host.command(name="export", description="Export the final Christmas board after the December 25 unlock.")
        async def export(interaction: discord.Interaction):
            if await self.guard(interaction, admin=True):
                await self.show_board(interaction, export=True)

        self.tree.add_command(host)

        @self.tree.error
        async def command_error(interaction: discord.Interaction, error: app_commands.AppCommandError):
            actual = getattr(error, "original", error)
            if isinstance(actual, GameError):
                await private(interaction, content=str(actual))
                return
            # Never log the interaction object or command arguments (private guesses).
            LOG.error("Application command failed", exc_info=(type(actual), actual, actual.__traceback__))
            await private(interaction, content="The workshop hit a snag. Check My progress if you just guessed; committed guesses stay saved even if a reply fails.")

    async def _channel(self, channel_id: int) -> discord.TextChannel | discord.Thread:
        channel = self.get_channel(channel_id) or await self.fetch_channel(channel_id)
        if not isinstance(channel, (discord.TextChannel, discord.Thread)):
            raise ValueError("Configure a normal text channel or thread, not a forum, category or voice channel.")
        if self.settings.guild_id and channel.guild.id != self.settings.guild_id:
            raise ValueError("Configured channel is outside GUILD_ID.")
        return channel

    async def _ensure_post(self, channel, key: str, embeds: list[discord.Embed], view=None, files=None):
        event = self.game.season.event_id
        marker = f"Guessathon · {event} · {key}"
        # This marker lets us reconcile a send that succeeded just before a restart.
        footer = embeds[0].footer.text or ""
        embeds[0].set_footer(text=f"{footer}\n{marker}".strip())
        existing = self.game.store.announcement(event, channel.guild.id, key)
        message = None
        if existing and existing["channel"] == channel.id:
            try:
                message = await channel.fetch_message(existing["message"])
            except discord.NotFound:
                pass
        if message is None:
            try:
                async for candidate in channel.history(limit=100):
                    if candidate.author.id == self.user.id and candidate.embeds and (candidate.embeds[0].footer.text or "").splitlines()[-1:] == [marker]:
                        message = candidate
                        break
            except discord.Forbidden:
                LOG.warning("Read Message History is missing; announcement crash recovery is limited.")
        if message is None:
            message = await channel.send(embeds=embeds, view=view, files=files or [])
        elif [e.to_dict() for e in message.embeds] != [e.to_dict() for e in embeds]:
            await message.edit(embeds=embeds, view=view)
        self.game.store.remember_announcement(event, channel.guild.id, key, channel.id, message.id)
        return message

    async def publish_current(self, manual: bool = False):
        async with self.post_lock:
            s, now = self.game.season, self.game.clock()
            day = s.day_at(now)
            if s.revealed(now):
                channel = await self._channel(self.settings.announcement_channel_id)
                old = self.game.store.announcement(s.event_id, channel.guild.id, "final")
                if old and old["channel"] == channel.id and not manual:
                    return
                files = [discord.File(BytesIO(board_csv(self.game, channel.guild.id)), filename="jolly_christmas_board.csv")]
                try:
                    await self._ensure_post(channel, "final", [board_embed(self.game, channel.guild.id)], files=files)
                finally:
                    for file in files:
                        file.close()
            elif day:
                channel = await self._channel(self.settings.game_channel_id)
                final_channel = await self._channel(self.settings.announcement_channel_id)
                if channel.guild.id != final_channel.guild.id:
                    raise ValueError("Game and announcement channels must belong to the same server.")
                embeds = [panel_embed(self.game, channel.guild.id)]
                if day > 1:
                    embeds.append(yesterday_embed(self.game))
                await self._ensure_post(channel, f"daily:{day}", embeds, view=PlayView(self))
            elif manual:
                channel = await self._channel(self.settings.game_channel_id)
                await self._ensure_post(channel, "welcome", [panel_embed(self.game, channel.guild.id), rules_embed(self.game)], view=PlayView(self))

    @tasks.loop(minutes=1, reconnect=True)
    async def season_tick(self):
        try:
            await self.publish_current()
        except (discord.HTTPException, OSError, ValueError):
            # A permission/network error must not permanently stop future days/reveal.
            LOG.exception("Season announcement failed; will retry on the next minute.")
        except Exception:
            LOG.exception("Unexpected scheduler error; saved games remain available.")

    @season_tick.before_loop
    async def before_tick(self):
        await self.wait_until_ready()

    @staticmethod
    def casual_images():
        # Enumerate actual files; the legacy list included a missing 33.jpg.
        from .config import ROOT
        return [p for p in (ROOT / "images").iterdir() if p.stem.isdigit() and p.suffix.lower() in {".jpg", ".jpeg", ".png", ".gif"}]

    async def on_message(self, message: discord.Message):
        if message.author.bot or not self.settings.message_content:
            return
        original = message.content.strip()
        is_private = original.startswith("?")
        text = original[1:].strip() if is_private else original
        lowered = " ".join(text.casefold().split())
        # No raw chat, prefix, keyword, emoji or reaction ever enters game.submit.
        if lowered.startswith("!guess"):
            content = "Keep your guesses secret! Use `/guess` or the **Make a guess** button. Text guesses in chat never spend an attempt or earn points."
        elif lowered in {"!play", "!guessathon"}:
            content = "🎄 Use `/play` for today's private Guessathon panel, `/guess` to guess, and `/jollyhelp` for the rules."
        elif lowered in {"help", "!help", "!jollyhelp"}:
            content = "🎄 **Jolly Bot**\n`/play` · `/guess` · `/hint` · `/jollyscore` · `/share` · `/yesterday` · `/leaderboard`\nFun: `jolly`, `jolly secret`, `!jollyart`, `!generatejolly`, `jolly update`.\n**Only Guessathon games earn points.** All old Advent activities are archived."
        elif lowered in {"!advent"}:
            content = "📦 The old Advent activity is archived. This year's only scoring event is the **Christmas Countdown Guessathon**. Use `/play`."
        elif lowered in {"!jollyscore", "!leaderboard", "!score"}:
            content = "Use `/jollyscore` for your private points. `/leaderboard` unlocks on December 25. Chatting adds zero points."
        elif lowered in {"!generatejolly", "!generatejollyimage"}:
            content = "Remember to be Jolly! 🎄"
        else:
            content = chat.response(text)
        if content is None:
            if self.settings.react_to_chat and message.guild and message.channel.id != self.settings.game_channel_id:
                key = (message.channel.id, message.author.id)
                current = time.monotonic()
                if current - self.chat_times.get(key, 0) >= self.settings.chat_cooldown:
                    self.chat_times[key] = current
                    try:
                        await message.add_reaction("🎄")
                    except discord.HTTPException:
                        pass
            return
        key = (message.channel.id, message.author.id)
        current = time.monotonic()
        if current - self.chat_times.get(key, 0) < self.settings.chat_cooldown:
            return
        self.chat_times[key] = current
        if len(self.chat_times) > 2000:
            self.chat_times = {k: t for k, t in self.chat_times.items() if current - t < 600}
        destination = message.author if is_private else message.channel
        try:
            if lowered in {"!generatejolly", "!generatejollyimage"}:
                images = self.casual_images()
                if images:
                    await destination.send(content, file=discord.File(random.choice(images)))
                    return
            await destination.send(content)
        except discord.Forbidden:
            if is_private:
                await message.channel.send("I couldn't DM you. Try a slash command for a private reply instead.")
        except discord.HTTPException:
            LOG.warning("A casual chat reply could not be sent.")
