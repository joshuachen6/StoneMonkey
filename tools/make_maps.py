#!/usr/bin/env python3
"""Lays out new maps and writes them as Tiled files (maps/*.tmj). Needs Pillow.

    python3 tools/make_maps.py <path to the unpacked "Jianghu" folder> [preview folder] [--overwrite <map id>]...

Run tools/make_sprites.py first: the sea's props and tiles are made there.

The maps in maps/ are edited in Tiled now, so this script never overwrites one that exists: it lays out every map and
checks it, but writes only maps that are not there yet, and those named with --overwrite (which loses any edits made
to them in Tiled). Previews are drawn for every map. The content checker holds edited maps to the same layout rules
(data/map_rules.json and checkContent's layout checks).
"""
import json, math, random, sys
from collections import deque
from pathlib import Path
from PIL import Image, ImageDraw
import extra_art, sea_art

ROOT = Path(__file__).resolve().parent.parent
OVERWRITE, ARGS, _a = set(), [], sys.argv[1:]
while _a:
    if _a[0] == "--overwrite" and len(_a) > 1: OVERWRITE.add(_a[1]); _a = _a[2:]
    else: ARGS.append(_a[0]); _a = _a[1:]
if not [a for a in ARGS if not a.startswith("--")]: sys.exit(__doc__)
ARGS = [a for a in ARGS if not a.startswith("--")]
PACK = Path(ARGS[0]) / "PNG" / "32x32"
PREVIEW = Path(ARGS[1]) if len(ARGS) > 1 else None
KEPT = []                                                # maps that exist and were not written
T = 32                                                   # pixels in a tile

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
               "wreck_a", "wreck_b", "wreck_c", "wreck_prow", "wreck_stern", "wreck_keel", "wreck_distant",
               "flagship_mast", "flagship_mast_dark", "flagship_mizzen", "flagship_mizzen_dark",
               "flagship_stern_n", "flagship_stern_n_dark", "flagship_stern_s", "flagship_stern_s_dark",
               "green_lantern", "green_lantern_dark", "anchor", "pearl_crate", "empty_crate", "pearl_lamp", "deck_rail",
               "heart_pillar", "heart_pillar_lit", "abyssal_vent", "jade_lantern", "vault_door", "vault_gate", "vault_stairs_s", "sluice_tunnel_e", "drain_culvert_w", "sky_chart_stele",
               "treasure_pile", "empty_socket", "armor_stand", "coral_planter", "dragon_throne", "bookshelf_jade", "war_table",
               "reef_beast_skull", "reef_giant_sword", "reef_cliff_altar", "reef_cairn",
               "regalia_stand_staff", "regalia_stand_mail", "regalia_stand_boots", "regalia_stand_cap", "regalia_stand_empty",
               "straw_dummy", "war_drum", "sect_banner_red", "sect_banner_indigo", "baskets", "bonsai_pine", "writing_desk", "spear_rack"}
FLAT = {"pier_straight_h", "pier_straight", "pier_end", "pier_end_h", "lily_pads", "stone_bridge", "stone_bridge_long", "stone_bridge_ns", "sampan", "throne_carpet", "dragon_throne"}
TREES = {"coral_tree_red", "coral_tree_white", "coral_red_a", "coral_red_b", "coral_white_a", "coral_white_b", "coral_gold", "green_lantern", "green_lantern_dark", "pearl_lamp", "jade_lantern", "abyssal_vent",
         "flagship_mast", "flagship_mast_dark", "flagship_mizzen", "flagship_mizzen_dark",
         "armor_stand", "coral_planter", "reef_cairn", "reef_giant_sword",
         "reef_spire_small", "reef_spire_medium", "reef_spire_tall", "cave_spire_small", "cave_spire_medium", "cave_spire_tall", "bamboo_dense", "bamboo", "bamboo_sparse", "pine_tree", "willow_tree", "plum_tree"}
IMG = {k: {p.stem: Image.open(p).convert("RGBA") for p in sorted((ROOT / "assets" / k).glob("*.png"))} for k in ("props", "buildings")}
SOLID_PROPS |= extra_art.SOLID; TREES |= extra_art.NARROW; FLAT |= extra_art.FLAT
FOOT = {k: v["footprint_tiles"] for k, v in json.loads((PACK / "buildings/buildings.json").read_text()).items()} | sea_art.FOOTPRINT | extra_art.FOOTPRINT
WALLS = [w["name"] for w in json.loads((PACK / "atlas/walls.json").read_text())["pieces"]]
(ROOT / "assets/tiles/walls.json").write_text(json.dumps(WALLS))
WALL_H = Image.open(ROOT / "assets/tiles/walls.png").height

SEA, PLANK, HULL, HOLD = 448, 896, 902, 903     # terrain.png: the day tiles, the same tiles in sea colours, ship planks
class Map:
    def __init__(s, name, w, h, base, kind, music, ambient=1.0, seed=1, sea=False, boss_seals=False, sky=False):
        s.sea, s.boss_seals, s.sky, s.detail = sea, boss_seals, sky, {}
        s.name, s.w, s.h, s.kind, s.music, s.ambient = name, w, h, kind, music, ambient
        s.v = {(x, y): base for x in range(w + 1) for y in range(h + 1)}
        s.f = None; s.flood_if = None
        s.overlays = []           # (layer name, {(x, y): tile}, condition): ground that changes with the story, drawn over the ground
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
        def gap(v, x, y): return sum(v[c] == "cloud" for c in ((x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1))) >= 3    # the cloud sea: whoever stands over it falls
        base = [[1 if (x, y) in s.block else 0 if (x, y) in s.bridge else 2 if water(s.v, x, y) else 3 if gap(s.v, x, y) else 0 for x in range(s.w)] for y in range(s.h)]
        flood = None
        if s.f: flood = [[2 if water(s.f, x, y) and (x, y) not in s.bridge and base[y][x] == 0 else 0 for x in range(s.w)] for y in range(s.h)]
        return base, flood
    def reach(s, start, flooded=False, closed=(), links=()):
        """Cells that can be walked to from start. links: pairs of cells joined some other way, by a drifting cloud or a vault."""
        base, flood = s.grids()
        solid = {(int(o["x"]) + i, int(o["y"]) + j) for o in s.objects if o["p"].get("solid") for i in range(math.ceil(o["w"])) for j in range(math.ceil(o["h"]))}
        ok = lambda x, y: 0 <= x < s.w and 0 <= y < s.h and base[y][x] == 0 and not (flooded and flood[y][x]) and (x, y) not in solid and (x, y) not in closed
        assert ok(*start), (s.name, "start is blocked", start)
        seen, q = {start}, deque([start])
        jump = {}
        for a, b in links: jump.setdefault(a, []).append(b); jump.setdefault(b, []).append(a)
        while q:
            x, y = q.popleft()
            for n in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1), *jump.get((x, y), ())):
                if n not in seen and ok(*n): seen.add(n); q.append(n)
        return seen
    def check(s, start, ignore=(), flooded=False, links=()):
        seen = s.reach(start, flooded, links=links)
        for o in s.objects:
            if o["id"] in ignore or o["type"] in ("location", "area", "barrier"): continue
            cells = {(int(o["x"]) + i, int(o["y"]) + j) for i in range(-1, math.ceil(o["w"]) + 1) for j in range(-1, math.ceil(o["h"]) + 1)}
            if o["type"] == "enemy": cells = {(int(o["x"]), int(o["y"]))}
            if o["type"] == "exit":      # the player has to step into an exit, not stand beside it
                cells = {(int(o["x"]) + i, int(o["y"]) + j) for i in range(math.ceil(o["x"] + o["w"]) - int(o["x"])) for j in range(math.ceil(o["y"] + o["h"]) - int(o["y"]))}
            if not cells & seen: raise SystemExit(f"{s.name}: {o['id']} cannot be reached{' after the flood' if flooded else ''}")

    def save(s):
        base, flood = s.grids()
        cols = 16
        def prop_list(d): return [dict(name=k, type="bool" if isinstance(v, bool) else "int" if isinstance(v, int) else "float" if isinstance(v, float) else "string",
                                       value=json.dumps(v) if isinstance(v, (list, dict)) else v) for k, v in d.items()]
        G_COLL, G_WALL, G_PROP = 929, 933, 933 + len(WALLS)
        G_BUILD = G_PROP + len(IMG["props"])
        def collection(name, first, folder, imgs):
            return dict(firstgid=first, name=name, tilewidth=max(i.width for i in imgs.values()), tileheight=max(i.height for i in imgs.values()),
                        tilecount=len(imgs), columns=0, margin=0, spacing=0, objectalignment="bottomleft",
                        tiles=[dict(id=k, image=f"../assets/{folder}/{n}.png", imagewidth=i.width, imageheight=i.height) for k, (n, i) in enumerate(imgs.items())])
        def sheet(name, first, image, iw, ih, tw, th): return dict(firstgid=first, name=name, image=image, imagewidth=iw, imageheight=ih, tilewidth=tw, tileheight=th,
                                                                  tilecount=(iw // tw) * (ih // th), columns=iw // tw, margin=0, spacing=0)
        tilesets = [sheet("terrain", 1, "../assets/tiles/terrain.png", 16 * T, 58 * T, T, T), sheet("collision", G_COLL, "collision.png", 4 * T, T, T, T),
                    sheet("walls", G_WALL, "../assets/tiles/walls.png", len(WALLS) * T, WALL_H, T, WALL_H),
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
        for name, cells, cond in s.overlays: tiles(name, [cells.get((x, y), -1) + 1 for y in range(s.h) for x in range(s.w)], **{"if": cond})
        def group(name): layers.append(dict(id=len(layers) + 1, name=name, type="objectgroup", x=0, y=0, opacity=1, visible=True, draworder="topdown", objects=[])); return layers[-1]["objects"]
        sets = {k: list(v) for k, v in IMG.items()}
        def put(into, p):
            nonlocal oid
            if p["kind"] == "wall": gid, w, h = G_WALL + WALLS.index(p["name"]), T, WALL_H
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
                   properties=prop_list(dict(name=f"map.{s.name}", kind=s.kind, music=s.music, ambient=float(s.ambient), **({"sea": True} if s.sea else {}), **({"boss_seals": True} if s.boss_seals else {}), **({"sky": True} if s.sky else {}))))
        out = ROOT / "maps" / f"{s.name}.tmj"
        if out.exists() and s.name not in OVERWRITE: KEPT.append(s.name)        # edited in Tiled: never overwritten unasked
        else: out.write_text(json.dumps(doc, separators=(",", ":")))
        if PREVIEW: s.preview(base, flood)
        print(f"{s.name}: {s.w}x{s.h}, {len(s.props)} props, {sum(o['type'] == 'enemy' for o in s.objects)} enemies")

    def preview(s, base, flood):
        sheet = Image.open(ROOT / "assets/tiles/terrain.png").convert("RGBA")
        wall_sheet = Image.open(ROOT / "assets/tiles/walls.png").convert("RGBA")
        wall_items = []
        for (x, y) in s.walls:
            letters = "".join(c for c, d in (("N", (0, -1)), ("E", (1, 0)), ("S", (0, 1)), ("W", (-1, 0))) if (x + d[0], y + d[1]) in s.walls)
            name = f"wall_{letters}" if letters else "wall_post"
            if name == "wall_EW" and random.Random(f"{x}{y}").random() < .25: name = "wall_EW_s1"
            wall_items.append(dict(kind="wall", name=name, x=x + .5, y=y + 1, flat=False, cond=None))
        for suffix, v in (("", s.v), ("_flood", s.f)):
            if v is None: continue
            im = Image.new("RGBA", (s.w * T, s.h * T))
            for y in range(s.h):
                for x in range(s.w):
                    g = s.detail.get((x, y), s.tile(v, x, y)); im.paste(sheet.crop((g % 16 * T, g // 16 * T, g % 16 * T + T, g // 16 * T + T)), (x * T, y * T))
            fresh = {"==": lambda v: v == 0, "!=": lambda v: v != 0, "<": lambda v: v > 0}
            shown = lambda p: not s.sea or all("flag" not in c or fresh.get(c.get("op"), lambda v: v <= 0)(c.get("value", 1)) for c in p["cond"] or [])      # the sea as the player first sees it
            for p in sorted(list(filter(shown, s.props)) + wall_items, key=lambda p: (not p["flat"], p["y"])):
                if p["kind"] == "wall":
                    wi = WALLS.index(p["name"]); i = wall_sheet.crop((wi * T, 0, wi * T + T, WALL_H))
                else:
                    i = IMG[p["kind"] + "s"][p["name"]]
                im.alpha_composite(i, (max(0, round(p["x"] * T - i.width / 2)), max(0, round(p["y"] * T - i.height))))
            d = ImageDraw.Draw(im, "RGBA")
            for y in range(s.h):
                for x in range(s.w):
                    if base[y][x] == 1 and "--solid" in sys.argv: d.rectangle((x * T, y * T, x * T + T - 1, y * T + T - 1), fill=(255, 0, 0, 50))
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
PEACE, NO_PEACE = outcome(2), [{"flag": OUTCOME, "op": "!=", "value": 2}]
WHISKER_STAYS = [{"flag": "demons.infamy", "op": "<", "value": 40}]                     # Old Whisker will not live beside a traitor to the clans
HERMIT_HOME = [{"flag": "heaven.demand.hermit", "op": "==", "value": 0}]                 # handed to Heaven (1) or warned away (2), he is gone
ARREST_WAITS = [{"stage": ["sea_throne", "complete"], "op": "=="}, {"flag": "sky.arrival", "op": "==", "value": 0}]
def river_folk(m, id_, kind, x, y, dialogue="river_folk", dir=0, **p):
    """One of Old Whisker's people: an enemy, until the player makes peace with him. Then the same one stands there and talks."""
    m.enemy(id_, kind, x, y, **{"if": NO_PEACE}, **p)
    m.obj("npc", id_ + "_friend", x, y, sprite=kind, dialogue=dialogue, dir=dir, stands_for=id_, **{"if": PEACE})
# The Dragon King's own soldiers leave the player alone until he is angry. Then every one of them attacks on sight, in the city and outside it.
ANGRY, NOT_ANGRY = ([{"reputation": "dragon", "op": op, "value": -50}] for op in ("<=", ">"))
def royal_guard(m, id_, kind, x, y, dialogue, dir=0, sprite=None, cond=(), group=""):
    """A soldier who talks. When the Dragon King is angry, the same one stands there and fights."""
    m.obj("npc", id_, x, y, sprite=sprite or kind, dialogue=dialogue, dir=dir, stands_for=id_ + "_foe", **{"if": NOT_ANGRY + list(cond)})
    m.enemy(id_ + "_foe", kind, x, y, **({"group": group} if group else {}), **{"if": ANGRY + list(cond)})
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
    m.prop("lotus_cluster_a", 29.5, 13.5, cond=FREED); m.prop("lotus_cluster_b", 35.0, 13.8, cond=FREED)
    m.prop("mossy_boulder", 32.4, 24.6)
    m.obj("sign", "stone_egg", 31.5, 24, 2, 1, dialogue="stone_egg")
    m.obj("entry", "start", 32, 27, dir=0)
    m.obj("npc", "old_ape", 36, 16, sprite="old_monkey", dialogue="old_ape", dir=7)
    m.obj("npc", "scout_monkey", 38, 26, sprite="tribe_monkey", dialogue="scout_monkey", dir=6)
    m.obj("npc", "young_monkey", 29, 17, sprite="tribe_monkey", dialogue="young_monkey", dir=4, **{"if": BEFORE_SAFE})
    m.obj("npc", "whisker_guard", 34, 35, sprite="catfish", dialogue="catfish_ally", dir=0, **{"if": PEACE + WHISKER_STAYS + [{"stage": ["stolen_river", s], "op": "!="} for s in ("river_freed", "complete")]})   # moves to the cave when the quest ends
    m.obj("shrine", "mountain_shrine", 26, 19, prop="bronze_ding")
    m.block |= {(25, 19), (26, 19)}
    m.obj("location", "falls", 24, 10, 16, 12, text="location.falls")
    # hut village and peach grove
    m.prop("bamboo_hut", 17, 20, "building"); m.prop("bamboo_hut", 12, 25, "building"); m.prop("straw_dummy", 22.5, 25); m.prop("straw_dummy", 24.5, 26)
    m.prop("monkey_treehouse", 15, 15.5, "building"); m.prop("monkey_treehouse", 9.5, 21, "building")
    m.prop("mountain_pavilion", 44, 15, "building")
    m.prop("baskets", 15, 22); m.prop("jar_large", 19.5, 21); m.prop("bench", 20, 24, solid=False)
    m.prop("campfire_lit", 16.5, 24.2); m.prop("firewood_pile", 13.5, 21.5)
    m.prop("fruit_basket_peaches", 20.5, 20.5, solid=False); m.prop("fruit_basket_peaches", 28.2, 18.8, solid=False); m.prop("fruit_basket_peaches", 35.5, 18.2, solid=False)
    m.prop("stone_milepost", 29.5, 39.2)
    m.obj("chest", "hut_chest", 9, 27, effects=[{"item": ["peach", 2]}, {"pearls": 15}])
    for x, y in ((50, 22), (54, 20), (57, 24), (52, 26), (48, 37), (52, 39), (56, 36), (45, 33), (15, 35), (11, 38), (18, 39)): m.prop("plum_tree", x + .5, y)
    m.prop("immortal_peach_tree", 52.5, 23.0); m.prop("immortal_peach_tree", 46.5, 35.5)
    for px, py in ((48.5, 19.5), (56.5, 21.5), (55.5, 33.5), (13.5, 32.5), (19.5, 35.5)): m.prop("peach_tree_fruiting", px, py)
    for ax, ay in ((25.5, 15.0), (38.5, 15.0), (42.5, 23.0), (47.5, 29.0), (20.5, 33.0)): m.prop("shrub_azalea", ax, ay, solid=False)
    for hx, hy in ((23.0, 14.0), (41.0, 17.5), (50.0, 28.5), (12.0, 31.0)): m.prop("herb_lingzhi", hx, hy, solid=False)
    m.enemy("grove_tiger", "tiger", 50, 35)
    m.enemy("west_tiger", "tiger", 15, 37)
    m.obj("chest", "grove_chest", 57, 39, effects=[{"item": ["peach", 1]}, {"pearls": 25}])
    m.obj("sign", "south_path_sign", 34, 38, prop="shop_sign_tall", dialogue="south_path_sign")
    m.obj("exit", "to_scroll", 28, 46.9, 9, 1.1, target="scroll", entry="flower_fruit_mountain")
    m.obj("entry", "from_scroll", 32, 43, dir=4)
    m.obj("area", "raid_begins", 24, 30, 18, 14, effects=[{"stage": ["stolen_river", "raid"]}, {"message": "message.raid_begins"}], **{"if": stage("river_freed")})
    raid = lambda i, k, x, y, c=[]: m.enemy(f"raid_{i}", k, x, y, group="mountain_raid", once=True, **{"if": stage("raid") + c})
    raid(1, "tiger", 31, 33); raid(2, "tiger", 26, 29); raid(3, "river_archer", 36, 30, NO_PEACE); raid(10, "tiger", 36, 30, PEACE)
    raid(4, "tiger", 22, 30, outcome(1)); raid(5, "river_archer", 25, 24, outcome(1)); raid(6, "shield_guard", 33, 22, outcome(1)); raid(7, "eel_captain", 30, 20, outcome(1))
    raid(8, "catfish_deceived", 31, 21, outcome(3)); raid(9, "river_archer", 25, 23, outcome(3))
    # the arrest: Captain Lei and three celestial guards wait at the path fork once the sea is steadied
    m.obj("npc", "captain_lei", 32, 32, sprite="captain_lei", dialogue="captain_lei", group="lei_arrest", dir=0, **{"if": ARREST_WAITS})
    m.enemy("lei_foe", "captain_lei", 32, 32, group="lei_arrest", waits=True, once=True, **{"if": ARREST_WAITS})
    for i, (x, y) in enumerate(((29, 33), (35, 33), (32, 35)), 1):
        m.obj("npc", f"arrest_guard_{i}", x, y, sprite="celestial_guard", dialogue="arrest_guard", group="lei_arrest", dir=0, **{"if": ARREST_WAITS})
        m.enemy(f"arrest_foe_{i}", "celestial_guard", x, y, group="lei_arrest", waits=True, once=True, **{"if": ARREST_WAITS})
    # the cliff path behind the huts climbs to the hermit's cliffs
    m.reserve(lambda x, y: 3 <= x <= 11 and 18 <= y <= 22)
    m.obj("exit", "to_cliffs", 2.6, 19, 1.4, 3, target="hermit_cliffs", entry="start", **{"if": [{"stage": ["sea_throne", "complete"], "op": "=="}]})
    m.obj("entry", "from_cliffs", 6, 20.5, dir=2)
    m.obj("sign", "cliff_path", 8, 19, prop="shop_sign_tall", dialogue="cliff_path")
    # what the patrons are owed shows at home
    PATRON = lambda f, n=2: [{"flag": f, "op": ">=", "value": n}]
    crab_post = PATRON("dragon.debt") + [{"flag": "dragon.refusals", "op": "==", "value": 0}]
    m.obj("npc", "crab_post_guard", 38, 14, sprite="crab_soldier", dialogue="crab_post", dir=6, **{"if": crab_post})
    m.prop("sect_banner_red", 39.6, 13.6, cond=crab_post)
    for x, y in ((14.6, 19.6), (19.4, 19.6), (9.6, 24.6)): m.prop("celestial_banner", x, y, cond=PATRON("heaven.debt"))
    m.prop("sampan", 29, 13.8, cond=PATRON("patron.tithe", 1)); m.prop("pearl_crate", 26.4, 14.6, cond=PATRON("patron.tithe", 1))
    m.obj("npc", "overseer", 35, 25, sprite="court_official", dialogue="overseer", dir=4, **{"if": PATRON("heaven.overseer", 1)})
    m.obj("npc", "dragon_herald", 37, 29, sprite="crab_collector", dialogue="dragon_herald", dir=6, **{"if": PATRON("dragon.demand_pending", 1)})
    m.obj("npc", "heaven_herald", 27, 29, sprite="celestial_guard", dialogue="heaven_herald", dir=2, **{"if": PATRON("heaven.demand_pending", 1)})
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
    m.prop("stone_watchtower", 44.5, 44.5, "building")
    m.prop("wooden_barricade", 48.5, 41.0); m.prop("wooden_barricade", 63.5, 41.0)
    m.prop("bandit_brazier", 53.4, 38.0); m.prop("bandit_brazier", 58.6, 38.0)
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
    m.enemy("stele_tiger", "tiger", 21, 46, group="stele"); river_folk(m, "stele_guard", "shield_guard", 13, 47, group="stele"); m.enemy("bamboo_tiger", "tiger", 28, 53); river_folk(m, "bamboo_archer", "river_archer", 20, 58)
    m.enemy("hidden_tiger_1", "tiger", 27, 26, group="hidden"); m.enemy("hidden_tiger_2", "tiger", 30, 25, group="hidden")
    m.obj("chest", "bamboo_chest", 10, 62, effects=[{"pearls": 40}, {"item": ["peach", 1]}])
    # the islet needs the growing staff
    m.obj("gap", "islet_out", 21, 15, 4, 2, to_x=22.5 * T, to_y=11.7 * T); m.obj("gap", "islet_back", 21, 11, 3, 1, to_x=23 * T, to_y=17.8 * T)
    m.obj("chest", "islet_chest", 21, 9, effects=[{"item": ["jade_pendant", 1]}, {"pearls": 60}])

    # --- town, west bank
    m.prop("inn", 41, 62, "building"); m.prop("house_a", 52, 61, "building"); m.prop("teahouse", 40, 70, "building")
    m.prop("well", 46.5, 67); m.prop("market_stall", 50, 66.6); m.prop("noodle_stall", 42.5, 75.4); m.prop("tea_table", 45, 72); m.prop("rice_sacks", 51.5, 64); m.prop("jar_large", 37.5, 64)
    m.prop("pole_lantern", 45.4, 62.4); m.prop("pole_lantern", 48.6, 62.4); m.prop("lantern_string", 47, 61.5, overhead=True)
    m.obj("npc", "merchant_bixi", 49, 67, sprite="merchant", dialogue="merchant_bixi", dir=0)
    m.obj("npc", "scribe_wen", 42, 71, sprite="scribe", dialogue="scribe_wen", dir=0); m.prop("writing_desk", 44, 71.6)
    m.obj("npc", "town_guard", 45, 58, sprite="town_guard", dialogue="town_guard", dir=2)
    m.obj("shrine", "town_shrine", 49, 73, prop="bronze_ding"); m.block |= {(48, 73), (49, 73)}
    m.obj("sign", "crossroads_sign", 50, 55, prop="shop_sign_tall", dialogue="crossroads_sign")
    m.prop("shop_pottery", 38.5, 78, "building"); m.prop("house_b", 52, 78, "building")
    m.prop("tea_awning", 46.5, 75.8); m.prop("village_notice_board", 48.8, 58.5); m.prop("fruit_basket_peaches", 50.2, 68.5, solid=False); m.prop("stone_milepost", 43.2, 84.0)
    # --- town, east bank
    m.prop("sect_hall", 70, 63.5, "building"); m.prop("house_b", 78, 67, "building"); m.prop("blacksmith", 66, 74, "building"); m.prop("house_a", 75, 76, "building")
    m.prop("river_granary", 78.5, 60.0, "building"); m.prop("ferry_moon_gate", 82.0, 69.0, "building"); m.block -= {(81, 68), (82, 68), (83, 68), (81, 69), (82, 69), (83, 69)}
    m.prop("stone_millstone", 64.5, 64.5); m.prop("firewood_pile", 63.5, 76.5); m.prop("penjing_large", 73.5, 64.5)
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
    river_folk(m, "wood_guard", "shield_guard", 96, 42, group="shrine_door"); river_folk(m, "wood_archer_1", "river_archer", 101, 42, group="shrine_door")
    river_folk(m, "wood_archer_2", "river_archer", 92, 56); m.enemy("wood_tiger_1", "tiger", 95, 58); m.enemy("wood_tiger_2", "tiger", 86, 58); m.enemy("wood_tiger_3", "tiger", 102, 68)
    m.obj("shrine", "woods_shrine", 91, 48, prop="bronze_ding"); m.block |= {(90, 48), (91, 48)}
    for x, y in ((102, 53), (103, 53), (104, 53), (105, 53), (106, 53), (102, 54), (102, 55), (102, 56), (106, 54), (106, 55), (106, 56), (103, 57), (105, 57)): m.prop("rock_large", x + .5, y + 1)
    m.reserve(lambda x, y: 101 <= x <= 107 and 53 <= y <= 59)
    m.obj("barrier", "boulder", 104, 57, solid=True, prop="mossy_boulder", dialogue="boulder", **{"if": [{"flag": "river.boulder_moved", "op": "==", "value": 0}]})
    m.obj("chest", "boulder_chest", 104, 54, effects=[{"item": ["red_beads", 1]}, {"pearls": 30}])

    # --- Gao's landing
    m.prop("pier_house", 87, 11, "building"); m.prop("drying_rack", 90, 13); m.prop("sampan", 80.5, 9)
    m.prop("fish_drying_rack", 91.5, 10.5); m.prop("fish_drying_rack", 93.5, 14.5); m.prop("campfire_lit", 84.5, 10.5); m.prop("firewood_pile", 91.0, 8.2)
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
    m.prop("lotus_cluster_a", 22.5, 13.5); m.prop("lotus_cluster_b", 26.0, 11.2); m.prop("lotus_cluster_a", 47.5, 12.2)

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
    river_folk(m, "eel_captain", "eel_captain", 20, 11, "river_captain", once=True, group="shrine_hall")
    river_folk(m, "shrine_archer", "river_archer", 11, 15, group="shrine_entry", dir=2); river_folk(m, "shrine_guard", "shield_guard", 28, 14, group="shrine_entry", dir=6)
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
    for i, (k, x, y) in enumerate(foes, 1):
        if k in ("river_archer", "shield_guard"):       # after the peace Old Whisker's people stay off the road, and tigers move in
            m.enemy(f"foe_{i}", k, x, y, group="ambush", **{"if": NO_PEACE}); m.enemy(f"foe_{i}_tiger", "tiger", x, y, group="ambush", **{"if": PEACE})
        else: m.enemy(f"foe_{i}", k, x, y, group="ambush")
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
    m.obj("npc", "hermit", 20, 12, sprite="wanderer", dialogue="hermit", dir=0, **{"if": HERMIT_HOME})   # Heaven may take him, or he may leave
    m.obj("chest", "hermit_chest", 29, 14, effects=[{"item": ["old_coin", 1]}])
    m.obj("shrine", "hermit_shrine", 12, 15, prop="bronze_ding", **{"if": HERMIT_HOME}); m.block |= {(11, 15), (12, 15)}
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
    m.f, m.flood_if = low, flag("sea.entered") + unset("sea.steadied")
    m.reserve(lambda x, y: room(x + .5, y + .5) > 1.5 or pool(x + .5, y + .5, 15) < 1)
    m.prop("stone_chair", 18.5, 6); m.obj("sign", "stone_chair", 17.5, 5, 2, 1, dialogue="stone_chair"); m.block |= {(17, 5), (18, 5), (19, 5)}
    m.prop("cave_mural", 8.5, 5); m.obj("sign", "cave_mural", 7.5, 4, 2, 1, dialogue="cave_mural"); m.block |= {(x, 4) for x in range(7, 11)}
    m.obj("npc", "grandmother_mo", 14, 11, sprite="white_monkey", dialogue="grandmother_mo", dir=1)
    m.obj("npc", "young_monkey", 21, 12, sprite="tribe_monkey", dialogue="cave_young_monkey", dir=2, **{"if": SAFE})
    for i, (x, y) in enumerate(((9, 9), (11, 14)), 1): m.obj("npc", f"cave_tribe_{i}", x, y, sprite="tribe_monkey", dialogue="cave_tribe", dir=1, **{"if": SAFE})
    m.obj("npc", "whisker_guard", 21, 16, sprite="catfish", dialogue="whisker_pool", dir=2, **{"if": PEACE + WHISKER_STAYS + stage("complete")})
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
    stream("stream_lesson", 20, 20, 18, 3, 1, 0, unset("sea.steadied"))
    m.enemy("arch_1", "reef_raider", 48, 21, group="arch"); m.enemy("arch_2", "reef_raider", 48, 25, group="arch"); m.enemy("arch_eel", "reef_eel", 45, 22, group="arch")
    m.reserve(lambda x, y: 28 <= x < 52 and 28 <= y < 42)                                   # the sand flat stays open
    m.enemy("flat_eel_1", "reef_eel", 36, 34, group="flat_eels"); m.enemy("flat_eel_2", "reef_eel", 45, 37, group="flat_eels")
    m.enemy("shallows_eel_1", "reef_eel", 12, 30); m.enemy("shallows_eel_2", "reef_eel", 22, 34)
    m.enemy("shallows_raider_1", "reef_raider", 60, 46); m.enemy("shallows_raider_2", "reef_raider", 34, 24); m.enemy("shallows_raider_3", "reef_raider", 52, 44)
    royal_guard(m, "shallows_guard_1", "crab_soldier", 27, 15, "shallows_patrol", 6); royal_guard(m, "shallows_guard_2", "crab_soldier", 29, 17, "shallows_patrol", 7)
    m.obj("point", "eel_post", 17, 38); m.obj("point", "raider_post", 70, 45)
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
    m.enemy("road_raider_1", "reef_raider", 55, 60, group="road_raiders", **{"if": away}); m.enemy("road_raider_2", "raider_harpooner", 59, 62, group="road_raiders", **{"if": away}); m.enemy("road_eel", "reef_eel", 62, 64, group="road_raiders", **{"if": away})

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
    m.prop("coral_gazebo", 112.0, 23.5, "building"); m.prop("coral_gazebo", 93.5, 42.5, "building")
    for ox, oy in ((92.0, 28.5), (115.5, 45.0), (101.0, 49.0), (115.0, 21.5)): m.prop("oyster_bed", ox, oy, solid=False)
    for ax, ay, an in ((91.0, 37.5, "giant_anemone_pink"), (108.5, 22.0, "giant_anemone_gold"), (118.5, 35.0, "giant_anemone_pink"), (95.5, 51.5, "giant_anemone_gold"), (104.5, 52.5, "giant_anemone_pink"), (44.0, 26.0, "giant_anemone_pink"), (56.0, 38.0, "giant_anemone_gold")):
        m.prop(an, ax, ay, solid=False)
    m.prop("fish_drying_rack", 109.5, 48.0); m.prop("jade_lamp_short", 102.0, 26.0); m.prop("jade_lamp_short", 108.0, 26.0)
    m.obj("npc", "auntie_gui", 106, 26, sprite="turtle_elder", dialogue="auntie_gui", dir=0)
    m.obj("npc", "diver_zhu", 92, 48, sprite="turtle_diver", dialogue="diver_zhu", dir=6, **{"if": [{"flag": "dragon.demand.tax", "op": "!=", "value": 2}]})   # gone to the Rogue Camp if the player paid the palace's tax for it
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
    m.obj("barrier", "keel_door", 109, 58, 3, 1, solid=True, prop="reef_boulder_b", dialogue="keel_door", **{"if": unset("sea.keel_tunnel")})
    for y in range(57, 70, 3): m.prop("kelp_mid", 108.6, y, solid=False); m.prop("kelp_mid", 112.4, y + 1, solid=False)

    # --- the Drowned Fleet
    m.obj("shade", "fleet_gloom", 0, 66, 128, 62, ambient=.84); m.obj("location", "drowned_fleet", 34, 72, 80, 50, text="location.drowned_fleet")
    crew = unset("sea.fleet.roll_read") + [{"flag": ADMIRAL, "op": "<", "value": 2}]
    m.enemy("hull_sailor_1", "drowned_sailor", 69, 74, group="hull_gate", **{"if": crew}); m.enemy("hull_sailor_2", "drowned_sailor", 75, 74, group="hull_gate", **{"if": crew}); m.enemy("hull_sailor_3", "drowned_sailor", 72, 76, group="hull_gate", **{"if": crew}); m.enemy("hull_raider", "reef_raider", 72, 71, group="hull_gate", **{"if": away})
    m.enemy("row_sailor_1", "drowned_sailor", 40, 97, group="wreck_row", **{"if": crew}); m.enemy("row_sailor_2", "drowned_sailor", 45, 102, group="wreck_row", **{"if": crew}); m.enemy("row_sailor_3", "drowned_sailor", 48, 98, group="wreck_row", **{"if": crew}); m.enemy("row_eel", "reef_eel", 41, 104, group="wreck_row")
    m.enemy("shallows_sailor_1", "drowned_sailor", 48, 52, **{"if": crew}); m.enemy("shallows_sailor_2", "drowned_sailor", 38, 48, **{"if": crew})
    m.enemy("efleet_sailor_1", "drowned_sailor", 96, 86, group="east_fleet", **{"if": crew}); m.enemy("efleet_sailor_2", "drowned_sailor", 101, 90, group="east_fleet", **{"if": crew}); m.enemy("efleet_raider", "reef_raider", 93, 91, group="east_fleet", **{"if": away})
    m.enemy("sfleet_sailor_1", "drowned_sailor", 51, 93, group="south_fleet", **{"if": crew}); m.enemy("sfleet_sailor_2", "drowned_sailor", 48, 106, group="south_fleet", **{"if": crew}); m.enemy("sfleet_eel", "reef_eel", 54, 113, group="south_fleet")
    m.enemy("nfleet_sailor_1", "drowned_sailor", 82, 82, group="north_fleet", **{"if": crew}); m.enemy("nfleet_sailor_2", "drowned_sailor", 86, 86, group="north_fleet", **{"if": crew})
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
    # Colossal curved flagship bow + carved gilded dragon figurehead attaching flush to west edge (x=59)
    m.prop("flagship_prow", 57.3, 113.7, solid=False)
    prow_cells = ({(58, y) for y in range(99, 113)} | {(57, y) for y in range(100, 112)}
                  | {(56, y) for y in range(102, 110)} | {(55, y) for y in range(104, 108)})
    m.block |= prow_cells; m.keep |= {(x + a, y + b) for x, y in prow_cells for a in (-1, 0, 1) for b in (-1, 0, 1)}
    # Twin ornate imperial stern quarter-towers flanking the open east gangway (y=103..105 stays walkable)
    m.prop("flagship_stern_n", 97.2, 102.6, cond=lit, solid=False); m.prop("flagship_stern_n_dark", 97.2, 102.6, cond=dark, solid=False)
    m.prop("flagship_stern_s", 97.2, 112.4, cond=lit, solid=False); m.prop("flagship_stern_s_dark", 97.2, 112.4, cond=dark, solid=False)
    m.keep |= {(x, y) for x in range(95, 100) for y in range(97, 114)}
    # Monumental Treasure-Ship mainmast & stern mizzen mast with bamboo-batten sails
    m.prop("flagship_mast", 73, 97.6, cond=lit); m.prop("flagship_mast_dark", 73, 97.6, cond=dark)
    m.prop("flagship_mizzen", 91.5, 98.8, cond=lit); m.prop("flagship_mizzen_dark", 91.5, 98.8, cond=dark)
    def lantern(x, y): m.prop("green_lantern", x, y, cond=lit); m.prop("green_lantern_dark", x, y, cond=dark)
    for x, y in ((61, 99.6), (85.4, 99.6), (61, 111.4), (85.4, 111.4), (95, 100.6), (95, 110.4)): lantern(x, y)
    # Flagship & seabed naval ordnance: cannons, helms, verdigris bells, chained buoys & sunken cargo
    for cx, cy in ((88.5, 100.5), (94.0, 100.5), (88.5, 109.5), (94.0, 109.5), (50.0, 91.0), (91.5, 82.0)): m.prop("ship_cannon", cx, cy)
    m.prop("ship_wheel", 92.5, 100.2); m.prop("ship_wheel", 58.0, 86.0)
    m.prop("sunken_bell", 88.5, 97.6); m.prop("sunken_bell", 88.0, 94.0)
    for mx, my in ((38.0, 88.0), (56.5, 118.0), (98.0, 108.0), (84.0, 76.0)): m.prop("sea_mine_chain", mx, my)
    quiet = unset(ADMIRAL)
    m.obj("npc", "admiral_npc", 73, 104, sprite="ghost_admiral", dialogue="ghost_admiral", group="ghost_admiral", dir=0, **{"if": quiet})
    m.obj("area", "flagship_deck", 60, 98.4, 26, 13.4, dialogue="ghost_admiral", group="ghost_admiral", **{"if": quiet})
    m.enemy("admiral", "ghost_admiral", 73, 104, group="ghost_admiral", waits=True, once=True, **{"if": quiet})
    for i, (x, y) in enumerate(((63, 101), (82, 101), (63, 109), (82, 109), (67, 101), (78, 109)), 1): m.enemy(f"deck_sailor_{i}", "drowned_sailor", x, y, group="deck_crew", waits=True, **{"if": quiet + unset("sea.fleet.roll_read")})
    # only along the rails, in opposite directions: the middle of the deck stays calm, so he can always be reached
    m.obj("current", "deck_current", 60, 98, 26, 3, flow_x=1.0, flow_y=0.0, boss="ghost_admiral"); m.obj("current", "deck_current_south", 60, 109, 26, 3, flow_x=-1.0, flow_y=0.0, boss="ghost_admiral")
    m.obj("barrier", "deck_gate", 72, 111.4, 3, .6, solid=True, dialogue="deck_gate", **{"if": quiet})
    for x in (72, 73, 74): m.prop("deck_rail", x + .5, 112.4, cond=quiet, solid=False)
    # behind him, the pillar and the edge of the deep: only his deck leads there
    rocks([(x, y) for x in range(63, 85) for y in range(114, 128) if x in (63, 84)] + [(x, 114) for x in range(64, 84) if x not in (71, 72, 73, 74, 75)])
    m.block |= {(x, 113) for x in (70, 71, 75, 76)}
    m.reserve(lambda x, y: 64 <= x <= 83 and 113 <= y <= 126)
    m.obj("sign", "pillar_fleet", 73, 117, solid=True, prop="iron_pillar", dialogue="pillar_fleet", **{"if": unset("sea.pillar.fleet")}); m.obj("sign", "pillar_fleet_turned", 73, 117, solid=True, prop="iron_pillar_turned", dialogue="pillar_fleet", **{"if": flag("sea.pillar.fleet")})
    stream("stream_deep", 64, 119, 20, 5, 0, -4, unset("sea.pillar.fleet"))
    m.obj("exit", "to_deep_sea", 68, 126.5, 10, 1.4, target="deep_sea", entry="from_upper_sea")
    m.obj("entry", "from_deep_sea", 73, 124.5, dir=4)
    # Shen, the burner, the tax boat
    m.obj("npc", "sailor_shen", 48, 86, sprite="sailor_shen", dialogue="sailor_shen", dir=0, **{"if": unset("sea.shen.rest")}); m.prop("green_lantern", 46.5, 86.6, cond=unset("sea.shen.rest")); m.prop("green_lantern_dark", 46.5, 86.6, cond=flag("sea.shen.rest"))
    m.obj("shrine", "lantern_shrine", 66, 84, prop="bronze_ding"); m.block |= {(65, 84), (66, 84)}; lantern(68.5, 84.6)
    m.prop("wreck_c", 99, 81); m.obj("sign", "tax_boat", 98, 81, 2, 1, dialogue="tax_boat"); m.obj("chest", "captain_chest", 104, 82, effects=[{"pearls": 60}, {"item": ["peach", 2]}])
    # the western wreck, open only to the staff
    rocks([(x, y) for x in range(31, 39) for y in range(108, 116) if x in (31, 38) or y in (108, 115)]); m.reserve(lambda x, y: 31 <= x <= 42 and 108 <= y <= 115)
    m.obj("chest", "mast_chest", 34, 111, effects=[{"pearls": 50}])
    m.obj("gap", "mast_out", 39, 110, 2, 4, to_x=36.5 * T, to_y=113 * T); m.obj("gap", "mast_back", 36, 111, 2, 3, to_x=40.6 * T, to_y=113 * T)
    # --- The 40-Ship Imperial Armada (1 colossal Flagship + 39 distinct wrecks in battle formation)
    # Reserve navigable lanes: north approach, Shen's cove, east stern boarding, keel tunnel & lantern shrine
    m.keep |= {(x, y) for x in range(46, 51) for y in range(85, 90)}           # Sailor Shen
    m.keep |= {(x, y) for x in range(64, 70) for y in range(82, 87)}           # Lantern Shrine
    m.keep |= {(x, y) for x in range(96, 103) for y in range(101, 107)}        # Flagship east stern gangway
    m.keep |= {(x, y) for x in range(107, 114) for y in range(69, 77)}         # Keel tunnel mouth
    m.keep |= {(x, y) for x in range(27, 34) for y in range(69, 76)}           # South stream mouth
    # 1. Playable basin squadrons in disciplined naval echelons (29 wrecks + tax_boat = 30 in-basin wrecks)
    fleet_plan = [
        # Vanguard line (North, flanking hull gate & tax boat cove)
        ("wreck_a", 37, 75), ("wreck_b", 48, 74), ("wreck_prow", 58, 75), ("wreck_stern", 63, 74),
        ("wreck_b", 81, 74), ("wreck_a", 91, 75), ("wreck_prow", 104, 75), ("wreck_distant", 115, 76),
        # Port / Western Flank Squadron (dense staggered columns west of flagship)
        ("wreck_stern", 30, 82), ("wreck_a", 41, 82), ("wreck_keel", 55, 82),
        ("wreck_b", 30, 90), ("wreck_prow", 41, 90), ("wreck_c", 52, 89),
        ("wreck_distant", 29, 98), ("wreck_stern", 52, 101),
        ("wreck_a", 47, 111), ("wreck_keel", 52, 116),
        # Center Escort Line (flanking lantern shrine & flagship approach)
        ("wreck_b", 76, 84), ("wreck_a", 86, 91), ("wreck_prow", 61, 91),
        # Starboard / Eastern Flank Squadron (flanking eastern approach & flagship stern)
        ("wreck_a", 105, 86), ("wreck_distant", 115, 85),
        ("wreck_b", 104, 95), ("wreck_stern", 114, 94),
        ("wreck_keel", 107, 105), ("wreck_c", 115, 106),
        ("wreck_a", 104, 115), ("wreck_b", 114, 117),
        # Rear Guard / Southern Rim (flanking Deep Sea trench gate)
        ("wreck_b", 30, 122), ("wreck_a", 41, 123), ("wreck_prow", 51, 123), ("wreck_keel", 59, 122),
        ("wreck_stern", 89, 122), ("wreck_a", 99, 123), ("wreck_b", 110, 123),
    ]
    placed_wrecks = 1  # tax_boat already placed at (99, 81)
    for kind, fx, fy in fleet_plan:
        hw = max(2, IMG["props"][kind].width // (2 * T))
        cells = {(fx + a, fy + b) for a in range(-hw, hw + 1) for b in (-1, 0)}
        if cells & m.keep or cells & m.block or seg(fx, fy, [(72, 70), (72, 80), (68, 88), (67, 98)]) < 5: continue
        m.prop(kind, fx, fy + .8)
        if placed_wrecks % 2 == 0 or kind in ("wreck_a", "wreck_b", "wreck_stern"):
            lx = fx + (hw + .6 if placed_wrecks % 2 else -(hw + .6))
            if (int(lx), fy) not in m.block and (int(lx), fy) not in m.keep: lantern(lx, fy + .9)
        m.keep |= {(fx + a, fy + b) for a in range(-hw - 1, hw + 2) for b in (-2, -1, 0, 1)}
        placed_wrecks += 1
    # 2. Outer Abyssal Horizon Echelon (phantom wrecks looming in the dark outer rim so all 40 ships fill the horizon!)
    horizon_plan = [
        ("wreck_distant", 23, 76), ("wreck_keel", 23, 88), ("wreck_distant", 23, 101), ("wreck_prow", 24, 114),
        ("wreck_distant", 119, 79), ("wreck_distant", 120, 92), ("wreck_keel", 119, 106), ("wreck_distant", 119, 119),
        ("wreck_distant", 36, 68), ("wreck_distant", 95, 68),
    ]
    for kind, fx, fy in horizon_plan:
        if placed_wrecks >= 39: break
        m.prop(kind, fx, fy + .8, solid=False)
        lantern(fx + 2.4, fy + .9)
        placed_wrecks += 1
    print(f"upper_sea: {placed_wrecks} wrecks and the flagship ({placed_wrecks + 1} ships total)")
    for x, y in ((62, 93), (80, 92), (54, 108), (101, 107), (44, 78), (93, 86), (36, 119), (106, 110)):
        if (int(x), int(y)) not in m.block: m.prop("anchor", x, y)
    for x, y, cr in ((43, 85, "empty_crate"), (79, 89, "empty_crate"), (97, 84, "pearl_crate"), (102, 100, "empty_crate"), (55, 112, "empty_crate"), (93, 119, "pearl_crate")):
        if (int(x), int(y)) not in m.block: m.prop(cr, x, y)

    # --- greenery, or what passes for it
    paved = lambda x, y: 93 <= x <= 116 and 27 <= y <= 42 or 99 <= x <= 109 and 20 <= y <= 49 or x >= 114 and 28 <= y <= 34
    m.scatter(["coral_tree_white", "coral_white_a", "coral_white_b", "reef_spire_small"], .10, lambda x, y: shallows(x, y) > 1 and x + (26 - y) * .8 > 48, spacing=2)
    # when the sea is steadied, colour returns to the bleached eastern coral
    healed = []
    for p in m.props:
        if p["name"] in ("coral_tree_white", "coral_white_a", "coral_white_b") and p["cond"] is None:
            p["cond"] = unset("sea.steadied")
            healed.append(dict(p, name=p["name"].replace("white", "red"), cond=flag("sea.steadied")))
    m.props.extend(healed)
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

# ---------------------------------------------------------------- the Deep Sea: The Trench and Dragon Palace city
def deep_sea():
    m = Map("deep_sea", 128, 128, "river", "region", "deep_sea", ambient=.72, sea=True)
    n = m.n
    box = lambda x, y, x0, y0, x1, y1: min(x - x0, x1 - x, y - y0, y1 - y)
    way = lambda x, y, pts, w: w - seg(x, y, pts)
    trench_n = lambda x, y: box(x, y, 16.5 if y >= 60 else 10.5, 4.5, 58.5, 76.5) + 1.1 * n(x, y, 7)
    trench_s = lambda x, y: box(x, y, 18.5, 97.5, 50.5, 119.5) + .9 * n(x, y, 6)
    chasm_isle = lambda x, y: box(x, y, 3.5, 66.5, 11.5, 76.5) + .4 * n(x, y, 4)
    north_spur = lambda x, y: box(x, y, 52.5, 22.5, 64.5, 31.5) + .4 * n(x, y, 4)
    palace = lambda x, y: box(x, y, 70.5, 6.5, 124.5, 122.5) + .7 * n(x, y, 7)
    causeway = lambda x, y: box(x, y, 43.5, 58.5, 74.5, 64.5)
    sluice_ch = lambda x, y: box(x, y, 27.5, 74.5, 33.5, 99.5)
    kelp_fis = [(45, 89), (56, 92), (66, 94), (76, 95)]
    kelp_link = lambda x, y: max(way(x, y, kelp_fis, 2.3), box(x, y, 40, 74, 48, 92))
    land = lambda x, y: max(trench_n(x, y), trench_s(x, y), chasm_isle(x, y), north_spur(x, y), palace(x, y), causeway(x, y), sluice_ch(x, y), kelp_link(x, y))
    m.paint("shallow", lambda x, y: land(x, y) > -1.1)
    m.paint("sand", lambda x, y: land(x, y) >= 0)
    # Trench floor: dark abyssal soil and sand; Palace: jade-stone slabs and grass courts
    m.paint("soil", lambda x, y: (trench_n(x, y) > 2 or trench_s(x, y) > 2) and n(x, y, 9) > -.35)
    m.paint("leaves", lambda x, y: trench_n(x, y) > 5 and n(x + 17, y, 7) > .38 and not (18 <= x <= 42 and 42 <= y <= 56))
    m.paint("grass", lambda x, y: palace(x, y) > 2)
    m.paint("slab", lambda x, y: (72 <= x <= 123 and 10 <= y <= 117) or (72 <= x <= 74 and 58 <= y <= 65) or (45 <= x <= 49 and 104 <= y <= 108))
    m.fix(m.v)
    REEF = ["reef_boulder_a", "reef_boulder_b", "reef_spire_small", "reef_spire_medium"]
    def rocks(cells, names=REEF):
        for i, (x, y) in enumerate(cells):
            m.block.add((x, y)); m.keep.add((x, y)); m.props.append(dict(kind="prop", name=names[(x * 7 + y * 3 + i) % len(names)], x=x + .5, y=y + 1, cond=None, overhead=False, flat=False))
    def stream(id_, x, y, w, h, fx, fy, cond=None):
        m.obj("current", id_, x, y, w, h, flow_x=float(fx), flow_y=float(fy), **({"if": cond} if cond else {})); m.reserve(lambda a, b: x <= a < x + w and y <= b < y + h)

    # --- lighting shades and location labels
    m.obj("shade", "trench_gloom", 0, 0, 68, 128, ambient=.58)
    m.obj("shade", "palace_glow", 68, 0, 60, 128, ambient=.90)
    m.obj("location", "the_trench", 8, 6, 56, 114, text="location.the_trench")
    m.obj("location", "dragon_palace", 71, 8, 52, 74, text="location.dragon_palace")
    m.obj("location", "night_market", 74, 84, 48, 36, text="location.night_market")

    # --- The Trench: descent from Drowned Fleet, NW sunken ruins, NE wreck pocket
    m.prop("tide_stairs", 26, 6, solid=False); m.block |= {(x, y) for x in (24, 25, 26, 27) for y in (3, 4)} | {(24, 5), (27, 5)}
    m.obj("exit", "to_upper_sea", 25, 5, 2, .9, target="upper_sea", entry="from_deep_sea"); m.obj("entry", "from_upper_sea", 26, 8, dir=0)
    m.obj("shrine", "trench_shrine", 21, 13, prop="bronze_ding"); m.block |= {(20, 13), (21, 13)}
    m.prop("abyssal_vent", 23.5, 11); m.prop("abyssal_vent", 31.5, 12); m.prop("reef_cairn", 28.5, 9); m.prop("reef_cairn", 23.5, 17)
    m.enemy("trench_eel_e1", "reef_eel", 24, 20, group="trench_entry"); m.enemy("trench_eel_e2", "reef_eel", 30, 22, group="trench_entry"); m.enemy("trench_raider_e1", "reef_raider", 27, 24, group="trench_entry")
    # NW sunken shrine ruins & ambush
    m.prop("palace_pavilion", 15, 19, "building"); m.prop("reef_cliff_altar", 15, 22); m.prop("lion_statue_l", 12.5, 21); m.prop("lion_statue_r", 17.5, 21)
    for x in (12, 13, 18, 19): m.wall(x, 15)
    m.prop("stone_lantern", 12, 23); m.prop("stone_lantern", 18, 23); m.prop("abyssal_vent", 14, 27)
    m.enemy("nw_sailor_1", "drowned_sailor", 16, 25, group="nw_ruins"); m.enemy("nw_sailor_2", "drowned_sailor", 21, 26, group="nw_ruins"); m.enemy("nw_sailor_3", "drowned_sailor", 18, 22, group="nw_ruins"); m.enemy("nw_eel", "reef_eel", 15, 27, group="nw_ruins")
    m.enemy("ne_patrol_s1", "drowned_sailor", 43, 24, group="ne_patrol"); m.enemy("ne_patrol_s2", "drowned_sailor", 49, 28, group="ne_patrol"); m.enemy("ne_patrol_raider", "reef_raider", 46, 33, group="ne_patrol")
    # NE sunken wreck, scavenger camp, lore stele, hidden vent chest
    m.prop("wreck_c", 39, 14); m.prop("pearl_crate", 35, 15); m.prop("empty_crate", 38, 17); m.prop("anchor", 43, 16)
    m.obj("npc", "trench_scavenger", 36, 17, sprite="fish_merchant", dialogue="trench_scavenger", dir=0)
    m.prop("wreck_b", 48, 21); m.prop("reef_beast_skull", 44, 28); m.prop("abyssal_vent", 51, 16); m.prop("abyssal_vent", 54, 14); m.prop("reef_cairn", 47, 13)
    m.obj("chest", "vent_chest", 52, 12, effects=[{"item": ["peach", 2]}, {"pearls": 45}])
    m.obj("sign", "trench_stele", 38, 28, solid=True, prop="dragon_stele", dialogue="trench_stele")
    m.prop("stone_lantern", 36, 29); m.prop("stone_lantern", 40, 29)

    # --- The Trench: Sunken Archway landmark, Hermit Gu, Scout-Captain Lin and Ruin Basin (24 x 14)
    m.prop("ruin_arch", 30, 36, solid=False); m.block |= {(27, 35), (28, 35), (32, 35), (33, 35)}
    for x in (23, 24, 35, 36): m.wall(x, 35)
    m.prop("stone_lantern", 25, 37); m.prop("stone_lantern", 35, 37); m.prop("lion_statue_l", 26, 38); m.prop("lion_statue_r", 34, 38)
    m.prop("abyssal_vent", 22, 36); m.prop("abyssal_vent", 38, 36); m.prop("abyssal_vent", 17.5, 42); m.prop("abyssal_vent", 43.5, 42)
    m.prop("abyssal_vent", 17.5, 55); m.prop("abyssal_vent", 43.5, 55); m.prop("reef_beast_skull", 45, 44); m.prop("reef_cairn", 43, 38)
    # Abyssal Trench bioluminescent crystals, naval debris, and sunken mines
    for cx, cy, cn in ((20.5, 22.0, "sea_crystal_large"), (36.5, 30.5, "sea_crystal_small"), (18.5, 52.0, "sea_crystal_large"), (44.5, 58.5, "sea_crystal_large"), (28.5, 86.5, "sea_crystal_small"), (42.5, 106.5, "sea_crystal_large"), (22.5, 112.5, "sea_crystal_small")):
        m.prop(cn, cx, cy)
    for mx, my in ((24.5, 18.0), (48.5, 42.0), (32.5, 108.0)): m.prop("sea_mine_chain", mx, my)
    m.prop("ship_cannon", 38.0, 16.0); m.prop("ship_wheel", 46.5, 25.5); m.prop("sunken_bell", 25.5, 114.5)
    m.prop("trench_hut", 15, 35, "building"); m.prop("tea_table", 19, 36); m.prop("bench", 13.5, 37, solid=False); m.prop("jar_large", 18, 34); m.prop("baskets", 13, 35)
    m.obj("npc", "trench_hermit", 16, 37, sprite="trench_hermit", dialogue="trench_hermit", dir=2)
    m.obj("chest", "trench_chest", 12, 32, effects=[{"item": ["peach", 2]}, {"pearls": 55}])
    # Scout-Captain Lin's survey camp
    m.obj("npc", "trench_captain", 47, 50, sprite="trench_captain", dialogue="trench_captain", dir=6)
    m.prop("jade_lantern", 49.5, 50); m.prop("weapon_rack", 50, 48); m.prop("spear_rack", 52, 49); m.prop("barrel", 49, 53); m.prop("sect_banner_indigo", 46, 48); m.prop("sect_banner_indigo", 52, 52)
    m.reserve(lambda x, y: 18 <= x < 42 and 42 <= y < 56)                                   # open 24 x 14 Ruin Basin
    m.enemy("ruin_sailor_1", "drowned_sailor", 24, 46, group="trench_ruins", once=True)
    m.enemy("ruin_sailor_2", "drowned_sailor", 35, 46, group="trench_ruins", once=True)
    m.enemy("ruin_sailor_3", "drowned_sailor", 29, 44, group="trench_ruins", once=True)
    m.enemy("ruin_raider", "reef_raider", 29, 49, group="trench_ruins", once=True, **{"if": unset("sea.trench.ruins_cleared")})
    m.enemy("ruin_chief", "raider_chief", 31, 52, group="trench_ruins", once=True, **{"if": unset("sea.trench.ruins_cleared")})
    stream("stream_ruin_drift", 11, 42, 5, 16, 0, 1.5, unset("sea.steadied"))

    # --- The Trench: Western Fissure secret (staff vault)
    m.obj("gap", "chasm_out", 16, 69, 2, 3, to_x=9.5 * T, to_y=71 * T); m.obj("gap", "chasm_back", 9, 69, 2, 3, to_x=18.5 * T, to_y=71 * T)
    m.obj("chest", "trench_secret_chest", 6, 70, effects=[{"item": ["abyssal_lantern", 1]}, {"pearls": 70}])
    m.prop("abyssal_vent", 7.5, 67); m.prop("reef_cairn", 5.5, 74); m.prop("coral_gold", 8.5, 74); m.prop("kelp_tall", 5, 68, solid=False)

    # --- The Trench: North Deep Pillar & Palace Causeway Stream
    rocks([(x, 58) for x in range(44, 68)] + [(x, 65) for x in range(44, 68)])
    stream("stream_trench_north", 45, 59, 16, 6, -3, 0, unset("sea.pillar.trench_n") + unset("sea.steadied"))
    stream("stream_trench_north_turned", 45, 59, 16, 6, 2, 0, flag("sea.pillar.trench_n") + unset("sea.steadied"))
    m.obj("sign", "pillar_trench_north", 41, 67, solid=True, prop="iron_pillar", dialogue="pillar_trench_north", **{"if": unset("sea.pillar.trench_n")})
    m.obj("sign", "pillar_trench_north_turned", 41, 67, solid=True, prop="iron_pillar_turned", dialogue="pillar_trench_north", **{"if": flag("sea.pillar.trench_n")})
    # The road patrol outside the gate: company, unless the Dragon King is angry
    for i, (k, x, y) in enumerate((("crab_soldier", 63, 60), ("crab_soldier", 63, 63), ("palace_guard", 66, 60)), 1): royal_guard(m, f"causeway_guard_{i}", k, x, y, "causeway_patrol", 6, group="causeway_patrol")

    # --- The Trench: South Deep Pillar, Sunken Sword, Lost Sentry & Abyssal Sluice Basin
    rocks([(27, y) for y in range(77, 99)] + [(34, y) for y in range(77, 99)])
    stream("stream_trench_south", 28, 78, 6, 20, 0, -3, unset("sea.pillar.trench_s") + unset("sea.steadied"))
    stream("stream_trench_south_turned", 28, 78, 6, 20, 0, 2, flag("sea.pillar.trench_s") + unset("sea.steadied"))
    m.obj("sign", "pillar_trench_south", 24, 75, solid=True, prop="iron_pillar", dialogue="pillar_trench_south", **{"if": unset("sea.pillar.trench_s")})
    m.obj("sign", "pillar_trench_south_turned", 24, 75, solid=True, prop="iron_pillar_turned", dialogue="pillar_trench_south", **{"if": flag("sea.pillar.trench_s")})
    m.obj("sign", "sunken_sword", 21, 61, solid=True, prop="reef_giant_sword", dialogue="sunken_sword")
    m.prop("reef_beast_skull", 37, 68); m.prop("wreck_c", 51, 72); m.prop("abyssal_vent", 23, 62); m.prop("abyssal_vent", 45, 70)
    m.obj("npc", "lost_sentry", 25, 71, sprite="crab_soldier", dialogue="lost_sentry", dir=0)
    m.enemy("trench_sailor_1", "drowned_sailor", 21, 65); m.enemy("trench_sailor_2", "drowned_sailor", 34, 62)
    m.enemy("trench_sailor_3", "drowned_sailor", 27, 65); m.enemy("trench_sailor_4", "drowned_sailor", 43, 69); m.enemy("trench_raider_1", "reef_raider", 35, 68)
    m.enemy("trench_eel_1", "reef_eel", 38, 74); m.enemy("trench_eel_2", "reef_eel", 46, 73)
    # South basin: sunken altar, wreck, chest, vents, and the raiders who live here
    m.prop("reef_cliff_altar", 24, 103); m.prop("stone_lantern", 22, 104); m.prop("stone_lantern", 26, 104)
    m.prop("wreck_b", 26, 113); m.prop("anchor", 32, 116); m.prop("reef_beast_skull", 38, 116); m.prop("reef_cairn", 45, 102)
    m.prop("abyssal_vent", 31, 102); m.prop("abyssal_vent", 43, 105); m.prop("abyssal_vent", 22, 110); m.prop("abyssal_vent", 44, 114)
    m.obj("chest", "sluice_chest", 22, 116, effects=[{"item": ["cold_iron", 1]}, {"pearls": 35}])
    m.enemy("sluice_raider_1", "reef_raider", 31, 107, group="sluice_raiders")
    m.enemy("sluice_raider_2", "raider_harpooner", 35, 112, group="sluice_raiders")
    m.enemy("sluice_chief", "raider_chief", 37, 107, group="sluice_raiders")
    m.enemy("sluice_sailor_1", "drowned_sailor", 27, 108, group="sluice_drowned")
    m.enemy("sluice_sailor_2", "drowned_sailor", 40, 111, group="sluice_drowned")
    m.enemy("sluice_eel", "reef_eel", 33, 114, group="sluice_drowned")
    # Abyssal Sluice (WEST entrance of Treasury): east-facing cliff tunnel at (48, 106)
    rocks([(49, y) for y in range(102, 111) if y not in (105, 106)] + [(48, 103), (48, 104), (48, 108), (48, 109)])
    m.prop("sluice_tunnel_e", 48.8, 107.6, solid=False); m.block |= {(48, 104), (49, 104), (48, 108), (49, 108)}
    m.prop("jade_lantern", 46.5, 104); m.prop("jade_lantern", 46.5, 109)
    m.obj("exit", "to_treasury_sluice", 47.6, 105.2, 1.8, 2.2, target="treasury", entry="from_sluice")
    m.obj("entry", "from_treasury_sluice", 45.5, 106, dir=6)

    # --- The Trench: Hidden Kelp Fissure (Bao's escape route + hidden Night Market entry)
    m.obj("location", "kelp_fissure", 55, 89, 12, 7, text="location.kelp_fissure")
    m.enemy("escape_eel_1", "reef_eel", 55, 91, group="trench_eels", once=True)
    m.enemy("escape_eel_2", "reef_eel", 59, 93, group="trench_eels", once=True)
    m.enemy("escape_eel_3", "reef_eel", 63, 92, group="trench_eels", once=True)
    for x in range(47, 75):
        for k in range(2):
            y = 89 + (x - 47) * .22 + m.rng.uniform(-2.0, 2.4)
            m.prop(m.rng.choice(["kelp_tall", "kelp_tall", "kelp_mid"]), x + m.rng.random(), y + 1.2, solid=False)
    m.reserve(lambda x, y: seg(x, y, kelp_fis) < 2.2 or 40 <= x <= 48 and 74 <= y <= 92)

    # --- North Canal Staff Vault (power way into Dragon Palace city)
    m.obj("gap", "north_canal_out", 61, 25, 2, 3, to_x=72 * T, to_y=26.5 * T)
    m.obj("gap", "north_canal_back", 71, 25, 2, 3, to_x=59.5 * T, to_y=26.5 * T)

    # --- Dragon Palace city: Outer Gate wall & guards (clean N-S palace wall flanking the E-W road)
    barred = flag("sea.gate.barred") + unset("sea.gate.opened")
    for y in list(range(50, 60)) + list(range(63, 74)): m.wall(71, y)
    m.block |= {(x, y) for x in (69, 70, 71, 72) for y in (58, 59, 63, 64)}
    m.prop("lion_statue_l", 73, 59.5); m.prop("lion_statue_r", 73, 64.5)
    m.prop("jade_lantern", 70, 59.5); m.prop("jade_lantern", 70, 64.5)
    m.obj("barrier", "palace_gate", 71, 60, 1, 3, solid=True, prop="toll_gate", dialogue="palace_gate", **{"if": barred})
    for i, (x, y) in enumerate(((69, 60), (69, 62)), 1):
        m.obj("npc", f"pgate_npc_{i}", x, y, sprite="crab_soldier", dialogue="palace_gate", group="gate_guards", dir=6, **{"if": barred})
        m.enemy(f"pgate_crab_{i}", "crab_soldier", x, y, group="gate_guards", waits=True, **{"if": barred})
    m.enemy("pgate_halberd", "palace_guard", 68, 61, group="gate_guards", waits=True, **{"if": barred})
    m.obj("area", "pgate_challenge", 65, 58, 4, 7, group="gate_guards", effects=[{"fight": "gate_guards"}], **{"if": barred + ANGRY})    # an angry king's gate does not talk first
    m.reserve(lambda x, y: 66 <= x <= 78 and 58 <= y <= 65)

    # Helper for walk-through Siheyuan gatehouse (广亮大门): blocks side jambs, leaves center doorway open
    def gate(x, y):
        m.prop("siheyuan_gate", x, y, "building")
        gx, gy = round(x - 1.5), math.ceil(y) - 1
        m.block -= {(gx + 1, gy - j) for j in range(3)}

    # --- Dragon Palace city: Night Market Fang (夜市坊, market square enclosed by joined shopfront buildings)
    # North shopfront arcade (tightly abutted row flanking the North Market Gate at x = 98)
    m.prop("palace_pavilion", 77.5, 92, "building"); m.prop("palace_teahouse", 81.5, 92, "building")
    m.prop("palace_shop_cloth", 85.2, 92, "building"); m.prop("palace_zhengfang", 89.5, 92, "building"); m.prop("palace_shop_pottery", 93.5, 92, "building")
    m.prop("palace_shop_pottery", 102.5, 92, "building"); m.prop("palace_forge", 106.5, 92, "building")
    m.prop("palace_shop_cloth", 110.2, 92, "building"); m.prop("palace_alchemy", 114.2, 92, "building"); m.prop("palace_house_a", 118.2, 92, "building")
    # East market arcade (long vertical wings facing west into the bazaar square, joining NE & SE corners)
    m.prop("palace_wing_e", 120.5, 98.5, "building"); m.prop("palace_wing_e", 120.5, 105.0, "building"); m.prop("palace_wing_e", 120.5, 111.5, "building")
    # West edge wing (between the hidden kelp-fissure lane at y = 93..96 and Smuggler's Drain at y = 103..109)
    m.prop("palace_wing_w_s", 76.0, 101.5, "building")
    # South shopfront reverse-hall row (continuous building wall facing south onto the south residential hutong)
    for x in (78, 82, 86, 90): m.prop("palace_back_hall", x, 114.5, "building")
    m.prop("palace_back_hall_s", 93.5, 114.5, "building")
    m.prop("palace_back_hall_s", 102.5, 114.5, "building")
    for x in (106, 110): m.prop("palace_back_hall", x, 114.5, "building")
    m.prop("palace_back_hall_s", 113.5, 114.5, "building"); gate(116.5, 114.5); m.prop("palace_back_hall_s", 119.5, 114.5, "building")
    # South residential hutong row (y = 115..118, behind the south market row, harmonized with sea-slate & palace palette)
    m.prop("shell_hut_blue", 81, 118.5, "building"); m.prop("palace_house_b", 88, 118.5, "building"); m.prop("palace_house_a", 98, 118.5, "building")
    m.prop("palace_house_b", 106, 118.5, "building"); m.prop("shell_hut_blue", 113, 118.5, "building")
    # Stalls, tables, smithy props, hanging lanterns
    m.prop("noodle_stall", 84, 96); m.prop("market_stall", 95, 96); m.prop("market_stall", 103, 96)
    m.prop("market_stall", 110, 103); m.prop("market_stall", 89, 109); m.prop("tea_table", 84, 109); m.prop("tea_table", 105, 109)
    m.prop("bench", 81, 109, solid=False); m.prop("bench", 108, 109, solid=False); m.prop("hand_cart", 93, 102); m.prop("hand_cart", 113, 109)
    m.prop("armor_stand", 109, 96); m.prop("weapon_rack", 112, 96); m.prop("pearl_crate", 91, 99); m.prop("rice_sacks", 81, 99); m.prop("jar_large", 87, 95); m.prop("baskets", 102, 108)
    def lantern_span(x, y):
        m.prop("jade_lantern", x - 1.75, y); m.prop("jade_lantern", x + 1.75, y)
        m.prop("lantern_string", x, y - 1.0, overhead=True)
    for x, y in ((98, 91), (98, 112), (87, 99), (107, 99), (98, 107)): lantern_span(x, y)
    for x, y in ((79, 95), (115, 95), (79, 111), (115, 111)): m.prop("jade_lantern", x, y)
    m.obj("shrine", "market_shrine", 85, 102, prop="bronze_ding"); m.block |= {(84, 102), (85, 102)}
    m.obj("npc", "night_peddler", 92, 95, sprite="fish_merchant", dialogue="night_peddler", dir=0)
    m.obj("npc", "palace_smith", 106, 95, sprite="palace_smith", dialogue="palace_smith", dir=0)
    m.obj("npc", "market_cook", 83, 96, sprite="turtle_elder", dialogue="market_cook", dir=0)
    m.obj("npc", "market_diver", 109, 105, sprite="turtle_diver", dialogue="market_diver", dir=6)
    royal_guard(m, "market_watch", "crab_soldier", 95, 112, "market_watch")
    m.obj("chest", "market_chest", 119, 116, effects=[{"pearls": 65}, {"item": ["peach", 2]}])
    xie_mad = outcome_of("sea.tax.outcome", 3) + unset("sea.xie.settled")
    m.obj("npc", "disgraced_xie", 98, 104, sprite="crab_collector", dialogue="disgraced_xie", group="xie_revenge", dir=4, **{"if": xie_mad})
    m.enemy("xie_revenge", "crab_collector", 98, 104, group="xie_revenge", waits=True, once=True, **{"if": xie_mad})
    # Smuggler's drain (EAST entrance of Treasury): cut into the western Night Market cliff at (75, 106) — walk WEST in
    rocks([(73, y) for y in range(101, 111)] + [(74, 103), (74, 104), (74, 108), (74, 109)])
    m.prop("drain_culvert_w", 74.6, 107.6, solid=False); m.block |= {(74, 104), (75, 104), (74, 108), (75, 108)}
    m.prop("empty_crate", 76.5, 104); m.prop("pearl_crate", 76.5, 109.5)
    m.reserve(lambda x, y: 73 <= x <= 80 and 103 <= y <= 110)
    m.obj("exit", "to_treasury_drain", 74.2, 105.2, 1.8, 2.2, target="treasury", entry="from_drain")
    m.obj("entry", "from_treasury_drain", 77.5, 106, dir=2)

    # --- Dragon Palace city: West Garrison Siheyuan & Barracks Hutongs (buildings form all four sealed sides!)
    # North-West Garrison Siheyuan (x = 73..89, y = 41..55): continuous north hall range, full west wing, east wing + shrine door, sealed south gate row
    m.prop("palace_erfang", 74.5, 43.5, "building"); m.prop("palace_erfang", 77.5, 43.5, "building")
    m.prop("palace_vault", 81.5, 43.5, "building")
    m.block -= {(81, 43), (82, 43)}
    m.obj("exit", "to_garrison", 80.8, 43.0, 1.6, 1.0, target="garrison_hall", entry="from_city")
    m.obj("entry", "from_garrison", 81.5, 45.2, dir=0)
    m.prop("palace_erfang", 85.0, 43.5, "building"); m.prop("palace_erfang", 88.0, 43.5, "building")
    m.prop("palace_wing_w", 74.0, 50.0, "building"); m.prop("palace_wing_w_s", 74.0, 53.0, "building")
    m.prop("palace_wing_e", 88.5, 50.0, "building")                                        # East wing (2-tile passage south to palace_shrine)
    m.prop("palace_back_hall", 75.5, 55, "building"); m.prop("palace_back_hall", 79.5, 55, "building")
    gate(83.5, 55); m.prop("palace_back_hall", 87.5, 55, "building")
    m.prop("weapon_rack", 80, 51); m.prop("spear_rack", 84, 46); m.prop("armor_stand", 76.5, 46); m.prop("barrel", 76.5, 52)
    m.prop("sect_banner_indigo", 81.5, 56.2); m.prop("sect_banner_indigo", 85.5, 56.2)
    m.obj("sign", "palace_notice", 89, 57, prop="shop_sign_tall", dialogue="palace_notice")
    m.obj("npc", "barracks_sergeant", 85, 57, sprite="crab_collector", dialogue="barracks_sergeant", dir=0)
    m.obj("chest", "barracks_chest", 77, 50, effects=[{"item": ["forged_pass", 1]}, {"pearls": 40}])
    # South-West Barracks Siheyuans separated by Bao's Hutong (x = 79..81, walled by facing wing buildings!)
    # West Drill Siheyuan (x = 73..78, y = 66..78.5)
    gate(75.5, 69); m.prop("palace_wing_w", 73.5, 76.0, "building"); m.prop("palace_wing_e_s", 78.0, 73.0, "building")
    m.prop("palace_back_hall", 75.5, 78.5, "building")
    m.prop("straw_dummy", 75.5, 71.5); m.prop("straw_dummy", 75.5, 74.5)
    royal_guard(m, "barracks_recruit", "crab_soldier", 77, 67, "barracks_recruit", 2)
    m.obj("npc", "crab_deserter", 80, 75, sprite="crab_soldier", dialogue="crab_deserter", dir=2, **{"if": unset("sea.deserter.outcome")})
    # East Officer Siheyuan (x = 82..92, y = 66..77.5)
    m.prop("palace_erfang", 84.5, 69, "building"); gate(87.5, 69); m.prop("palace_erfang", 90.5, 69, "building")
    m.prop("palace_wing_w", 83.0, 75.0, "building"); m.prop("palace_wing_e", 91.5, 75.0, "building")
    m.prop("palace_back_hall", 85.0, 77.5, "building"); gate(88.5, 77.5); m.prop("palace_back_hall_s", 91.0, 77.5, "building")
    m.prop("war_drum", 86.5, 73)

    # --- Dragon Palace city: East Siheyuan & Hutong Grid (东城四合院胡同: sealed four-building courtyard blocks!)
    # North-East Block 1: Jade Tide Inn Siheyuan (x = 103..112, y = 41..55)
    m.prop("palace_erfang", 104.5, 43.5, "building"); m.prop("palace_inn", 108.0, 43.5, "building"); m.prop("palace_erfang", 111.0, 43.5, "building")
    m.block -= {(107, 43), (108, 43)}
    m.obj("exit", "to_jade_inn", 107.2, 43.0, 1.6, 1.0, target="jade_inn", entry="from_city")
    m.obj("entry", "from_jade_inn", 108.0, 45.2, dir=0)
    m.prop("palace_wing_w", 104.0, 50.0, "building"); m.prop("palace_wing_w_s", 104.0, 53.0, "building")
    m.prop("palace_wing_e", 111.5, 50.0, "building"); m.prop("palace_wing_e_s", 111.5, 53.0, "building")
    m.prop("palace_back_hall_s", 105.0, 55, "building"); gate(108.0, 55); m.prop("palace_back_hall_s", 111.0, 55, "building")
    m.prop("lotus_basin", 108, 48.5); m.prop("coral_planter", 106, 46.5); m.prop("coral_planter", 110, 46.5)
    m.obj("npc", "noble_lady", 107, 51, sprite="palace_lady", dialogue="noble_lady", dir=0)
    # Pagoda Hutong (x = 113..114) runs directly between Inn East Wing (111.5) and Pagoda Temple West Wing (115.5)
    # North-East Block 2: Pagoda Temple Siheyuan (x = 115..123, y = 41..55)
    m.prop("palace_erfang", 116.0, 43.5, "building"); m.prop("palace_teahouse", 119.0, 43.5, "building"); m.prop("palace_erfang", 121.5, 43.5, "building")
    m.prop("palace_wing_w", 115.5, 50.0, "building"); m.prop("palace_wing_w_s", 115.5, 53.0, "building")
    m.prop("palace_wing_e", 122.0, 50.0, "building"); m.prop("palace_wing_e_s", 122.0, 53.0, "building")
    m.prop("palace_back_hall_s", 116.0, 55, "building"); gate(119.0, 55); m.prop("palace_back_hall_s", 121.5, 55, "building")
    m.prop("palace_pagoda", 119, 50.5, "building")
    m.obj("npc", "pagoda_monk", 118, 52.5, sprite="turtle_elder", dialogue="pagoda_monk", dir=0)
    # South-East Row 1 (north of E-W Residential Hutong at y = 76..77)
    # Teahouse Siheyuan (x = 104..112, y = 66..75)
    m.prop("palace_erfang", 105.0, 69, "building"); m.prop("palace_teahouse", 108.0, 69, "building"); m.prop("palace_erfang", 111.0, 69, "building")
    m.prop("palace_wing_w_s", 104.5, 73.0, "building"); m.prop("palace_wing_e_s", 111.5, 73.0, "building")
    m.prop("palace_back_hall_s", 105.0, 75.0, "building"); gate(108.0, 75.0); m.prop("palace_back_hall_s", 111.0, 75.0, "building")
    m.prop("tea_table", 109.2, 71.5); m.prop("bench", 106.8, 71.5, solid=False)
    # East Garden Siheyuan (x = 114..122, y = 66..75)
    m.prop("palace_erfang", 115.0, 69, "building"); m.prop("palace_zhengfang", 118.0, 69, "building"); m.prop("palace_erfang", 121.0, 69, "building")
    m.prop("palace_wing_w_s", 114.5, 73.0, "building"); m.prop("palace_wing_e_s", 121.5, 73.0, "building")
    m.prop("palace_back_hall_s", 115.0, 75.0, "building"); gate(118.0, 75.0); m.prop("palace_back_hall_s", 121.0, 75.0, "building")
    m.prop("lotus_basin", 118, 71.5)
    # South-East Row 2 (south of E-W Residential Hutong y = 76..77, bordering the Night Market at y = 89)
    # Clan Siheyuan (x = 104..112, y = 79..87.5)
    m.prop("palace_erfang", 105.0, 81.0, "building"); gate(108.0, 81.0); m.prop("palace_erfang", 111.0, 81.0, "building")
    m.prop("palace_wing_w_s", 104.5, 85.5, "building"); m.prop("palace_wing_e_s", 111.5, 85.5, "building")
    m.prop("palace_back_hall_s", 105.0, 87.5, "building"); gate(108.0, 87.5); m.prop("palace_back_hall_s", 111.0, 87.5, "building")
    m.prop("water_jar", 106.5, 84); m.prop("laundry_line", 109.2, 84, solid=False)
    m.obj("npc", "hutong_weaver", 108, 83, sprite="palace_lady", dialogue="hutong_weaver", dir=0)
    # Conch Mansion Siheyuan (x = 114..122, y = 79..87.5)
    m.prop("palace_erfang", 115.0, 81.0, "building"); m.prop("shell_house", 118, 82.0, "building"); m.prop("palace_erfang", 121.0, 81.0, "building")
    m.prop("palace_wing_w_s", 114.5, 85.5, "building"); m.prop("palace_wing_e_s", 121.5, 85.5, "building")
    m.prop("palace_back_hall_s", 115.0, 87.5, "building"); gate(118.0, 87.5); m.prop("palace_back_hall_s", 121.0, 87.5, "building")
    m.prop("coral_planter", 103, 57); m.prop("coral_planter", 103, 65)
    for x, y in ((93, 44), (102, 44), (93, 67), (103, 67), (93, 76), (103, 76), (113, 57), (113, 76.5)): m.prop("jade_lantern", x, y)
    for x, y in ((98, 56), (98, 72), (80, 58.5)): lantern_span(x, y)
    # Imperial Avenue officials, guards & couriers
    royal_guard(m, "ave_guard_w", "palace_guard", 94, 54, "ave_guard", 2, group="avenue_guards")
    royal_guard(m, "ave_guard_e", "vault_guard", 101, 54, "ave_guard", 6, sprite="palace_guard", group="avenue_guards")
    m.obj("npc", "official_works", 95, 48, sprite="court_official", dialogue="official_works", dir=2)
    m.obj("npc", "official_censor", 101, 69, sprite="court_minister", dialogue="official_censor", dir=6)
    m.obj("npc", "palace_courier", 95, 62, sprite="crab_soldier", dialogue="palace_courier", dir=2)
    m.obj("npc", "palace_gossip", 106, 66, sprite="turtle_man", dialogue="palace_gossip", dir=6)
    m.obj("shrine", "palace_shrine", 91, 46, prop="bronze_ding"); m.block |= {(90, 46), (91, 46)}

    # --- Dragon Palace city: Royal Inner Palace (龙宫内廷, three-courtyard building-enclosed imperial complex)
    # North Imperial Hall Range (grand multi-tiered Dragon Palace Ancestral Hall + joined bell towers)
    m.prop("palace_bell", 88, 15, "building"); m.prop("palace_erfang", 92, 15, "building")
    m.prop("palace_immortal_hall", 98, 15, "building")
    m.block -= {(96, 14), (97, 14), (98, 14), (99, 14), (97, 15), (98, 15)}
    m.obj("exit", "to_throne", 97.0, 14.0, 2.0, 1.0, target="palace_throne", entry="from_court")
    m.obj("entry", "from_throne", 98.0, 16.2, dir=0)
    m.prop("palace_erfang", 104, 15, "building"); m.prop("palace_bell", 108, 15, "building")
    # Symmetrical East & West Palace Side-Galleries (配殿) framing the open 22 x 13 Royal Courtyard (86..107, 18..30)
    m.prop("palace_wing_w", 84.5, 22.5, "building"); m.prop("palace_wing_w_s", 84.5, 33.5, "building")
    m.prop("palace_wing_e", 111.5, 22.5, "building"); m.prop("palace_wing_e_s", 111.5, 33.5, "building")
    # West Imperial Side-Court (西六宫): North Archive Hall + ear room, West Wings flanking north_canal_back
    m.prop("palace_vault", 79.5, 16, "building"); m.prop("palace_erfang", 83.0, 16, "building")
    m.prop("palace_wing_w", 74.5, 23.0, "building"); m.prop("palace_wing_w_s", 74.5, 33.5, "building")
    m.prop("palace_sword_pavilion", 79.5, 28.5, "building"); m.prop("spirit_spring_basin", 79.5, 21.0); m.prop("bonsai_pine", 82, 19); m.prop("bench", 77, 29, solid=False)
    m.prop("crane_statue_l", 77.2, 22.5); m.prop("crane_statue_r", 81.8, 22.5)
    # East Imperial Side-Court (东六宫): North Imperial Library (enterable!) + ear room, East Wings
    m.prop("palace_erfang", 113.0, 16, "building"); m.prop("palace_library", 116.5, 16, "building")
    m.block -= {(116, 15), (117, 15)}
    m.obj("exit", "to_archive", 115.8, 15.0, 1.6, 1.1, target="imperial_archive", entry="from_court")
    m.obj("entry", "from_archive", 116.5, 17.5, dir=0)
    m.prop("palace_wing_e", 121.5, 23.0, "building"); m.prop("palace_wing_e_s", 121.5, 33.5, "building")
    m.prop("palace_sword_pavilion", 116.5, 28.5, "building"); m.prop("spirit_spring_basin", 116.5, 21.0); m.prop("bonsai_pine", 114, 19); m.prop("dragon_stele", 119.5, 29)
    m.prop("crane_statue_l", 114.2, 22.5); m.prop("crane_statue_r", 118.8, 22.5)
    # Imperial courtyard dragon pillars, jade lamps & garden moon gates
    for dx, dy in ((85.5, 18.5), (110.5, 18.5), (85.5, 31.5), (110.5, 31.5)): m.prop("dragon_pillar", dx, dy)
    for lx, ly in ((94.5, 38.5), (102.5, 38.5), (93.5, 50.0), (102.5, 50.0)): m.prop("jade_lamp_post", lx, ly)
    m.prop("penjing_large", 94.5, 17.8); m.prop("penjing_large", 101.5, 17.8); m.prop("oyster_bed", 92.5, 111.5, solid=False); m.prop("oyster_bed", 104.5, 111.5, solid=False)
    # South Palace Gatehouse Range (continuous imperial facade flanking palace_gate_arch at x = 98.5)
    for x in (76.5, 80.5, 84.5, 88.5, 92.5): m.prop("palace_back_hall", x, 35.5, "building")
    for x in (104.5, 108.5, 112.5, 116.5, 120.5): m.prop("palace_back_hall", x, 35.5, "building")
    m.prop("palace_gate_arch", 98.5, 36.1, "building")
    m.block -= {(x, y) for x in (97, 98, 99) for y in (34, 35, 36)}
    m.prop("lion_statue_l", 95.5, 36.6); m.prop("lion_statue_r", 101.5, 36.6); m.prop("sect_banner_red", 94.5, 36.6); m.prop("sect_banner_red", 102.5, 36.6)
    royal_guard(m, "court_sentry", "honor_guard", 92, 37, "court_sentry", sprite="imperial_guard", group="court_sentries")
    royal_guard(m, "court_sentry_e", "honor_guard", 103, 37, "court_sentry_e", sprite="imperial_guard", group="court_sentries")
    m.obj("sign", "court_stele", 105, 37, solid=True, prop="dragon_stele", dialogue="court_stele")
    m.prop("lion_statue_l", 94, 16.5); m.prop("lion_statue_r", 102, 16.5); m.prop("sect_banner_red", 92, 16.5); m.prop("sect_banner_red", 104, 16.5)
    m.prop("armor_stand", 90, 16.5); m.prop("armor_stand", 106, 16.5); m.prop("coral_planter", 87, 17); m.prop("coral_planter", 109, 17)
    m.prop("coral_planter", 87, 33); m.prop("coral_planter", 109, 33)
    for x, y in ((86, 21), (110, 21), (86, 27), (110, 27), (86, 32), (110, 32), (76, 17), (120, 17)): m.prop("jade_lantern", x, y)
    m.obj("npc", "palace_scholar", 115, 22, sprite="turtle_elder", dialogue="palace_scholar", dir=6)
    m.obj("chest", "garden_chest", 75, 11, effects=[{"pearls": 65}])
    m.reserve(lambda x, y: 86 <= x < 108 and 18 <= y < 31)                                  # open 22 x 13 Royal Courtyard
    # Heart Pillar stands at the ceremonial center of the Royal Courtyard; Dragon King Ao Guang holds court inside Jade Dragon Hall
    m.obj("sign", "heart_pillar", 98, 18, solid=True, prop="heart_pillar", dialogue="heart_pillar", **{"if": unset("sea.steadied")})
    m.obj("sign", "heart_pillar_lit", 98, 18, solid=True, prop="heart_pillar_lit", dialogue="heart_pillar", **{"if": flag("sea.steadied")})
    m.obj("npc", "dragon_heir", 91, 21, sprite="dragon_heir", dialogue="dragon_heir", dir=1, **{"if": [{"flag": "sea.ruler", "op": "<", "value": 2}]})
    m.obj("npc", "sea_general", 105, 21, sprite="sea_general", dialogue="sea_general", group="general_duel", dir=7, **{"if": unset("sea.general.gone") + unset("sea.ruler")})
    m.enemy("general_yin", "sea_general", 105, 21, group="general_duel", waits=True, once=True, **{"if": unset("sea.general.gone") + unset("sea.ruler")})
    for i, (k, x, y) in enumerate((("palace_guard", 89, 25), ("palace_guard", 107, 25), ("crab_soldier", 93, 28), ("crab_soldier", 103, 28)), 1):
        m.enemy(f"rguard_{i}", k, x, y, group="royal_guards", waits=True, once=True, **{"if": unset("sea.steadied")})
    m.obj("npc", "court_xie", 84, 24, sprite="crab_collector", dialogue="court_xie", dir=2, **{"if": outcome_of("sea.tax.outcome", 2)})
    m.obj("chest", "palace_chest", 119, 11, effects=[{"item": ["peach", 2]}, {"pearls": 85}])
    # Grand Vault Stairs (NORTH entrance of Treasury): guarded by Vault Stairs Guards until fought through or granted favor
    m.reserve(lambda x, y: 85 <= x <= 93 and 78 <= y <= 86)
    m.prop("vault_stairs_s", 89, 84, solid=False); m.block |= {(87, 81), (87, 82), (87, 83), (90, 81), (90, 82), (90, 83), (87, 84), (88, 84), (89, 84), (90, 84)}
    m.prop("lion_statue_l", 86.5, 81); m.prop("lion_statue_r", 91.5, 81)
    m.prop("jade_lantern", 86.5, 84); m.prop("jade_lantern", 91.5, 84)
    vault_locked = unset("sea.vault_front.open")
    m.obj("barrier", "vault_gate", 88, 81, 2, 1, solid=True, prop="vault_gate", dialogue="vault_gate", **{"if": vault_locked})
    for i, (x, y) in enumerate(((87.5, 78.8), (90.0, 78.8)), 1):
        m.obj("npc", f"vstairs_npc_{i}", x, y, sprite="palace_guard", dialogue="vault_gate", group="vault_stairs_guards", dir=4, **{"if": vault_locked})
        m.enemy(f"vstairs_guard_{i}", "palace_guard", x, y, group="vault_stairs_guards", waits=True, once=True, **{"if": vault_locked})
    m.enemy("vstairs_crab_1", "crab_soldier", 85.5, 78.8, group="vault_stairs_guards", waits=True, once=True, **{"if": vault_locked})
    m.enemy("vstairs_crab_2", "crab_soldier", 92.0, 78.8, group="vault_stairs_guards", waits=True, once=True, **{"if": vault_locked})
    royal_guard(m, "vault_sentry", "honor_guard", 87, 79.5, "vault_sentry", sprite="imperial_guard", cond=flag("sea.vault_front.open"))
    m.obj("exit", "to_treasury_front", 88, 82.8, 2.0, 1.3, target="treasury", entry="from_palace")
    m.obj("entry", "from_treasury_front", 89, 80, dir=4)

    # --- Deep Sea scenery (lush abyssal kelp, pale/gold reefs outside the walled palace city)
    paved = lambda x, y: (72 <= x <= 123 and 10 <= y <= 118) or (45 <= x <= 49 and 104 <= y <= 108)
    m.scatter(["reef_spire_medium", "reef_spire_small", "reef_boulder_a", "reef_boulder_b", "coral_tree_white", "coral_white_a", "reef_cairn"], .13,
              lambda x, y: (trench_n(x, y) > 1 or trench_s(x, y) > 1) and not (18 <= x < 42 and 42 <= y < 56), spacing=2.2)
    m.scatter(["coral_gold", "coral_red_a", "coral_red_b", "coral_tree_red", "reef_spire_small"], .09,
              lambda x, y: palace(x, y) > 1 and not paved(x, y), spacing=2.3)
    m.scatter(["kelp_tall", "kelp_mid", "kelp_short", "coral_fan_white", "coral_pink", "sea_snail", "starfish", "jar_broken", "barrel_broken"], .13,
              lambda x, y: (trench_n(x, y) > 0 or trench_s(x, y) > 0) and not (18 <= x < 42 and 42 <= y < 56), solid=False)
    m.scatter(["coral_pink", "coral_fan_red", "coral_fan_pink", "kelp_short", "starfish", "sea_shell", "sea_snail"], .12,
              lambda x, y: palace(x, y) > 0 and not paved(x, y), solid=False)

    # --- layout checks
    start = (26, 8); cells = lambda x, y, w, h: {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    north_s, south_s, kelp_c = cells(45, 59, 18, 6), cells(28, 78, 6, 20), cells(58, 88, 2, 10)
    court, market, sluice = (98, 25), (96, 100), (45, 106)
    everything = m.objects
    opened = lambda *ids: [o for o in everything if o["id"] not in ids]
    def reach(closed, *gone):
        m.objects = opened(*gone); seen = m.reach(start, closed=closed); m.objects = everything; return seen
    assert court in reach(kelp_c | south_s, "palace_gate"), "causeway does not reach Dragon Palace"
    assert court not in reach(kelp_c | south_s), "barred outer gate does not close Dragon Palace"
    assert market in reach(north_s | south_s), "hidden kelp fissure does not reach Night Market"
    assert market not in reach(north_s | south_s | kelp_c), "Dragon Palace has an unplanned leak"
    assert sluice in reach(north_s | kelp_c) and sluice not in reach(north_s | kelp_c | south_s), "south stream does not guard the abyssal sluice"
    assert (6, 70) not in reach(set()), "western fissure chest can be reached without the staff"
    for name, (x0, y0, w, h) in dict(ruin_basin=(18, 42, 24, 14), royal_courtyard=(86, 18, 22, 13)).items():
        busy = {(x, y) for x, y in cells(x0, y0, w, h) if (x, y) in m.block}
        assert any(not (cells(a, b, 20, 12) & busy) for a in range(x0, x0 + w - 19) for b in range(y0, y0 + h - 11)), f"{name} has no open 20 x 12 fighting space"
    assert (89, 82) not in reach(set(), "palace_gate"), "vault_gate does not guard the front Treasury stairs"
    assert (89, 82) in reach(set(), "palace_gate", "vault_gate"), "opening vault_gate does not reach the front Treasury stairs"
    m.objects = opened("palace_gate", "vault_gate"); m.check(start, ("trench_secret_chest", "chasm_back")); m.objects = everything
    m.save()

# ---------------------------------------------------------------- Black Water Mouth (task 8 of docs/work_plan.md; docs/locations/black_water_mouth.md)
def black_water_mouth():
    """The delta where the Black Water meets the sea. One channel runs east from the Trench to Tuolong's hall, crossed by three
    toll gates. Each gate is a sluice: shut, its current runs too hard to swim against; raised, it carries the player east. The reed
    maze on the north bank goes round the second gate."""
    m = Map("black_water_mouth", 96, 64, "river", "region", "deep_sea", ambient=.6, sea=True, seed=47)
    n = m.n
    box = lambda x, y, x0, y0, x1, y1: min(x - x0, x1 - x, y - y0, y1 - y)
    channel = lambda x, y: box(x, y, -2, 29.5, 64, 41.5) + .3 * n(x, y, 4)
    hut = lambda x, y: box(x, y, 6.5, 11.5, 20.5, 29.5) + .6 * n(x, y, 4)
    maze = lambda x, y: box(x, y, 26.5, 9.5, 56.5, 26.5) + .4 * n(x, y, 5)
    necks = lambda x, y: max(box(x, y, 30.5, 24, 33.5, 31), box(x, y, 51.5, 24, 54.5, 31))
    hall = lambda x, y: box(x, y, 60.5, 15.5, 93.5, 50.5) + .5 * n(x, y, 6)
    land = lambda x, y: max(channel(x, y), hut(x, y), maze(x, y), necks(x, y), hall(x, y))
    m.paint("shallow", lambda x, y: land(x, y) > -1.1)
    m.paint("sand", lambda x, y: land(x, y) >= 0)
    m.paint("shallow", lambda x, y: 67 <= x <= 91 and 29 <= y <= 44)          # Tuolong's flooded courtyard
    m.paint("slab", lambda x, y: 72 <= x <= 88 and 18 <= y <= 26)
    m.fix(m.v)
    def stream(id_, x, y, w, h, fx, fy, cond=None):
        m.obj("current", id_, x, y, w, h, flow_x=float(fx), flow_y=float(fy), **({"if": cond} if cond else {})); m.reserve(lambda a, b: x <= a < x + w and y <= b < y + h)
    m.obj("shade", "mouth_gloom", 0, 0, 96, 64, ambient=.6)
    m.obj("location", "black_water_mouth", 0, 0, 96, 64, text="location.black_water_mouth")
    writ = unset("mouth.writ")

    # --- the toll channel from the Trench, and the river god's reed hut on the north bank
    m.obj("exit", "to_trench", 0, 33, .9, 4, target="deep_sea", entry="from_mouth"); m.obj("entry", "from_trench", 3, 35, dir=2)
    m.reserve(lambda x, y: x <= 5 and 32 <= y <= 38)
    m.prop("sunken_cabin", 13, 17, "building"); m.prop("reeds", 9, 19); m.prop("reeds", 18.5, 19.5); m.prop("fish_drying_rack", 17, 22)
    m.obj("npc", "river_god", 13, 20, sprite="turtle_elder", dialogue="river_god", dir=0)
    m.obj("shrine", "mouth_shrine", 9, 23, prop="bronze_ding"); m.block |= {(8, 23), (9, 23)}
    m.reserve(lambda x, y: 10 <= x <= 16 and 18 <= y <= 31)
    m.obj("npc", "crab_brother", 16, 38, sprite="crab_soldier", dialogue="crab_brother", dir=2, **{"if": flag("sea.deserter.outcome", 1, "==")})
    m.obj("npc", "crab_brother_pardoned", 16, 38, sprite="crab_soldier", dialogue="crab_brother", dir=2, **{"if": flag("sea.deserter.outcome", 3, "==")})

    # --- the three toll gates: guards and a lever on the near side, the current behind
    for k, gx in enumerate((22, 42, 60), 1):
        g = f"mouth.gate_{k}"
        for y in (29, 41): m.prop("iron_pillar", gx + .5, y + 1); m.block.add((gx, y))
        for y in list(range(8, 29)) + list(range(42, 58)):      # reef on either side of the sluice, so that the gate is the only way past
            if land(gx + .5, y + .5) > -1.6 and maze(gx + .5, y + .5) < -1.6:
                m.block.add((gx, y)); m.keep.add((gx, y))
                m.props.append(dict(kind="prop", name=("reef_boulder_a", "reef_boulder_b", "reef_spire_small")[y % 3], x=gx + .5, y=y + 1, cond=None, overhead=False, flat=False))
        m.prop("toll_gate", gx + .5, 36, solid=False, cond=unset(g) + writ)
        m.obj("sign", f"toll_lever_{k}", gx - 2, 31, solid=True, prop="granary_lever", dialogue=f"toll_lever_{k}", **{"if": unset(g)})
        m.obj("sign", f"toll_lever_{k}_raised", gx - 2, 31, solid=True, prop="granary_lever_on", dialogue="toll_lever_raised", **{"if": flag(g)})
        stream(f"gate_current_{k}", gx, 30, 6, 11, -3, 0, unset(g) + writ)
        stream(f"gate_current_{k}_turned", gx, 30, 6, 11, 2, 0, flag(g))
        m.obj("npc", f"held_family_{k}", gx - 4, 39, sprite="fish_merchant", dialogue="held_family", dir=2, **{"if": unset(g)})
        foes = (("crab_soldier", gx - 3, 33), ("crab_soldier", gx - 3, 37), ("raider_harpooner", gx - 6, 35))
        for i, (kind, x, y) in enumerate(foes, 1): m.enemy(f"gate{k}_guard_{i}", kind, x, y, group=f"gate_crabs_{k}", **{"if": writ + unset(g)})
    m.enemy("pinch_foe", "crab_soldier", 18, 36, group="gate_crabs_1", **{"if": writ + flag("sea.deserter.outcome", 2, "==") + unset("mouth.gate_1")})
    m.obj("npc", "toll_clerk", 53, 39, sprite="clerk", dialogue="toll_clerk", dir=0, **{"if": flag("mouth.tuolong", 0, "==")})
    m.prop("writing_desk", 55, 39.4); m.prop("pearl_crate", 57, 39.6); m.prop("empty_crate", 51, 39.6)

    # --- the reed maze: two gaps in the reeds, a way between them, and a chest in the middle
    path = [(32, 30), (32, 22), (36, 15), (41, 13), (46, 17), (50, 14), (54, 19), (53, 30)]
    m.reserve(lambda x, y: seg(x + .5, y + .5, path) < 1.5)
    m.thicket(["reeds", "reeds", "kelp_tall"], lambda x, y: maze(x + .5, y + .5) > -.2 and seg(x + .5, y + .5, path) > 1.6 and not necks(x + .5, y + .5) > -.5)
    for x, y in ((31, 29), (34, 29), (51, 29), (55, 29)): m.prop("reeds", x, y + .4, solid=False)
    m.obj("chest", "reed_chest", 41, 12, effects=[{"pearls": 60}])
    for i, (x, y) in enumerate(((33, 20), (44, 15), (52, 16)), 1): m.enemy(f"reed_eel_{i}", "reef_eel", x, y, group="reed_eels")

    # --- Tuolong's hall and his strongroom
    m.reserve(lambda x, y: 66 <= x <= 92 and 28 <= y <= 45)
    m.prop("palace_hall", 80, 26, "building")
    for x, y in ((68, 28), (91, 28), (68, 45), (91, 45)): m.prop("dragon_pillar", x, y)
    m.prop("dragon_throne", 80, 30, solid=False)
    m.obj("npc", "tuolong_npc", 80, 32, sprite="eel_captain", dialogue="tuolong", group="tuolong", dir=4, **{"if": flag("mouth.tuolong", 0, "==")})
    m.enemy("tuolong", "tuolong", 80, 32, group="tuolong", waits=True, once=True, **{"if": flag("mouth.tuolong", 0, "==")})
    for x in range(86, 93): m.wall(x, 17)
    for y in range(18, 25): m.wall(92, y)
    for x in range(86, 93):
        if x != 88: m.wall(x, 25)
    for y in range(18, 25): m.wall(86, y)
    room = dict(type="barrier", id="strongroom_door", x=88, y=25, w=1, h=1, p={"solid": True, "dialogue": "strongroom_door", "prop": "vault_door", "if": flag("mouth.tuolong", 0, "==")})
    m.objects.append(room)
    m.obj("chest", "toll_chest", 89, 20, effects=[{"pearls": 90}, {"item": ["peach", 2]}])
    m.prop("treasure_pile", 90.5, 23); m.prop("pearl_crate", 87.5, 19.5)
    m.prop("sea_crystal_large", 64, 20); m.prop("abyssal_vent", 70, 48); m.prop("abyssal_vent", 90, 49)

    # --- layout checks (reach ignores currents: a shut gate's current is passed as closed cells)
    start = (3, 35)
    cells = lambda x, y, w, h: {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    gate = {k: cells(gx, 30, 6, 11) for k, gx in enumerate((22, 42, 60), 1)}
    reeds = cells(30, 27, 4, 3) | cells(51, 27, 4, 3)
    throne, maze_mid = (80, 37), (41, 13)
    room["p"]["solid"] = False
    m.check(start)
    inside = m.reach(start)
    room["p"]["solid"] = True
    assert (89, 21) in inside and (89, 21) not in m.reach(start), "the strongroom door does not guard the toll chest"
    assert throne not in m.reach(start, closed=gate[1]), "the first gate does not close the channel"
    assert throne not in m.reach(start, closed=gate[2] | reeds), "the second gate and the reeds do not close the channel"
    assert throne in m.reach(start, closed=gate[2]), "the reed maze does not go round the second gate"
    assert throne not in m.reach(start, closed=gate[3]), "the third gate does not close the hall"
    assert maze_mid in m.reach(start, closed=gate[2]), "the reed chest cannot be reached"
    busy = {(x, y) for x, y in cells(66, 28, 27, 18) if (x, y) in m.block}
    assert any(not (cells(a, b, 20, 12) & busy) for a in range(66, 74) for b in range(28, 35)), "Tuolong's hall has no open 20 x 12 fighting space"
    m.save()

# ---------------------------------------------------------------- The Treasury (interior boss dungeon)
def treasury():
    m = Map("treasury", 40, 24, "canal", "interior", "deep_sea", ambient=.68, sea=True, boss_seals=True)
    # Stone slab vault + NORTH palace stairs + WEST Trench sluice + EAST Night Market drain, framed by sunken canal water
    m.paint("slab", lambda x, y: (1 <= x <= 39 and 2 <= y <= 23) or (18 <= x <= 22 and 0 <= y <= 2)
            or (0 <= x <= 2 and 12 <= y <= 15) or (38 <= x <= 40 and 12 <= y <= 15))
    # Sunken canal channel separating the NW secret alcove (staff vault across y = 7..9)
    m.paint("canal", lambda x, y: 2 <= x <= 8 and 8 <= y <= 9)
    m.fix(m.v)
    for x in range(1, 39):
        if x not in (19, 20): m.wall(x, 2)
        m.wall(x, 22)
    for y in (0, 1): m.wall(18, y); m.wall(21, y)
    for y in range(3, 22):
        if y not in (12, 13, 14): m.wall(1, y); m.wall(38, y)
    for y in range(3, 8): m.wall(8, y)
    m.reserve(lambda x, y: 9 <= x < 31 and 6 <= y < 19)                                     # open 22 x 13 Central Vault
    m.obj("location", "the_treasury", 2, 3, 35, 18, text="location.the_treasury")

    # Three entrances aligned to their true compass positions on deep_sea:
    # NORTH = Dragon Palace Vault Stairs, WEST = Trench Abyssal Sluice, EAST = Night Market Drain
    m.obj("exit", "to_palace", 19, 0.0, 2, 1.0, target="deep_sea", entry="from_treasury_front"); m.obj("entry", "from_palace", 20, 4.2, dir=0)
    m.obj("exit", "to_sluice", 0.0, 12, 1.0, 3, target="deep_sea", entry="from_treasury_sluice"); m.obj("entry", "from_sluice", 4, 13.5, dir=2)
    m.obj("exit", "to_drain", 39.0, 12, 1.0, 3, target="deep_sea", entry="from_treasury_drain"); m.obj("entry", "from_drain", 35, 13.5, dir=6)

    # People on opposite sides of the conflict + the Vault Warden boss
    m.obj("npc", "treasury_keeper", 16, 4.5, sprite="treasury_keeper", dialogue="treasury_keeper", dir=0)
    m.obj("npc", "smuggler_miao", 34, 16, sprite="smuggler", dialogue="smuggler_miao", dir=6)
    m.obj("npc", "warden_npc", 20, 13, sprite="vault_warden", dialogue="vault_warden", group="vault_warden", dir=4, **{"if": unset("sea.treasury.warden_gone")})
    m.enemy("vault_warden", "vault_warden", 20, 13, group="vault_warden", waits=True, once=True, **{"if": unset("sea.treasury.warden_gone")})
    # Two royal Palace Guards flank the Vault Warden and fight alongside it during the Trial of Arms
    for i, (x, y, d) in enumerate(((15, 11, 1), (25, 11, 7)), 1):
        m.obj("npc", f"tguard_npc_{i}", x, y, sprite="palace_guard", dialogue="vault_trial_guard", group="vault_warden", dir=d, **{"if": unset("sea.treasury.warden_gone") + unset("sea.treasury.stolen")})
        m.enemy(f"trial_guard_{i}", "vault_guard", x, y, group="vault_warden", waits=True, once=True, **{"if": unset("sea.treasury.warden_gone")})
    # Theft rings the alarm: the Warden's two guards and the side doors at once, then reinforcements down the palace stairs.
    # Every further weapon brings one more pair. The usual patrols wait until the player has left and come back.
    alarm = lambda group, *foes: [m.enemy(f"{group}_{i}", k, x, y, group=group, waits=True, once=True) for i, (k, x, y) in enumerate(foes, 1)]
    alarm("vault_alarm", ("palace_guard", 15, 11), ("vault_guard", 25, 11), ("crab_soldier", 3, 13), ("crab_soldier", 36, 13))
    alarm("vault_reinforcements", ("palace_guard", 19.5, 3), ("crab_soldier", 18.4, 5), ("crab_soldier", 20.6, 5))
    for w in ("staff", "mail", "boots", "cap"): alarm(f"vault_alarm_{w}", ("palace_guard", 19, 4), ("crab_soldier", 20.5, 4))
    hostile = ANGRY + [{"flag": "sea.treasury.alarm", "op": "!=", "value": 1}]
    m.enemy("vguard_1", "palace_guard", 13, 5, group="vault_front", **{"if": hostile})
    m.enemy("vguard_2", "palace_guard", 27, 5, group="vault_front", **{"if": hostile})
    m.enemy("vcrab_1", "crab_soldier", 6, 17, group="vault_side", **{"if": hostile})
    m.enemy("vcrab_2", "crab_soldier", 33, 18, group="vault_side", **{"if": hostile})
    m.enemy("vault_eel", "reef_eel", 35, 7)
    # Phase-2 vault currents along north and south aisles; middle stays calm
    m.obj("current", "vault_current_north", 9, 6, 22, 3, flow_x=1.2, flow_y=0.0, boss="vault_warden")
    m.obj("current", "vault_current_south", 9, 15, 22, 3, flow_x=-1.2, flow_y=0.0, boss="vault_warden")

    # The Regalia of the Four Seas on four stands + Wukong's empty Great Pillar socket along the south dais.
    # A stand is empty once its piece has been taken: sea.treasury.<piece> remembers how (1 trust, 2 trial, 3 theft, 4 given back)
    for id_, prop_, taken, x in (("rack_staff", "regalia_stand_staff", "sea.treasury.ebb_tide_staff", 14),
                                 ("rack_mail", "regalia_stand_mail", "sea.treasury.golden_chain_mail", 18),
                                 ("rack_boots", "regalia_stand_boots", "sea.treasury.cloud_boots", 22),
                                 ("rack_cap", "regalia_stand_cap", "sea.treasury.phoenix_cap", 26)):
        m.obj("sign", id_, x, 20, solid=True, prop=prop_, dialogue=id_, **{"if": unset(taken)})
        m.obj("sign", id_ + "_empty", x, 20, solid=True, prop="regalia_stand_empty", dialogue=id_, **{"if": flag(taken)})
    m.obj("sign", "pillar_socket", 10, 20, solid=True, prop="empty_socket", dialogue="pillar_socket")

    # Safe spot (west sluice alcove), staff-vault secret (NW alcove), extra chests, celestial sky chart lead
    m.obj("shrine", "treasury_shrine", 4, 19, prop="bronze_ding"); m.block |= {(3, 19), (4, 19)}
    m.obj("gap", "vault_gap_out", 4, 10, 2, 1.2, to_x=5 * T, to_y=6.5 * T)
    m.obj("gap", "vault_gap_back", 4, 6, 2, 1.2, to_x=5 * T, to_y=11.5 * T)
    m.obj("chest", "vault_secret_chest", 4, 4, effects=[{"item": ["cold_iron", 1]}, {"item": ["abyssal_pearl", 1]}, {"pearls": 75}])
    m.obj("chest", "vault_gold_chest", 36, 20, effects=[{"pearls": 90}, {"item": ["peach", 2]}])
    m.obj("chest", "vault_iron_chest", 2, 20.5, effects=[{"item": ["cold_iron", 1]}, {"pearls": 35}])
    m.obj("sign", "sky_chart", 34, 4, solid=True, prop="sky_chart_stele", dialogue="sky_chart")

    # Rich Dragon Treasury decor: gold hoards, armor stands, weapon racks, banners, lions, braziers, lanterns
    for x, y in ((12, 20.6), (28, 20.6)): m.prop("lion_statue_l" if x < 20 else "lion_statue_r", x, y)
    for x, y in ((17, 4), (23, 4)): m.prop("lion_statue_l" if x < 20 else "lion_statue_r", x, y)
    for x in (13.5, 26.5): m.prop("sect_banner_red", x, 3.6)
    for x in (10, 30): m.prop("sect_banner_indigo", x, 3.6)
    for x, y in ((36, 17.5), (6.5, 15.5)): m.prop("armor_stand", x, y)
    for dx, dy in ((16.5, 3.8), (23.5, 3.8), (11.2, 19.6), (28.8, 19.6)): m.prop("dragon_pillar", dx, dy)
    m.prop("crane_statue_l", 8.2, 6.2); m.prop("crane_statue_r", 31.8, 6.2); m.prop("palace_gong_stand", 33.2, 12.2)
    m.prop("jade_lamp_post", 12.2, 18.2); m.prop("jade_lamp_post", 27.8, 18.2)
    for x, y in ((36.8, 8.8), (3, 15.8)): m.prop("weapon_rack", x, y)
    for x, y in ((32, 6.8), (6.5, 21)): m.prop("spear_rack", x, y)
    for x, y in ((36.5, 5.6), (30, 21), (8, 21), (34, 21.2), (6.5, 4.6), (2.5, 4.6), (32, 4.4)): m.prop("treasure_pile", x, y)
    for x, y in ((34, 19.2), (32, 19.2), (6.5, 19)): m.prop("pearl_crate", x, y)
    m.prop("jar_large", 32, 16.5); m.prop("bronze_ding", 15, 4); m.prop("bronze_ding", 25, 4)
    m.prop("dragon_stele", 11.5, 4); m.prop("dragon_stele", 28.5, 4)
    for x, y in ((9.5, 5.4), (30, 5.4), (8.5, 19.6), (30, 19.6), (35, 10.6), (35, 15), (6.5, 6.6), (2.5, 18.2)): m.prop("jade_lantern", x, y)

    # Checks
    cells = lambda x, y, w, h: {(a, b) for a in range(x, x + w) for b in range(y, y + h)}
    busy = {(x, y) for x, y in cells(9, 6, 22, 13) if (x, y) in m.block}
    assert any(not (cells(a, b, 20, 12) & busy) for a in range(9, 12) for b in range(6, 8)), "treasury has no open 20 x 12 fighting space"
    assert (4, 4) not in m.reach((19, 4)), "treasury secret chest can be reached without the staff"
    for exit_pt in ((19, 2), (1, 13), (38, 13)): assert exit_pt in m.reach((19, 4)), f"treasury exit {exit_pt} is blocked"
    m.check((19, 4), ("vault_secret_chest", "vault_gap_back"))
    m.save()

# ---------------------------------------------------------------- Dragon Palace Interiors (Throne Hall, Inn, Archive, Garrison)
def palace_throne():
    """The Jade Dragon Throne Hall (40 x 24): raised Dragon Throne, crimson carpet, honor guards & court officials."""
    m = Map("palace_throne", 40, 24, "canal", "interior", "palace", ambient=.84, sea=True)
    m.paint("slab", lambda x, y: (1 <= x <= 39 and 2 <= y <= 23) or (18 <= x <= 22 and 22 <= y <= 24))
    m.fix(m.v)
    for x in range(1, 39):
        m.wall(x, 2)
        if x not in (19, 20): m.wall(x, 22)
    for y in range(3, 22): m.wall(1, y); m.wall(38, y)
    for y in (23,): m.wall(18, y); m.wall(21, y)
    m.obj("location", "palace_throne", 2, 3, 35, 18, text="location.palace_throne")
    m.obj("exit", "to_court", 19, 22.8, 2, 1.2, target="deep_sea", entry="from_throne")
    m.obj("entry", "from_court", 20, 20.2, dir=4)

    # Crimson-and-gold imperial carpet aisle leading straight to the Dragon Throne
    for y in (10, 12, 14, 16, 18, 20, 22): m.prop("throne_carpet", 20, y)
    m.prop("dragon_throne", 20, 7.8, solid=False)
    m.block |= {(x, 5) for x in (18, 19, 20, 21)} | {(18, 6), (21, 6), (18, 7), (21, 7)}

    # Enthroned ruler (Dragon King Ao Guang by default; Prince Ao Mo or General Yin after succession!)
    m.obj("npc", "dragon_king", 19.5, 6.2, sprite="dragon_king", dialogue="dragon_king", dir=0, **{"if": [{"flag": "sea.ruler", "op": "!=", "value": 2}, {"flag": "sea.ruler", "op": "!=", "value": 3}]})
    m.obj("npc", "dragon_king_elder", 16.5, 7.5, sprite="dragon_king", dialogue="dragon_king", dir=1, **{"if": outcome_of("sea.ruler", 2)})
    m.obj("npc", "dragon_heir_throne", 19.5, 6.2, sprite="dragon_heir", dialogue="dragon_heir", dir=0, **{"if": outcome_of("sea.ruler", 2)})
    m.obj("npc", "sea_general_throne", 19.5, 6.2, sprite="sea_general", dialogue="sea_general", dir=0, **{"if": outcome_of("sea.ruler", 3)})

    # Golden Imperial Honor Guard & Court Officials lining both sides of the royal aisle
    for i, (x, y, d) in enumerate(((16, 11, 2), (24, 11, 6), (16, 16, 2), (24, 16, 6)), 1):
        m.obj("npc", f"throne_guard_{i}", x, y, sprite="imperial_guard", dialogue="throne_guard", dir=d)
    m.obj("npc", "court_chancellor", 14, 8.5, sprite="court_chancellor", dialogue="court_chancellor", dir=2)
    m.obj("npc", "tide_minister", 26, 8.5, sprite="court_minister", dialogue="tide_minister", dir=6)
    m.obj("npc", "imperial_scribe", 11, 13.5, sprite="court_official", dialogue="imperial_scribe", dir=2)
    m.obj("npc", "court_chamberlain", 29, 13.5, sprite="court_official", dialogue="court_chamberlain", dir=6)
    m.obj("npc", "lady_pearl", 11, 18.5, sprite="palace_lady", dialogue="lady_pearl", dir=2)
    m.obj("sign", "imperial_edict", 29, 19.5, solid=True, prop="dragon_stele", dialogue="imperial_edict")
    m.obj("chest", "throne_chest", 4, 5, effects=[{"pearls": 60}, {"item": ["peach", 2]}])

    # Imperial hall decor: red banners, bronze braziers, scroll racks, lions, armor, jade lanterns & tribute hoards
    for x in (13, 17, 23, 27): m.prop("sect_banner_red", x, 3.6)
    for x in (7, 33): m.prop("sect_banner_indigo", x, 3.6)
    for x in (15.5, 24.5): m.prop("bronze_ding", x, 6.2)
    for x in (17.5, 22.5): m.prop("lion_statue_l" if x < 20 else "lion_statue_r", x, 20.6)
    for x in (10, 30): m.prop("bookshelf_jade", x, 4.2)
    m.prop("dragon_stele", 10, 20.6)
    for x in (6, 34): m.prop("armor_stand", x, 11); m.prop("armor_stand", x, 16); m.prop("coral_planter", x, 20.6)
    m.prop("writing_desk", 9, 13.5); m.prop("treasure_pile", 35, 5.2); m.prop("treasure_pile", 35, 8.2)
    m.prop("imperial_screen", 20.0, 4.4)
    for dx, dy in ((13.0, 11.0), (27.0, 11.0), (13.0, 16.0), (27.0, 16.0)): m.prop("dragon_pillar", dx, dy)
    m.prop("palace_gong_stand", 12.5, 6.2); m.prop("palace_gong_stand", 27.5, 6.2)
    m.prop("crane_statue_l", 17.2, 18.5); m.prop("crane_statue_r", 22.8, 18.5)
    for x, y in ((14, 13.5), (26, 13.5), (14, 19.5), (26, 19.5), (6, 7), (34, 7)): m.prop("jade_lantern", x, y)
    m.check((20, 20)); m.save()

def _small_interior(name, back_entry, ambient=.82):
    m = Map(name, 24, 18, "canal", "interior", "palace", ambient=ambient, sea=True)
    m.paint("slab", lambda x, y: (1 <= x <= 23 and 2 <= y <= 17) or (10 <= x <= 14 and 16 <= y <= 18))
    m.fix(m.v)
    for x in range(1, 23):
        m.wall(x, 2)
        if x not in (11, 12): m.wall(x, 16)
    for y in range(3, 16): m.wall(1, y); m.wall(22, y)
    m.wall(10, 17); m.wall(13, 17)
    m.obj("location", name, 2, 3, 19, 12, text=f"location.{name}")
    m.obj("exit", "to_city", 11, 16.8, 2, 1.2, target="deep_sea", entry=back_entry)
    m.obj("entry", "from_city" if back_entry != "from_archive" else "from_court", 12, 14.2, dir=4)
    return m

def jade_inn():
    """Jade Tide Inn & Teahouse (24 x 18): lantern-lit inn, resting hearth, off-duty guards, brokers & coral bard."""
    m = _small_interior("jade_inn", "from_jade_inn", ambient=.88)
    m.prop("noodle_stall", 12, 5.2); m.prop("jar_large", 8.5, 4.5); m.prop("rice_sacks", 15.5, 4.5)
    m.prop("tea_table", 6, 9); m.prop("bench", 4, 9, solid=False); m.prop("tea_table", 17, 10); m.prop("bench", 19.5, 10, solid=False)
    m.prop("tea_table", 6, 13.5); m.prop("bench", 4, 13.5, solid=False)
    m.prop("meditation_cushion_red", 18, 6, solid=False); m.prop("bookshelf_jade", 20, 4.2)
    m.prop("coral_planter", 4, 15); m.prop("coral_planter", 20, 15)
    m.prop("imperial_screen", 12.0, 3.8); m.prop("guqin_table", 17.0, 6.2); m.prop("penjing_large", 4.0, 11.5)
    m.prop("jade_lamp_short", 9.5, 9.0); m.prop("jade_lamp_short", 14.5, 9.0)
    for x, y in ((5, 5.5), (19, 5.5), (9, 14.5), (15, 14.5)): m.prop("jade_lantern", x, y)
    m.obj("shrine", "inn_hearth", 16, 5.2, prop="bronze_ding"); m.block |= {(15, 5), (16, 5)}
    m.obj("npc", "innkeeper_su", 12, 6.2, sprite="palace_lady", dialogue="innkeeper_su", dir=0)
    m.obj("npc", "offduty_guard", 6, 10.5, sprite="palace_guard", dialogue="offduty_guard", dir=2)
    m.obj("npc", "caravan_broker", 17, 11.5, sprite="fish_merchant", dialogue="caravan_broker", dir=6)
    m.obj("npc", "coral_bard", 18, 7.2, sprite="trench_hermit", dialogue="coral_bard", dir=0)
    m.obj("chest", "inn_chest", 3, 5, effects=[{"pearls": 35}, {"item": ["peach", 2]}])
    m.check((12, 14)); m.save()

def imperial_archive():
    """Imperial Archive & Scriptorium (24 x 18): jade scroll racks, royal histories & scholar scribes."""
    m = _small_interior("imperial_archive", "from_archive", ambient=.80)
    for x in (5, 8, 16, 19): m.prop("bookshelf_jade", x, 4.2)
    for y in (7, 11): m.prop("bookshelf_jade", 3.5, y); m.prop("bookshelf_jade", 20.5, y)
    m.prop("writing_desk", 7, 10.5); m.prop("writing_desk", 17, 10.5); m.prop("lotus_basin", 12, 9.5)
    m.prop("alchemy_furnace", 12.0, 13.4); m.prop("alchemy_table", 12.0, 8.0); m.prop("medicine_shelf", 3.5, 4.2); m.prop("medicine_shelf", 20.5, 4.2)
    m.prop("pill_jars", 8.2, 10.2, solid=False); m.prop("herb_drying_rack", 20.2, 9.0)
    m.prop("sect_banner_indigo", 10.5, 3.6); m.prop("sect_banner_indigo", 13.5, 3.6)
    for x, y in ((6, 6.5), (18, 6.5), (9, 14.5), (15, 14.5)): m.prop("jade_lantern", x, y)
    m.obj("npc", "archive_keeper", 12, 6.2, sprite="treasury_keeper", dialogue="archive_keeper", dir=0)
    m.obj("npc", "archive_scribe", 7, 12, sprite="court_official", dialogue="archive_scribe", dir=2)
    m.obj("sign", "archive_tides", 6, 14.2, solid=True, prop="dragon_stele", dialogue="archive_tides")
    m.obj("sign", "archive_wukong", 12, 4.2, solid=True, prop="dragon_stele", dialogue="archive_wukong")
    m.obj("sign", "archive_heaven", 18, 14.2, solid=True, prop="sky_chart_stele", dialogue="archive_heaven")
    m.obj("chest", "archive_chest", 20, 13.6, effects=[{"pearls": 70}])
    m.check((12, 14)); m.save()

def garrison_hall():
    """Garrison Command Hall (24 x 18): tactical war table, uniformed crab troopers & barracks dispatches."""
    m = _small_interior("garrison_hall", "from_garrison", ambient=.80)
    m.prop("war_table", 12, 9.5)
    for x in (4.5, 19.5): m.prop("weapon_rack", x, 5); m.prop("spear_rack", x, 13.5)
    for x in (7.5, 16.5): m.prop("armor_stand", x, 4.6)
    m.prop("war_drum", 5, 10.5); m.prop("sect_banner_indigo", 10, 3.6); m.prop("sect_banner_indigo", 14, 3.6)
    m.prop("palace_gong_stand", 12.0, 4.4); m.prop("talisman_board", 6.0, 4.5)
    m.prop("barrel", 19, 11); m.prop("pearl_crate", 19, 8.5)
    for x, y in ((9, 5), (15, 5), (9, 14.5), (15, 14.5)): m.prop("jade_lantern", x, y)
    m.obj("npc", "garrison_captain", 12, 6.8, sprite="trench_captain", dialogue="garrison_captain", dir=0)
    m.obj("npc", "crab_armourer", 6, 8, sprite="crab_soldier", dialogue="crab_armourer", dir=2)
    m.obj("npc", "crab_orderly", 17, 10, sprite="crab_soldier", dialogue="crab_orderly", dir=6)
    m.obj("sign", "garrison_board", 18, 6.2, solid=True, prop="shop_sign_tall", dialogue="garrison_board")
    m.obj("chest", "garrison_chest", 3, 7, effects=[{"pearls": 45}, {"item": ["peach", 2]}])
    m.check((12, 14)); m.save()

# ---------------------------------------------------------------- the painted scroll map
class Brush:
    """Draws the scroll map in units of the 640 by 360 screen, on a picture with twice that many pixels."""
    def __init__(s, im): s.d = ImageDraw.Draw(im)
    def flat(s, pts): return [v * 2 for p in pts for v in (p if isinstance(p, (tuple, list)) else (p,))]
    def line(s, pts, width=1, **k): s.d.line(s.flat(pts), width=round(width * 2), **k)
    def polygon(s, pts, **k): s.d.polygon(s.flat(pts), **k)
    def box(s, b): x0, y0, x1, y1 = s.flat(b); return round(x0), round(y0), round(x1) + 1, round(y1) + 1
    def rectangle(s, b, **k): s.d.rectangle(s.box(b), width=2, **k)
    def ellipse(s, b, **k): s.d.ellipse(s.box(b), width=2, **k)
    def arc(s, b, a0, a1, **k): s.d.arc(s.box(b), a0, a1, width=2, **k)

def scroll_picture():
    C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(paper="e8dcc4", paper2="d2c4a8", line="6b5f52", ink="3a3440", green="80995f", green2="557046", water="8aaeb3", water2="6f97a0", red="c8483a",
         snow="e4e6e0", rock="9d9079", rock2="837665", road="a5705a", gold="d8a84a", autumn="e07b5f", autumn2="8e2f2a").items()}
    im = Image.new("RGB", (1280, 720), C["paper"]); d = Brush(im); r = random.Random(5); n = noise("scroll")
    for y in range(0, 720, 2):
        for x in range(0, 1280, 2):
            if n(x / 2, y / 2, 40) + .5 * n(x / 2, y / 2, 12) > .45: im.paste(C["paper2"], (x, y, x + 2, y + 2))
    coast = lambda x: 292 + 10 * n(x, 0, 40) if x < 250 else 292 + (x - 250) * 1.2 + 8 * n(x, 0, 30)
    for x in (k / 2 for k in range(1280)):
        c = coast(x)
        if c < 360: d.line((x, c, x, 360), .5, fill=C["water"]); d.line((x, c, x, c + 2), .5, fill=C["ink"]); d.line((x, c + 6, x, c + 7), .5, fill=C["paper"])
    for y in (k / 2 for k in range(720)):
        w = 84 + 8 * n(0, y, 30) if y < 300 else 0
        if w: d.line((0, y, w, y), .5, fill=C["water"]); d.line((w, y, w + 2, y), .5, fill=C["ink"])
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
        i = IMG["buildings"][name]; i = i.resize((round(i.width * sc), round(i.height * sc)), 0); im.paste(i, (round(x * 2 - i.width / 2), round(y * 2 - i.height)), i)
    (ROOT / "assets/ui").mkdir(exist_ok=True); im.save(ROOT / "assets/ui/scroll_map.png")

c = Image.new("RGBA", (4 * T, T)); d = ImageDraw.Draw(c)     # open, solid, water, cloud sea
d.rectangle((T, 0, 2 * T - 1, T - 1), fill=(220, 40, 40, 140)); d.rectangle((2 * T, 0, 3 * T - 1, T - 1), fill=(40, 90, 220, 140)); d.rectangle((3 * T, 0, 4 * T - 1, T - 1), fill=(240, 240, 255, 140))
if not (ROOT / "maps/collision.png").exists() or OVERWRITE: c.save(ROOT / "maps/collision.png")
import reck_maps; reck_maps.install(globals())    # the Reckoning's changes to maps made below
mountain(); ferry(); shrine(); hermit(); cave(); upper_sea(); hold(); deep_sea(); treasury(); palace_throne(); jade_inn(); imperial_archive(); garrison_hall(); black_water_mouth()
ambush("ambush_road", "road", [("tiger", 27, 13), ("tiger", 28, 20), ("river_archer", 33, 16)], ["pine_tree", "willow_tree", "plum_tree"], 3)
ambush("ambush_forest", "forest", [("shield_guard", 26, 16), ("river_archer", 32, 12), ("tiger", 28, 21)], ["pine_tree", "pine_tree", "bamboo_dense"], 4)
scroll_picture()
import ground_maps; ground_maps.build(globals())      # the Cracked Plain and White Bone Ridge
import sky_maps; sky_maps.build(globals())            # Heaven, the hermit's cliffs and the patrons' hunters
reck_maps.build(globals())                            # the Burning West, the Graves and the Gate of Shadows
if KEPT:
    print(f"{len(KEPT)} maps already exist and were left as they are: maps are edited in Tiled now. "
          f"To lay one out again from this script, losing its edits, run with --overwrite <map id>.")
