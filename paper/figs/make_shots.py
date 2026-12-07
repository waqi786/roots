"""Annotated viewer screenshots for the paper (letters sit outside the red frames)."""
import os
from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SHOTS = "/tmp/cs"
OUT = os.path.join(ROOT, "paper", "figures")
S = 1.6  # display (2000 px wide) -> source (3200 px wide)
RED = (220, 30, 30); BLUE = (37, 99, 235); WHITE = (255, 255, 255)
F = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)

def annotate(src, dst, targets, crop_h=None):
    im = Image.open(os.path.join(SHOTS, src)).convert("RGB")
    if crop_h:
        im = im.crop((0, 0, im.width, int(crop_h * S)))
    d = ImageDraw.Draw(im)
    for letter, (x, y, w, h), (bx, by) in targets:
        x0, y0, x1, y1 = x * S, y * S, (x + w) * S, (y + h) * S
        d.rectangle([x0, y0, x1, y1], outline=RED, width=7)
        cx, cy, r = bx * S, by * S, 38
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=BLUE, outline=WHITE, width=5)
        tw = d.textlength(letter, font=F)
        d.text((cx - tw / 2, cy - 27), letter, font=F, fill=WHITE)
    im.save(os.path.join(OUT, dst), optimize=True)
    print(dst, im.size)

annotate("s3_selected.png", "fig_viewer_selected.png", [
    ("A", (398, 12, 394, 52), (378, 22)),
    ("B", (820, 1120, 95, 100), (800, 1100)),
    ("C", (1573, 412, 404, 94), (1560, 398)),
    ("D", (1573, 850, 404, 150), (1560, 836)),
    ("E", (1585, 345, 290, 40), (1568, 330)),
])
annotate("i1_top.png", "fig_viewer_insights.png", [
    ("A", (1903, 606, 480, 300), (1888, 592)),
    ("B", (1903, 955, 490, 190), (1888, 941)),
])
annotate("s1_overview.png", "fig_viewer_overview.png", [
    ("A", (395, 12, 400, 50), (376, 22)),
    ("B", (18, 148, 268, 45), (6, 134)),
    ("C", (1205, 148, 262, 176), (1188, 132)),
    ("D", (615, 147, 770, 40), (598, 131)),
    ("E", (838, 183, 40, 40), (820, 166)),
], crop_h=720)
