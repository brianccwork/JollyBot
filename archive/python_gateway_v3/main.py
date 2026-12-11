"""Run Jolly Bot. Importing this file never logs in or starts a live event."""

import logging
import sys

from jolly.config import load_settings
from jolly.discord_app import JollyBot
from jolly.game import Game
from jolly.heat import HeatEngine
from jolly.store import Store


def main() -> int:
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    try:
        settings = load_settings()
        engine = HeatEngine()
        store = Store(settings.database)
        game = Game(settings.season, engine, store, cooldown=settings.guess_cooldown)
    except (ValueError, OSError, KeyError) as exc:
        print(f"Jolly Bot setup needs attention: {exc}", file=sys.stderr)
        return 1
    client = JollyBot(settings, game)
    client.run(settings.token, log_handler=None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
