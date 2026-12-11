"""JollyHeat: a small, inspectable, offline Christmas semantic engine.

Explicit associations outrank ontology matches. Spelling only supplies a fallback;
it never turns a typo into a win. Scores are a 1-100 closeness scale, not a
probability or a claimed statistical percentile of all English words.
"""

from __future__ import annotations

from dataclasses import dataclass
from difflib import SequenceMatcher
from functools import lru_cache
import json
import re
import unicodedata
from pathlib import Path

from .config import ROOT


class InvalidGuess(ValueError):
    pass


def normalize(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.casefold())
    text = "".join(c for c in text if not unicodedata.combining(c))
    text = text.replace("’", "'").replace("–", "-").replace("—", "-")
    text = text.replace("'", "").replace("-", " ")
    text = re.sub(r"\bst\.(?=\s|$)", "st", text)
    text = " ".join(text.split()).strip(".!? ")
    text = re.sub(r"^(?:a|an|the)\s+", "", text)
    return text


def validate_guess(text: str) -> str:
    if not isinstance(text, str) or len(text) > 64:
        raise InvalidGuess("Use one word or a short phrase, up to 64 characters.")
    if len(text.replace("-", " ").split()) > 4:
        raise InvalidGuess("Use one word or a short phrase of at most four words.")
    key = normalize(text)
    if not re.fullmatch(r"[a-z]+(?: [a-z]+){0,3}", key) or len(key) < 2:
        raise InvalidGuess("Enter one English word or a short phrase. No lists, links, numbers or mentions.")
    return key


def compact(text: str) -> str:
    return normalize(text).replace(" ", "")


@dataclass(frozen=True)
class Heat:
    percent: int
    solved: bool
    normalized: str
    feedback: str
    method: str


class HeatEngine:
    def __init__(self, data: Path = ROOT / "data"):
        self.puzzles = json.loads((data / "puzzles.json").read_text(encoding="utf-8"))
        self.lexicon = json.loads((data / "semantic_lexicon.json").read_text(encoding="utf-8"))
        self.feedback = json.loads((data / "heat_messages.json").read_text(encoding="utf-8"))
        if len(self.puzzles) != 15 or [p["day"] for p in self.puzzles] != list(range(1, 16)):
            raise ValueError("Exactly 15 consecutive puzzles are required.")
        if set(self.feedback) != {str(i) for i in range(1, 101)}:
            raise ValueError("Exactly 100 heat responses, numbered 1-100, are required.")
        if len(set(self.feedback.values())) != 100:
            raise ValueError("Each heat response must be unique.")
        self.groups = {k: {normalize(w) for w in v["words"]} for k, v in self.lexicon.items()}
        if any(n not in self.groups for v in self.lexicon.values() for n in v.get("related", [])):
            raise ValueError("Semantic graph contains an unknown related group.")
        self.term_groups: dict[str, set[str]] = {}
        for group, words in self.groups.items():
            for word in words:
                self.term_groups.setdefault(word, set()).add(group)
        self.aliases: dict[int, set[str]] = {}
        self.neighbors: dict[int, dict[str, int]] = {}
        for p in self.puzzles:
            self.aliases[p["day"]] = {compact(x) for x in [p["answer"], *p["aliases"]]}
            self.neighbors[p["day"]] = {normalize(k): int(v) for k, v in p["neighbors"].items()}
            if len(p["hints"]) != 3 or not p["groups"] or not p["neighbors"]:
                raise ValueError("Each puzzle needs three hints, concepts and neighbors.")
            if any(not 1 <= v <= 99 for v in p["neighbors"].values()):
                raise ValueError("Only exact answers may receive 100%.")
            if any(g not in self.groups for g in p["groups"]):
                raise ValueError("Puzzle references an unknown semantic concept.")

    def puzzle(self, day: int) -> dict:
        if not 1 <= day <= 15:
            raise ValueError("Invalid puzzle day.")
        return self.puzzles[day - 1]

    @staticmethod
    def variants(word: str) -> set[str]:
        values = {word}
        if word.endswith("ies") and len(word) > 4:
            values.add(word[:-3] + "y")
        if word.endswith("es") and len(word) > 4:
            values.add(word[:-2])
        if word.endswith("s") and not word.endswith("ss") and len(word) > 3:
            values.add(word[:-1])
        return values

    def _concepts(self, word: str) -> set[str]:
        result: set[str] = set()
        for variant in self.variants(word):
            result.update(self.term_groups.get(variant, set()))
        return result

    def _ontology_heat(self, p: dict, word: str) -> int:
        concepts = self._concepts(word)
        best = 0
        for target, weight in p["groups"].items():
            if target in concepts:
                best = max(best, int(weight))
            for neighbor in self.lexicon[target].get("related", []):
                if neighbor in concepts:
                    best = max(best, round(weight * 0.56))
        # Unknown phrases can still inherit a *discounted* concept from their words.
        tokens = word.split()
        if len(tokens) > 1 and not concepts:
            best = max([best] + [round(self._ontology_heat(p, t) * 0.55) for t in tokens])
        return best

    @lru_cache(maxsize=8192)
    def _score(self, day: int, word: str) -> tuple[int, str]:
        p = self.puzzle(day)
        direct = self.neighbors[day]
        if word in direct:
            return direct[word], "curated association"
        values = [direct[x] for x in self.variants(word) if x in direct]
        if values:
            return max(values), "curated association"
        semantic = self._ontology_heat(p, word)
        # Conservative typo recovery only; strings must be very close in spelling.
        typo = 0
        for candidate in [p["answer"], *p["aliases"]]:
            ratio = SequenceMatcher(None, compact(word), compact(candidate)).ratio()
            if len(compact(word)) >= 4 and ratio >= 0.78:
                typo = max(typo, min(96, round(50 + (ratio - 0.78) * 210)))
        if typo > semantic:
            return typo, "spelling proximity"
        return max(1, min(99, semantic)), "semantic concepts" if semantic else "unmapped word"

    def evaluate(self, day: int, text: str) -> Heat:
        word = validate_guess(text)
        if compact(word) in self.aliases[day]:
            return Heat(100, True, compact(word), self.feedback["100"], "accepted answer")
        percent, method = self._score(day, word)
        return Heat(percent, False, compact(word), self.feedback[str(percent)], method)
