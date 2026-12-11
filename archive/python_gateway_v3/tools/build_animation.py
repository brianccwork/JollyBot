"""Render the bot's precise animated success card. No external asset request."""

from pathlib import Path
import math
import random

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent


def main():
    width, height, count = 640, 300, 48
    rng = random.Random(1225)
    particles = [(rng.randrange(width), rng.randrange(height), rng.uniform(1, 4), rng.randrange(2, 5)) for _ in range(65)]
    title = ImageFont.load_default(size=38)
    big = ImageFont.load_default(size=76)
    small = ImageFont.load_default(size=22)
    frames = []
    for frame in range(count):
        im = Image.new("RGB", (width, height), "#0b211e")
        draw = ImageDraw.Draw(im)
        draw.rounded_rectangle((7, 7, width - 8, height - 8), radius=22, outline="#d7af58", width=3)
        for x, y, speed, size in particles:
            py = (y + frame * speed * 2) % height
            draw.ellipse((x, py, x + size, py + size), fill="#a6d8cc")
        for x in range(35, width, 47):
            color = ["#ff615c", "#ffd367", "#73ddb1"][(x // 47 + frame // 6) % 3]
            draw.ellipse((x, 21, x + 9, 30), fill=color)
        for x in (62, 577):
            for y, half in ((127, 25), (157, 37), (191, 49)):
                draw.polygon([(x, y - 39), (x - half, y + 12), (x + half, y + 12)], fill="#208c66")
            draw.rectangle((x - 5, 199, x + 5, 220), fill="#d7af58")
            draw.text((x, 78), "*", font=title, anchor="mm", fill="#ffd367")
        pulse = int(18 * math.sin(frame * 2 * math.pi / count))
        warm = (255, 177 + pulse, 76)
        draw.text((width // 2, 72), "HOT HOT HOT!", font=title, anchor="mm", fill=warm)
        draw.text((width // 2, 153), "100%", font=big, anchor="mm", fill="#fff7de")
        draw.text((width // 2, 222), "YOU GOT IT!", font=title, anchor="mm", fill="#80e0b7")
        draw.text((width // 2, 267), "CHRISTMAS COUNTDOWN GUESSATHON", font=small, anchor="mm", fill="#e1cd98")
        frames.append(im)
    destination = ROOT / "images" / "guessathon_win.gif"
    frames[0].save(destination, save_all=True, append_images=frames[1:], duration=70, loop=0, optimize=True, disposal=2)
    print(f"Rendered {count} real animation frames: {destination.name} ({destination.stat().st_size:,} bytes)")


if __name__ == "__main__":
    main()
