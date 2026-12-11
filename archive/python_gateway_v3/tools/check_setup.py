"""Read-only local preflight. Never logs in, posts messages, or writes scores."""

from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))


def main():
    from jolly.config import load_settings
    from jolly.heat import HeatEngine
    from PIL import Image
    import discord

    settings = load_settings(require_token=False)
    engine = HeatEngine()
    print(f"Python {sys.version.split()[0]} / discord.py {discord.__version__}")
    print(f"Season: {settings.season.event_id}, {settings.season.start} to {settings.season.date_for(15)}")
    print(f"Reveal: {settings.season.reveal} 00:00 {settings.season.timezone}")
    print(f"Puzzles: {len(engine.puzzles)} / responses: {len(engine.feedback)} / concept entries: {sum(len(x['words']) for x in engine.lexicon.values())}")
    with Image.open(settings.winner_gif) as gif:
        if gif.format != "GIF" or getattr(gif, "n_frames", 1) < 2:
            raise ValueError("WINNER_GIF must be a real animated GIF.")
        print(f"Success animation: {gif.n_frames} frames")
    paths = [p for p in (ROOT / "images").iterdir() if p.stem.isdigit()]
    print(f"Original jolly images: {len(paths)}")
    print("Token: configured" if settings.token and settings.token != "YOUR_BOT_TOKEN_HERE" else "Next: put your bot token in .env")
    print("Server command sync: immediate server scope" if settings.guild_id else "Server command sync: global (set GUILD_ID for immediate server updates)")
    print("Local preflight passed. Discord permissions/login still need a live check after you start the bot.")


if __name__ == "__main__":
    main()
