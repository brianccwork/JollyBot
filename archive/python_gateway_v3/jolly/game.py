"""Discord-independent rules so gameplay can be tested without a token."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from .config import Season, rules_fingerprint
from .heat import HeatEngine, InvalidGuess
from .store import GameError, Receipt, Store


class Game:
    def __init__(self, season: Season, engine: HeatEngine, store: Store,
                 clock: Callable[[], datetime] | None = None, cooldown: float = 2):
        self.season, self.engine, self.store = season, engine, store
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.cooldown = cooldown
        store.ensure_rules(season.event_id, rules_fingerprint(season, engine.puzzles, engine.lexicon))

    def active_day(self, now: datetime | None = None) -> int:
        now = now or self.clock()
        day = self.season.day_at(now)
        if day is None:
            if self.season.local(now).date() < self.season.start:
                raise GameError("not_started", f"The Guessathon opens {self.season.start:%B %d, %Y} at midnight {self.season.timezone}.")
            raise GameError("closed", "The daily games have closed. The final Jolly Christmas Board unlocks December 25!")
        return day

    def submit(self, *, guild: int, user: int, name: str, text: str,
               request_id: str, expected_day: int | None = None) -> Receipt:
        now = self.clock()
        day = self.active_day(now)
        if expected_day is not None and expected_day != day:
            raise GameError("expired", "A new Christmas word has opened since that form was created. Open a fresh form; no guess was used.")
        try:
            result = self.engine.evaluate(day, text)
        except InvalidGuess as exc:
            raise GameError("invalid", f"{exc} No guess was used.") from exc
        return self.store.record(
            event=self.season.event_id, guild=guild, user=user, name=name, day=day,
            guess=text.strip(), normalized=result.normalized, heat=result.percent,
            solved=result.solved, now=now, request_id=request_id,
            limit=self.season.guesses_per_day, point_factor=self.season.points_per_heat,
            bonus=self.season.solve_bonus, cooldown=self.cooldown,
        )

    def public_board(self, guild: int) -> list[dict]:
        if not self.season.revealed(self.clock()):
            raise GameError("sealed", "The Jolly Christmas Board is sealed until December 25. Use My progress for your own points.")
        return self.store.board(self.season.event_id, guild)

    def hints(self) -> list[str]:
        now = self.clock()
        return self.engine.puzzle(self.active_day(now))["hints"][:self.season.hint_count(now)]

    def share(self, guild: int, user: int, day: int | None = None) -> str:
        day = day or self.active_day()
        if self.season.date_for(day) > self.season.local(self.clock()).date():
            raise GameError("future", "That puzzle has not opened yet.")
        history = self.store.history(self.season.event_id, guild, user, day)
        if not history:
            return f"🎄 Christmas Countdown Guessathon · Day {day}/15\nNo guesses yet."
        def square(heat: int) -> str:
            return "🌟" if heat == 100 else "🟥" if heat >= 80 else "🟧" if heat >= 60 else "🟨" if heat >= 40 else "🟦"
        tiles = " ".join(square(g["heat"]) for g in history)
        final = history[-1]
        return (f"🎄 Christmas Countdown Guessathon · Day {day}/15\n{tiles}\n"
                f"{len(history)}/5 guesses · best {final['best_heat']}% · {final['points']:,} points\n"
                "No words, no spoilers. Just festive heat.")
