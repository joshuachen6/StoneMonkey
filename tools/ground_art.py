"""Art for the later ground regions (the Cracked Plain and White Bone Ridge). Called by tools/make_sprites.py after sea_art.

Everything is recoloured, cut or drawn with the two packs' own palette."""
import json, random
from PIL import Image
from sea_art import FINE, INK, Pen, outline, ramp, rgb, swap

T = 32                                                   # pixels in a tile
GRASS = "9bb07a 80995f 68834e 557046 46603f"
STRAW = "d2c4a8 b8aa8f 9d9079 9a7352 6e5039"
FOOTPRINT = dict(green_hall=[4, 2], green_quarters=[4, 1], pagoda=[3, 2], cliff_shrine=[3, 1], thatch_hut=[3, 1], pass_gate=[4, 1], bone_gate=[4, 1], bone_hall_ext=[4, 2])

# ---------------------------------------------------------------- terrain: free cells of the shared sheet hold the new tiles
def terrain(pack, peaks, tiles):
    """Adds dry copies of every tile with grass in it, and the peaks' rock. ground.json says where they went."""
    path = tiles / "terrain.png"; im = Image.open(path).convert("RGBA")
    box = lambda g: (g % 16 * T, g // 16 * T, g % 16 * T + T, g // 16 * T + T)
    free = [g for g in range(im.height // T * 16) if im.crop(box(g)).getextrema()[3][1] == 0]
    dry, rock, fill = {}, {}, []                                   # dry: green tile -> its straw-coloured copy
    def place(tile): g = free.pop(0); im.paste(tile, box(g)); return g
    for t in json.loads((pack / "atlas/terrain.json").read_text())["tiles"]:
        g = t["y"] // T * 16 + t["x"] // T
        if "grass" in t["corners"].values() and g not in dry: dry[g] = place(swap(im.crop(box(g)), ramp(GRASS, STRAW)))
    sheet = Image.open(peaks / "32x32/tiles/peak_rock_grass.png").convert("RGBA")
    for t in json.loads((peaks / "32x32/tiles/peak_rock_grass.json").read_text())["tileset_data"]["tiles"]:
        c = [{"lower": "rock", "upper": "grass"}[t["corners"][k]] for k in ("NW", "NE", "SW", "SE")]; b = t["bounding_box"]
        cut = sheet.crop((b["x"], b["y"], b["x"] + T, b["y"] + T))
        if len(set(c)) > 1: g = rock[",".join(c)] = place(cut); dry[g] = place(swap(cut.copy(), ramp(GRASS, STRAW)))
        elif c[0] == "rock": fill.append(place(cut))
    more = Image.open(peaks / "32x32/tiles/variants/rock.png").convert("RGBA")
    for x in range(0, more.width, T): fill.append(place(more.crop((x, 0, x + T, T))))
    im.save(path)
    (tiles / "ground.json").write_text(json.dumps(dict(dry=dry, rock=rock, fill=fill)))

# ---------------------------------------------------------------- characters
def bone_white(im):
    """The rogue's cloak is mostly ink. Ink that does not touch the edge becomes bone; the edge stays as the outline."""
    im = im.convert("RGBA"); a = im.load(); out = im.copy(); b = out.load()
    tab = ramp("3a3440 40424c 2d3149 5b5e68 5f2126 8e2f2a c8483a", "d2c4a8 e8dcc4 9d9079 b8aa8f 5d668a 5d668a 90c6aa")
    for y in range(im.height):
        for x in range(im.width):
            p = a[x, y]
            if not p[3]: continue
            if p[:3] == INK:
                edge = any(not (0 <= x + i < im.width and 0 <= y + j < im.height) or not a[x + i, y + j][3] for i, j in ((1, 0), (-1, 0), (0, 1), (0, -1)))
                if not edge: b[x, y] = rgb("e8dcc4" if (x + y * 2) % 5 else "b8aa8f") + (255,)
            elif p[:3] in tab: b[x, y] = tab[p[:3]] + (p[3],)
    return out

HORSE = (ramp("90c6aa 5fa58c 3f7a68", "a5705a 6e5039 40424c") | ramp("e8dcc4 d2c4a8 b8aa8f 9d9079", "5b5e68 40424c 3a3440 3a3440") | ramp("d8a84a f0cf7c a8772f", "e4e6e0 e4e6e0 bcc5c8"))
BONES = ramp("a5705a 9a7352 6e5039 837665 6b5f52", "e8dcc4 d2c4a8 9d9079 b8aa8f 837665") | ramp("e07b5f c8483a 8e2f2a 5f2126", "bcc5c8 8f9ca6 5b5e68 40424c") | ramp("f0c9a2 d29f79", "e4e6e0 bcc5c8")
ROBE = "90c6aa 5fa58c 3f7a68"
CLOTH = "e07b5f c8483a 8e2f2a 5f2126"

def characters(pack, peaks, out, index):
    def add(name, anim, im, cell, foot, frames):
        (out / name).mkdir(exist_ok=True); im.save(out / name / f"{anim}.png")       # cell and foot in units, the picture at twice that
        assert im.size == (cell * FINE * frames, cell * FINE * 8), (name, anim, im.size, cell, frames)
        index.setdefault(name, {})[anim] = dict(cell=round(cell * FINE), foot=[round(v * FINE) for v in foot], frames=frames)
    def from_peaks(name, kind, src, names, change):
        info = json.loads((peaks / f"32x32/{kind}/characters.json" if kind == "enemies" else peaks / f"32x32/{kind}/{src}/characters.json").read_text())
        info = info.get(src, info); table = info.get("anims", info)
        for anim, theirs in names.items():
            im = Image.open(peaks / f"32x32/{kind}/{src}/{theirs}_sheet.png").convert("RGBA")
            a = table[theirs]; add(name, anim, change(im), a["cell"][0] / FINE, [v / FINE for v in a["foot_px"]], a["frames"])
    fight = dict(idle="idle", walk="walk", attack="attack", hurt="hurt", death="death")
    from_peaks("iron_horse", "enemies", "qilin", fight, lambda im: swap(im, HORSE))
    from_peaks("bone_lady", "enemies", "rogue_cultivator", fight, bone_white)
    from_peaks("basket_girl", "heroes", "talisman_maiden", fight, lambda im: im)
    small = (("idle", 20, 4), ("walk", 20, 6), ("attack", 32, 10), ("hurt", 32, 5), ("death", 32, 9))
    for name, table in (("bandit", {}), ("bone_soldier", BONES)):
        for anim, cell, n in small: add(name, anim, swap(Image.open(pack / "enemies/bandit" / f"{anim}_sheet.png"), table), cell, (10, 18) if cell == 20 else (16, 24.5), n)
    for anim, cell, n in small: add("bandit_archer", anim, Image.open(pack / "enemies/archer" / f"{anim}_sheet.png").convert("RGBA"), cell, (10, 18) if cell == 20 else (16, 25.5), n)
    for anim, cell, n in (("idle", 20, 4), ("walk", 20, 6), ("attack", 36, 10), ("hurt", 36, 5), ("death", 36, 9)):
        add("bone_widow", anim, swap(Image.open(pack / "enemies/poison" / f"{anim}_sheet.png"), ramp(ROBE, "8f9ca6 5b5e68 40424c") | ramp("5d668a 414968 2d3149", "e4e6e0 bcc5c8 8f9ca6")), cell, (10, 18) if cell == 20 else (18, 25.5), n)
    def folk(name, folder, src, table, foot): add(name, "idle", swap(Image.open(pack / folder / src / "idle_sheet.png"), table), 20, foot, 4)
    hero, foe = (10, 19), (10, 18)
    folk("magistrate", "enemies", "poison", ramp(ROBE, "b96c84 8e2f2a 5f2126"), foe)
    folk("clerk", "enemies", "poison", ramp(ROBE, "bcc5c8 8f9ca6 5b5e68"), foe)
    folk("cook", "heroes", "dancer", ramp(CLOTH, "f5a95b d8a84a a8772f 6e5039"), hero)
    folk("child", "heroes", "dancer", ramp(CLOTH, "90c6aa 5fa58c 3f7a68 456b78"), hero)
    folk("farmer", "enemies", "archer", ramp("9a7352 6e5039 837665", "d2c4a8 9d9079 b8aa8f"), foe)
    folk("smith", "enemies", "bandit", ramp("a5705a 9a7352", "5b5e68 40424c"), foe)
    folk("abbot", "heroes", "monk", {}, hero)
    folk("innkeeper", "heroes", "dancer", ramp(CLOTH, "9bb07a 68834e 557046 46603f"), hero)
    folk("lamplighter", "enemies", "poison", ramp(ROBE, "f5a95b e07b5f 8e2f2a"), foe)
    folk("hunter", "enemies", "archer", ramp("9a7352 6e5039 837665", "8e2f2a 5f2126 6e5039"), foe)
    # children are the same people, smaller
    im = Image.open(out / "child/idle.png"); small_one = Image.new("RGBA", im.size)
    for r in range(8):
        for k in range(4):
            c = im.crop((k * 40, r * 40, k * 40 + 40, r * 40 + 40)).resize((32, 30), Image.NEAREST); small_one.paste(c, (k * 40 + 4, r * 40 + 8))
    small_one.save(out / "child/idle.png")

# ---------------------------------------------------------------- props
def stalks(seed, w=16, h=14, lying=False):
    r, p = random.Random(seed), Pen(w, h); c = [rgb(v) for v in ("d8a84a", "a8772f", "6e5039", "d2c4a8")]
    for i in range(2, w - 1, 3):
        t = r.randint(2, 7); lean = r.choice((-2, -1, 0, 1, 2)) + (3 if lying else 0)
        p.line((i, h - 1), (i + lean, t + (4 if lying else 0)), c[1 + (i % 2)])
        p.dot(i + lean, t + (4 if lying else 0), c[0]); p.dot(i + lean, t + 1 + (4 if lying else 0), c[3])
    return p.im
def plough():
    p = Pen(26, 14); w, i = rgb("6e5039"), rgb("8f9ca6")
    p.line((2, 3), (12, 9), w, 2); p.line((12, 9), (24, 6), w, 2); p.line((8, 7), (5, 11), w, 1)
    for k in range(4): p.line((12 + k, 9), (9 + k, 12), i)
    return p.done()
def bell():
    p = Pen(12, 12); g = [rgb(v) for v in ("f0cf7c", "d8a84a", "a8772f")]
    p.blob(6, 6, 3.4, 3.8, g); p.rect(2, 8, 8, 2, g[1]); p.dot(5, 10, INK); p.dot(6, 10, INK); p.line((6, 0), (6, 2), g[2])
    return p.done()
def dead(tree, seed):                                      # a pack tree with its leaves gone the colour of straw
    return swap(tree, ramp(GRASS, "d8a84a a8772f 9a7352 6e5039 6b5f52"))
def bones(seed):
    r, p = random.Random(seed), Pen(18, 10); c = rgb("e8dcc4"), rgb("b8aa8f")
    for _ in range(4):
        x, y = r.randint(3, 13), r.randint(4, 8); dx, dy = r.choice(((4, 1), (3, -2), (-4, 1), (4, -1))); p.line((x, y), (x + dx, y + dy), c[0]); p.dot(x, y, c[1]); p.dot(x + dx, y + dy, c[1])
    p.blob(6, 4, 2.4, 2.2, (c[0], c[0], c[1])); p.dot(5, 4, INK); p.dot(7, 4, INK)
    return p.done()

def third_door(variant):
    """Freestanding upright doors set into stone plinths inside White Bone Hall."""
    p = Pen(24, 32)
    stone = [rgb(v) for v in ("bcc5c8", "8f9ca6", "5b5e68")]
    # Stone plinth base
    p.rect(2, 27, 20, 4, stone[1]); p.rect(3, 27, 18, 1, stone[0]); p.rect(2, 30, 20, 1, stone[2])
    if variant == "house":
        wood = [rgb(v) for v in ("9a7352", "6e5039", "40424c")]
        # Upright timber frame & planked wooden door
        p.rect(4, 5, 16, 22, wood[2]); p.rect(6, 7, 12, 20, wood[1])
        for x in (9, 12, 15): p.line((x, 7), (x, 26), wood[2])
        # Horizontal door bar & iron brackets
        p.rect(5, 15, 14, 3, wood[0]); p.rect(6, 15, 2, 3, stone[2]); p.rect(16, 15, 2, 3, stone[2])
        # Worn pale cup where she knocked
        p.blob(12, 12, 2.0, 1.8, (rgb("e8dcc4"), rgb("d2c4a8"), wood[0]))
    elif variant == "waxed":
        wood = [rgb(v) for v in ("837665", "6b5f52", "40424c")]
        p.rect(4, 5, 16, 22, stone[2]); p.rect(6, 7, 12, 20, wood[1])
        for x in (10, 14): p.line((x, 7), (x, 26), wood[2])
        p.rect(6, 7, 12, 2, wood[0]); p.rect(6, 24, 12, 2, wood[0])
        # Brass-rimmed peephole stopped up with pale wax
        p.rect(10, 11, 4, 4, rgb("a8772f")); p.rect(11, 12, 2, 2, rgb("f0cf7c"))
        p.dot(12, 14, rgb("e8dcc4")); p.dot(12, 15, rgb("d2c4a8"))
    else:  # temple door
        red = [rgb(v) for v in ("c8483a", "8e2f2a", "5f2126")]
        gold = rgb("d8a84a")
        p.rect(3, 3, 18, 24, stone[2]); p.rect(2, 2, 20, 3, stone[1]); p.rect(3, 2, 18, 1, stone[0])
        p.rect(5, 6, 14, 21, red[1]); p.line((12, 6), (12, 26), red[2])
        # Brass temple studs
        for y in (9, 13, 17):
            for x in (7, 10, 14, 17): p.dot(x, y, gold)
        # Child-shoulder height worn patch low down on the paint
        p.blob(14, 21, 2.6, 2.0, (rgb("e8dcc4"), rgb("d2c4a8"), red[0]))
    return p.done()

def props(pack, peaks, out):
    P = lambda n: Image.open(peaks / "32x32/props" / f"{n}.png").convert("RGBA")
    here = lambda n: Image.open(out / f"{n}.png").convert("RGBA")
    made = {"dry_stalks_a": stalks(1), "dry_stalks_b": stalks(2), "dry_stalks_c": stalks(3, lying=True), "plough": plough(), "horse_bell": bell(), "bones_a": bones(1), "bones_b": bones(4),
            "dry_willow": dead(here("willow_tree"), 1), "dry_shrub": dead(here("shrub_round"), 2), "dry_shrub_wide": dead(here("shrub_wide"), 3),
            "third_door_house": third_door("house"), "third_door_waxed": third_door("waxed"), "third_door_temple": third_door("temple"),
            "unlit_lamp": swap(here("stone_lantern"), ramp("fff0b8 f0cf7c f5a95b d8a84a e07b5f a8772f", "5b5e68 5b5e68 40424c 40424c 40424c 3a3440"))}
    for n in ("peak/dead_tree", "peak/sword_grave_a", "peak/sword_grave_b", "peak/sword_grave_c", "peak/pine_twisted", "peak/pine_leaning", "peak/cloud_stele", "peak/cairn", "peak/beast_skull", "peak/giant_sword", "peak/wind_chime_post",
              "peak/boulder_a", "peak/boulder_b", "peak/rock_spire_small", "peak/rock_spire_medium", "peak/rock_spire_tall", "peak/shrub_juniper", "peak/shrub_tall_grass", "peak/chain_bridge_v_mid", "peak/chain_bridge_v_end_n", "peak/chain_bridge_v_end_s",
              "peak/crane_nest", "peak/cliff_altar", "sect/bagua_mirror_stand", "sect/censer_tall", "sect/sect_banner_white", "sect/scripture_stand", "sect/weiqi_table", "sect/spirit_screen_wall", "sect/herb_bed_tilled", "sect/tea_table_stone"):
        made[n.split("/")[1]] = P(n)
    for n, im in made.items(): im.save(out / f"{n}.png")

def buildings(peaks, out):
    B = lambda n: Image.open(peaks / "32x32/buildings" / f"{n}.png").convert("RGBA")
    for dst, src in (("green_hall", "scripture_pavilion"), ("green_quarters", "disciple_quarters"), ("pagoda", "pagoda"), ("cliff_shrine", "cliff_shrine"), ("thatch_hut", "hermit_hut"), ("pass_gate", "mountain_gate")): B(src).save(out / f"{dst}.png")
    bone_tab = ramp("90c6aa 5fa58c 3f7a68", "e8dcc4 b8aa8f 837665") | ramp("e07b5f c8483a 8e2f2a 5f2126", "bcc5c8 8f9ca6 5b5e68 40424c") | ramp("f0cf7c d8a84a a8772f", "e4e6e0 bcc5c8 8f9ca6")
    swap(B("mountain_gate"), bone_tab).save(out / "bone_gate.png")
    swap(B("scripture_pavilion"), bone_tab).save(out / "bone_hall_ext.png")

def build(pack, peaks, out, index):
    characters(pack, peaks, out / "sprites", index); terrain(pack, peaks, out / "tiles"); props(pack, peaks, out / "props"); buildings(peaks, out / "buildings")

if __name__ == "__main__":       # adds this art to an assets folder that already exists, without touching the rest
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "assets"; idx = json.loads((root / "sprites/index.json").read_text())
    if (root / "tiles/ground.json").exists(): sys.exit("this art is already there; run tools/make_sprites.py to build everything again")
    build(Path(sys.argv[1]) / "PNG/32x32", Path(sys.argv[2]) / "PNG", root, idx); (root / "sprites/index.json").write_text(json.dumps(idx, indent=1))
