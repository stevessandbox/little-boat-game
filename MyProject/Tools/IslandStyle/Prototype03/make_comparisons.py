"""Join matching Prototype 02 and Prototype 03 captures side by side."""
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

SAVED = Path(r"d:\GitHubRepos\little-boat-game\MyProject\Saved\IslandStyle\Prototype03")
CAP = SAVED / "captures"
OUT = SAVED / "comparisons"
OUT.mkdir(exist_ok=True)
font = ImageFont.truetype("arial.ttf", 28)


def pair(name, left, right, labels):
    im = Image.new("RGB", (2400, 725), (20, 20, 20))
    d = ImageDraw.Draw(im)
    for i, (src, label) in enumerate(zip((left, right), labels)):
        im.paste(Image.open(src).convert("RGB").resize((1200, 675)), (i * 1200, 50))
        d.text((i * 1200 + 16, 10), label, fill="white", font=font)
    im.save(OUT / (name + ".jpg"), quality=90)


for v in ("Aerial", "SailApproach", "VolcanicCloseC", "ArchWest", "InteriorCanopy"):
    pair(v, CAP / f"P02_{v}.png", CAP / f"{v}.png", (f"Prototype 02 - {v}", f"Prototype 03 - {v}"))
pair("Reference", SAVED / "reference.jpg", CAP / "Aerial.png", ("Reference", "Prototype 03"))
