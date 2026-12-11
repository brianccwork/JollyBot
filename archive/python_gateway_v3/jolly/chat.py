"""Opt-in fun with exact triggers. Nothing here can award points or spend guesses."""

from __future__ import annotations

import json
import random

from .config import ROOT

PHRASES = json.loads((ROOT / "data" / "jolly_phrases.json").read_text(encoding="utf-8"))
SECRETS = [
    "🎅 CLASSIFIED NORTH POLE MEMO: the naughty list is just a spreadsheet with too many tabs.",
    "🦌 Rudolph's nose has a better uptime record than the workshop Wi-Fi.",
    "📻 Elf radio, frequency 1225: maximum jolliness detected. Continue your festivities.",
    "🤫 The sleigh has a cupholder. Santa refuses to explain the other seventeen buttons.",
    "🎄 Secret unlocked: you may now refer to every minor inconvenience as an elf emergency.",
    "🍪 The cookie audit has been delayed because the evidence was delicious.",
    "🧦 Somewhere in the workshop, a single sock is running the entire operation.",
    "📦 This message was packed by elf #404. The elf could not be found.",
    "🛷 Sleigh patch notes: added more jingle; removed one suspicious squeak.",
    "👀 Santa sees you when you're sleeping because you left your Discord status online.",
    "☃️ The snowmen formed a committee. Their only policy is 'please stop turning up the heat.'",
    "🔒 The vault password is definitely not HOHOHO. The elves have been informed.",
]

# Code blocks preserve spacing in Discord; no generated image service is involved.
ART = {
    "tree": "```text\n             *\n            /\\\n           /o \\\n          /o * \\\n         / * o *\\\n        /o * o * \\\n       /__________\\\n            ||\n         [__||__]\n      MAXIMUM JOLLY\n```",
    "snowman": "```text\n         _===_\n        (o   o)\n        (  >  )\n      --(  :  )--\n       (   :   )\n      (_________)\n     FROSTY BUSINESS\n```",
    "gift": "```text\n        __  __\n       /  \\/  \\\n       \\__/\\__/\n      +----++----+\n      |    ||    |\n      +----++----+\n      |    ||    |\n      +----++----+\n       OPEN FOR JOY\n```",
    "sleigh": "```text\n           *       .\n       .      *\n         __________\n    ____/  HO HO! /\n   /___/________/___\n     \\_____________>\n        jingle.exe\n```",
}


def random_jolly() -> str:
    return random.choice(PHRASES)


def response(text: str) -> str | None:
    key = " ".join(text.casefold().strip().split())
    if key == "jolly":
        return random_jolly()
    if key in {"jolly secret", "!secret", "elf radio", "north pole confidential", "sudo jolly", "cookie audit"}:
        return random.choice(SECRETS)
    if key in {"jolly art", "!jollyart", "show me the tree"}:
        return random.choice(list(ART.values()))
    fixed = {
        "merry christmas": "Merry Christmas to you too! 🎄",
        "merry christmas!": "Merry Christmas to you too! 🎄",
        "merry christmas.": "Merry Christmas to you too! 🎄",
        "🎄": "A tree of impeccable jolliness. 🎄",
        "🎅": "The big man himself. Clipboard out. Cookies ready.",
        "🤶": "The actual workshop operations manager.",
        "😉": "I see you ARE getting quite jolly... HO HO HO",
        "cure my crippling sadness": "I'm here for a little company. One breath, one small step, and maybe a warm drink. 🎄",
        "jolly update": "Guessathon season is here: 15 words, five daily guesses, and a sealed Christmas Day board. Chat is still free-range jolly.",
        "are you the jolliest": "Only the jolliest of them all.",
        "are you the jolliest?": "Only the jolliest of them all.",
        "are you the jolliest of them all": "Only the jolliest of them all.",
        "are you the jolliest of them all?": "Only the jolliest of them all.",
        "what do you think of christmas": "Maximum jolly. No further questions. HO HO HO!",
        "what do you think of christmas?": "Maximum jolly. No further questions. HO HO HO!",
        "hohoho": "Only the jolliest know this saying!",
        "ho ho ho": "Your jolly credentials have been accepted.",
        "ho": "Two more and you've got a catchphrase.",
        "rudolph": "An old friend of mine. Excellent navigation. Very bright personality.",
    }
    return fixed.get(key)
