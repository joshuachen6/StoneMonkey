#!/usr/bin/env python3
"""Builds assets/ from the two unzipped packs.

    python3 tools/make_sprites.py <unpacked "Jianghu" folder> <unpacked "JianghuImmortalPeaks" folder>

Copies the 16x16 art the game uses and derives the characters the pack does not have:
the stone monkey (from the warrior monk), his tribe, the townspeople and the river demons.
Every derived colour still comes from the pack's own palette. Needs Pillow.
"""
import json, shutil, sys
from pathlib import Path
from PIL import Image
import sea_art

ROOT = Path(__file__).resolve().parent.parent
PACK = Path(sys.argv[1]) / "PNG" / "16x16"
PEAKS = Path(sys.argv[2]) / "PNG"
OUT = ROOT / "assets"
DIRS = ["south", "south-east", "east", "north-east", "north", "north-west", "west", "south-west"]

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))

# ---------------------------------------------------------------- animation tables (see the pack README)
def anims(cell, foot, frames, extra):
    return {n: dict(cell=c, foot=f, frames=k) for n, c, f, k in
            [("idle", cell, foot, frames), ("walk", cell, foot, 6)] + extra}

HERO = lambda sig: anims(20, (10, 19), 4, [
    ("attack", 36, (18, 29), 10), ("hurt", 28, (14, 24), 6), ("death", 28, (14, 24), 8),
    ("qinggong", 36, (18, 29), 14), (sig, 36, (18, 29), 16)])
ENEMY = {
    "archer":   anims(20, (10, 18), 4, [("attack", 32, (16, 25), 10), ("hurt", 32, (16, 25), 5), ("death", 32, (16, 25), 9)]),
    "assassin": anims(20, (10, 18), 4, [("attack", 32, (16, 23), 10), ("hurt", 32, (16, 23), 5), ("death", 32, (16, 23), 9)]),
    "bandit":   anims(20, (10, 18), 4, [("attack", 32, (16, 24), 10), ("hurt", 32, (16, 24), 5), ("death", 32, (16, 24), 9)]),
    "poison":   anims(20, (10, 18), 4, [("attack", 36, (18, 25), 10), ("hurt", 36, (18, 25), 5), ("death", 36, (18, 25), 9)]),
    "guard":    anims(22, (11, 20), 4, [("attack", 40, (20, 28), 10), ("hurt", 40, (20, 28), 5), ("death", 40, (20, 28), 9)]),
    "tiger":    anims(34, (17, 32), 9, [("attack", 40, (20, 30), 9), ("hurt", 40, (20, 30), 5), ("death", 40, (20, 30), 9)]),
    "boss":     anims(36, (18, 32), 4, [(a, 48, (24, 35), 10) for a in ("attack_palm", "attack_dash", "attack_slam")]
                      + [("hurt", 48, (24, 35), 5), ("death", 48, (24, 35), 9)]),
}
SIG = {"monk": "staff_sweep", "swordsman": "combo", "dancer": "dance_storm", "assassin": "needle_rain"}

# ---------------------------------------------------------------- recolouring
def ramp(src, dst): return {rgb(a): rgb(b) for a, b in zip(src.split(), dst.split())}

YELLOW, RED = "f0cf7c d8a84a a8772f", "e07b5f c8483a 8e2f2a"
SKIN = "f0c9a2 d29f79 a5705a"
CREAM = "e8dcc4 d2c4a8 b8aa8f 9d9079 837665"
GREYS = "e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c"
JADE, WATER = "90c6aa 5fa58c 3f7a68", "a9c4c6 8aaeb3 6f97a0 58818c 456b78"

def recolour(im, table):
    px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and p[:3] in table: px[x, y] = table[p[:3]] + (p[3],)
    return im

# ---------------------------------------------------------------- the monkey: head stamped on the monk, tail behind him
HEADS = {
    "south": ["..KKKKK..", ".KFLLLFK.", ".KGGGGGK.", "KEFSFSFEK", "KESKSKSEK", ".KFSSSFK.", "..KKKKK.."],
    "south-east": ["..KKKKK..", ".KFLLLFK.", ".KGGGGGK.", "KEFFSFSK.", "KEFSKSKSK", ".KFFSSSK.", "..KKKKK.."],
    "east": ["..KKKK...", ".KFLLLK..", ".KGGGGGK.", "KFFEFSSK.", "KFEEFSKSK", ".KFFSSSSK", "..KKKKKK."],
    "north-east": ["..KKKKK..", ".KFLLLFK.", ".KGGGGGK.", "KEFLLFFSK", "KEFFLFFSK", ".KFFFFFK.", "..KKKKK.."],
    "north": ["..KKKKK..", ".KFLLLFK.", ".KGGGGGK.", "KEFLLLFEK", "KEFFLFFEK", ".KFFFFFK.", "..KKKKK.."],
}
for a, b in (("south-west", "south-east"), ("west", "east"), ("north-west", "north-east")):
    HEADS[a] = [r[::-1] for r in HEADS[b]]
CAP = {rgb(c) for c in "9d9079 b8aa8f d2c4a8 e8dcc4".split()}

def find_head(cell, foot, anim, k, n):
    """The monk's bald cap is the palest cluster near where a head should be."""
    ex, ey = foot[0], foot[1] - 15
    if anim == "death": ey += int(12 * min(1, max(0, k - 3) / 2))
    if anim == "qinggong" and 3 <= k <= 9: ey -= 4
    best, at = -1e9, (ex, ey)
    px = cell.load()
    for y in range(0, cell.height - 2):
        for x in range(1, cell.width - 3):
            s = sum(px[x + i, y + j][3] > 0 and px[x + i, y + j][:3] in CAP for i in range(3) for j in range(3))
            if s < 2: continue
            far = abs(x + 1 - ex) * (0.35 if anim == "death" else .8) + abs(y + 1 - ey) * .7
            if s - far > best: best, at = s - far, (x + 1, y + 1)
    if best < -5: at = (ex, ey)
    return at

def monkey(im, info, anim, robe, fur):
    cw, foot, n = info["cell"], info["foot"], info["frames"]
    dark, mid, light = (rgb(c) for c in fur.split())
    cols = dict(K=rgb("24202a"), F=mid, L=light, G=rgb("f0cf7c"), S=rgb("f0c9a2"), E=rgb("d29f79"))
    table = ramp(YELLOW, robe) | ramp(SKIN, " ".join(fur.split()[::-1])) | ramp("5d668a 414968", "f0cf7c d8a84a")
    out = Image.new("RGBA", im.size)
    for r, d in enumerate(DIRS):
        for k in range(n):
            box = (k * cw, r * cw, (k + 1) * cw, (r + 1) * cw)
            src = im.crop(box)
            hx, hy = find_head(src, foot, anim, k, n)
            recolour(src, table)
            cell = Image.new("RGBA", (cw, cw))
            px = cell.load()
            def dot(x, y, c):
                if 0 <= x < cw and 0 <= y < cw: px[x, y] = c + (255,)
            # the tail curls away from the facing direction and sways with the frame
            side = {"south": 1, "south-east": -1, "east": -1, "north-east": -1, "north": 1,
                    "north-west": 1, "west": 1, "south-west": 1}[d]
            if anim != "death":
                bx, by = foot[0] + side * 2, min(foot[1] - 5, hy + 10)
                sway = [0, 1, 1, 0, -1, -1][k % 6]
                pts = [(0, 0), (1, 1), (2, 1), (3, 0), (4, -1), (4, -2), (4 + (sway > 0), -3), (3 + (sway > 0), -4)]
                pts = [(bx + side * x, by + y) for x, y in pts]
                for x, y in pts:
                    for ox, oy in ((1, 0), (-1, 0), (0, 1), (0, -1)): dot(x + ox, y + oy, cols["K"])
                for i, (x, y) in enumerate(pts): dot(x, y, light if i > 5 else mid)
            cell.alpha_composite(src)
            for j, row in enumerate(HEADS[d]):
                for i, ch in enumerate(row):
                    if ch != ".": dot(hx - 4 + i, hy - 2 + j, cols[ch])
            out.paste(cell, box)
    return out


# ---------------------------------------------------------------- the cast: name -> (folder, source, recolouring)
FUR = "a5705a a8772f d8a84a"
CAST = {
    "stone_monkey": ("heroes", "monk", ("monkey", RED, FUR)),
    "tribe_monkey": ("heroes", "monk", ("monkey", "9bb07a 68834e 46603f", FUR)),
    "old_monkey":   ("heroes", "monk", ("monkey", "8f9ca6 5b5e68 40424c", "6b5f52 9d9079 e8dcc4")),
    "white_monkey": ("heroes", "monk", ("monkey", "5d668a 414968 2d3149", "bcc5c8 e4e6e0 e4e6e0")),
    "town_guard":   ("enemies", "guard", ramp(RED + " 5f2126", "5d668a 414968 2d3149 24202a")),
    "elder_man":    ("enemies", "poison", ramp(JADE, "e4e6e0 bcc5c8 8f9ca6")),
    "scribe":       ("enemies", "poison", ramp(JADE, "5d668a 414968 2d3149")),
    "merchant":     ("enemies", "poison", ramp(JADE, "f0cf7c d8a84a a8772f")),
    "fisher":       ("enemies", "archer", ramp("a5705a 8e2f2a", "5fa58c 3f7a68")),
    "widow":        ("heroes", "dancer", ramp(RED + " 5f2126", "8aaeb3 6f97a0 456b78 414968")),
    "wanderer":     ("heroes", "swordsman", {}),
    "tiger":        ("enemies", "tiger", {}),
    "river_archer": ("enemies", "archer", ramp("9a7352 6e5039 837665", "6f97a0 456b78 58818c")),
    "shield_guard": ("enemies", "guard", ramp(RED + " 5f2126", "5fa58c 3f7a68 456b78 414968")),
    "eel_captain":  ("enemies", "assassin", ramp("5d668a 414968 2d3149", "5fa58c 456b78 2d3149")),
    "catfish":      ("enemies", "boss", ramp(GREYS, "90c6aa 5fa58c 3f7a68 456b78 414968") | ramp("e07b5f c8483a 8e2f2a", "f5a95b d8a84a a8772f")),
}

def main():
    for d in ("sprites", "props", "buildings", "tiles", "ui", "icons", "fx"):
        shutil.rmtree(OUT / d, ignore_errors=True); (OUT / d).mkdir(parents=True)
    index = {}
    for name, (folder, src, how) in CAST.items():
        table = HERO(SIG[src]) if folder == "heroes" else ENEMY[src]
        (OUT / "sprites" / name).mkdir()
        index[name] = {}
        for anim, info in table.items():
            im = Image.open(PACK / folder / src / f"{anim}_sheet.png").convert("RGBA")
            assert im.size == (info["cell"] * info["frames"], info["cell"] * 8), (name, anim, im.size)
            im = monkey(im, info, anim, *how[1:]) if isinstance(how, tuple) else recolour(im, how)
            key = "special" if anim in SIG.values() else anim
            im.save(OUT / "sprites" / name / f"{key}.png")
            index[name][key] = dict(cell=info["cell"], foot=list(info["foot"]), frames=info["frames"])
    sea_art.characters(PACK, PEAKS, OUT / "sprites", index)
    (OUT / "sprites" / "index.json").write_text(json.dumps(index, indent=1))

    for f in PACK.glob("props/*/*.png"): shutil.copy(f, OUT / "props")
    for f in PACK.glob("buildings/*.png"): shutil.copy(f, OUT / "buildings")
    for f in ("terrain.png", "walls.png"): shutil.copy(PACK / "atlas" / f, OUT / "tiles")
    sea_art.terrain(OUT / "tiles/terrain.png")
    sea_art.props(PEAKS, OUT / "props"); sea_art.buildings(OUT / "buildings")
    shutil.copy(PEAKS / "16x16/tiles/lights/light_spirit_l.png", OUT / "tiles")
    for f in PACK.glob("tiles/lights/*.png"): shutil.copy(f, OUT / "tiles")
    for f in PACK.glob("ui/*.png"): shutil.copy(f, OUT / "ui")
    for f in PACK.glob("icons/*/*.png"):
        if not f.name.startswith("icons_"): shutil.copy(f, OUT / "icons" / f"{f.parent.name}_{f.name}")
    for f in PEAKS.glob("16x16/icons/*/*.png"):
        if not f.name.startswith("icons_"): shutil.copy(f, OUT / "icons" / f"peaks_{f.parent.name}_{f.name}")
    for f in PACK.glob("enemies/fx/*_sheet.png"): shutil.copy(f, OUT / "fx")
    shutil.copy(Path(sys.argv[1]) / "LICENSE.txt", OUT / "JIANGHU_LICENSE.txt")
    shutil.copy(Path(sys.argv[2]) / "LICENSE.txt", OUT / "IMMORTAL_PEAKS_LICENSE.txt")
    print(len(index), "characters built")

main()
