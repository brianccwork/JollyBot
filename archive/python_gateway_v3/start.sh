#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "$0")"
if [ ! -x .venv/bin/python ]; then
    python3 -m venv .venv
fi
if [ ! -f .env ]; then
    cp .env.example .env
    echo 'Created .env. Set DISCORD_TOKEN and GUILD_ID, then run again.'
    exit 0
fi
.venv/bin/python -m pip install -r requirements.txt
exec .venv/bin/python main.py
