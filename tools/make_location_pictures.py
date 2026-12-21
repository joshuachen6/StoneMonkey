#!/usr/bin/env python3
"""Makes the labelled maps in docs/locations/maps from the Tiled maps, so the design documents never show an old layout.

    python3 tools/make_maps.py <Jianghu folder> <preview folder>
    python3 tools/make_location_pictures.py <preview folder>

Every label is the object's permanent id, the same one the documents, saves and Tiled use. Needs Pillow.
"""
import json, pathlib, sys
from PIL import Image, ImageDraw, ImageFont

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "docs/locations/maps"
# document: (map, part of the map in tiles: left, top, right, bottom)
PLACES = {
    "flower_fruit_mountain": ("flower_fruit_mountain", None),
    "stone_ferry_town": ("stone_ferry", (34, 54, 84, 96)),
    "black_dam": ("stone_ferry", (38, 12, 78, 54)),
    "western_bamboo": ("stone_ferry", (2, 2, 46, 68)),
    "red_woods": ("stone_ferry", (80, 34, 112, 74)),
    "gaos_landing": ("stone_ferry", (74, 2, 108, 34)),
    "sunken_shrine": ("sunken_shrine", None),
    "hermit_clearing": ("hermit_clearing", None),
    "water_curtain_cave": ("water_curtain_cave", None),
    "coral_shallows": ("upper_sea", (0, 0, 84, 70)),
    "pearl_village": ("upper_sea", (80, 6, 128, 74)),
    "drowned_fleet": ("upper_sea", (22, 66, 124, 128)),
    "road_ambush": ("ambush_road", None),
    "forest_ambush": ("ambush_forest", None),
}
COLOUR = {"enemy": "#e8513c", "npc": "#f2c14e", "chest": "#ffffff", "shrine": "#ff9ef0", "sign": "#9fd3ff", "exit": "#7dffb0", "gap": "#c9a0ff", "barrier": "#c9a0ff", "point": "#7dffb0"}

def main(previews):
    font = ImageFont.truetype(str(ROOT / "assets/fonts/fusion12.ttf"), 12)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, box) in PLACES.items():
        data = json.loads((ROOT / "maps" / f"{source}.tmj").read_text())
        x0, y0, x1, y1 = box or (0, 0, data["width"], data["height"])
        im = Image.open(previews / f"{source}.png").convert("RGB").crop((x0 * 16, y0 * 16, x1 * 16, y1 * 16))
        d = ImageDraw.Draw(im)
        taken = []
        for o in (o for l in data["layers"] if l["type"] == "objectgroup" for o in l["objects"]):
            kind = o.get("type") or o.get("class")
            x, y = o["x"] + o.get("width", 0) / 2 - x0 * 16, o["y"] + o.get("height", 0) / 2 - y0 * 16
            if kind not in COLOUR or not (0 <= x < im.width and 0 <= y < im.height): continue
            w = d.textlength(o["name"], font=font)
            tx, ty = min(max(2, x + 7), im.width - w - 3), min(y - 7, im.height - 16)
            while any(abs(ty - b) < 14 and tx < a + v and a < tx + w for a, b, v in taken): ty += 14
            taken.append((tx, ty, w + 4))
            d.ellipse((x - 4, y - 4, x + 4, y + 4), fill=COLOUR[kind], outline="#1d1a22")
            d.rectangle((tx - 1, ty, tx + w + 1, ty + 13), fill="#1d1a22")
            d.text((tx, ty - 1), o["name"], font=font, fill=COLOUR[kind])
        im.save(OUT / f"{name}.png")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(pathlib.Path(sys.argv[1]))
