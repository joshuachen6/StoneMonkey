#!/usr/bin/env python3
"""Lays out the maps and writes them as Tiled files (maps/*.tmj). Needs Pillow.

    python3 tools/make_maps.py <path to the unpacked "Jianghu" folder> [preview folder]

Run tools/make_sprites.py first: the sea's props and tiles are made there.

The .tmj files open in Tiled and can be edited there. Running this again overwrites those edits.
"""
import json, math, random, sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw
import sea_art

ROOT = Path(__file__).resolve().parent.parent
PACK = Path(sys.argv[1]) / "PNG" / "16x16"
PREVIEW = Path(sys.argv[2]) if len(sys.argv) > 2 else None
T = 16

# ---------------------------------------------------------------- terrain tiles
atlas = json.loads((PACK / "atlas/terrain.json").read_text())
WANG, FILL = {}, {}
for t in atlas["tiles"]:
    gid = t["y"] // T * 16 + t["x"] // T
    c = tuple(t["corners"][k] for k in ("NW", "NE", "SW", "SE"))
    if t["set"] == "fill_mud": continue
    elif t["set"].startswith("fill_"): FILL.setdefault(c[0], []).append((gid, t["probability"], t["name"]))
    else: WANG.setdefault(c, gid)
PARENT = dict(mud="sand", river="shallow", shallow="sand", sand="grass", slab="dirt", dirt="grass", leaves="soil", soil="grass", canal="slab")
RANK = dict(mud=5.5, leaves=1, soil=2, slab=3, dirt=4, canal=5, sand=6, shallow=7, river=8)   # lower gives way first

def ancestors(k):
    out = []
    while k in PARENT: k = PARENT[k]; out.append(k)
    return out

def noise(seed):
    def h(x, y): return random.Random(f"{seed},{x},{y}").random()
    cache = {}
    def g(x, y):
        if (x, y) not in cache: cache[x, y] = h(x, y)
        return cache[x, y]
    def f(x, y, scale=6):
        x, y = x / scale, y / scale
        i, j = math.floor(x), math.floor(y); u, v = x - i, y - j
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        return ((g(i, j) * (1 - u) + g(i + 1, j) * u) * (1 - v) + (g(i, j + 1) * (1 - u) + g(i + 1, j + 1) * u) * v) * 2 - 1
    return f

def seg(px, py, pts):
    best = 1e9
    for (ax, ay), (bx, by) in zip(pts, pts[1:]):
        dx, dy = bx - ax, by - ay
        k = max(0, min(1, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy + 1e-9)))
        best = min(best, math.hypot(px - ax - k * dx, py - ay - k * dy))
    return best

SOLID_PROPS = {"bamboo_dense", "bamboo", "bamboo_sparse", "pine_tree", "willow_tree", "plum_tree", "rock_large", "rock_medium", "mossy_boulder",
               "well", "market_stall", "noodle_stall", "stone_lantern", "pole_lantern", "bronze_ding", "dragon_stele", "lion_statue_l", "lion_statue_r",
               "tea_table", "hand_cart", "barrel", "jar_large", "fallen_log", "rice_sacks", "drying_rack", "weapon_rack", "bell_frame", "lotus_basin",
               "coral_tree_red", "coral_tree_white", "coral_red_a", "coral_red_b", "coral_white_a", "coral_white_b", "coral_gold", "reef_boulder_a", "reef_boulder_b",
               "reef_spire_small", "reef_spire_medium", "reef_spire_tall", "cave_boulder_a", "cave_boulder_b", "cave_boulder_mossy", "cave_spire_small", "cave_spire_medium", "cave_spire_tall",
               "wreck_a", "wreck_b", "wreck_c", "flagship_mast", "flagship_mast_dark", "green_lantern", "green_lantern_dark", "anchor", "pearl_crate", "empty_crate", "pearl_lamp", "deck_rail",
               "straw_dummy", "war_drum", "sect_banner_red", "sect_banner_indigo", "baskets", "bonsai_pine", "writing_desk", "spear_rack"}
FLAT = {"pier_straight_h", "pier_straight", "pier_end", "pier_end_h", "lily_pads", "stone_bridge", "stone_bridge_long", "stone_bridge_ns", "sampan"}
TREES = {"coral_tree_red", "coral_tree_white", "coral_red_a", "coral_red_b", "coral_white_a", "coral_white_b", "coral_gold", "green_lantern", "green_lantern_dark", "pearl_lamp", "flagship_mast", "flagship_mast_dark",
         "reef_spire_small", "reef_spire_medium", "reef_spire_tall", "cave_spire_small", "cave_spire_medium", "cave_spire_tall", "bamboo_dense", "bamboo", "bamboo_sparse", "pine_tree", "willow_tree", "plum_tree"}
IMG = {k: {p.stem: Image.open(p).convert("RGBA") for p in sorted((ROOT / "assets" / k).glob("*.png"))} for k in ("props", "buildings")}
FOOT = {k: v["footprint_tiles"] for k, v in json.loads((PACK / "buildings/buildings.json").read_text()).items()} | sea_art.FOOTPRINT
WALLS = [w["name"] for w in json.loads((PACK / "atlas/walls.json").read_text())["pieces"]]
(ROOT / "assets/tiles/walls.json").write_text(json.dumps(WALLS))

SEA, PLANK, HULL, HOLD = 448, 896, 902, 903     # terrain.png: the day tiles, the same tiles in sea colours, ship planks
class Map:
    def __init__(s, name, w, h, base, kind, music, ambient=1.0, seed=1, sea=False):
        s.sea, s.detail = sea, {}
        s.name, s.w, s.h, s.kind, s.music, s.ambient = name, w, h, kind, music, ambient
        s.v = {(x, y): base for x in range(w + 1) for y in range(h + 1)}
        s.f = None; s.flood_if = None
        s.block = set(); s.keep = set(); s.bridge = set()
        s.props, s.objects, s.walls = [], [], {}
        s.rng, s.n = random.Random(name + str(seed)), noise(name + str(seed))

    # -- terrain is painted on tile corners
    def paint(s, terrain, test, layer=None, over=None):
        v = layer if layer is not None else s.v
        for (x, y), old in v.items():
            if (over is None or old in over) and test(x, y): v[x, y] = terrain
    def road(s, terrain, pts, width, layer=None, wobble=.5):
        s.paint(terrain, lambda x, y: seg(x, y, pts) < width + wobble * s.n(x, y, 4), layer)
        s.reserve(lambda x, y: seg(x + .5, y + .5, pts) < width + .8)
    def reserve(s, test):
        s.keep |= {(x, y) for x in range(s.w) for y in range(s.h) if test(x, y)}
    def fix(s, v):
        """Inserts buffer terrains until every tile has a drawable set of corners.

        The transitions we use form a tree with grass at the root. Every repair moves a corner one step
        towards grass, so this always finishes."""
        while True:
            bad = 0
            for y in range(s.h):
                for x in range(s.w):
                    cs = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
                    kinds = {v[c] for c in cs}
                    if len(kinds) == 1 or len(kinds) == 2 and any(PARENT.get(a) == b for a in kinds for b in kinds): continue
                    bad += 1
                    deepest = max(kinds, key=lambda k: len(ancestors(k)))
                    if kinds <= {deepest, *ancestors(deepest)}: low = deepest          # all on one branch: the far end gives way
                    else: low = min((k for k in kinds if k in PARENT), key=RANK.get)
                    for c in cs:
                        if v[c] == low: v[c] = PARENT[low]
            if not bad: return
    def tile(s, v, x, y): return s.day_tile(v, x, y) + (SEA if s.sea else 0)
    def day_tile(s, v, x, y):
        c = tuple("soil" if v[k] == "mud" else v[k] for k in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)))   # riverbed mud is soil that borders sand
        if len(set(c)) > 1: return WANG[c]
        r = random.Random(f"{x},{y},{s.name}")
        names = {n: g for g, _, n in FILL[c[0]]}
        if "macro_0_0" in names: return names[f"macro_{x % 3}_{y % 3}"]
        return r.choices([g for g, _, _ in FILL[c[0]]], [p for _, p, _ in FILL[c[0]]])[0]

    # -- things
    def prop(s, name, x, y, kind="prop", cond=None, solid=None, overhead=False):
        """x, y in tiles: the bottom centre of the image."""
        s.props.append(dict(kind=kind, name=name, x=x, y=y, cond=cond, overhead=overhead, flat=name in FLAT))
        if kind == "building":
            fw, fd = FOOT[name]
            fd += 1
            x0 = round(x - fw / 2)
            cells = {(x0 + i, math.ceil(y) - 1 - j) for i in range(fw) for j in range(fd)}
            s.block |= cells; s.keep |= {(a + i, b + j) for a, b in cells for i in (-1, 0, 1) for j in (-1, 0, 1, 2)}
        elif name in SOLID_PROPS if solid is None else solid:
            w = 1 if name in TREES else max(1, round(IMG["props"][name].width / T))
            x0 = math.floor(x - w / 2 + .01)
            s.block |= {(x0 + i, math.ceil(y) - 1) for i in range(w)}
        s.keep.add((math.floor(x), math.ceil(y) - 1))
    def wall(s, x, y): s.walls[x, y] = 1; s.block.add((x, y)); s.keep.add((x, y))
    def obj(s, type_, id_, x, y, w=1, h=1, **p):
        """x, y, w, h in tiles."""
        s.objects.append(dict(type=type_, id=id_, x=x, y=y, w=w, h=h, p=p))
        if s.sea and type_ in ("location", "area", "shade"): return       # only a name or a trigger: the ground stays free
        s.keep |= {(math.floor(x) + i, math.floor(y) + j) for i in range(-1, math.ceil(w) + 1) for j in range(-1, math.ceil(h) + 1)}
        if p.get("solid"): s.keep |= {(math.floor(x) + i, math.floor(y) + j) for i in range(math.ceil(w)) for j in range(math.ceil(h))}
    def enemy(s, id_, kind, x, y, **p): s.obj("enemy", id_, x, y, enemy=kind, **p)
    def scatter(s, names, chance, where, solid=None, spacing=1.6):
        placed = []
        for y in range(1, s.h):
            for x in range(s.w):
                if (x, y) in s.keep or (x, y) in s.block or not where(x, y) or s.rng.random() > chance: continue
                if any(abs(x - a) < spacing and abs(y - b) < spacing for a, b in placed[-60:]): continue
                placed.append((x, y))
                s.prop(s.rng.choice(names), x + .5, y + 1, solid=solid)
    def thicket(s, names, where):
        """A dense mass nobody can walk through."""
        cells = [(x, y) for y in range(s.h) for x in range(s.w) if where(x, y) and (x, y) not in s.keep]
        for x, y in cells:
            s.block.add((x, y))
            if (x + y * 2) % 3 == 0 or s.rng.random() < .3:
                s.props.append(dict(kind="prop", name=s.rng.choice(names), x=x + .5 + s.rng.uniform(-.2, .2), y=y + 1, cond=None, overhead=False, flat=False))
        s.keep |= set(cells)

    # -- finishing
    def grids(s):
        def water(v, x, y): return sum(v[c] in ("river", "canal") for c in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))) >= 2
        base = [[1 if (x, y) in s.block else 0 if (x, y) in s.bridge else 2 if water(s.v, x, y) else 0 for x in range(s.w)] for y in range(s.h)]
        flood = None
        if s.f: flood = [[2 if water(s.f, x, y) and (x, y) not in s.bridge and base[y][x] == 0 else 0 for x in range(s.w)] for y in range(s.h)]
        return base, flood
    def reach(s, start, flooded=False, closed=()):
        base, flood = s.grids()
        solid = {(int(o["x"]) + i, int(o["y"]) + j) for o in s.objects if o["p"].get("solid") for i in range(math.ceil(o["w"])) for j in range(math.ceil(o["h"]))}
        ok = lambda x, y: 0 <= x < s.w and 0 <= y < s.h and base[y][x] == 0 and not (flooded and flood[y][x]) and (x, y) not in solid and (x, y) not in closed
        assert ok(*start), (s.name, "start is blocked", start)
        seen, q = {start}, deque([start])
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
                if n not in seen and ok(*n): seen.add(n); q.append(n)
        return seen
    def check(s, start, ignore=(), flooded=False):
        seen = s.reach(start, flooded)
        for o in s.objects:
            if o["id"] in ignore or o["type"] in ("location", "area", "barrier"): continue
            cells = {(int(o["x"]) + i, int(o["y"]) + j) for i in range(-1, math.ceil(o["w"]) + 1) for j in range(-1, math.ceil(o["h"]) + 1)}
            if o["type"] == "enemy": cells = {(int(o["x"]), int(o["y"]))}
            if not cells & seen: raise SystemExit(f"{s.name}: {o['id']} cannot be reached{' after the flood' if flooded else ''}")

    def save(s):
        base, flood = s.grids()
        cols = 16
        def prop_list(d): return [dict(name=k, type="bool" if isinstance(v, bool) else "int" if isinstance(v, int) else "float" if isinstance(v, float) else "string",
                                       value=json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in d.items()]
        G_COLL, G_WALL, G_PROP = 929, 932, 932 + len(WALLS)
        G_BUILD = G_PROP + len(IMG["props"])
        def collection(name, first, folder, imgs):
            return dict(firstgid=first, name=name, tilewidth=max(i.width for i in imgs.values()), tileheight=max(i.height for i in imgs.values()),
                        tilecount=len(imgs), columns=0, margin=0, spacing=0, objectalignment="bottomleft",
                        tiles=[dict(id=k, image=f"../assets/{folder}/{n}.png", imagewidth=i.width, imageheight=i.height) for k, (n, i) in enumerate(imgs.items())])
        def sheet(name, first, image, iw, ih, tw, th): return dict(firstgid=first, name=name, image=image, imagewidth=iw, imageheight=ih, tilewidth=tw, tileheight=th,
                                                                  tilecount=(iw // tw) * (ih // th), columns=iw // tw, margin=0, spacing=0)
        tilesets = [sheet("terrain", 1, "../assets/tiles/terrain.png", 256, 928, T, T), sheet("collision", G_COLL, "collision.png", 48, 16, T, T),
                    sheet("walls", G_WALL, "../assets/tiles/walls.png", len(WALLS) * 16, 42, 16, 42),
                    collection("props", G_PROP, "props", IMG["props"]), collection("buildings", G_BUILD, "buildings", IMG["buildings"])]
        layers, oid = [], 1
        def tiles(name, data, visible=True, **p):
            layers.append(dict(id=len(layers) + 1, name=name, type="tilelayer", width=s.w, height=s.h, x=0, y=0, opacity=1, visible=visible, data=data, properties=prop_list(p)))
        ground = [s.tile(s.v, x, y) + 1 for y in range(s.h) for x in range(s.w)]
        tiles("ground", ground)
        tiles("detail", [s.detail.get((x, y), -1) + 1 for y in range(s.h) for x in range(s.w)])
        if s.f:
            same = lambda x, y: all(s.v[x + i, y + j] == s.f[x + i, y + j] for i in (0, 1) for j in (0, 1))
            tiles("flood", [0 if same(x, y) else s.tile(s.f, x, y) + 1 for y in range(s.h) for x in range(s.w)], **{"if": s.flood_if})
        def group(name): layers.append(dict(id=len(layers) + 1, name=name, type="objectgroup", x=0, y=0, opacity=1, visible=True, draworder="topdown", objects=[])); return layers[-1]["objects"]
        sets = {k: list(v) for k, v in IMG.items()}
        def put(into, p):
            nonlocal oid
            if p["kind"] == "wall": gid, w, h = G_WALL + WALLS.index(p["name"]), 16, 42
            else:
                k = p["kind"] + "s"; im = IMG[k][p["name"]]
                gid, w, h = (G_PROP if k == "props" else G_BUILD) + sets[k].index(p["name"]), im.width, im.height
            d = {}
            if p["flat"]: d["flat"] = True
            if p["cond"]: d["if"] = p["cond"]
            into.append(dict(id=oid, gid=gid, name=p["name"], type=p["kind"], x=round(p["x"] * T - w / 2), y=round(p["y"] * T), width=w, height=h, rotation=0, visible=True, properties=prop_list(d)))
            oid += 1
        scenery, above = group("scenery"), group("overhead")
        for (x, y) in s.walls:
            letters = "".join(c for c, d in (("N", (0, -1)), ("E", (1, 0)), ("S", (0, 1)), ("W", (-1, 0))) if (x + d[0], y + d[1]) in s.walls)
            name = f"wall_{letters}" if letters else "wall_post"
            if name == "wall_EW" and random.Random(f"{x}{y}").random() < .25: name = "wall_EW_s1"
            put(scenery, dict(kind="wall", name=name, x=x + .5, y=y + 1, flat=False, cond=None))
        for p in sorted(s.props, key=lambda p: p["y"]): put(above if p["overhead"] else scenery, p)
        tiles("collision", [G_COLL + c for r in base for c in r], visible=False)
        if flood: tiles("flood_collision", [G_COLL + c for r in flood for c in r], visible=False)
        where = dict(enemy="spawns", npc="npcs", exit="exits", entry="exits")
        for g in ("spawns", "npcs", "triggers", "exits"):
            out = group(g)
            for o in s.objects:
                if where.get(o["type"], "triggers") != g: continue
                out.append(dict(id=oid, name=o["id"], type=o["type"], x=o["x"] * T, y=o["y"] * T, width=o["w"] * T, height=o["h"] * T, rotation=0, visible=True, properties=prop_list(o["p"])))
                oid += 1
        doc = dict(type="map", version="1.10", tiledversion="1.11.2", orientation="orthogonal", renderorder="right-down", infinite=False, compressionlevel=-1,
                   width=s.w, height=s.h, tilewidth=T, tileheight=T, nextlayerid=len(layers) + 1, nextobjectid=oid, layers=layers, tilesets=tilesets,
                   properties=prop_list(dict(name=f"map.{s.name}", kind=s.kind, music=s.music, ambient=float(s.ambient), **({"sea": True} if s.sea else {}))))
        (ROOT / "maps" / f"{s.name}.tmj").write_text(json.dumps(doc, separators=(",", ":")))
        if PREVIEW: s.preview(base, flood)
        print(f"{s.name}: {s.w}x{s.h}, {len(s.props)} props, {sum(o['type'] == 'enemy' for o in s.objects)} enemies")

    def preview(s, base, flood):
        sheet = Image.open(ROOT / "assets/tiles/terrain.png").convert("RGBA")
        for suffix, v in (("", s.v), ("_flood", s.f)):
            if v is None: continue
            im = Image.new("RGBA", (s.w * T, s.h * T))
            for y in range(s.h):
                for x in range(s.w):
                    g = s.detail.get((x, y), s.tile(v, x, y)); im.paste(sheet.crop((g % 16 * T, g // 16 * T, g % 16 * T + T, g // 16 * T + T)), (x * T, y * T))
            fresh = {"==": lambda v: v == 0, "!=": lambda v: v != 0, "<": lambda v: v > 0}
            shown = lambda p: not s.sea or all("flag" not in c or fresh.get(c.get("op"), lambda v: v <= 0)(c.get("value", 1)) for c in p["cond"] or [])      # the sea as the player first sees it
            for p in sorted(filter(shown, s.props), key=lambda p: (not p["flat"], p["y"])):
                i = IMG[p["kind"] + "s"][p["name"]]; im.alpha_composite(i, (max(0, round(p["x"] * T - i.width / 2)), max(0, round(p["y"] * T - i.height))))
            d = ImageDraw.Draw(im, "RGBA")
            for y in range(s.h):
                for x in range(s.w):
                    if base[y][x] == 1 and "--solid" in sys.argv: d.rectangle((x * T, y * T, x * T + 15, y * T + 15), fill=(255, 0, 0, 50))
            for o in s.objects:
                if o["p"].get("prop"): i = IMG["props"][o["p"]["prop"]]; im.alpha_composite(i, (max(0, round((o["x"] + o["w"] / 2) * T - i.width / 2)), max(0, round((o["y"] + o["h"]) * T - i.height))))
                if o["type"] == "current": im.alpha_composite(Image.new("RGBA", (int(o["w"] * T), int(o["h"] * T)), (220, 245, 255, 50)), (int(o["x"] * T), int(o["y"] * T)))
                d.rectangle((o["x"] * T, o["y"] * T, (o["x"] + o["w"]) * T, (o["y"] + o["h"]) * T), outline=(255, 0, 255) if o["type"] == "enemy" else (255, 255, 0))
            im.convert("RGB").save(PREVIEW / f"{s.name}{suffix}.png")

# ---------------------------------------------------------------- conditions used by several objects
OUTCOME = "river.catfish.outcome"
DAMMED = [{"flag": OUTCOME, "op": "==", "value": 0}]
FREED = [{"flag": OUTCOME}]
def outcome(n): return [{"flag": OUTCOME, "op": "==", "value": n}]
def stage(x): return [{"stage": ["stolen_river", x]}]
SAFE = [{"stage": ["stolen_river", "mountain_safe"], "op": ">="}]
BEFORE_SAFE = [{"stage": ["stolen_river", "mountain_safe"], "op": "<"}]
FOREST = ["pine_tree", "pine_tree", "willow_tree", "bamboo_dense"]
LITTER = ["shrub_round", "shrub_wide", "mushrooms", "rock_small"]

# ---------------------------------------------------------------- Flower Fruit Mountain
def mountain():
    m = Map("flower_fruit_mountain", 64, 48, "grass", "region", "mountain")
    n = m.n
    edge = lambda x, y: min(x - 3, 60 - x, y - 7, (42 - y) + (5 if 28 < x < 36 else 0)) + 3 * n(x, y, 7)
    m.paint("soil", lambda x, y: edge(x, y) < 1)
    m.paint("sand", lambda x, y: math.hypot((x - 32) / 1.5, y - 12) < 4.4 + .6 * n(x, y, 4))
    stream = [(35, 13), (42, 18), (45, 26), (54, 31), (66, 33)]
    m.road("sand", stream, 2.1)
    m.road("dirt", [(32, 48), (32, 38), (30, 30), (32, 22), (32, 17)], 1.5)
    m.road("dirt", [(30, 30), (22, 27), (18, 22)], 1.1)
    m.paint("mud", lambda x, y: seg(x, y, stream) < 1.5 + .3 * n(x, y, 4) and m.v[x, y] == "sand" and x < 63)
    m.fix(m.v)
    m.f = dict(m.v); m.flood_if = FREED
    m.paint("shallow", lambda x, y: math.hypot((x - 32) / 1.5, y - 12) < 3.3 or seg(x, y, stream) < 1.4 and m.v[x, y] in ("sand", "mud"), m.f)
    m.paint("river", lambda x, y: math.hypot((x - 32) / 1.5, y - 11.4) < 2.0, m.f)
    m.fix(m.f)
    m.reserve(lambda x, y: math.hypot((x + .5 - 32) / 1.5, y - 12) < 5 or math.hypot(x - 32, y - 27) < 4)
    # a shallow way through the pool to the cave behind the falls
    m.paint("shallow", lambda x, y: abs(x - 32) <= 2 and y >= 9 and m.f[x, y] == "river", m.f)
    m.obj("exit", "to_cave", 31, 9, 2, .9, target="water_curtain_cave", entry="behind_falls", **{"if": FREED}); m.obj("entry", "from_cave", 32, 11.5, dir=0)
    # the falls: rock while dammed, water afterwards
    for x in (29.3, 34.7): m.prop("mossy_boulder", x, 9); m.prop("rock_large", x + (-1.6 if x < 32 else 1.6), 9.6)
    m.prop("mossy_boulder", 32, 8.6, cond=DAMMED); m.prop("rock_large", 31.2, 7.8, cond=DAMMED); m.prop("rock_medium", 33, 7.7, cond=DAMMED)
    m.prop("waterfall_0", 32, 10, cond=FREED)
    m.block |= {(x, y) for x in range(27, 37) for y in range(6, 9)}; m.keep |= m.block
    m.prop("lily_pads", 28.6, 14.6, cond=FREED); m.prop("reeds", 27, 13.2); m.prop("reeds", 37.6, 13)
    m.prop("mossy_boulder", 32.4, 24.6)
    m.obj("sign", "stone_egg", 31.5, 24, 2, 1, dialogue="stone_egg")
    m.obj("entry", "start", 32, 27, dir=0)
    m.obj("npc", "old_ape", 36, 16, sprite="old_monkey", dialogue="old_ape", dir=7)
    m.obj("npc", "scout_monkey", 38, 26, sprite="tribe_monkey", dialogue="scout_monkey", dir=6)
    m.obj("npc", "young_monkey", 29, 17, sprite="tribe_monkey", dialogue="young_monkey", dir=4, **{"if": BEFORE_SAFE})
    m.obj("npc", "whisker_guard", 34, 35, sprite="catfish", dialogue="catfish_ally", dir=0, **{"if": outcome(2) + [{"stage": ["stolen_river", "river_freed"], "op": "!="}] + BEFORE_SAFE})
    m.obj("shrine", "mountain_shrine", 26, 19, prop="bronze_ding")
    m.block |= {(25, 19), (26, 19)}
    m.obj("location", "falls", 24, 10, 16, 12, text="location.falls")
    # hut village and peach grove
    m.prop("bamboo_hut", 17, 20, "building"); m.prop("bamboo_hut", 12, 25, "building"); m.prop("straw_dummy", 22.5, 25); m.prop("straw_dummy", 24.5, 26)
    m.prop("baskets", 15, 22); m.prop("jar_large", 19.5, 21); m.prop("bench", 20, 24, solid=False)
    m.obj("chest", "hut_chest", 9, 27, effects=[{"item": ["peach", 2]}, {"pearls": 15}])
    for x, y in ((50, 22), (54, 20), (57, 24), (52, 26), (48, 37), (52, 39), (56, 36), (45, 33), (15, 35), (11, 38), (18, 39)): m.prop("plum_tree", x + .5, y)
    m.enemy("grove_tiger", "tiger", 50, 35)
    m.enemy("west_tiger", "tiger", 15, 37)
    m.obj("chest", "grove_chest", 57, 39, effects=[{"item": ["peach", 1]}, {"pearls": 25}])
    m.obj("sign", "south_path_sign", 34, 38, prop="shop_sign_tall", dialogue="south_path_sign")
    m.obj("exit", "to_scroll", 28, 46.9, 9, 1.1, target="scroll", entry="flower_fruit_mountain")
    m.obj("entry", "from_scroll", 32, 43, dir=4)
    m.obj("area", "raid_begins", 24, 30, 18, 14, effects=[{"stage": ["stolen_river", "raid"]}, {"message": "message.raid_begins"}], **{"if": stage("river_freed")})
    raid = lambda i, k, x, y, c=[]: m.enemy(f"raid_{i}", k, x, y, group="mountain_raid", once=True, **{"if": stage("raid") + c})
    raid(1, "tiger", 31, 33); raid(2, "tiger", 26, 29); raid(3, "river_archer", 36, 30)
    raid(4, "tiger", 22, 30, outcome(1)); raid(5, "river_archer", 25, 24, outcome(1)); raid(6, "shield_guard", 33, 22, outcome(1)); raid(7, "eel_captain", 30, 20, outcome(1))
    raid(8, "catfish_deceived", 31, 21, outcome(3)); raid(9, "river_archer", 25, 23, outcome(3))
    # trees all around, with a way out in the south
    m.reserve(lambda x, y: y > 40 and 28 <= x <= 36)
    m.thicket(FOREST, lambda x, y: edge(x + .5, y + .5) < .2)
    m.scatter(["pine_tree", "plum_tree", "bamboo_dense"], .05, lambda x, y: edge(x, y) > 2, spacing=3)
    m.scatter(LITTER, .05, lambda x, y: True, solid=False)
    for fl in (False, True): m.check((32, 27), flooded=fl)
    m.save()

# ---------------------------------------------------------------- Stone Ferry
def ferry():
    m = Map("stone_ferry", 112, 96, "grass", "region", "river")
    n = m.n
    lake = lambda x, y: math.hypot((x - 56) / 2.2, y - 9) - 10 - .8 * n(x, y, 5)
    bed = [(73, 13), (74, 26), (72, 38), (64, 48), (58, 58), (57, 70), (60, 82), (58, 98)]
    bamboo = lambda x, y: 37 - x + 4 * n(x, y, 9)
    woods = lambda x, y: x - 80 + 4 * n(x + 50, y, 9)
    m.paint("soil", lambda x, y: bamboo(x, y) > 0 or woods(x, y) > 0)
    m.paint("leaves", lambda x, y: woods(x, y) > 3 and n(x, y, 8) > -.25 and y > 24)
    m.paint("leaves", lambda x, y: bamboo(x, y) > 5 and n(x, y, 7) > .35)
    # the dam ground
    arena = lambda x, y: 44 <= x <= 68 and 20 <= y <= 38
    m.paint("soil", lambda x, y: 43 < x < 70 and 20 < y < 39)
    # town paving and roads
    m.paint("slab", lambda x, y: 37 <= x <= 52 and 62 <= y <= 74 or 63 <= x <= 79 and 63 <= y <= 74)
    roads = [([(46, 97), (46, 74)], 1.7), ([(47, 62), (48, 52), (55, 44), (56, 38)], 1.6), ([(48, 53), (36, 50), (24, 50), (16, 46)], 1.3),
             ([(52, 68), (64, 68)], 1.4), ([(78, 69), (86, 64), (89, 50), (97, 41), (98, 37)], 1.5), ([(89, 50), (87, 34), (84, 18)], 1.3), ([(50, 50), (64, 47), (76, 50), (89, 50)], 1.3)]
    for pts, w in roads: m.road("dirt", pts, w)
    m.paint("sand", lambda x, y: lake(x, y) < 2)
    m.road("sand", bed, 3.2, wobble=.8)
    pond = lambda x, y: math.hypot(x - 22, (y - 10) * 1.2)
    m.paint("sand", lambda x, y: pond(x, y) < 8.6)
    m.paint("shallow", lambda x, y: lake(x, y) < 1 or pond(x, y) < 7.4)
    m.paint("river", lambda x, y: lake(x, y) < 0 or 3.4 < pond(x, y) < 6.6)
    m.paint("sand", lambda x, y: pond(x, y) < 2.3)
    m.paint("mud", lambda x, y: seg(x, y, bed) < 2 + .6 * n(x, y, 4) and lake(x, y) > 3 and m.v[x, y] == "sand")
    m.fix(m.v)
    m.f = dict(m.v); m.flood_if = FREED
    m.paint("shallow", lambda x, y: seg(x, y, bed) < 2.6 and m.v[x, y] in ("sand", "mud"), m.f)
    m.paint("river", lambda x, y: seg(x, y, bed) < 1.6 and m.v[x, y] in ("sand", "mud", "shallow"), m.f)
    m.fix(m.f)
    # bridges stand over the dry bed too
    for y in (67, 68):
        for x in range(53, 62): m.bridge.add((x, y))
    for x in range(53, 62):
        for y in (67, 68): m.prop("pier_straight_h", x + .5, y + 1)
    for x in range(61, 69):
        for y in (46, 47): m.bridge.add((x, y)); m.prop("pier_straight_h", x + .5, y + 1)

    # --- the Black Dam: wall and gate in the south, rocks in the east, bamboo with one gap in the west
    for x in range(42, 71):
        if x not in (54, 55, 56, 57): m.wall(x, 39)
    m.prop("gate_paifang", 56, 40, "building")
    m.block -= {(x, y) for x in (55, 56) for y in (38, 39)}; m.block |= {(54, 39), (57, 39)}
    for y in range(14, 39):
        for x in (69, 70):
            m.block.add((x, y)); m.keep.add((x, y))
        m.prop(m.rng.choice(["rock_large", "mossy_boulder", "rock_medium"]), 70, y + 1)
    for y in range(15, 21): m.prop("fallen_log", 73, y + .6, cond=DAMMED, solid=False)
    m.prop("dragon_stele", 73, 21.4, cond=DAMMED, solid=False)
    m.obj("barrier", "dam_wall", 71, 15, 5, 6, solid=True, **{"if": DAMMED})
    m.reserve(lambda x, y: arena(x, y) and y < 37)
    m.prop("sect_banner_indigo", 53.4, 41); m.prop("sect_banner_indigo", 58.6, 41)
    m.prop("war_drum", 60, 37); m.prop("weapon_rack", 51, 37); m.prop("pole_lantern", 48, 37); m.prop("pole_lantern", 65, 37)
    m.prop("barrel", 46.5, 24); m.prop("baskets", 66, 24)
    m.obj("npc", "catfish_npc", 56, 27, sprite="catfish", dialogue="catfish", group="catfish_boss", dir=0, **{"if": DAMMED})
    m.obj("npc", "catfish_friend", 56, 27, sprite="catfish", dialogue="catfish", dir=0, **{"if": outcome(2) + stage("river_freed")})
    m.enemy("catfish_boss", "catfish_demon", 56, 27, group="catfish_boss", waits=True, once=True, **{"if": DAMMED})
    guard = lambda i, k, x, y: m.enemy(f"gate_{i}", k, x, y, group="gate" if y > 39 else "inner_gate", **{"if": DAMMED})
    guard(1, "shield_guard", 54, 43); guard(2, "shield_guard", 58, 43); guard(3, "river_archer", 51, 42); guard(4, "river_archer", 62, 42)
    guard(5, "river_archer", 50, 34)
    m.obj("sign", "gate_sign", 60, 43, prop="shop_sign_tall", dialogue="gate_sign")
    m.obj("shrine", "gate_shrine", 46, 49, prop="bronze_ding"); m.block |= {(45, 49), (46, 49)}
    m.obj("location", "dam", 44, 22, 25, 16, text="location.dam")
    m.obj("sign", "ferry_back", 47, 21, prop="sampan", dialogue="ferry_back", **{"if": [{"flag": "river.fisher.favor"}]})
    m.obj("point", "ferry_landing", 48, 23)

    # --- western bamboo, the stele, and the hidden path behind it
    hidden = [(16, 42), (17, 33), (28, 27), (38, 29), (46, 29)]
    m.reserve(lambda x, y: seg(x + .5, y + .5, hidden) < 1.4 or math.hypot(x - 28, y - 26) < 4 or seg(x + .5, y + .5, [(28, 26), (26, 18), (23, 17)]) < 1.6)
    m.reserve(lambda x, y: math.hypot(x - 16, y - 46) < 5 or pond(x, y) < 9)
    m.prop("dragon_stele", 16, 43); m.prop("stone_lantern", 13.5, 44); m.prop("stone_lantern", 18.5, 44)
    m.obj("sign", "old_stele", 15.5, 42, dialogue="old_stele")
    m.thicket(["bamboo_dense", "bamboo_dense", "bamboo"], lambda x, y: (x < 44 and 20 <= y <= 40 and lake(x, y) > 1.2) or (x == 43 and 14 <= y <= 38 and y not in (28, 29)) or (30 <= x <= 36 and y < 21 and lake(x, y) > 1.2))
    m.block |= {(x, y) for x in (42, 43) for y in range(12, 21)}
    for y in range(12, 21): m.prop("rock_large", 43, y + 1)
    m.obj("location", "bamboo", 8, 42, 24, 16, text="location.bamboo")
    m.enemy("stele_tiger", "tiger", 21, 46, group="stele"); m.enemy("stele_guard", "shield_guard", 13, 47, group="stele"); m.enemy("bamboo_tiger", "tiger", 28, 53); m.enemy("bamboo_archer", "river_archer", 20, 58)
    m.enemy("hidden_tiger_1", "tiger", 27, 26, group="hidden"); m.enemy("hidden_tiger_2", "tiger", 30, 25, group="hidden")
    m.obj("chest", "bamboo_chest", 10, 62, effects=[{"pearls": 40}, {"item": ["peach", 1]}])
    # the islet needs the growing staff
    m.obj("gap", "islet_out", 21, 15, 4, 2, to_x=22.5 * T, to_y=11.7 * T); m.obj("gap", "islet_back", 21, 11, 3, 1, to_x=23 * T, to_y=17.8 * T)
    m.obj("chest", "islet_chest", 21, 9, effects=[{"item": ["jade_pendant", 1]}, {"pearls": 60}])

    # --- town, west bank
    m.prop("inn", 41, 62, "building"); m.prop("house_a", 52, 61, "building"); m.prop("teahouse", 40, 70, "building")
    m.prop("well", 46.5, 67); m.prop("market_stall", 50, 66.6); m.prop("noodle_stall", 42.5, 75.4); m.prop("tea_table", 45, 72); m.prop("rice_sacks", 51.5, 64); m.prop("jar_large", 37.5, 64)
    m.prop("pole_lantern", 44.5, 62.4); m.prop("pole_lantern", 49.6, 62.4); m.prop("lantern_string", 47, 61.4, overhead=True)
    m.obj("npc", "merchant_bixi", 49, 67, sprite="merchant", dialogue="merchant_bixi", dir=0)
    m.obj("npc", "scribe_wen", 42, 71, sprite="scribe", dialogue="scribe_wen", dir=0); m.prop("writing_desk", 44, 71.6)
    m.obj("npc", "town_guard", 45, 58, sprite="town_guard", dialogue="town_guard", dir=2)
    m.obj("shrine", "town_shrine", 49, 73, prop="bronze_ding"); m.block |= {(48, 73), (49, 73)}
    m.obj("sign", "crossroads_sign", 50, 55, prop="shop_sign_tall", dialogue="crossroads_sign")
    m.prop("shop_pottery", 38.5, 78, "building"); m.prop("house_b", 52, 78, "building")
    # --- town, east bank
    m.prop("sect_hall", 70, 63.5, "building"); m.prop("house_b", 78, 67, "building"); m.prop("blacksmith", 66, 74, "building"); m.prop("house_a", 75, 76, "building")
    m.prop("lion_statue_l", 67.5, 65); m.prop("lion_statue_r", 73, 65); m.prop("laundry_line", 78, 70, solid=False); m.prop("hand_cart", 70, 76); m.prop("plum_tree", 80.5, 72)
    m.obj("npc", "elder_qiao", 70, 65, sprite="elder_man", dialogue="elder_qiao", dir=0)
    m.obj("npc", "widow_lan", 75, 70, sprite="widow", dialogue="widow_lan", dir=6)
    m.obj("chest", "barn_chest", 79, 77, effects=[{"item": ["offering_basket", 1]}, {"pearls": 10}])
    m.obj("location", "town", 38, 60, 42, 17, text="location.town")
    # --- the riverbed while it is dry
    for i, (x, y) in enumerate(((66, 44), (72, 32), (59, 84)), 1): m.enemy(f"bed_tiger_{i}", "tiger", x, y, **{"if": DAMMED})
    m.enemy("road_tiger_1", "tiger", 46, 82); m.enemy("road_tiger_2", "tiger", 53, 52, **{"if": DAMMED})

    # --- red woods, the Sunken Shrine and the boulder
    m.prop("library", 98, 37, "building"); m.prop("stone_lantern", 95.5, 38); m.prop("stone_lantern", 101.5, 38)
    m.obj("exit", "to_shrine", 97.4, 37, 1.3, .7, target="sunken_shrine", entry="door"); m.obj("entry", "shrine_door", 98, 39, dir=0)
    m.obj("location", "red_woods", 88, 40, 20, 24, text="location.red_woods")
    m.enemy("wood_guard", "shield_guard", 96, 42, group="shrine_door"); m.enemy("wood_archer_1", "river_archer", 101, 42, group="shrine_door")
    m.enemy("wood_archer_2", "river_archer", 92, 56); m.enemy("wood_tiger_1", "tiger", 95, 58); m.enemy("wood_tiger_2", "tiger", 86, 58); m.enemy("wood_tiger_3", "tiger", 102, 68)
    m.obj("shrine", "woods_shrine", 91, 48, prop="bronze_ding"); m.block |= {(90, 48), (91, 48)}
    for x, y in ((102, 53), (103, 53), (104, 53), (105, 53), (106, 53), (102, 54), (102, 55), (102, 56), (106, 54), (106, 55), (106, 56), (103, 57), (105, 57)): m.prop("rock_large", x + .5, y + 1)
    m.reserve(lambda x, y: 101 <= x <= 107 and 53 <= y <= 59)
    m.obj("barrier", "boulder", 104, 57, solid=True, prop="mossy_boulder", dialogue="boulder", **{"if": [{"flag": "river.boulder_moved", "op": "==", "value": 0}]})
    m.obj("chest", "boulder_chest", 104, 54, effects=[{"item": ["red_beads", 1]}, {"pearls": 30}])

    # --- Gao's landing
    m.prop("pier_house", 87, 11, "building"); m.prop("drying_rack", 90, 13); m.prop("sampan", 80.5, 9)
    m.obj("npc", "fisher_gao", 87, 12, sprite="fisher", dialogue="fisher_gao", dir=0)
    m.obj("point", "fisher_landing", 85, 13); m.obj("location", "lake", 80, 6, 16, 16, text="location.lake")
    for i, (x, y) in enumerate(((82, 19), (86, 21), (89, 18)), 1): m.enemy(f"landing_tiger_{i}", "tiger", x, y, group="landing_tigers", once=True)

    m.obj("exit", "to_scroll", 42, 94.9, 9, 1.1, target="scroll", entry="stone_ferry"); m.obj("entry", "from_scroll", 46, 91, dir=4)

    # --- greenery
    border = lambda x, y: min(x, 111 - x, y, 95 - y) - 2.2 - 1.2 * n(x, y, 5)
    m.reserve(lambda x, y: y > 90 and 43 <= x <= 49)
    m.thicket(["bamboo_dense", "bamboo"], lambda x, y: border(x, y) < 0 and bamboo(x, y) > 0 and pond(x, y) > 9)
    m.thicket(["pine_tree", "willow_tree"], lambda x, y: border(x, y) < 0 and bamboo(x, y) <= 0 and lake(x, y) > 2 and seg(x, y, bed) > 4.5)
    m.block |= {(x, y) for x in range(112) for y in (94, 95) if seg(x + .5, y + .5, bed) < 4.6}
    for x in range(54, 64): m.prop("rock_large" if x % 2 else "mossy_boulder", x + .5, 95 + x % 2)
    wild = lambda x, y: not arena(x, y) and lake(x, y) > 3 and seg(x, y, bed) > 4.5 and not (36 <= x <= 82 and 57 <= y <= 78)
    m.scatter(["bamboo_dense", "bamboo_dense", "bamboo", "bamboo_sparse"], .16, lambda x, y: wild(x, y) and bamboo(x, y) > 0)
    m.scatter(["pine_tree", "pine_tree", "plum_tree"], .12, lambda x, y: wild(x, y) and woods(x, y) > 0, spacing=2)
    m.scatter(["pine_tree", "willow_tree", "plum_tree"], .045, lambda x, y: wild(x, y), spacing=3)
    m.scatter(LITTER, .05, wild, solid=False)
    m.scatter(["reeds"], .22, lambda x, y: 1.6 < lake(x, y) < 3 and not arena(x, y), solid=False)
    m.scatter(["rock_small", "rock_medium", "jar_broken"], .035, lambda x, y: seg(x, y, bed) < 3 and y > 22, solid=False)
    m.prop("lily_pads", 40, 6); m.prop("lily_pads", 66, 7); m.prop("lily_pads", 52, 13)

    # --- every promise the layout makes is tested here
    start = (46, 91)
    islet = ("islet_chest", "islet_back", "boulder_chest", "to_shrine")
    m.check(start, islet)
    m.check(start, islet + tuple(f"bed_tiger_{i}" for i in (1, 2, 3)), flooded=True)   # the bed tigers leave with the drought
    inside = (56, 30)
    gate, gap = {(x, 39) for x in range(54, 58)}, {(x, y) for x in (42, 43, 44) for y in range(26, 32)}
    assert inside in m.reach(start, closed=gap), "the guarded front does not reach the dam"
    assert inside in m.reach(start, closed=gate), "the hidden path does not reach the dam"
    leak = m.reach(start, closed=gate | gap)
    assert inside not in leak and (48, 23) not in leak, "there is an unplanned way into the dam"
    assert any(all((x, y) not in m.block for x in range(x0, x0 + 20) for y in range(24, 36)) for x0 in range(43, 50)), "the dam has no open 20 x 12 fighting space"
    assert (22, 10) not in m.reach(start), "the islet can be reached without the staff"
    m.save()

# ---------------------------------------------------------------- the Sunken Shrine
def shrine():
    m = Map("sunken_shrine", 40, 24, "canal", "interior", "river", ambient=.5)
    m.paint("slab", lambda x, y: 5 <= x <= 35 and 4 <= y <= 18 or 17 <= x <= 23 and 18 <= y <= 24)
    for x0, y0 in ((9, 9), (27, 9)): m.paint("canal", lambda x, y: x0 <= x <= x0 + 4 and y0 <= y <= y0 + 4)
    m.fix(m.v)
    for x in range(5, 35): m.wall(x, 4)
    for y in range(5, 18): m.wall(5, y); m.wall(34, y)
    for x in list(range(5, 17)) + list(range(23, 35)): m.wall(x, 18)
    for y in range(19, 24): m.wall(16, y); m.wall(23, y)
    m.prop("dragon_stele", 20, 6); m.prop("bronze_ding", 20, 8.4)
    m.obj("sign", "shrine_altar", 19, 8, 2, 1, dialogue="shrine_altar")
    for x in (8, 15, 25, 32): m.prop("stone_lantern", x + .5, 7)
    for x in (8, 31): m.prop("stone_lantern", x + .5, 16)
    m.prop("sect_banner_red", 17.5, 6); m.prop("sect_banner_red", 22.5, 6); m.prop("lion_statue_l", 17.5, 17); m.prop("lion_statue_r", 23, 17)
    m.prop("spear_rack", 12.5, 6); m.prop("jar_broken", 28, 15, solid=False)
    m.obj("chest", "seal_chest", 21, 6, effects=[{"item": ["dragon_seal", 1]}, {"pearls": 20}])
    m.obj("chest", "side_chest", 32, 8, effects=[{"pearls": 45}, {"item": ["peach", 2]}])
    m.enemy("eel_captain", "eel_captain", 20, 11, once=True, group="shrine_hall")
    m.enemy("shrine_archer", "river_archer", 11, 15, group="shrine_entry"); m.enemy("shrine_guard", "shield_guard", 28, 14, group="shrine_entry")
    m.obj("entry", "door", 19.5, 21, dir=4)
    m.obj("exit", "to_ferry", 17, 23.2, 6, .8, target="stone_ferry", entry="shrine_door")
    m.check((19, 21)); m.save()

# ---------------------------------------------------------------- road encounters
def ambush(name, ground, foes, trees, seed):
    m = Map(name, 48, 32, "grass", "encounter", "battle", seed=seed)
    if ground == "forest":
        m.paint("soil", lambda x, y: m.n(x, y, 9) > -.5); m.paint("leaves", lambda x, y: m.n(x, y, 9) > -.1)
    m.road("dirt", [(-2, 18), (14, 16), (30, 18), (50, 14)], 1.6)
    m.fix(m.v)
    m.obj("entry", "start", 14, 16, dir=2)
    for i, (k, x, y) in enumerate(foes, 1): m.enemy(f"foe_{i}", k, x, y, group="ambush")
    m.reserve(lambda x, y: math.hypot((x - 23) / 1.5, y - 16) < 8)
    m.scatter(trees, .12, lambda x, y: True, spacing=2)
    m.scatter(LITTER, .06, lambda x, y: True, solid=False)
    m.check((14, 16)); m.save()

def hermit():
    m = Map("hermit_clearing", 40, 24, "grass", "interior", "mountain")
    edge = lambda x, y: min(x - 5, 35 - x, y - 4, 20 - y + (6 if 17 < x < 23 else 0)) + 2 * m.n(x, y, 5)
    m.paint("soil", lambda x, y: edge(x, y) < 1)
    m.road("dirt", [(20, 25), (20, 14)], 1.2)
    m.fix(m.v)
    m.prop("bamboo_hut", 14, 11, "building"); m.prop("bonsai_pine", 17.5, 11); m.prop("tea_table", 24, 13); m.prop("lotus_basin", 27, 10); m.prop("meditation_cushion_red", 21, 12, solid=False)
    m.obj("npc", "hermit", 20, 12, sprite="wanderer", dialogue="hermit", dir=0)
    m.obj("chest", "hermit_chest", 29, 14, effects=[{"item": ["old_coin", 1]}])
    m.obj("shrine", "hermit_shrine", 12, 15, prop="bronze_ding"); m.block |= {(11, 15), (12, 15)}
    m.obj("entry", "from_scroll", 20, 19, dir=4); m.obj("exit", "to_scroll", 15, 23, 11, 1, target="scroll", entry="hermit_clearing")
    m.reserve(lambda x, y: y > 18 and 18 <= x <= 21)
    m.thicket(FOREST, lambda x, y: edge(x + .5, y + .5) < .3)
    m.scatter(LITTER, .07, lambda x, y: True, solid=False)
    m.check((20, 19)); m.save()

# ---------------------------------------------------------------- Water Curtain Cave
def flag(name, value=1, op=">="): return [{"flag": name, "op": op, "value": value}]
def unset(name): return flag(name, 0, "==")

def cave():
    m = Map("water_curtain_cave", 40, 24, "soil", "interior", "mountain", ambient=.62)
    n = m.n
    room = lambda x, y: min(x - 3, 38.6 - x, y - 3, 20.5 - y + (6 if 17.5 < x < 22.5 else 0)) + 1.2 * n(x, y, 5)
    pool = lambda x, y, y1: max(25.5 - x, x - 35.5, y - y1) + .5 * n(x, y, 3)
    m.paint("sand", lambda x, y: pool(x, y, 12.5) < 1.6)
    m.fix(m.v)
    low = dict(m.v)
    m.paint("sand", lambda x, y: pool(x, y, 14.5) < 1.6, m.v)
    for v, y1 in ((m.v, 12.5), (low, 14.5)):
        if v is low: m.paint("sand", lambda x, y: pool(x, y, 14.5) < 1.6, v)
        m.paint("shallow", lambda x, y: pool(x, y, y1) < .5, v); m.paint("river", lambda x, y: pool(x, y, y1) < -.6, v); m.fix(v)
    m.f, m.flood_if = low, flag("sea.entered")
    m.reserve(lambda x, y: room(x + .5, y + .5) > 1.5 or pool(x + .5, y + .5, 15) < 1)
    m.prop("stone_chair", 18.5, 6); m.obj("sign", "stone_chair", 17.5, 5, 2, 1, dialogue="stone_chair"); m.block |= {(17, 5), (18, 5), (19, 5)}
    m.prop("cave_mural", 8.5, 5); m.obj("sign", "cave_mural", 7.5, 4, 2, 1, dialogue="cave_mural"); m.block |= {(x, 4) for x in range(7, 11)}
    m.obj("npc", "grandmother_mo", 14, 11, sprite="white_monkey", dialogue="grandmother_mo", dir=1)
    m.obj("npc", "young_monkey", 21, 12, sprite="tribe_monkey", dialogue="cave_young_monkey", dir=2, **{"if": SAFE})
    for i, (x, y) in enumerate(((9, 9), (11, 14)), 1): m.obj("npc", f"cave_tribe_{i}", x, y, sprite="tribe_monkey", dialogue="cave_tribe", dir=1, **{"if": SAFE})
    m.obj("npc", "whisker_guard", 21, 16, sprite="catfish", dialogue="whisker_pool", dir=2, **{"if": outcome(2) + SAFE})
    m.obj("shrine", "cave_shrine", 8, 17, prop="bronze_ding"); m.block |= {(7, 17), (8, 17)}
    m.obj("barrier", "to_upper_sea", 24.6, 5, 11, 10.6, dialogue="salt_pool")
    # the chest stands across the pool, behind rocks
    for x in (35, 36, 37, 38): m.prop("cave_boulder_a" if x % 2 else "cave_boulder_b", x + .5, 8)
    m.block |= {(x, y) for x in range(35, 40) for y in (6, 7)}
    m.obj("chest", "tide_chest", 37, 4, effects=[{"item": ["peach", 3]}, {"pearls": 40}])
    m.obj("gap", "ledge_out", 36, 13, 2.4, 4, to_x=37.2 * T, to_y=5.8 * T); m.obj("gap", "ledge_back", 36, 5, 2, 1, to_x=37.2 * T, to_y=16.6 * T)
    m.prop("straw_dummy", 5.6, 12.6); m.prop("baskets", 13, 18); m.prop("jar_large", 10, 19); m.prop("bench", 13, 9, solid=False); m.prop("pole_lantern", 12.5, 7); m.prop("stone_lantern", 23.5, 8); m.prop("stone_lantern", 6.5, 16)
    m.obj("exit", "to_mountain", 17.6, 22.9, 5, 1.1, target="flower_fruit_mountain", entry="from_cave"); m.obj("entry", "behind_falls", 20, 20.4, dir=4); m.obj("entry", "from_sea", 23, 10, dir=6)
    m.reserve(lambda x, y: 18 <= x < 22 and y > 16)
    m.thicket(["cave_boulder_a", "cave_boulder_b", "cave_spire_small", "cave_spire_medium", "cave_boulder_mossy"], lambda x, y: room(x + .5, y + .5) < .6)
    m.scatter(["mushrooms", "rock_small"], .05, lambda x, y: room(x, y) > 1 and pool(x, y, 15) > 1.5, solid=False)
    for fl in (False, True):
        m.check((20, 20), ("tide_chest", "ledge_back"), flooded=fl)
        assert (37, 4) not in m.reach((20, 20), flooded=fl), "the ledge can be reached without the staff"
    m.save()

# ---------------------------------------------------------------- the Upper Sea
ADMIRAL = "sea.fleet.outcome"
def upper_sea():
    m = Map("upper_sea", 128, 128, "river", "region", "sea", ambient=.97, sea=True)
    n = m.n
    box = lambda x, y, x0, y0, x1, y1: min(x - x0, x1 - x, y - y0, y1 - y)
    way = lambda x, y, pts, w: w - seg(x, y, pts)
    shallows = lambda x, y: box(x, y, 1.5, 1.5, 78.5, 54.5) + 1.4 * n(x, y, 7)
    village = lambda x, y: box(x, y, 88.6, 17.5, 123, 55.5) + .8 * n(x, y, 6)
    fleet = lambda x, y: box(x, y, 24.5, 69, 119.5, 126.5) + 1.2 * n(x, y, 7)
    sand_road, north_path = [(56, 52), (57, 60), (66, 65), (72, 72)], [(76, 11), (90, 12)]
    kelp_path, keel = [(73, 51), (80, 53.5), (92, 52.5)], [(110.5, 53), (110.5, 74)]
    ways = lambda x, y: max(way(x, y, sand_road, 3.4), way(x, y, north_path, 2.2), way(x, y, kelp_path, 1.9), way(x, y, keel, 1.6),
                            box(x, y, 58, 29, 90, 35), box(x, y, 27, 48, 33, 72))
    land = lambda x, y: max(shallows(x, y), village(x, y), fleet(x, y), ways(x, y))
    m.paint("shallow", lambda x, y: land(x, y) > -1.1)
    m.paint("sand", lambda x, y: land(x, y) >= 0)
    # each region has its own floor
    m.paint("grass", lambda x, y: shallows(x, y) > 3 and n(x + 40, y, 9) > .22 and box(x, y, 27, 27, 53, 43) < -1)
    m.paint("soil", lambda x, y: shallows(x, y) > 3 and x > 48 and y < 26 and n(x, y, 8) > .1)
    m.paint("grass", lambda x, y: village(x, y) > 2)
    m.paint("slab", lambda x, y: 94 <= x <= 116 and 28 <= y <= 41 or 101 <= x <= 107 and 21 <= y <= 47)
    m.paint("soil", lambda x, y: fleet(x, y) > 2 and n(x, y, 11) > -.45)
    m.paint("leaves", lambda x, y: fleet(x, y) > 5 and n(x + 9, y, 7) > .4)
    m.fix(m.v)
    REEF = ["reef_boulder_a", "reef_boulder_b", "reef_spire_small", "reef_spire_medium"]
    def rocks(cells, names=REEF):
        for i, (x, y) in enumerate(cells):
            m.block.add((x, y)); m.keep.add((x, y)); m.props.append(dict(kind="prop", name=names[(x * 7 + y * 3 + i) % len(names)], x=x + .5, y=y + 1, cond=None, overhead=False, flat=False))
    def stream(id_, x, y, w, h, fx, fy, cond=None):
        m.obj("current", id_, x, y, w, h, flow_x=float(fx), flow_y=float(fy), **({"if": cond} if cond else {})); m.reserve(lambda a, b: x <= a < x + w and y <= b < y + h)

    # --- Coral Shallows
    m.prop("tide_stairs", 15, 6, solid=False); m.block |= {(x, y) for x in (13, 14, 15, 16) for y in (3, 4)} | {(13, 5), (16, 5)}
    m.obj("exit", "to_cave", 14, 5, 2, .9, target="water_curtain_cave", entry="from_sea"); m.obj("entry", "tide_stairs", 14.5, 8, dir=0)
    m.obj("shrine", "shallows_shrine", 18, 14, prop="bronze_ding"); m.block |= {(17, 14), (18, 14)}
    m.obj("location", "coral_shallows", 8, 6, 62, 46, text="location.coral_shallows")
    m.prop("coral_arch", 42, 24, solid=False); m.block |= {(39, 23), (40, 23), (44, 23), (45, 23)}
    m.reserve(lambda x, y: 38 <= x <= 46 and 18 <= y <= 27)
    stream("stream_lesson", 20, 20, 18, 3, 1, 0)
    m.enemy("arch_1", "crab_soldier", 48, 21, group="arch"); m.enemy("arch_2", "crab_soldier", 48, 25, group="arch")
    m.reserve(lambda x, y: 28 <= x < 52 and 28 <= y < 42)                                   # the sand flat stays open
    m.enemy("flat_eel_1", "reef_eel", 36, 34, group="flat_eels"); m.enemy("flat_eel_2", "reef_eel", 45, 37, group="flat_eels")
    m.enemy("shallows_eel_1", "reef_eel", 12, 30); m.enemy("shallows_crab_1", "crab_soldier", 60, 46)
    m.obj("point", "eel_post", 17, 38); m.obj("point", "crab_post", 70, 45)
    m.obj("chest", "coral_chest", 8, 44, effects=[{"item": ["peach", 2]}, {"pearls": 35}])
    # the clam sits in a hollow of white coral, open only to the north
    hollow = [(x, y) for x in range(57, 69) for y in range(5, 16) if 3.6 <= math.hypot((x - 62) / 1.2, y - 10) < 4.7 and not (60 <= x <= 63 and y < 9)]
    rocks(hollow, ["coral_white_a", "coral_tree_white", "coral_white_b"])
    m.obj("sign", "giant_clam", 61, 10, 3, 1, solid=True, prop="giant_clam", dialogue="giant_clam"); m.reserve(lambda x, y: math.hypot(x - 62, y - 10) < 4 or 59 <= x <= 64 and 3 <= y <= 9)
    # the east stream: walls on both sides, and a ledge that opens only onto the water
    rocks([(x, 28) for x in range(61, 88)] + [(x, 35) for x in range(61, 88)])
    stream("stream_east", 60, 29, 24, 6, -3, 0, unset("sea.pillar.east")); stream("stream_east_turned", 60, 29, 24, 6, 2, 0, flag("sea.pillar.east"))
    m.block -= {(69, 28), (70, 28), (71, 28)}; m.props = [p for p in m.props if not (p["y"] == 29 and 69 <= p["x"] < 72)]
    rocks([(x, y) for x in range(66, 75) for y in range(19, 28) if x in (66, 74) or y == 19])
    m.reserve(lambda x, y: 67 <= x <= 73 and 20 <= y <= 28)
    m.obj("chest", "drift_chest", 70, 22, effects=[{"item": ["current_anchor", 1]}, {"pearls": 20}])
    m.obj("sign", "pillar_east", 56, 37, solid=True, prop="iron_pillar", dialogue="pillar_east", **{"if": unset("sea.pillar.east")}); m.obj("sign", "pillar_east_turned", 56, 37, solid=True, prop="iron_pillar_turned", dialogue="pillar_east", **{"if": flag("sea.pillar.east")})
    # the south stream
    rocks([(26, y) for y in range(49, 71)] + [(33, y) for y in range(49, 71)])
    stream("stream_south", 27, 49, 6, 21, 0, -3, unset("sea.pillar.west")); stream("stream_south_turned", 27, 49, 6, 21, 0, 2, flag("sea.pillar.west"))
    m.obj("sign", "pillar_west", 24, 47, solid=True, prop="iron_pillar", dialogue="pillar_west", **{"if": unset("sea.pillar.west")}); m.obj("sign", "pillar_west_turned", 24, 47, solid=True, prop="iron_pillar_turned", dialogue="pillar_west", **{"if": flag("sea.pillar.west")})
    # the kelp path is hidden, not locked
    m.obj("location", "kelp_path", 76, 50, 10, 6, text="location.kelp_path")
    for x in range(69, 93):
        for k in range(2):
            y = 51 + (x - 69) * .11 + m.rng.uniform(-2.4, 2.8); m.prop(m.rng.choice(["kelp_tall", "kelp_tall", "kelp_mid"]), x + m.rng.random(), y + 1.2, solid=False)
    m.reserve(lambda x, y: seg(x, y, kelp_path) < 2 or seg(x, y, sand_road) < 3.5 or seg(x, y, north_path) < 2)
    away = [{"flag": ADMIRAL, "op": "==", "value": 0}]
    m.enemy("road_crab_1", "crab_soldier", 55, 60, group="road_crabs", **{"if": away}); m.enemy("road_crab_2", "crab_soldier", 59, 62, group="road_crabs", **{"if": away}); m.enemy("road_eel", "reef_eel", 62, 64, group="road_crabs", **{"if": away})

    # --- Pearl Village
    m.obj("location", "pearl_village", 89, 18, 34, 37, text="location.pearl_village")
    toll = unset("sea.tax.toll") + unset("sea.tax.outcome")
    rocks([(88, y) for y in range(25, 40) if y not in (31, 32)], ["reef_spire_tall", "reef_spire_medium"])
    m.block |= {(x, y) for x in range(84, 88) for y in (28, 35)}
    m.prop("pearl_lamp", 87.5, 31); m.prop("pearl_lamp", 87.5, 34.8)
    m.obj("barrier", "tax_gate", 88, 31, 1, 2, solid=True, prop="toll_gate", dialogue="tax_gate", **{"if": toll})
    for i, y in ((1, 30), (2, 33)):
        m.obj("npc", f"gate_guard_{i}", 86, y, sprite="crab_soldier", dialogue="tax_gate", group="tax_guards", dir=6, **{"if": toll})
        m.enemy(f"tax_guard_{i}", "crab_soldier", 86, y, group="tax_guards", waits=True, **{"if": toll})
    m.reserve(lambda x, y: 84 <= x <= 95 and 30 <= y <= 33)
    m.prop("shell_house", 104, 24, "building"); m.prop("shell_hut_red", 93, 25, "building"); m.prop("shell_hut_blue", 119, 28, "building"); m.prop("shell_hut_gold", 119, 38, "building")
    m.prop("shell_hut_red", 117, 49, "building"); m.prop("shell_hut_blue", 97, 47, "building")
    m.obj("npc", "auntie_gui", 106, 26, sprite="turtle_elder", dialogue="auntie_gui", dir=0)
    m.obj("npc", "diver_zhu", 92, 48, sprite="turtle_diver", dialogue="diver_zhu", dir=6)
    m.obj("npc", "merchant_ke", 117, 31, sprite="fish_merchant", dialogue="merchant_ke", dir=6); m.prop("market_stall", 119.5, 32)
    m.obj("npc", "village_turtle", 111, 43, sprite="turtle_man", dialogue="village_turtle", dir=0)
    unsettled = unset("sea.tax.outcome")
    m.obj("npc", "collector_xie", 97, 31, sprite="crab_collector", dialogue="collector_xie", group="collector", dir=2, **{"if": unsettled}); m.enemy("xie", "crab_collector", 97, 31, group="collector", waits=True, once=True, **{"if": unsettled})
    for i, (x, y) in enumerate(((95, 34), (99, 29)), 1):
        m.obj("npc", f"xie_soldier_{i}", x, y, sprite="crab_soldier", dialogue="xie_soldier", group="collector", dir=2, **{"if": unsettled}); m.enemy(f"xie_guard_{i}", "crab_soldier", x, y, group="collector", waits=True, once=True, **{"if": unsettled})
    m.obj("sign", "tax_chest", 100, 35, prop="chest_closed", dialogue="tax_chest", **{"if": unsettled})
    m.reserve(lambda x, y: 94 <= x < 116 and 28 <= y < 41)
    for x, y in ((96, 26), (109, 27), (113, 27), (121, 32)): m.prop("pearl_crate", x + .5, y, cond=unsettled); m.prop("pearl_lamp", x + .5, y, cond=flag("sea.tax.outcome"))
    m.prop("hand_cart", 109, 24.4, cond=outcome_of("sea.tax.outcome", 1), solid=False); m.prop("drying_rack", 102, 43); m.prop("drying_rack", 107.5, 43); m.prop("water_jar", 113.5, 43)
    m.obj("shrine", "pearl_shrine", 106, 46, prop="bronze_ding"); m.block |= {(105, 46), (106, 46)}
    m.obj("chest", "kelp_chest", 119, 52, effects=[{"pearls": 50}, {"item": ["peach", 1]}])
    m.obj("gap", "reef_out", 88, 10, 3, 4, to_x=95.5 * T, to_y=19.4 * T); m.obj("gap", "reef_back", 94, 18, 3, 1.2, to_x=88.6 * T, to_y=12.6 * T)
    # the keel tunnel: one slab closes it from both sides
    m.block |= {(x, y) for x in (107, 108, 112, 113) for y in range(56, 71)}
    m.obj("barrier", "keel_door", 109, 58, 3, 1, solid=True, prop="hold_hatch", dialogue="keel_door", **{"if": unset("sea.keel_tunnel")})
    for y in range(57, 70, 3): m.prop("kelp_mid", 108.6, y, solid=False); m.prop("kelp_mid", 112.4, y + 1, solid=False)

    # --- the Drowned Fleet
    m.obj("shade", "fleet_gloom", 0, 66, 128, 62, ambient=.84); m.obj("location", "drowned_fleet", 34, 72, 80, 50, text="location.drowned_fleet")
    crew = unset("sea.fleet.roll_read") + [{"flag": ADMIRAL, "op": "<", "value": 2}]
    m.enemy("hull_sailor_1", "drowned_sailor", 69, 74, group="hull_gate", **{"if": crew}); m.enemy("hull_sailor_2", "drowned_sailor", 75, 74, group="hull_gate", **{"if": crew}); m.enemy("hull_crab", "crab_soldier", 72, 71, group="hull_gate", **{"if": away})
    m.enemy("row_sailor_1", "drowned_sailor", 40, 97, group="wreck_row", **{"if": crew}); m.enemy("row_sailor_2", "drowned_sailor", 45, 102, group="wreck_row", **{"if": crew}); m.enemy("row_eel", "reef_eel", 41, 104, group="wreck_row")
    stream("stream_wrecks", 34, 95, 14, 10, 0, .8)
    # the flagship: main deck, then the stern with the hold behind a bulkhead
    for x in range(60, 86):
        for y in range(98, 112): m.detail[x, y] = PLANK + (x * 5 + y * 3) % 6
    for x in range(87, 96):
        for y in range(99, 111): m.detail[x, y] = PLANK + (x + y) % 6
    for y in (112, 113):
        for x in range(60, 86): m.detail[x, y] = HULL
    for x in range(87, 96): m.detail[x, 111] = HULL
    m.keep |= {(x, y) for x in range(58, 98) for y in range(95, 116)}
    for x in range(59, 87):
        if x not in (66, 67, 68): m.prop("deck_rail", x + .5, 98); m.block.add((x, 97))
        if x not in (72, 73, 74): m.prop("deck_rail", x + .5, 112.4); m.block |= {(x, 112), (x, 113)}
    for y in range(97, 113): m.block |= {(59, y), (86, y)}; m.detail[59, y] = m.detail[86, y] = HULL
    for y in (112, 113):
        for x in (72, 73, 74): m.detail[x, y] = PLANK
    for x in range(87, 97): m.prop("deck_rail", x + .5, 99); m.block |= {(x, 98), (x, 111)}
    for y in range(98, 112):
        if y not in (103, 104, 105): m.block.add((96, y)); m.detail[96, y] = HULL
        else: m.detail[96, y] = PLANK
    m.prop("hold_hatch", 92, 104, solid=False); m.block |= {(91, 102), (92, 102), (90, 103), (93, 103)}
    m.obj("exit", "to_hold", 91, 103, 2, .9, target="flagship_hold", entry="ladder"); m.obj("entry", "hold_ladder", 91.5, 106, dir=0)
    dark = outcome_of(ADMIRAL, 3); lit = [{"flag": ADMIRAL, "op": "!=", "value": 3}]
    m.prop("flagship_mast", 73, 96.6, cond=lit); m.prop("flagship_mast_dark", 73, 96.6, cond=dark)
    def lantern(x, y): m.prop("green_lantern", x, y, cond=lit); m.prop("green_lantern_dark", x, y, cond=dark)
    for x, y in ((61, 99.6), (85.4, 99.6), (61, 111.4), (85.4, 111.4), (95, 100.6), (95, 110.4)): lantern(x, y)
    quiet = unset(ADMIRAL)
    m.obj("npc", "admiral_npc", 73, 104, sprite="ghost_admiral", dialogue="ghost_admiral", group="ghost_admiral", dir=0, **{"if": quiet})
    m.obj("area", "flagship_deck", 60, 98.4, 26, 13.4, dialogue="ghost_admiral", group="ghost_admiral", **{"if": quiet})
    m.enemy("admiral", "ghost_admiral", 73, 104, group="ghost_admiral", waits=True, once=True, **{"if": quiet})
    for i, (x, y) in enumerate(((63, 101), (82, 101), (63, 109), (82, 109)), 1): m.enemy(f"deck_sailor_{i}", "drowned_sailor", x, y, group="deck_crew", waits=True, **{"if": quiet + unset("sea.fleet.roll_read")})
    m.obj("current", "deck_current", 60, 98, 26, 14, flow_x=1.0, flow_y=0.0, boss="ghost_admiral")
    m.obj("barrier", "deck_gate", 72, 111.4, 3, .6, solid=True, dialogue="deck_gate", **{"if": quiet})
    for x in (72, 73, 74): m.prop("deck_rail", x + .5, 112.4, cond=quiet, solid=False)
    # behind him, the pillar and the edge of the deep: only his deck leads there
    rocks([(x, y) for x in range(63, 85) for y in range(114, 128) if x in (63, 84)] + [(x, 114) for x in range(64, 84) if x not in (71, 72, 73, 74, 75)])
    m.block |= {(x, 113) for x in (70, 71, 75, 76)}
    m.reserve(lambda x, y: 64 <= x <= 83 and 113 <= y <= 126)
    m.obj("sign", "pillar_fleet", 73, 117, solid=True, prop="iron_pillar", dialogue="pillar_fleet", **{"if": unset("sea.pillar.fleet")}); m.obj("sign", "pillar_fleet_turned", 73, 117, solid=True, prop="iron_pillar_turned", dialogue="pillar_fleet", **{"if": flag("sea.pillar.fleet")})
    stream("stream_deep", 64, 119, 20, 5, 0, -4, unset("sea.pillar.fleet"))
    m.obj("sign", "to_deep_sea", 73, 125, dialogue="to_deep_sea")
    # Shen, the burner, the tax boat
    m.obj("npc", "sailor_shen", 48, 86, sprite="sailor_shen", dialogue="sailor_shen", dir=0, **{"if": unset("sea.shen.rest")}); m.prop("green_lantern", 46.5, 86.6, cond=unset("sea.shen.rest")); m.prop("green_lantern_dark", 46.5, 86.6, cond=flag("sea.shen.rest"))
    m.obj("shrine", "lantern_shrine", 66, 84, prop="bronze_ding"); m.block |= {(65, 84), (66, 84)}; lantern(68.5, 84.6)
    m.prop("wreck_c", 99, 81); m.obj("sign", "tax_boat", 98, 81, 2, 1, dialogue="tax_boat"); m.obj("chest", "captain_chest", 104, 82, effects=[{"pearls": 60}, {"item": ["peach", 2]}])
    # the western wreck, open only to the staff
    rocks([(x, y) for x in range(31, 39) for y in range(108, 116) if x in (31, 38) or y in (108, 115)]); m.reserve(lambda x, y: 31 <= x <= 42 and 108 <= y <= 115)
    m.obj("chest", "mast_chest", 34, 111, effects=[{"item": ["cold_iron", 1]}, {"pearls": 25}])
    m.obj("gap", "mast_out", 39, 110, 2, 4, to_x=36.5 * T, to_y=113 * T); m.obj("gap", "mast_back", 36, 111, 2, 3, to_x=40.6 * T, to_y=113 * T)
    # the rest of the fleet, still in rows
    kinds = ["wreck_a", "wreck_b", "wreck_c"]; k = 0
    for y in (78, 90, 102, 114, 123):
        for x in range(31, 118, 11):
            fx, fy = x + (y // 12 % 2) * 4, y
            cells = {(fx + a, fy + b) for a in range(-5, 5) for b in range(-3, 2)}
            if fx > 112 or cells & m.keep or cells & m.block or seg(fx, fy, [(72, 70), (72, 80), (68, 88), (67, 98)]) < 6 or 28 <= fx <= 36 and fy < 80: continue
            m.prop(kinds[k % 3], fx, fy + .8); lantern(fx + (4.5 if k % 2 else -4.5), fy + 1); m.keep |= cells; k += 1
    print(f"upper_sea: {k + 2} wrecks and the flagship")
    for x, y in ((62, 93), (80, 92), (54, 108), (101, 107)): m.prop("anchor", x, y)

    # --- greenery, or what passes for it
    paved = lambda x, y: 93 <= x <= 116 and 27 <= y <= 42 or 99 <= x <= 109 and 20 <= y <= 49 or x >= 114 and 28 <= y <= 34
    m.scatter(["coral_tree_white", "coral_white_a", "coral_white_b", "reef_spire_small"], .10, lambda x, y: shallows(x, y) > 1 and x + (26 - y) * .8 > 48, spacing=2)
    m.scatter(["coral_tree_red", "coral_red_a", "coral_red_b", "coral_gold", "reef_boulder_a"], .10, lambda x, y: shallows(x, y) > 1 and x + (26 - y) * .8 <= 48, spacing=2)
    m.scatter(["coral_red_a", "coral_gold", "coral_red_b"], .07, lambda x, y: village(x, y) > 1 and not paved(x, y), spacing=2.4)
    m.scatter(["reef_spire_medium", "reef_boulder_b", "coral_tree_white", "reef_spire_small"], .045, lambda x, y: fleet(x, y) > 1, spacing=3)
    m.scatter(["coral_pink", "coral_fan_pink", "coral_fan_red", "kelp_short", "starfish", "sea_shell", "sea_snail"], .09, lambda x, y: shallows(x, y) > 0 or village(x, y) > 0 and not paved(x, y), solid=False)
    m.scatter(["kelp_short", "kelp_mid", "sea_snail", "jar_broken", "barrel_broken"], .06, lambda x, y: fleet(x, y) > 0, solid=False)

    # --- every promise the documents make is tested here
    start = (14, 8); cells = lambda x, y, w, h: {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    east, south, deep, weak = cells(60, 29, 24, 6), cells(27, 49, 6, 21), cells(64, 119, 20, 5), set()
    yard, hold, pillar, edge = (105, 35), (92, 105), (73, 119), (73, 125)
    kelp, road, deck, keel_cells = cells(80, 50, 1, 8), cells(57, 55, 1, 12) | cells(52, 58, 12, 1), cells(60, 98, 26, 14), cells(109, 60, 3, 1)
    opened = lambda *ids: [o for o in m.objects if o["id"] not in ids]
    everything = m.objects
    def reach(closed, *gone):
        m.objects = opened(*gone); seen = m.reach(start, closed=closed); m.objects = everything; return seen
    assert yard in reach(east | south), "the kelp path does not reach the village"
    assert yard not in reach(east | south | kelp), "the village has an unplanned way in"
    assert yard not in reach(south | kelp), "the toll gate does not close the village"
    assert yard in reach(south | kelp, "tax_gate"), "the front gate does not reach the village"
    front = (67, 92)
    assert front in reach(east | south), "the sand road does not reach the fleet"
    assert front not in reach(east | south | road), "the fleet has an unplanned way in"
    assert front in reach(road | east), "the south stream does not reach the fleet"
    assert front in reach(road | south, "keel_door"), "the keel tunnel does not reach the fleet"
    assert front not in reach(road | south), "the keel door does not close the tunnel"
    assert hold in reach(deck | east | south), "the hold can only be reached past the admiral"
    assert pillar not in reach(deck, "deck_gate") and pillar not in reach(set()) and (73, 116) in reach(set(), "deck_gate"), "the admiral does not guard the pillar"
    assert (70, 22) in reach(set()) and (70, 22) not in reach(east), "the drift chest is not behind the stream"
    for name, spot, box_ in (("reef gap", (90, 12), None), ("mast chest", (34, 112), None)): assert (spot in reach(set())) == (name == "reef gap"), name
    for name, (x0, y0, w, h) in dict(sand_flat=(28, 28, 24, 14), drying_yard=(94, 28, 22, 13), deck=(60, 98, 26, 14)).items():
        busy = {(x, y) for x, y in cells(x0, y0, w, h) if (x, y) in m.block}
        assert any(not (cells(a, b, 20, 12) & busy) for a in range(x0, x0 + w - 19) for b in range(y0, y0 + h - 11)), f"{name} has no open 20 x 12 fighting space"
    m.objects = opened("tax_gate", "keel_door", "deck_gate"); m.check(start, ("mast_chest", "mast_back")); m.objects = everything
    m.save()
def outcome_of(name, n): return [{"flag": name, "op": "==", "value": n}]

def hold():
    m = Map("flagship_hold", 24, 16, "river", "interior", "sea", ambient=.85, sea=True)
    for x in range(24):
        for y in range(16):
            inside = 2 <= x <= 21 and 3 <= y <= 13
            m.detail[x, y] = HOLD if inside else HULL
            if not inside: m.block.add((x, y))
    m.bridge |= {(x, y) for x in range(24) for y in range(16)}; m.keep |= {(x, y) for x in range(24) for y in range(16)}
    m.prop("tide_stairs", 5, 4, solid=False); m.block |= {(x, 3) for x in (3, 6)}
    m.obj("exit", "to_deck", 4, 3, 2, .9, target="upper_sea", entry="hold_ladder"); m.obj("entry", "ladder", 4.5, 6, dir=0)
    m.prop("writing_desk", 17, 6); m.obj("sign", "muster_roll", 16, 5, 2, 1, dialogue="muster_roll"); m.prop("green_lantern", 19.5, 6); m.prop("green_lantern", 9, 6)
    m.obj("chest", "hold_chest", 18, 11, effects=[{"item": ["tax_ledger", 1]}, {"pearls": 40}])
    for x, y in ((15, 13), (16.5, 13.4), (20.5, 12), (13, 13.4)): m.prop("pearl_crate" if x > 14 else "empty_crate", x, y)
    m.prop("anchor", 10, 13); m.prop("barrel_broken", 7, 12, solid=False); m.prop("weapon_rack", 12.5, 5); m.prop("jar_broken", 5, 11, solid=False)
    m.check((4, 6)); m.save()

# ---------------------------------------------------------------- the painted scroll map
def scroll_picture():
    C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(paper="e8dcc4", paper2="d2c4a8", line="6b5f52", ink="3a3440", green="80995f", green2="557046", water="8aaeb3", water2="6f97a0", red="c8483a",
         snow="e4e6e0", rock="9d9079", rock2="837665", road="a5705a", gold="d8a84a", autumn="e07b5f", autumn2="8e2f2a").items()}
    im = Image.new("RGB", (640, 360), C["paper"]); d = ImageDraw.Draw(im); r = random.Random(5); n = noise("scroll")
    for y in range(0, 360, 2):
        for x in range(0, 640, 2):
            if n(x, y, 40) + .5 * n(x, y, 12) > .45: d.rectangle((x, y, x + 1, y + 1), fill=C["paper2"])
    coast = lambda x: 292 + 10 * n(x, 0, 40) if x < 250 else 292 + (x - 250) * 1.2 + 8 * n(x, 0, 30)
    for x in range(0, 640):
        c = coast(x)
        if c < 360: d.line((x, c, x, 360), fill=C["water"]); d.line((x, c, x, c + 2), fill=C["ink"]); d.line((x, c + 6, x, c + 7), fill=C["paper"])
    for y in range(0, 360):
        w = 84 + 8 * n(0, y, 30) if y < 300 else 0
        if w: d.line((0, y, w, y), fill=C["water"]); d.line((w, y, w + 2, y), fill=C["ink"])
    for _ in range(60):
        x, y = r.randrange(6, 240), r.randrange(6, 350)
        if x < 66 or y > coast(x) + 14: d.arc((x, y, x + 9, y + 6), 180, 360, fill=C["water2"])
    for _ in range(26):
        x, y = r.randrange(570, 634), r.randrange(236, 350); d.arc((x - 6, y, x + 9, y + 8), 180, 360, fill=C["line"])
    def peak(x, y, w, h, snow=False):
        pts = [(x - w, y)] + [(x - w * (1 - k / 6) + r.randint(-2, 2), y - h * k / 6) for k in range(1, 6)] + [(x, y - h)] + [(x + w * k / 6 + r.randint(-2, 2), y - h * (1 - k / 6)) for k in range(1, 6)] + [(x + w, y)]
        d.polygon(pts, fill=C["rock"]); d.polygon([(x, y - h), (x + w, y), (x + w * .15, y), (x - 2, y - h * .5)], fill=C["rock2"])
        if snow: d.polygon([(x - w * .25, y - h * .75), (x, y - h), (x + w * .25, y - h * .75), (x + 2, y - h * .68)], fill=C["snow"])
        d.line(pts, fill=C["ink"], width=1)
    def tree(x, y, c, c2): d.line((x, y, x, y - 3), fill=C["ink"]); d.ellipse((x - 3, y - 10, x + 3, y - 3), fill=c, outline=c2)
    river = [(470, 26), (482, 60), (470, 96), (478, 128), (470, 170), (440, 210), (446, 250), (410, 300), (424, 360)]
    for w, c in ((11, C["ink"]), (8, C["water"])):
        d.line(river, fill=c, width=w, joint="curve")
    d.ellipse((440, 18, 506, 48), fill=C["water"], outline=C["ink"])
    for x, y, w, h, s in ((330, 70, 34, 46, 1), (290, 86, 28, 34, 0), (372, 82, 26, 32, 0), (580, 90, 34, 50, 1), (616, 110, 28, 36, 0), (548, 104, 22, 26, 0), (200, 60, 30, 36, 1), (236, 76, 24, 28, 0), (160, 78, 22, 24, 0)): peak(x, y, w, h, s)
    peak(142, 226, 40, 62, False); peak(112, 232, 24, 32); peak(174, 234, 22, 28)
    d.line((142, 176, 141, 222), fill=C["snow"], width=3)
    road = [(142, 240), (190, 226), (250, 214), (310, 196), (370, 178), (420, 166), (466, 156)]
    for (ax, ay), (bx, by) in zip(road, road[1:]):
        for k in range(0, 10, 2): d.line((ax + (bx - ax) * k / 10, ay + (by - ay) * k / 10, ax + (bx - ax) * (k + 1) / 10, ay + (by - ay) * (k + 1) / 10), fill=C["road"], width=2)
    spots = []
    for _ in range(1500):
        x, y = r.randrange(96, 630), r.randrange(100, 350)
        if y > coast(x) - 8 or seg(x, y, road) < 12 or seg(x, y, river) < 12 or any(abs(x - a) < 9 and abs(y - b) < 7 for a, b in spots): continue
        if math.hypot(x - 470, y - 150) < 40 or math.hypot(x - 336, y - 286) < 24 or 90 < x < 205 and y < 245 or x > 560 and y > 226 or y < 116 and not 400 < x < 540: continue
        if n(x, y, 50) < -.15: continue
        spots.append((x, y))
    for x, y in sorted(spots, key=lambda p: p[1]):
        if x > 300 and y < 200: tree(x, y, C["autumn"], C["autumn2"])
        else: tree(x, y, C["green"], C["green2"])
    for k in (0, 1, 2): d.rectangle((4 + k * 3, 4 + k * 3, 635 - k * 3, 355 - k * 3), outline=C["line"] if k != 1 else C["gold"])
    for name, x, y, sc in (("house_a", 446, 150, .6), ("inn", 486, 152, .6), ("house_b", 512, 158, .6), ("bamboo_hut", 336, 290, .6)):
        i = IMG["buildings"][name]; i = i.resize((round(i.width * sc), round(i.height * sc)), 0); im.paste(i, (round(x - i.width / 2), round(y - i.height)), i)
    (ROOT / "assets/ui").mkdir(exist_ok=True); im.save(ROOT / "assets/ui/scroll_map.png")

c = Image.new("RGBA", (48, 16)); d = ImageDraw.Draw(c)
d.rectangle((16, 0, 31, 15), fill=(220, 40, 40, 140)); d.rectangle((32, 0, 47, 15), fill=(40, 90, 220, 140)); c.save(ROOT / "maps/collision.png")
mountain(); ferry(); shrine(); hermit(); cave(); upper_sea(); hold()
ambush("ambush_road", "road", [("tiger", 27, 13), ("tiger", 28, 20), ("river_archer", 33, 16)], ["pine_tree", "willow_tree", "plum_tree"], 3)
ambush("ambush_forest", "forest", [("shield_guard", 26, 16), ("river_archer", 32, 12), ("tiger", 28, 21)], ["pine_tree", "pine_tree", "bamboo_dense"], 4)
scroll_picture()
