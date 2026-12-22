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
    "the_trench": ("deep_sea", (0, 0, 72, 126)),
    "dragon_palace": ("deep_sea", (66, 4, 128, 126)),
    "the_treasury": ("treasury", None),
    "millet_cross": ("cracked_plain", (32, 50, 78, 86)),
    "cracked_fields": ("cracked_plain", (0, 22, 46, 94)),
    "horseshoe_quarry": ("cracked_plain", (46, 0, 112, 50)),
    "granary_cellar": ("granary_cellar", None),
    "lantern_pass": ("white_bone_ridge", (26, 74, 72, 112)),
    "sword_graves": ("white_bone_ridge", (4, 32, 92, 76)),
    "white_bone_hall": ("white_bone_ridge", (4, 6, 92, 42)),
    "bone_hall": ("bone_hall", None),
    "dust_ambush": ("ambush_fields", None),
    "pass_ambush": ("ambush_pass", None),
    "road_ambush": ("ambush_road", None),
    "forest_ambush": ("ambush_forest", None),
    "hermit_cliffs": ("hermit_cliffs", None),
    "southern_gate": ("outer_heaven", (32, 54, 64, 80)),
    "cloud_market": ("outer_heaven", (26, 0, 64, 52)),
    "thunder_ministry": ("outer_heaven", (66, 0, 96, 46)),
    "thunder_hall": ("thunder_hall", None),
    "rogue_camp": ("outer_heaven", (0, 36, 30, 62)),
    "drifting_isles": ("outer_heaven", (58, 44, 96, 80)),
    "celestial_court": ("inner_heaven", (26, 2, 56, 30)),
    "peach_garden": ("inner_heaven", (2, 6, 26, 42)),
    "judgment_isle": ("inner_heaven", (56, 10, 78, 36)),
    "hall_of_judgment": ("hall_of_judgment", None),
    "ministry_of_rain": ("inner_heaven", (54, 38, 78, 60)),
    "heavenly_stables": ("inner_heaven", (2, 44, 30, 62)),
    "hunt_widow": ("hunt_widow", None),
    "hunt_twins": ("hunt_twins", None),
    "ash_road": ("burning_west", (34, 56, 82, 96)),
    "banana_leaf_market": ("burning_west", (0, 36, 40, 70)),
    "iron_fan_palace": ("burning_west", (34, 0, 78, 30)),
    "iron_fan_hall": ("iron_fan_palace", None),
    "the_furnace": ("burning_west", (76, 24, 112, 56)),
    "furnace_hall": ("the_furnace", None),
    "lava_fields": ("burning_west", (72, 52, 112, 96)),
    "ash_ambush": ("ambush_ash", None),
    "ten_thousand_graves": ("ten_thousand_graves", None),
    "gate_of_shadows": ("gate_of_shadows", None),
    "refugee_column": ("cracked_plain", (34, 22, 60, 46)),
    "mountain_siege": ("flower_fruit_mountain", None),
}
T = 32                                                   # pixels in a tile
COLOUR = {"enemy": "#e8513c", "npc": "#f2c14e", "chest": "#ffffff", "shrine": "#ff9ef0", "sign": "#9fd3ff", "exit": "#7dffb0", "gap": "#c9a0ff", "barrier": "#c9a0ff", "point": "#7dffb0"}

def main(previews):
    font = ImageFont.truetype(str(ROOT / "assets/fonts/fusion12.ttf"), 24)
    OUT.mkdir(parents=True, exist_ok=True)
    for name, (source, box) in PLACES.items():
        data = json.loads((ROOT / "maps" / f"{source}.tmj").read_text())
        x0, y0, x1, y1 = box or (0, 0, data["width"], data["height"])
        im = Image.open(previews / f"{source}.png").convert("RGB").crop((x0 * T, y0 * T, x1 * T, y1 * T))
        d = ImageDraw.Draw(im)
        taken = []
        for o in (o for l in data["layers"] if l["type"] == "objectgroup" for o in l["objects"]):
            kind = o.get("type") or o.get("class")
            x, y = o["x"] + o.get("width", 0) / 2 - x0 * T, o["y"] + o.get("height", 0) / 2 - y0 * T
            if kind not in COLOUR or not (0 <= x < im.width and 0 <= y < im.height): continue
            w = d.textlength(o["name"], font=font)
            tx, ty = min(max(4, x + 14), im.width - w - 6), min(y - 14, im.height - 32)
            while any(abs(ty - b) < 28 and tx < a + v and a < tx + w for a, b, v in taken): ty += 28
            taken.append((tx, ty, w + 8))
            d.ellipse((x - 8, y - 8, x + 8, y + 8), fill=COLOUR[kind], outline="#1d1a22", width=2)
            d.rectangle((tx - 2, ty, tx + w + 2, ty + 27), fill="#1d1a22")
            d.text((tx, ty - 2), o["name"], font=font, fill=COLOUR[kind])
        im.save(OUT / f"{name}.png")

if __name__ == "__main__":
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(pathlib.Path(sys.argv[1]))
