"""Removes the baked-in cue card from assets/app_camera.webp so the header video can animate its own.

The card sits on the wooden floor; each column is refilled by blending the floor row just above the card
into the row just below it, then softened so the seam doesn't read. The video's own card covers most of
this patch, so it only has to survive the moment the card slides in.

    python3 tools/header_video/clean_camera.py
"""
from pathlib import Path
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[2]
TOP, BOTTOM, LEFT, RIGHT = 1052, 1256, 18, 662

im = Image.open(ROOT / "assets/app_camera.webp").convert("RGB")
px = im.load()
for x in range(LEFT, RIGHT):
    a, b = px[x, TOP], px[x, BOTTOM]
    for y in range(TOP + 1, BOTTOM):
        t = (y - TOP) / (BOTTOM - TOP)
        px[x, y] = tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
patch = im.crop((LEFT - 8, TOP - 8, RIGHT + 8, BOTTOM + 8)).filter(ImageFilter.GaussianBlur(6))
im.paste(patch.crop((8, 8, patch.width - 8, patch.height - 8)), (LEFT, TOP))
im.save(Path(__file__).with_name("camera_clean.webp"), quality=90)
