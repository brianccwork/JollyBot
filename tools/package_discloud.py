"""Build the small Python-only Discloud upload. Never includes a real .env."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parents[1]

def build(destination: Path) -> int:
    files = {name: ROOT / name for name in (
        "main.py", "classic_bot.py", "responses.py", "data_loader.py",
        "check_discloud.py", "discloud.config")}
    files["requirements.txt"] = ROOT / "deploy/discloud.requirements.txt"
    files[".env.example"] = ROOT / "deploy/discloud.env.example"
    for name in ("fun.json", "jolly_phrases.json", "santa_images.json"):
        files["data/" + name] = ROOT / "data" / name
    for name in json.loads((ROOT / "data/santa_images.json").read_text()):
        image = ROOT / name
        if not image.is_file():
            image = next(iter(sorted((ROOT / "images").glob(image.stem + ".*"))), image)
        if not image.is_file():
            raise ValueError("Missing classic image " + image.name)
        files["images/" + image.name] = image
    files["README.md"] = ROOT / "deploy/discloud-upload-readme.md"
    destination.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(destination, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        for name, path in sorted(files.items()):
            archive.write(path, name)
    return len(files)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print("Packed", build(args.output), "files into", args.output.name)
