"""Art for the Reckoning: the Burning West, the Yellow Plains after the sky, the Underworld's door and the last stand.
Called by tools/make_sprites.py after sky_art.

Everything is cut, recoloured or drawn with the two packs' own palette. Most people and monsters are recolours of
sprites the earlier art scripts have already built (assets/sprites), so this must run after them."""
import json, math
from PIL import Image
from sea_art import FINE, INK, R, Pen, ramp, rgb, swap
from ground_art import GRASS

T = 32
FOOTPRINT = dict(great_hall=[7, 3], fan_palace=[7, 3], furnace_hall=[4, 1], shadow_gate=[4, 1], burnt_house_a=[3, 1], burnt_house_b=[3, 1],
                 burnt_treehouse=[2, 1], market_awning=[3, 1])
SOLID = {"banana_tree", "charred_tree", "lava_rock_a", "lava_rock_b", "basalt_spire", "grave_mound", "grave_open", "lava_pool", "siege_ladder_rack", "burnt_stump",
         "bull_banner", "fan_banner", "judge_desk", "register_stand", "anvil", "quench_trough", "spear_bundle"}
NARROW = {"banana_tree", "charred_tree", "basalt_spire", "bull_banner", "fan_banner", "burnt_stump"}

# ---------------------------------------------------------------- terrain
ASH = "837665 6b5f52 5b5e68 40424c 3a3440"            # grass, burned to ash: light to dark, as GRASS
BASALT = ramp("bcc5c8 8f9ca6 5b5e68", "5b5e68 40424c 3a3440")

def terrain(pack, peaks, tiles):
    """Adds a charred copy of every grass tile and of the peaks' rock. reck.json maps each tile to its charred copy."""
    path = tiles / "terrain.png"; im = Image.open(path).convert("RGBA")
    box = lambda g: (g % 16 * T, g // 16 * T, g % 16 * T + T, g // 16 * T + T)
    free = [g for g in range(im.height // T * 16) if im.crop(box(g)).getextrema()[3][1] == 0]
    charred = {}
    table = ramp(GRASS, ASH) | BASALT
    def place(tile):
        if not free: raise SystemExit("reck_art: the terrain sheet is full")
        g = free.pop(0); im.paste(tile, box(g)); return g
    ground = json.loads((tiles / "ground.json").read_text())
    want = [t["y"] // T * 16 + t["x"] // T for t in json.loads((pack / "atlas/terrain.json").read_text())["tiles"] if "grass" in t["corners"].values()]
    want += list(ground["rock"].values()) + list(ground["fill"])
    for g in want:
        if g in charred: continue
        tile = swap(im.crop(box(g)), table); q = tile.load()
        for k in range(3):                                  # a few embers still glowing in the ash
            x, y = (g * 7 + k * 11) % T, (g * 13 + k * 5) % T
            if q[x, y][3] and (g + k) % 3 == 0: q[x, y] = rgb("c8483a" if k else "e07b5f") + (255,)
        charred[g] = place(tile)
    im.save(path)
    (tiles / "reck.json").write_text(json.dumps(dict(charred=charred)))

# ---------------------------------------------------------------- characters
CLAN = ramp("6e5039 9a7352 a5705a 6b5f52 837665 b8aa8f 414968 5d668a", "5f2126 8e2f2a a5705a 40424c 5b5e68 8f9ca6 8e2f2a c8483a")
IMP = ramp("5fa58c 90c6aa 3f7a68 414968 2d3149 5d668a 3a3440 f0c9a2 a5705a", "c8483a e07b5f 8e2f2a 5f2126 3a3440 8e2f2a 40424c f0cf7c d8a84a")
HOUND = ramp("d8a84a e8dcc4 a8772f f0cf7c 9d9079 b8aa8f d2c4a8 9a7352 6e5039", "40424c c8483a 3a3440 5b5e68 8e2f2a e07b5f e07b5f 5b5e68 3a3440")
BULLGUARD = ramp("2d3149 414968 5d668a f0cf7c e4e6e0", "5f2126 8e2f2a c8483a d8a84a d8a84a")
BULL = ramp("90c6aa 5fa58c 3f7a68 7fe3cc dcfff2", "d8a84a a8772f 6e5039 e07b5f fff0b8")
MACAQUE = ramp("a8772f d8a84a 6e5039 f0cf7c 9a7352 8e2f2a c8483a e8dcc4", "6e5039 9a7352 3a3440 a5705a 6e5039 2d3149 414968 b8aa8f")
OX = ramp("2d3149 414968 5d668a f0cf7c e4e6e0", "3a3440 6e5039 9a7352 a8772f e8dcc4")
HORSE = ramp("2d3149 414968 5d668a f0cf7c e4e6e0", "40424c 5b5e68 8f9ca6 bcc5c8 e4e6e0")
WISP = ramp("3a3440 5fa58c 90c6aa 3f7a68 414968 2d3149 5d668a f0c9a2 a5705a c8483a 8e2f2a 5f2126", "414968 bcc5c8 e4e6e0 8f9ca6 5d668a 414968 8aaeb3 a9c4c6 6f97a0 7fe3cc 5fa58c 3f7a68")
BAILIFF = ramp("2d3149 414968 5d668a f0cf7c 6e5039 9a7352", "3a3440 40424c 5b5e68 c8483a 3a3440 40424c")
FERRY = ramp("6b5f52 6e5039 9d9079 9a7352 b8aa8f 414968 2d3149", "40424c 3a3440 5b5e68 40424c 8f9ca6 3a3440 24283c")
GHOST = ramp("3a3440 8f9ca6 bcc5c8 5b5e68 414968 2d3149 5d668a 40424c f0c9a2 a5705a c8483a 8e2f2a", "414968 a9c4c6 dcfff2 8aaeb3 5d668a 414968 6f97a0 5d668a bcc5c8 8f9ca6 5fa58c 3f7a68")
SOOT = ramp("9d9079 6b5f52 d2c4a8 b8aa8f", "6b5f52 40424c 9d9079 837665")
HEADMAN = ramp("bcc5c8 e4e6e0 8f9ca6", "d2c4a8 e8dcc4 9d9079")
JIAO = ramp("bcc5c8 e4e6e0 8f9ca6", "e07b5f f0cf7c c8483a")
TRADER = ramp("d8a84a f0cf7c a8772f", "c8483a e07b5f 8e2f2a")
SMITH = ramp("6e5039 40424c 5b5e68", "8e2f2a 3a3440 40424c")
HUNTER = ramp("5f2126 8e2f2a", "6e5039 9a7352")
REFUGEE = ramp("9d9079 d2c4a8 b8aa8f", "837665 b8aa8f 9d9079")

def characters(pack, peaks, out, index):
    def add(name, anim, im, cell, foot, frames):
        (out / name).mkdir(exist_ok=True); im.save(out / name / f"{anim}.png")
        index.setdefault(name, {})[anim] = dict(cell=cell, foot=foot, frames=frames)
    def derive(name, src, table, only=None):
        """A recolour of a sprite already built, every animation, with the same cells and feet."""
        for anim, a in index[src].items():
            if only and anim not in only: continue
            add(name, anim, swap(Image.open(out / src / f"{anim}.png"), table), a["cell"], list(a["foot"]), a["frames"])
    def from_table(name, folder, table, anims, colours):
        for anim, theirs in anims.items():
            a = table[theirs]; im = swap(Image.open(folder / f"{theirs}_sheet.png").convert("RGBA"), colours)
            assert im.size == (a["cell"][0] * a["frames"], a["cell"][1] * 8), (name, anim, im.size)
            add(name, anim, im, a["cell"][0], list(a["foot_px"]), a["frames"])
    pack_info = json.loads((pack / "enemies/characters.json").read_text())
    peaks_info = json.loads((peaks / "32x32/enemies/characters.json").read_text())
    fight = dict(idle="idle", walk="walk", attack="attack", hurt="hurt", death="death")
    from_table("bull_demon_king", peaks / "32x32/enemies/jade_golem", peaks_info["jade_golem"]["anims"], fight, BULL)
    from_table("judge_cui", pack / "enemies/boss", pack_info["boss"]["anims"],
               dict(idle="idle", walk="walk", attack_palm="attack_palm", attack_dash="attack_dash", attack_slam="attack_slam", hurt="hurt", death="death"), {})
    derive("clan_warrior", "bandit", CLAN)
    from_table("fire_imp", pack / "enemies/poison", pack_info["poison"]["anims"], fight, IMP)
    from_table("grave_wisp", pack / "enemies/poison", pack_info["poison"]["anims"], fight, WISP)
    derive("cinder_hound", "tiger", HOUND); derive("bull_guard", "town_guard", BULLGUARD)
    derive("six_eared_macaque", "stone_monkey", MACAQUE)
    derive("ox_head", "town_guard", OX); derive("horse_face", "town_guard", HORSE)
    # people who only talk
    for name, src, table in (("bailiff_hei", "town_guard", BAILIFF), ("ferryman", "fisher", FERRY), ("clerk_lu", "clerk", GHOST), ("wagoner_ruo", "farmer", SOOT),
                             ("headman_wu", "elder_man", HEADMAN), ("grandfather_jiao", "elder_man", JIAO), ("market_trader", "merchant", TRADER), ("smith_gang", "smith", SMITH),
                             ("clan_hunter", "hunter", HUNTER), ("refugee", "farmer", REFUGEE)):
        derive(name, src, table, only={"idle"})

# ---------------------------------------------------------------- props
EMBER = [rgb(c) for c in "f0cf7c e07b5f c8483a".split()]
LAVA = [rgb(c) for c in "e07b5f c8483a 8e2f2a".split()]
BASALT_R = [rgb(c) for c in "5b5e68 40424c 3a3440".split()]
ASH_R = [rgb(c) for c in "837665 6b5f52 3a3440".split()]

def banana_tree(seed):
    """A banana plant: a ringed trunk and a crown of long ragged leaves, the market's namesake."""
    p = Pen(30, 46); x0 = 15
    for y in range(20, 45): p.rect(x0 - 2 + (1 if y > 36 else 0), y, 4, 1, R["wood"][1] if y % 4 else R["wood"][2])
    p.rect(x0 - 2, 20, 1, 25, R["wood"][0])
    for k, (dx, dy, l) in enumerate(((-13, -6, 1), (12, -7, 1), (-10, 4, .8), (10, 3, .8), (-2, -14, .7), (5, -12, .9))):
        tip = (x0 + dx * l, 20 + dy * l + 6)
        mid = ((x0 + tip[0]) / 2, min(20, tip[1]) - 4)
        for t in range(12):
            u = t / 11; x = (1 - u) ** 2 * x0 + 2 * u * (1 - u) * mid[0] + u * u * tip[0]; y = (1 - u) ** 2 * 20 + 2 * u * (1 - u) * mid[1] + u * u * tip[1]
            w = 2.6 * math.sin(math.pi * min(.95, u + .05))
            p.blob(x, y, max(.8, w), max(.6, w * .6), R["green"] if (k + seed) % 3 else R["jade"])
        if (k + seed) % 2: p.hair((tip[0], tip[1]), (tip[0] - dx * .1, tip[1] + 2), R["gold"][2])     # a torn, browned edge
    if seed % 2:
        p.blob(x0 + 3, 24, 2, 3, R["gold"]); p.blob(x0 + 1, 25, 1.6, 2.6, R["gold"])               # a hand of fruit
    return p.done()

def charred_tree():
    p = Pen(24, 40)
    p.line((12, 39), (12, 14), R["wood"][2], 3); p.line((12, 22), (5, 10), R["wood"][2], 1.5); p.line((12, 18), (19, 8), R["wood"][2], 1.5)
    p.line((6, 11), (3, 6), INK, 1); p.line((18, 9), (21, 4), INK, 1); p.line((12, 15), (11, 6), INK, 1)
    for y in (24, 30, 35): p.dot(12 + (y % 3) - 1, y, EMBER[1])
    p.blob(12, 39, 6, 1.4, ASH_R)
    return p.done()

def burnt_stump():
    p = Pen(18, 16); p.blob(9, 10, 6, 5, [rgb("3a3440"), rgb("3a3440"), INK]); p.blob(9, 7, 5, 2.5, ASH_R); p.dot(8, 7, EMBER[1]); p.dot(11, 8, EMBER[2])
    return p.done()

def lava_rock(seed, w, h):
    p = Pen(w, h)
    p.blob(w / 2, h * .58, w * .44, h * .38, BASALT_R, True)
    if seed % 2 == 0: p.blob(w * .35, h * .48, w * .22, h * .25, BASALT_R)
    for k in range(3):                                     # glowing cracks
        x = w * (.3 + .2 * k); y = h * (.45 + .1 * ((seed + k) % 2))
        p.hair((x, y), (x + 2, y + 3), EMBER[1 if k else 0])
    return p.done()

def basalt_spire():
    p = Pen(20, 44)
    for i, (x, w, top) in enumerate(((5, 4, 10), (9, 4, 2), (13, 4, 14))):
        p.rect(x, top, w, 42 - top, BASALT_R[1]); p.rect(x, top, 1, 42 - top, BASALT_R[0]); p.rect(x, top, w, 1.5, BASALT_R[0])
    p.blob(10, 42, 9, 2, BASALT_R)
    return p.done()

def lava_pool():
    """A small pool of lava that never cools: two tiles wide, solid."""
    p = Pen(32, 20)
    p.blob(16, 11, 15, 8, BASALT_R, True); p.blob(16, 11, 12, 6, LAVA); p.blob(13, 9, 6, 2.5, EMBER)
    for x, y in ((20, 12), (10, 13), (17, 8)): p.dot(x, y, rgb("fff0b8"))
    return p.done()

def grave_mound(seed):
    p = Pen(22, 18)
    p.blob(11, 12, 10, 5, R["grey"] if seed % 2 else R["cream"], True)
    p.rect(9, 1, 4, 9, R["iron"][1]); p.rect(9, 1, 4, 1, R["iron"][0]); p.rect(9, 1, 1, 9, R["iron"][0])
    p.hair((10, 4), (12, 4), R["iron"][2]); p.hair((10, 6), (12, 6), R["iron"][2])
    return p.done()

def grave_open():
    """A grave dug open from below: a heap of soil and a dark hole, the marker knocked crooked."""
    p = Pen(24, 18)
    p.blob(12, 12, 11, 5, R["grey"], True); p.blob(12, 12, 6, 3, [rgb("3a3440"), rgb("24283c"), INK])
    p.line((4, 3), (7, 10), R["iron"][1], 2.5); p.blob(20, 9, 3, 2, R["cream"])
    return p.done()

def bone_hand():
    p = Pen(12, 10)
    for k in range(4): p.line((3 + k * 2, 8), (2.5 + k * 2.2, 2 + abs(k - 1.5)), R["cream"][0], .6)
    p.blob(6, 8, 4, 1.5, R["grey"])
    return p.done()

def banner(col, sign):
    p = Pen(16, 40); p.rect(3, 2, 1.5, 37, R["wood"][2]); p.rect(4.5, 4, 9, 18, col[1]); p.rect(4.5, 4, 9, 2, col[0]); p.rect(4.5, 20, 9, 2, col[2])
    if sign == "horns":
        p.line((6, 13), (8, 9), R["gold"][0], .8); p.line((12, 13), (10, 9), R["gold"][0], .8); p.blob(9, 14, 2, 2, R["gold"])
    else:
        for k in range(5): p.line((9, 17), (5.5 + k * 1.75, 9), R["cream"][0], .5)
    return p.done()

def siege_ladder_rack():
    p = Pen(32, 30)
    for x in (4, 12, 20):
        p.line((x, 28), (x + 8, 3), R["wood"][1], 1); p.line((x + 4, 28), (x + 12, 3), R["wood"][1], 1)
        for k in range(6): y = 26 - k * 4; p.line((x + (28 - y) * 8 / 25, y), (x + 4 + (28 - y) * 8 / 25, y), R["wood"][2], .6)
    return p.done()

def anvil():
    p = Pen(20, 16); p.rect(3, 3, 14, 4, R["iron"][1]); p.rect(3, 3, 14, 1, R["iron"][0]); p.rect(7, 7, 6, 4, R["iron"][2]); p.rect(5, 11, 10, 4, R["wood"][2])
    p.dot(10, 2.5, EMBER[0])
    return p.done()

def quench_trough():
    p = Pen(30, 14); p.rect(1, 3, 28, 10, R["wood"][2]); p.rect(2, 4, 26, 6, R["navy"][1]); p.rect(2, 4, 26, 1, R["blue"][0])
    for x in (8, 18, 24): p.blob(x, 2, 2, 1.4, R["white"])            # steam
    return p.done()

def spear_bundle():
    p = Pen(18, 34)
    for k in range(7):
        x = 3 + k * 2; p.line((x, 33), (x + (k - 3) * .5, 6), R["wood"][1], .6); p.line((x + (k - 3) * .5, 6), (x + (k - 3) * .5, 2), R["iron"][0], .6)
    p.rect(2, 22, 15, 2, R["red"][2])
    return p.done()

def judge_desk():
    p = Pen(44, 26); p.rect(1, 8, 42, 16, R["red"][2]); p.rect(1, 8, 42, 2, R["red"][1]); p.rect(3, 10, 38, 1, R["gold"][1])
    p.rect(5, 3, 14, 6, R["cream"][0]); p.rect(5, 3, 14, 1, R["cream"][1])        # the Register, open
    for y in (5, 7): p.hair((6, y), (17, y), INK)
    p.rect(26, 4, 2, 5, R["wood"][2]); p.rect(32, 5, 6, 3, R["iron"][2])            # a brush and an inkstone
    return p.done()

def register_stand():
    p = Pen(20, 30); p.rect(9, 12, 2, 16, R["wood"][2]); p.rect(3, 26, 14, 3, R["wood"][2])
    p.rect(2, 4, 16, 10, R["cream"][1]); p.rect(2, 4, 16, 2, R["cream"][0]); p.rect(9.5, 4, 1, 10, R["red"][2])
    for y in (8, 10, 12): p.hair((3, y), (8, y), INK); p.hair((11, y), (17, y), INK)
    return p.done()

def props(pack, peaks, out):
    P = lambda n: Image.open(out / f"{n}.png").convert("RGBA")
    made = {"banana_tree": banana_tree(0), "banana_tree_fruit": banana_tree(1), "charred_tree": charred_tree(), "burnt_stump": burnt_stump(),
            "lava_rock_a": lava_rock(0, 26, 20), "lava_rock_b": lava_rock(1, 18, 14), "basalt_spire": basalt_spire(), "lava_pool": lava_pool(),
            "grave_mound": grave_mound(0), "grave_mound_b": grave_mound(1), "grave_open": grave_open(), "bone_hand": bone_hand(),
            "bull_banner": banner(R["red"], "horns"), "fan_banner": banner(R["jade"], "fan"), "siege_ladder_rack": siege_ladder_rack(),
            "anvil": anvil(), "quench_trough": quench_trough(), "spear_bundle": spear_bundle(), "judge_desk": judge_desk(), "register_stand": register_stand()}
    char = ramp(GRASS, ASH) | ramp("9a7352 6e5039 d2c4a8 b8aa8f e8dcc4", "40424c 3a3440 6b5f52 5b5e68 837665")
    made["burnt_cart"] = swap(P("broken_cart"), char); made["ash_barrel"] = swap(P("barrel_broken"), char)
    made["shadow_lantern"] = swap(P("stone_lantern"), ramp("e07b5f c8483a f0cf7c d8a84a", "7fe3cc 5fa58c dcfff2 90c6aa"))
    for n, im in made.items(): im.save(out / f"{n}.png")

# ---------------------------------------------------------------- buildings
BURNT = ramp("e07b5f c8483a 8e2f2a 5f2126 9a7352 6e5039 a5705a d2c4a8 b8aa8f e8dcc4 9d9079 f0cf7c d8a84a a8772f 90c6aa 5fa58c 3f7a68 9bb07a 68834e 46603f 80995f 557046",
             "6b5f52 5b5e68 40424c 3a3440 40424c 3a3440 5b5e68 837665 6b5f52 9d9079 5b5e68 6b5f52 5b5e68 40424c 6b5f52 5b5e68 3a3440 6b5f52 40424c 3a3440 5b5e68 3a3440")

def burn(im, roof=.5):
    """A ruin: the roof fallen in, the walls broken to ragged stubs, everything blackened, charred beams still standing
    and embers in the timbers. roof: the share of the picture, from the top, that was roof and is gone.
    The base of the building is kept as it was, so the footprint and the collision stay the same."""
    w, h = im.size; src = im.load()
    out = Image.new("RGBA", (w, h)); px = out.load()
    CHAR = [rgb(c) for c in "1e1f2c 2a2a38 3a3440 40424c 4e4b52 5b5e68 6b5f52 837665".split()]
    top = [max((y for y in range(h) if src[x, y][3]), default=h) for x in range(w)]          # lowest opaque pixel per column
    base = max(top)
    # the broken line the ruin stops at: ragged, lower in the middle where the roof fell through
    cut, x, seg = [], 0, 0
    while x < w:                                               # wall sections of a few pixels each, broken at different heights
        span = 4 + (seg * 5) % 6; k = abs(x + span / 2 - w / 2) / (w / 2)
        y = int(h * (roof + .14 * (1 - k)) + (seg * 7) % 9 - 4)
        for i in range(span): cut.append(y + (1 if i in (0, span - 1) else 0))
        x += span; seg += 1
    cut = cut[:w]
    beams = {int(w * f) for f in (.22, .48, .76)}            # posts left standing above the line
    for x in range(w):
        for y in range(h):
            r, g, b, a = src[x, y]
            if not a: continue
            post = any(abs(x - bx) <= 1 for bx in beams) and y >= h * (roof - .2) + (x % 5)
            if y < cut[x] and not post: continue
            lum = (r * 3 + g * 6 + b) / 10 / 255
            c = CHAR[min(len(CHAR) - 1, int(lum * len(CHAR) * .8))]
            if (r, g, b) == INK: c = CHAR[0]
            if y < cut[x] + 2 and not post: c = CHAR[0]       # a charred edge along the break
            px[x, y] = c + (255,)
    for k in range(40):                                        # embers, mostly along the break
        x = (k * 37 + 5) % w; y = cut[x] + (k * 13) % max(1, (base - cut[x]) // 2)
        if 0 <= y < h and px[x, y][3]: px[x, y] = EMBER[k % 3] + (255,)
    for k in range(10):                                        # soot streaks running down the walls
        x = (k * 53 + 11) % w
        for y in range(cut[x], min(h, cut[x] + 6 + k % 5)):
            if px[x, y][3]: px[x, y] = CHAR[0] + (255,)
    return out

def buildings(peaks, out):
    B = lambda n: Image.open(out / f"{n}.png").convert("RGBA")
    wood = ramp("5b5e68 40424c 90c6aa 5fa58c", "6b5f52 3a3440 9bb07a 68834e")                       # the mountain's own timber and moss
    fan = ramp("3f7a68 5fa58c 90c6aa 8aaeb3 6f97a0 58818c 456b78 e4e6e0 bcc5c8 bcd0c8", "5f2126 8e2f2a c8483a 9d9079 6b5f52 5b5e68 40424c d2c4a8 b8aa8f b8aa8f")
    ash = ramp("3f7a68 456b78 8aaeb3 6f97a0 5fa58c bcd0c8 e4e6e0", "3a3440 40424c 8f9ca6 5b5e68 c8483a bcc5c8 e07b5f")
    dark = ramp("e8dcc4 d2c4a8 b8aa8f 9d9079 837665 e4e6e0 bcc5c8 8f9ca6", "5d668a 414968 2d3149 24283c 24283c 8aaeb3 6f97a0 456b78")
    for dst, im in (("great_hall", swap(B("sect_hall"), wood)), ("fan_palace", swap(B("palace_hall"), fan)), ("furnace_hall", swap(B("palace_forge"), ash)),
                    ("shadow_gate", swap(B("bone_gate"), dark)), ("burnt_house_a", burn(B("house_a"))), ("burnt_house_b", burn(B("house_b"))),
                    ("burnt_treehouse", burn(B("monkey_treehouse"), .3)),
                    *((f"burnt_{n}", burn(B(n))) for n in ("inn", "teahouse", "shop_pottery", "river_granary")),
                    ("market_awning", swap(B("bandit_tent"), ramp("c8483a 8e2f2a 5f2126 e07b5f", "9bb07a 68834e 46603f d8a84a")))):
        im.save(out / f"{dst}.png")
    # the refugees' tents come and go with the column, so they are props: nothing solid is left behind when they are gone
    swap(B("bandit_tent"), ramp("c8483a 8e2f2a 5f2126 e07b5f", "b8aa8f 9d9079 837665 d2c4a8")).save(out.parent / "props/refugee_tent.png")

def build(pack, peaks, out, index):
    characters(pack, peaks, out / "sprites", index); terrain(pack, peaks, out / "tiles")
    props(pack, peaks, out / "props"); buildings(peaks, out / "buildings")

if __name__ == "__main__":       # adds this art to an assets folder that already exists
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "assets"; idx = json.loads((root / "sprites/index.json").read_text())
    if (root / "tiles/reck.json").exists(): sys.exit("this art is already there; run tools/make_sprites.py to build everything again")
    build(Path(sys.argv[1]) / "PNG/32x32", Path(sys.argv[2]) / "PNG", root, idx); (root / "sprites/index.json").write_text(json.dumps(idx, indent=1))
