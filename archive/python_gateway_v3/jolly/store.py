"""Transactional SQLite state. Old chat points are never imported."""

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass
from datetime import datetime
import sqlite3
from pathlib import Path
from typing import Iterator


class GameError(ValueError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Receipt:
    day: int
    guess: str
    heat: int
    solved: bool
    attempts: int
    best_heat: int
    points: int
    delta: int
    previous_heat: int | None
    replayed: bool = False


class Store:
    def __init__(self, path: Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as db:
            db.execute("PRAGMA journal_mode=WAL")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS event_rules (
                    event TEXT PRIMARY KEY, fingerprint TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS players (
                    event TEXT NOT NULL, guild INTEGER NOT NULL, user INTEGER NOT NULL,
                    name TEXT NOT NULL, PRIMARY KEY(event, guild, user)
                );
                CREATE TABLE IF NOT EXISTS plays (
                    event TEXT NOT NULL, guild INTEGER NOT NULL, user INTEGER NOT NULL,
                    day INTEGER NOT NULL CHECK(day BETWEEN 1 AND 15),
                    attempts INTEGER NOT NULL DEFAULT 0 CHECK(attempts BETWEEN 0 AND 5),
                    best_heat INTEGER NOT NULL DEFAULT 0 CHECK(best_heat BETWEEN 0 AND 100),
                    solved INTEGER NOT NULL DEFAULT 0 CHECK(solved IN (0, 1)),
                    points INTEGER NOT NULL DEFAULT 0 CHECK(points >= 0),
                    PRIMARY KEY(event, guild, user, day)
                );
                CREATE TABLE IF NOT EXISTS guesses (
                    id INTEGER PRIMARY KEY,
                    event TEXT NOT NULL, guild INTEGER NOT NULL, user INTEGER NOT NULL,
                    day INTEGER NOT NULL, request_id TEXT UNIQUE NOT NULL,
                    guess TEXT NOT NULL, normalized TEXT NOT NULL,
                    heat INTEGER NOT NULL CHECK(heat BETWEEN 1 AND 100),
                    solved INTEGER NOT NULL CHECK(solved IN (0, 1)),
                    created TEXT NOT NULL, attempts INTEGER NOT NULL,
                    best_heat INTEGER NOT NULL, points INTEGER NOT NULL,
                    delta INTEGER NOT NULL, previous_heat INTEGER,
                    UNIQUE(event, guild, user, day, normalized)
                );
                CREATE INDEX IF NOT EXISTS guesses_lookup ON guesses(event, guild, user, day, id);
                CREATE TABLE IF NOT EXISTS announcements (
                    event TEXT NOT NULL, guild INTEGER NOT NULL, key TEXT NOT NULL,
                    channel INTEGER NOT NULL, message INTEGER NOT NULL,
                    PRIMARY KEY(event, guild, key)
                );
                CREATE TABLE IF NOT EXISTS guild_settings (
                    event TEXT NOT NULL, guild INTEGER NOT NULL, paused INTEGER NOT NULL DEFAULT 0,
                    PRIMARY KEY(event, guild)
                );
            """)

    @contextmanager
    def connection(self, write: bool = False) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(str(self.path), timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA busy_timeout=15000")
        try:
            if write:
                db.execute("BEGIN IMMEDIATE")
            yield db
            if write:
                db.commit()
        except BaseException:
            if write:
                db.rollback()
            raise
        finally:
            db.close()

    def ensure_rules(self, event: str, fingerprint: str) -> None:
        with self.connection(write=True) as db:
            row = db.execute("SELECT fingerprint FROM event_rules WHERE event=?", (event,)).fetchone()
            if row and row["fingerprint"] != fingerprint:
                count = db.execute("SELECT COUNT(*) FROM guesses WHERE event=?", (event,)).fetchone()[0]
                if count:
                    raise ValueError("Season rules or puzzle data changed after guesses were recorded. Restore the original files; use a new event_id for a new season.")
            db.execute("INSERT OR REPLACE INTO event_rules VALUES (?, ?)", (event, fingerprint))

    @staticmethod
    def _receipt(row: sqlite3.Row, replayed: bool = False) -> Receipt:
        return Receipt(day=row["day"], guess=row["guess"], heat=row["heat"], solved=bool(row["solved"]),
                       attempts=row["attempts"], best_heat=row["best_heat"], points=row["points"],
                       delta=row["delta"], previous_heat=row["previous_heat"], replayed=replayed)

    def record(self, *, event: str, guild: int, user: int, name: str, day: int,
               guess: str, normalized: str, heat: int, solved: bool, now: datetime,
               request_id: str, limit: int, point_factor: int, bonus: int,
               cooldown: float) -> Receipt:
        if not 1 <= heat <= 100 or solved != (heat == 100):
            raise ValueError("Invalid result: 100% must be an accepted exact answer.")
        key = (event, guild, user, day)
        with self.connection(write=True) as db:
            replay = db.execute("SELECT * FROM guesses WHERE request_id=?", (request_id,)).fetchone()
            if replay:
                if (replay["event"], replay["guild"], replay["user"], replay["day"]) != key:
                    raise GameError("request", "This interaction belongs to a different game session.")
                return self._receipt(replay, replayed=True)
            paused = db.execute("SELECT paused FROM guild_settings WHERE event=? AND guild=?", (event, guild)).fetchone()
            if paused and paused[0]:
                raise GameError("paused", "The host has paused the Guessathon. No guess was used.")
            old = db.execute("SELECT * FROM plays WHERE event=? AND guild=? AND user=? AND day=?", key).fetchone()
            duplicate = db.execute("SELECT 1 FROM guesses WHERE event=? AND guild=? AND user=? AND day=? AND normalized=?", (*key, normalized)).fetchone()
            if duplicate:
                raise GameError("duplicate", "You already tried that word today. No guess was used.")
            if old and old["solved"]:
                raise GameError("solved", "You already solved today's word! Come back tomorrow. No guess was used.")
            if old and old["attempts"] >= limit:
                raise GameError("limit", "All five guesses have been used today. Tomorrow brings a new word and five fresh guesses.")
            last = db.execute("SELECT heat, created FROM guesses WHERE event=? AND guild=? AND user=? AND day=? ORDER BY id DESC LIMIT 1", key).fetchone()
            if last and (now - datetime.fromisoformat(last["created"])).total_seconds() < cooldown:
                raise GameError("cooldown", "Give the thermometer a moment, then try again. No guess was used.")
            attempts = (old["attempts"] if old else 0) + 1
            best_heat = max(heat, old["best_heat"] if old else 0)
            points = best_heat * point_factor + (bonus if solved else 0)
            delta = points - (old["points"] if old else 0)
            previous = last["heat"] if last else None
            db.execute("INSERT INTO players VALUES (?, ?, ?, ?) ON CONFLICT(event,guild,user) DO UPDATE SET name=excluded.name",
                       (event, guild, user, name[:80]))
            db.execute("INSERT INTO plays VALUES (?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(event,guild,user,day) DO UPDATE SET attempts=excluded.attempts,best_heat=excluded.best_heat,solved=excluded.solved,points=excluded.points",
                       (*key, attempts, best_heat, int(solved), points))
            db.execute("""INSERT INTO guesses
                (event,guild,user,day,request_id,guess,normalized,heat,solved,created,attempts,best_heat,points,delta,previous_heat)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                       (*key, request_id, guess, normalized, heat, int(solved), now.isoformat(), attempts, best_heat, points, delta, previous))
            row = db.execute("SELECT * FROM guesses WHERE request_id=?", (request_id,)).fetchone()
            return self._receipt(row)

    def history(self, event: str, guild: int, user: int, day: int) -> list[dict]:
        with self.connection() as db:
            return [dict(r) for r in db.execute("SELECT * FROM guesses WHERE event=? AND guild=? AND user=? AND day=? ORDER BY id", (event, guild, user, day))]

    def personal(self, event: str, guild: int, user: int) -> dict:
        with self.connection() as db:
            row = db.execute("SELECT COALESCE(SUM(points),0) points, COALESCE(SUM(solved),0) solves, COALESCE(SUM(attempts),0) attempts, COUNT(*) days FROM plays WHERE event=? AND guild=? AND user=?", (event, guild, user)).fetchone()
            return dict(row)

    def board(self, event: str, guild: int) -> list[dict]:
        with self.connection() as db:
            rows = db.execute("""SELECT p.user, u.name, SUM(p.points) points, SUM(p.solved) solves,
                SUM(p.attempts) attempts, COUNT(*) days FROM plays p
                JOIN players u ON p.event=u.event AND p.guild=u.guild AND p.user=u.user
                WHERE p.event=? AND p.guild=? GROUP BY p.user
                ORDER BY points DESC, solves DESC, attempts ASC, p.user ASC""", (event, guild)).fetchall()
        result, previous, rank = [], None, 0
        for index, row in enumerate(rows, 1):
            item = dict(row)
            tie = (item["points"], item["solves"], item["attempts"])
            if tie != previous:
                rank = index
            item["rank"] = rank
            result.append(item)
            previous = tie
        return result

    def activity(self, event: str, guild: int, day: int) -> dict:
        with self.connection() as db:
            return dict(db.execute("SELECT COUNT(*) players, COALESCE(SUM(solved),0) solves, COALESCE(SUM(attempts),0) attempts FROM plays WHERE event=? AND guild=? AND day=?", (event, guild, day)).fetchone())

    def announcement(self, event: str, guild: int, key: str) -> dict | None:
        with self.connection() as db:
            row = db.execute("SELECT * FROM announcements WHERE event=? AND guild=? AND key=?", (event, guild, key)).fetchone()
            return dict(row) if row else None

    def remember_announcement(self, event: str, guild: int, key: str, channel: int, message: int) -> None:
        with self.connection(write=True) as db:
            db.execute("INSERT OR REPLACE INTO announcements VALUES (?, ?, ?, ?, ?)", (event, guild, key, channel, message))

    def is_paused(self, event: str, guild: int) -> bool:
        with self.connection() as db:
            row = db.execute("SELECT paused FROM guild_settings WHERE event=? AND guild=?", (event, guild)).fetchone()
            return bool(row and row[0])

    def set_paused(self, event: str, guild: int, paused: bool) -> None:
        with self.connection(write=True) as db:
            db.execute("INSERT OR REPLACE INTO guild_settings VALUES (?, ?, ?)", (event, guild, int(paused)))

    def backup(self, destination: Path) -> None:
        destination = Path(destination)
        if destination.resolve() == self.path.resolve():
            raise ValueError("Backup destination must be a different file.")
        destination.parent.mkdir(parents=True, exist_ok=True)
        with self.connection() as source:
            with sqlite3.connect(str(destination)) as target:
                source.backup(target)
