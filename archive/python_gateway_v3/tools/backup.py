"""Consistent, online-safe SQLite backup; does not connect to Discord."""

from datetime import datetime, timezone
from pathlib import Path
import argparse
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from jolly.config import load_settings
from jolly.store import Store


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", nargs="?", type=Path)
    args = parser.parse_args()
    settings = load_settings(require_token=False)
    if not settings.database.is_file():
        parser.error("No live database exists yet. There is nothing to back up.")
    now = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    target = args.destination or ROOT / "runtime" / "backups" / f"jolly-{now}.sqlite3"
    if target.exists():
        parser.error("That destination exists. Choose a new filename to preserve the previous backup.")
    Store(settings.database).backup(target)
    print(f"Saved consistent backup: {target}")


if __name__ == "__main__":
    main()
