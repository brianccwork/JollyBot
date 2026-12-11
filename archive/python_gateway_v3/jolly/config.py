"""Load and validate one explicit season; never roll into another year silently."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
import hashlib
import json
import os
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent


@dataclass(frozen=True)
class Season:
    event_id: str
    start: date
    days: int
    reveal: date
    timezone: str
    guesses_per_day: int = 5
    points_per_heat: int = 10
    solve_bonus: int = 500
    hint_hours: tuple[int, ...] = (0, 8, 16)

    @property
    def zone(self) -> ZoneInfo:
        return ZoneInfo(self.timezone)

    def local(self, now: datetime) -> datetime:
        if now.tzinfo is None:
            raise ValueError("An aware datetime is required.")
        return now.astimezone(self.zone)

    def midnight(self, day: date) -> datetime:
        return datetime.combine(day, time.min, self.zone)

    def day_at(self, now: datetime) -> int | None:
        index = (self.local(now).date() - self.start).days
        return index + 1 if 0 <= index < self.days else None

    def date_for(self, day: int) -> date:
        if not 1 <= day <= self.days:
            raise ValueError("Puzzle day is outside this season.")
        return self.start + timedelta(days=day - 1)

    def revealed(self, now: datetime) -> bool:
        return self.local(now) >= self.midnight(self.reveal)

    def hint_count(self, now: datetime) -> int:
        return sum(self.local(now).hour >= hour for hour in self.hint_hours)

    def day_end(self, day: int) -> datetime:
        return self.midnight(self.date_for(day) + timedelta(days=1))


@dataclass(frozen=True)
class Settings:
    token: str
    guild_id: int | None
    announcement_channel_id: int
    game_channel_id: int
    database: Path
    message_content: bool
    react_to_chat: bool
    chat_cooldown: float
    guess_cooldown: float
    winner_gif: Path
    season: Season


def load_season(path: Path = ROOT / "data" / "event.json") -> Season:
    raw = json.loads(path.read_text(encoding="utf-8"))
    season = Season(
        event_id=raw["event_id"], start=date.fromisoformat(raw["start_date"]),
        days=int(raw["days"]), reveal=date.fromisoformat(raw["reveal_date"]),
        timezone=raw["timezone"], guesses_per_day=int(raw["guesses_per_day"]),
        points_per_heat=int(raw["points_per_heat"]), solve_bonus=int(raw["solve_bonus"]),
        hint_hours=tuple(raw["hint_hours"]),
    )
    if season.days != 15 or season.guesses_per_day != 5:
        raise ValueError("This Guessathon requires 15 days and five guesses per day.")
    if season.reveal != season.start + timedelta(days=season.days):
        raise ValueError("Reveal date must immediately follow the last puzzle date.")
    if season.reveal.month != 12 or season.reveal.day != 25:
        raise ValueError("The final reveal must be on Christmas Day.")
    if season.points_per_heat < 1 or season.solve_bonus < 0:
        raise ValueError("Invalid scoring configuration.")
    if season.hint_hours != (0, 8, 16):
        raise ValueError("Hints must unlock at 00:00, 08:00 and 16:00.")
    season.zone  # Fail early if the time zone cannot be loaded.
    return season


def env_flag(name: str, default: bool = False) -> bool:
    raw = os.getenv(name, str(default)).strip().lower()
    if raw not in {"true", "false", "1", "0", "yes", "no"}:
        raise ValueError(f"{name} must be true or false.")
    return raw in {"true", "1", "yes"}


def load_settings(require_token: bool = True) -> Settings:
    from dotenv import load_dotenv

    load_dotenv(ROOT / ".env")
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if require_token and (not token or token == "YOUR_BOT_TOKEN_HERE"):
        raise ValueError("Put your Discord bot token in .env; see .env.example.")
    guild = int(os.getenv("GUILD_ID", "0")) or None
    announcement = int(os.getenv("ANNOUNCEMENT_CHANNEL_ID", "1440361844471758999"))
    game = int(os.getenv("GAME_CHANNEL_ID", "0")) or announcement
    if announcement <= 0 or game <= 0 or (guild is not None and guild <= 0):
        raise ValueError("Discord channel and server IDs must be positive integers.")
    database = Path(os.getenv("DATABASE_PATH", "runtime/jolly.sqlite3"))
    gif = Path(os.getenv("WINNER_GIF", "images/guessathon_win.gif"))
    return Settings(
        token=token, guild_id=guild, announcement_channel_id=announcement,
        game_channel_id=game, database=database if database.is_absolute() else ROOT / database,
        message_content=env_flag("ENABLE_MESSAGE_CONTENT", True),
        react_to_chat=env_flag("REACT_TO_CHAT", False),
        chat_cooldown=max(1.0, float(os.getenv("CHAT_COOLDOWN_SECONDS", "8"))),
        guess_cooldown=max(0.0, float(os.getenv("GUESS_COOLDOWN_SECONDS", "2"))),
        winner_gif=gif if gif.is_absolute() else ROOT / gif,
        season=load_season(),
    )


def rules_fingerprint(season: Season, puzzles: list, lexicon: dict) -> str:
    # Freeze anything that can change points once real attempts exist.
    payload = {"season": season.__dict__, "puzzles": puzzles,
               "lexicon": lexicon, "engine": "jollyheat-1"}
    encoded = json.dumps(payload, sort_keys=True, default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
