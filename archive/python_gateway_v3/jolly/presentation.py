"""Spoiler-safe Discord presentation and CSV export."""

from __future__ import annotations

import csv
from io import StringIO

import discord

from .game import Game
from .store import Receipt

GREEN, GOLD, BLUE, RED = 0x218C62, 0xF3C969, 0x72B7D2, 0xDB4747


def safe(text: str, limit: int = 80) -> str:
    return discord.utils.escape_markdown(discord.utils.escape_mentions(str(text)[:limit]))


def stamp(moment, style="R") -> str:
    return f"<t:{int(moment.timestamp())}:{style}>"


def meter(heat: int) -> str:
    full = round(heat / 10)
    tile = "🟥" if heat >= 80 else "🟧" if heat >= 60 else "🟨" if heat >= 40 else "🟦"
    return tile * full + "⬛" * (10 - full)


def rules_embed(game: Game) -> discord.Embed:
    s = game.season
    embed = discord.Embed(title="🎄 CHRISTMAS COUNTDOWN GUESSATHON", color=GREEN,
        description=(f"**15 secret Christmas words. Five guesses each day. One final board.**\n"
                     f"{s.start:%B %d}–{s.date_for(15):%B %d, %Y} · `{s.timezone}`"))
    embed.add_field(name="Play privately", value="Use `/play`, `/guess`, or **Make a guess**. Your words, heat, and points are visible only to you. Ordinary chat never spends a guess.", inline=False)
    embed.add_field(name="Follow the heat", value="Each accepted guess gets a 1–100% closeness rating and one of 100 festive responses. Only the exact answer or an accepted alias earns 100%.", inline=False)
    embed.add_field(name="Your five daily guesses", value="Five new guesses at local midnight. Duplicate or malformed guesses use none. A solve finishes your day. Guesses do not carry over. The bot must stay online to accept guesses.", inline=False)
    max_daily = 100 * s.points_per_heat + s.solve_bonus
    embed.add_field(name="Points", value=f"Best daily heat × **{s.points_per_heat}**, plus **{s.solve_bonus}** for a solve. A worse guess never reduces points. Maximum **{max_daily:,}/day**, **{max_daily * s.days:,}/season**. Chat, art and secrets earn zero points.", inline=False)
    embed.add_field(name="Equal hints & final reveal", value="Hints unlock at 00:00, 08:00 and 16:00. The public board stays sealed until **December 25 at 00:00**. Ties use solves, then fewer guesses; identical records share rank.", inline=False)
    embed.set_footer(text="Keep guesses private. Please leave the mystery intact for everyone else.")
    return embed


def panel_embed(game: Game, guild: int) -> discord.Embed:
    s, now = game.season, game.clock()
    day = s.day_at(now)
    if s.revealed(now):
        return board_embed(game, guild)
    if day is None:
        return discord.Embed(title="🎄 The Guessathon is warming up", color=BLUE,
            description=f"Fifteen daily Christmas mysteries begin {stamp(s.midnight(s.start), 'F')}.\nFive guesses per member, per day. The final board opens on Christmas Day.")
    hints = game.hints()
    stats = game.store.activity(s.event_id, guild, day)
    paused = game.store.is_paused(s.event_id, guild)
    embed = discord.Embed(title=f"🎄 CHRISTMAS COUNTDOWN GUESSATHON · DAY {day}/15", color=GOLD,
        description=f"**{game.engine.puzzle(day)['title']}**\nA secret Christmas word is waiting. Follow the heat from 1% to **100%**.\n" + ("⏸️ **Temporarily paused by the host.**" if paused else "Five private guesses per member today. Make them count."))
    embed.add_field(name=f"🔎 Shared hints · {len(hints)}/3 unlocked", value="\n".join(f"**{i}.** {hint}" for i, hint in enumerate(hints, 1)), inline=False)
    embed.add_field(name="⏳ Today's word closes", value=f"{stamp(s.day_end(day), 'F')}\n{stamp(s.day_end(day))}")
    embed.add_field(name="🎁 Christmas Day reveal", value=f"{stamp(s.midnight(s.reveal), 'F')}\nAll final ranks stay sealed until then.")
    embed.add_field(name="🦌 Workshop activity", value=f"**{stats['players']}** playing · **{stats['solves']}** solved\nChatting earns zero points.", inline=False)
    embed.set_footer(text=f"{s.event_id} · Buttons always open the current day's game · {s.timezone}")
    return embed


def receipt_embed(game: Game, receipt: Receipt) -> discord.Embed:
    r = receipt
    embed = discord.Embed(title="🔥 HOT HOT HOT! You got it!" if r.solved else f"🌡️ {r.heat}% · Guess {r.attempts}/5", color=GREEN if r.solved else RED if r.heat >= 80 else BLUE,
        description=f"**Your guess:** {safe(r.guess, 64)}\n{meter(r.heat)} **{r.heat}%**\n\n{game.engine.feedback[str(r.heat)]}")
    if r.previous_heat is not None:
        delta = r.heat - r.previous_heat
        trend = f"Warmer by {delta}% 🔥" if delta > 0 else f"Colder by {-delta}% ❄️" if delta < 0 else "Same heat as your last guess ↔️"
        embed.add_field(name="Thermometer trend", value=trend, inline=False)
    embed.add_field(name="Best today", value=f"**{r.best_heat}%** · **{r.points:,} points**\n+{r.delta:,} points from this guess")
    embed.add_field(name="Guesses left", value="Solved! See you tomorrow. 🌟" if r.solved else f"**{5-r.attempts}/5**\nFresh guesses at midnight.")
    if not r.solved and r.heat >= 90:
        embed.add_field(name="So close", value="The exact word or an accepted alias is still needed. A typo can be hot without being correct.", inline=False)
    if r.attempts == 5 and not r.solved:
        embed.add_field(name="Day complete", value="Your best heat is safely on the board. The answer will appear in Yesterday's case file after midnight.", inline=False)
    if r.solved and r.attempts in {1,5}:
        embed.add_field(name="Workshop badge", value="🎯 First-guess magic! Santa would like to borrow your intuition." if r.attempts == 1 else "🛷 Last-chance miracle! Landed it on the final runner.", inline=False)
    embed.set_footer(text=f"Day {r.day}/15 · Private result · The public board opens December 25")
    return embed


def progress_embed(game: Game, guild: int, user: int) -> discord.Embed:
    s, now = game.season, game.clock()
    totals = game.store.personal(s.event_id, guild, user)
    embed = discord.Embed(title="🧦 Your private Jolly progress", color=GREEN,
        description=f"**{totals['points']:,}** season points · **{totals['solves']}** solves · **{totals['days']}/15 days played")
    day = s.day_at(now)
    if day:
        history = game.store.history(s.event_id, guild, user, day)
        if history:
            lines = [f"**{i}.** {safe(row['guess'],64)} · **{row['heat']}%** {'🌟' if row['solved'] else ''}" for i, row in enumerate(history, 1)]
            last = history[-1]
            embed.add_field(name=f"Day {day} · {len(history)}/5 used", value="\n".join(lines), inline=False)
            embed.add_field(name="Best today", value=f"{last['best_heat']}% · {last['points']:,} points", inline=True)
        else:
            embed.add_field(name=f"Day {day}", value="Five guesses are waiting for you.", inline=False)
        embed.add_field(name="Resets", value=stamp(s.day_end(day), "F"), inline=False)
    embed.set_footer(text="Only Guessathon games add points. Other players' scores stay sealed until Christmas.")
    return embed


def board_embed(game: Game, guild: int) -> discord.Embed:
    rows = game.public_board(guild)
    embed = discord.Embed(title="🏆 THE JOLLY CHRISTMAS BOARD", color=GOLD,
        description="🎄 Merry Christmas! The Guessathon vault is open.\n" + ("\n".join(
            f"**{row['rank']}. {safe(row['name'],45)}** · **{row['points']:,}** pts · {row['solves']} solves · {row['attempts']} guesses"
            for row in rows[:20]) if rows else "No games were played this season. There is still plenty of jolly to go around."))
    embed.set_footer(text=f"{game.season.event_id} · Top 20 shown; /leaderboard file includes everyone · Equal records share rank")
    return embed


def csv_safe(value):
    text = str(value)
    return "'" + text if text.startswith(("=", "+", "-", "@", "\t", "\r", "\n")) else text


def board_csv(game: Game, guild: int) -> bytes:
    output = StringIO(newline="")
    writer = csv.writer(output)
    writer.writerow(["rank", "discord_user_id", "display_name", "points", "solves", "guesses", "days_played"])
    for r in game.public_board(guild):
        writer.writerow([r["rank"], r["user"], csv_safe(r["name"]), r["points"], r["solves"], r["attempts"], r["days"]])
    return output.getvalue().encode("utf-8-sig")


def yesterday_embed(game: Game) -> discord.Embed:
    s = game.season
    elapsed = (s.local(game.clock()).date() - s.start).days
    previous = min(elapsed, 15)
    if previous < 1:
        return discord.Embed(title="📁 Yesterday's case file", description="The first puzzle is still a mystery. Finished answers appear here after midnight.", color=BLUE)
    p = game.engine.puzzle(previous)
    return discord.Embed(title=f"📁 Closed case · Day {previous}/15", description=f"The word was **{p['answer'].upper()}**.\n{s.date_for(previous):%B %d, %Y} · This game is closed.\n{p['hints'][2]}", color=GREEN)
