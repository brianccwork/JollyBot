"""Read-only package/backend check. Does not log in or send a Discord message."""
from __future__ import annotations

import argparse
import importlib.metadata
import json
from pathlib import Path
import sys
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

DEFAULT_SITE = "https://dainty-brigadeiros-d17499.netlify.app"
ROOT = Path(__file__).resolve().parent

def check_package(root: Path) -> list[str]:
    errors = []
    required = ["main.py", "classic_bot.py", "responses.py", "data_loader.py", "requirements.txt",
                "discloud.config", "data/fun.json", "data/jolly_phrases.json", "data/santa_images.json"]
    for name in required:
        if not (root / name).is_file():
            errors.append("Missing " + name)
    if errors:
        return errors
    config = {}
    for line in (root / "discloud.config").read_text().splitlines():
        if "=" in line and not line.lstrip().startswith("#"):
            key, value = line.split("=", 1)
            config[key.strip()] = value.strip()
    for key, value in {"MAIN": "main.py", "TYPE": "bot", "RAM": "100", "VERSION": "3.12"}.items():
        if config.get(key) != value:
            errors.append("Expected " + key + "=" + value + " in discloud.config")
    for name in json.loads((root / "data/santa_images.json").read_text()):
        path = root / name
        if not path.is_file() and not list((root / "images").glob(path.stem + ".*")):
            errors.append("Missing classic image " + path.name)
    for line in (root / "requirements.txt").read_text().splitlines():
        if "==" in line and not line.startswith("#"):
            package, version = line.split("==", 1)
            try:
                installed = importlib.metadata.version(package)
            except importlib.metadata.PackageNotFoundError:
                installed = None
            if installed != version:
                errors.append("Install requirements.txt: need " + package + "==" + version)
    return errors

def check_backend(site: str, opener=urlopen) -> list[str]:
    url = urlsplit(site)
    if url.scheme != "https" or not url.netloc or url.path or url.query or url.fragment or url.username:
        return ["Use the base HTTPS site address without a path."]
    errors = []
    try:
        with opener(Request(site + "/.netlify/functions/health", headers={"User-Agent": "JollyBot-Setup/3.3.1"}), timeout=15) as response:
            health = json.load(response)
        if not health.get("configured"):
            errors.append("Netlify still needs its existing Discord environment variables.")
        if health.get("visibility") != "public" or health.get("word_count") != 100:
            errors.append("Netlify reports version " + str(health.get("version", "unknown")) +
                          ". Deploy the included 3.3.1 project to the same Netlify site first.")
        request = Request(site + "/.netlify/functions/chat-game", headers={"User-Agent": "JollyBot-Setup/3.3.1"})
        try:
            with opener(request, timeout=15) as response:
                status = response.status
        except HTTPError as exc:
            status = exc.code
            exc.close()
        if status != 405:
            errors.append("The chat-game endpoint should return HTTP 405 to a read-only GET; got " + str(status) + ".")
    except (URLError, OSError, ValueError) as exc:
        errors.append("Could not verify the backend: " + type(exc).__name__)
    return errors

def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--offline", action="store_true", help="Check local files and dependencies only.")
    parser.add_argument("--site", default=DEFAULT_SITE)
    args = parser.parse_args()
    errors = check_package(ROOT)
    if not args.offline:
        errors += check_backend(args.site.rstrip("/"))
    for error in errors:
        print("CHECK: " + error)
    if errors:
        return 1
    print("Package checks passed." if args.offline else "Package and backend checks passed.")
    print("No bot login, Discord message or score write was performed.")
    print("Verify your token, server permissions and live memory after deploying.")
    return 0

if __name__ == "__main__":
    raise SystemExit(main())
