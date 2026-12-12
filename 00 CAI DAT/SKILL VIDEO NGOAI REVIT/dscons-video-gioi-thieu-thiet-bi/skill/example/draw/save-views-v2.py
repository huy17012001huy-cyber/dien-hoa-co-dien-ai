"""Decode the views drawn by cassette-v2.html (reelcrew render --data IMGS) into the files the story uses.

Usage: reelcrew python save-views-v2.py <project-dir> <imgs.json>
illus-* -> video/assets/media/<name>.png, trimmed to the drawing, at most 900 px.
phong-hop-card -> src-ai/phong-hop-card-v2.jpg (1080x1920) and video/assets/media/phong-hop-card.jpg at that file's current size.
Every file overwritten in video/assets/media is first copied to <name>.v1.<ext> (only if no .v1 exists yet).
"""
import base64
import io
import json
import shutil
import sys
from pathlib import Path

from PIL import Image

proj, src = Path(sys.argv[1]).expanduser(), Path(sys.argv[2])
data = json.loads(src.read_text(encoding="utf8"))
imgs = data.get("IMGS", data) if isinstance(data, dict) else data
media = proj / "video/assets/media"


def backup(path):
    v1 = path.with_name(f"{path.stem}.v1{path.suffix}")
    if path.exists() and not v1.exists():
        shutil.copy2(path, v1)
        print(f"backup {v1.relative_to(proj)}")


for name, url in imgs.items():
    if name.endswith("-error"):
        raise SystemExit(f"{name}: page error")
    im = Image.open(io.BytesIO(base64.b64decode(url.split(",", 1)[1])))
    if name.startswith("illus-"):
        im = im.convert("RGBA")
        box = im.getchannel("A").point(lambda a: 255 if a > 6 else 0).getbbox()
        pad = 6
        im = im.crop((max(0, box[0] - pad), max(0, box[1] - pad), min(im.width, box[2] + pad), min(im.height, box[3] + pad)))
        im.thumbnail((900, 900), Image.LANCZOS)
        out = media / f"{name}.png"
        backup(out)
        im.save(out, optimize=True)
        print(f"{out.relative_to(proj)} {im.width}x{im.height}")
    elif name == "phong-hop-card":
        full = im.convert("RGB").resize((1080, 1920), Image.LANCZOS)
        out = proj / "src-ai" / "phong-hop-card-v2.jpg"
        full.save(out, quality=93, subsampling=0)
        print(f"{out.relative_to(proj)} {full.width}x{full.height}")
        card = media / "phong-hop-card.jpg"
        size = Image.open(card).size if card.exists() else (675, 1200)
        backup(card)
        small = full.resize(size, Image.LANCZOS)
        small.save(card, quality=92)
        print(f"{card.relative_to(proj)} {small.width}x{small.height}")
