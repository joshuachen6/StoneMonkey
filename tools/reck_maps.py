"""Maps of the Reckoning: the Burning West, the Palace of the Iron Fan, the Furnace, the Ten Thousand Graves, the Gate of
Shadows and the ash-field ambush, and what the Reckoning changes on maps that already exist.

Two calls from tools/make_maps.py:
  install(globals())  before the first map is made. Every later Map.save first runs this file's patch for that map, so
                      the Reckoning's additions sit on top of whatever the map's own code (and anyone filling it with
                      props) has put there. Nothing in the other map scripts needs to know about the Reckoning.
  build(globals())    at the end, for the new maps.

The rule from docs/the_reckoning.md: state changes occupants, not maps. The same maps serve every outcome through
conditions; ruins are the only variants, and only where the Burning Night requires them."""
import json, math
from PIL import Image, ImageDraw
import reck_art

T = 32
def on(name, value=1, op=">="): return [{"flag": name, "op": op, "value": value}]
def off(name): return on(name, 0, "==")
def stage_is(q, s, op="=="): return [{"stage": [q, s], "op": op}]
alive = lambda who: on(f"fate.{who}", 0, "==")
BEGUN = on("reck.list", 1)
FIGHTING, CALM = on("finale.fighting", 1, "=="), on("finale.fighting", 1, "!=")
OVERRUN, STANDING = on("reck.mountain_overrun"), off("reck.mountain_overrun")

PATCH = {}
def patch(name):
    def put(f): PATCH[name] = f; return f
    return put

def install(tools):
    globals().update({k: v for k, v in tools.items() if not k.startswith("_") and k not in ("build", "install", "on", "off", "patch")})
    SOLID_PROPS.update(reck_art.SOLID); TREES.update(reck_art.NARROW); FOOT.update(reck_art.FOOTPRINT)
    Map_ = tools["Map"]; plain_save = Map_.save
    def save(s):
        if s.name in PATCH: PATCH[s.name](s)
        plain_save(s)
    Map_.save = save
    picture = tools["scroll_picture"]
    def scroll_picture(): picture(); volcanoes()
    tools["scroll_picture"] = scroll_picture

# ---------------------------------------------------------------- helpers for patches
def clear(m, x0, y0, x1, y1, keep_objects=True):
    """Takes every prop standing in the tiles x0..x1, y0..y1 out of a map that is already laid out, and frees those tiles."""
    inside = lambda x, y: x0 <= x <= x1 and y0 <= y <= y1
    m.props = [p for p in m.props if not (p["kind"] != "building" and inside(math.floor(p["x"]), math.ceil(p["y"]) - 1))]
    m.block -= {(x, y) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1)}
    if not keep_objects: m.objects = [o for o in m.objects if not inside(int(o["x"]), int(o["y"]))]
def add_if(m, ids, cond):
    """Adds conditions to objects already placed, by id."""
    for o in m.objects:
        if o["id"] in ids: o["p"]["if"] = list(o["p"].get("if", [])) + cond
def point(m, id_, x, y): m.obj("point", id_, x, y)
CHARRED = None
def scorch(m, name, test, cond):
    """Ground burned to ash where test(x, y), shown while cond holds. Only grass and rock char: paving and dirt stay as they are."""
    global CHARRED
    if CHARRED is None: CHARRED = {int(a): b for a, b in json.loads((ROOT / "assets/tiles/reck.json").read_text())["charred"].items()}
    cells = {}
    for y in range(m.h):
        for x in range(m.w):
            g = m.tile(m.v, x, y)
            if test(x, y) and g in CHARRED: cells[x, y] = CHARRED[g]
    m.overlays.append((name, cells, cond))
def ruin(m, keep, burnt, standing, names=None):
    """Every building (of these names) that has a burnt copy and is not kept becomes that copy while `burnt` holds."""
    for p in [p for p in m.props if p["kind"] == "building" and not p["name"].startswith("burnt_")
              and (names is None or p["name"] in names) and not keep(p) and (ROOT / f"assets/buildings/burnt_{p['name']}.png").exists()]:
        whole = list(p["cond"] or [])
        p["cond"] = whole + standing; m.props.append(dict(p, name="burnt_" + p["name"], cond=whole + burnt))
def char_trees(m, test, burnt, standing):
    """Trees, bushes and flowers where test(x, y) burn while `burnt` holds: trees to charred trunks, bushes to stumps, flowers to nothing."""
    for p in [p for p in m.props if p["kind"] == "prop" and not p["cond"] and test(p["x"], p["y"])]:
        n = p["name"]
        if any(k in n for k in ("tree", "pine", "willow", "bamboo")): p["cond"] = standing; m.props.append(dict(p, name="charred_tree", cond=burnt, flat=False))
        elif "bush" in n or "shrub" in n: p["cond"] = standing; m.props.append(dict(p, name="burnt_stump", cond=burnt, flat=False))
        elif "flower" in n or "grass_tuft" in n: p["cond"] = standing

# ---------------------------------------------------------------- Flower Fruit Mountain
GRAVES_BY_POOL = (("young_monkey", 26.6, 16.6), ("scout", 38.4, 17.4), ("old_ape", 40.4, 17.6))
@patch("flower_fruit_mountain")
def mountain(m):
    # the list comes up the south path
    m.obj("npc", "bailiff_hei", 32, 37, sprite="bailiff_hei", dialogue="bailiff_hei", dir=0, **{"if": stage_is("withheld_rain", "complete") + off("reck.list")})
    m.obj("area", "bailiff_reads", 28, 38, 9, 3, dialogue="bailiff_hei", **{"if": stage_is("withheld_rain", "complete") + off("reck.list")})
    # who lives, and who is buried by the pool
    add_if(m, {"young_monkey"}, alive("young_monkey")); add_if(m, {"scout_monkey"}, alive("scout")); add_if(m, {"old_ape"}, alive("old_ape"))
    add_if(m, {"whisker_guard"}, on("fate.old_whisker", 3, "!="))
    for who, x, y in GRAVES_BY_POOL: m.prop("grave_mound", x, y, cond=on(f"fate.{who}", 1, "=="), solid=False)
    # nobody leaves while a wave is on the mountain
    add_if(m, {"to_scroll", "to_cave", "to_cliffs"}, CALM)
    # the great hall, on the west side below the huts: the second place to hold in the last stand
    clear(m, 8, 25, 20, 37)
    m.prop("great_hall", 14, 31, "building")
    m.prop("sect_banner_red", 9.6, 32.4); m.prop("sect_banner_red", 18.4, 32.4)
    m.obj("location", "great_hall", 8, 26, 12, 9, text="location.great_hall")
    m.obj("entry", "finale_hall", 14, 33, dir=0)
    for i, (x, y) in enumerate(((10, 35), (18, 35), (14, 36.5)), 1): point(m, f"hall_{i}", x, y)
    m.obj("entry", "finale_falls", 32, 17, dir=0)
    for i, (x, y) in enumerate(((27, 19), (37, 19), (32, 21)), 1): point(m, f"falls_{i}", x, y)
    for i, (x, y) in enumerate(((28, 33), (36, 33), (32, 36)), 1): point(m, f"night_{i}", x, y)
    # the war drum at the path fork
    clear(m, 25, 31, 27, 32)
    m.obj("sign", "war_drum", 25.5, 31, 2, 1, prop="war_drum", dialogue="war_drum", **{"if": BEGUN}); m.block |= {(25, 31), (26, 31)}
    # the two building plots: a watchtower over the south path, treehouses for whoever was taken in
    clear(m, 37, 35, 42, 40)
    m.prop("stone_watchtower", 39.5, 40, "building", cond=on("reck.watchtower"))
    clear(m, 41, 36, 49, 40); clear(m, 47, 29, 53, 33)
    for x, y in ((45, 39), (50, 32.5)):
        m.prop("monkey_treehouse", x, y, "building", cond=on("reck.treehouses") + STANDING)
        m.prop("burnt_treehouse", x, y, "building", cond=on("reck.treehouses") + OVERRUN)
    # a night the mountain was overrun: the old treehouses burned too
    for p in [p for p in m.props if p["kind"] == "building" and p["name"] == "monkey_treehouse" and not p["cond"]]:
        p["cond"] = STANDING; m.props.append(dict(p, name="burnt_treehouse", cond=OVERRUN))
    m.prop("burnt_stump", 21.5, 21.2, cond=OVERRUN, solid=False); m.prop("ash_barrel", 18.6, 22.4, cond=OVERRUN, solid=False)
    camp = lambda x, y: 8 <= x <= 56 and 8 <= y <= 42 and not (24 <= x <= 40 and 9 <= y <= 22)      # everywhere but the falls and the pool
    burnt_at = [(p["x"], p["y"]) for p in m.props if p["name"] == "burnt_treehouse"] + [(20, 22)]      # fire spread from each house that burned
    scorched = lambda x, y: camp(x, y) and min(math.hypot(x - bx, (y - by) * 1.2) for bx, by in burnt_at) < 6.5 + 2 * m.n(int(x), int(y), 8)
    char_trees(m, lambda x, y: scorched(x, y - 1), OVERRUN, STANDING)
    scorch(m, "ash", scorched, OVERRUN)
    for x, y in ((44.5, 28), (23, 35.5), (52, 37), (11.5, 28.5), (36.5, 41)): m.prop("burnt_stump", x, y, cond=OVERRUN, solid=False)
    for x, y, b in ((29, 29.5, "bones_a"), (46, 33.5, "barrel_broken"), (15.5, 24, "jar_broken")): m.prop(b, x, y, cond=OVERRUN, solid=False)
    # newcomers
    for i, (x, y, d) in enumerate(((44, 41, 0), (48, 35, 6), (51, 34.5, 2)), 1):
        m.obj("npc", f"mountain_refugee_{i}", x, y, sprite="refugee", dialogue="refugee", dir=d, **{"if": on("reck.refugees", 1) + on("reck.refugees", 2, "<=")})
    m.obj("npc", "ruo_home", 21, 26, sprite="wagoner_ruo", dialogue="wagoner_ruo", dir=0, **{"if": on("ruo.safe") + alive("ruo")})
    m.obj("npc", "jiao_home", 38, 22, sprite="grandfather_jiao", dialogue="grandfather_jiao", dir=6, **{"if": on("reck.west", 3, "==")})
    for i, (x, y) in enumerate(((30, 40.5), (34.5, 40.5)), 1):
        m.obj("npc", f"garrison_heaven_{i}", x, y, sprite="celestial_guard", dialogue="garrison_soldier", dir=0, **{"if": on("reck.letter.heaven")})
        m.obj("npc", f"garrison_dragon_{i}", x - .5, y - 2.5, sprite="crab_soldier", dialogue="garrison_soldier", dir=0, **{"if": on("reck.letter.dragon")})
    m.check((32, 27)); m.check((32, 27), flooded=True)

@patch("water_curtain_cave")
def cave(m):
    add_if(m, {"grandmother_mo"}, alive("grandmother_mo")); add_if(m, {"young_monkey"}, alive("young_monkey"))
    add_if(m, {"whisker_guard"}, on("fate.old_whisker", 3, "!="))
    m.obj("npc", "whisker_freed", 22, 16, sprite="catfish", dialogue="whisker_pool", dir=2, **{"if": on("fate.old_whisker", 3, "==") + on("finale.done")})
    m.prop("stone_tomb_stele", 14.5, 10.4, cond=on("fate.grandmother_mo", 1, "=="), solid=False)
    add_if(m, {"to_mountain"}, CALM)
    m.obj("entry", "finale_cave", 20, 17, dir=0)
    for i, (x, y) in enumerate(((10, 12), (16, 15), (25, 16)), 1): point(m, f"cave_{i}", x, y)
    point(m, "macaque_point", 18.5, 8.5)
    m.obj("area", "epilogue", 4, 4, 30, 16, dialogue="epilogue", **{"if": on("finale.done") + off("epilogue.seen")})

@patch("stone_ferry")
def ferry(m):
    burned, whole = on("reck.ferry_burned"), off("reck.ferry_burned")
    town = lambda x, y: 31 <= x <= 84 and 51 <= y <= 88
    # the town burned: every house, the inn, the teahouse, the potter's and the granary. The stone buildings stand,
    # and so does the library over the shrine stairs.
    ruin(m, lambda p: not town(p["x"], p["y"]), burned, whole)
    char_trees(m, town, burned, whole)
    WRECK = {"market_stall": "burnt_cart", "noodle_stall": "burnt_cart", "tea_awning": "burnt_cart", "hand_cart": "burnt_cart", "jar_large": "jar_broken",
             "firewood_pile": "ash_barrel", "fruit_basket_peaches": "clay_urn_broken", "tea_table": "barrel_broken", "writing_desk": "chest_broken",
             "laundry_line": None, "lantern_string": None, "pole_lantern": None, "penjing_large": "burnt_stump"}
    for p in [p for p in m.props if p["kind"] == "prop" and not p["cond"] and p["name"] in WRECK and town(p["x"], p["y"])]:
        p["cond"] = whole
        if WRECK[p["name"]]: m.props.append(dict(p, name=WRECK[p["name"]], cond=burned, flat=False))
    scorch(m, "ash", lambda x, y: ((x - 57) / 26) ** 2 + ((y - 69) / 18) ** 2 < 1 + .3 * m.n(x, y, 12), burned)
    for x, y in ((49.5, 70.2), (44, 64.5), (71.5, 70.5), (58, 66), (62, 79.5), (45.5, 75), (68.5, 58.5)): m.prop("burnt_stump", x, y, cond=burned, solid=False)
    for x, y in ((51.5, 69.4), (40.5, 66.5), (66, 71)): m.prop("ash_barrel", x, y, cond=burned, solid=False)
    for x, y, b in ((47.5, 63.5, "bones_a"), (56.5, 74.5, "bones_b"), (78, 72.5, "barrel_broken"), (42, 80.5, "jar_broken")): m.prop(b, x, y, cond=burned, solid=False)
    # the one who died that night is buried by the river
    m.prop("grave_mound", 60, 83.5, cond=on("fate.elder_qiao", 1, "=="), solid=False); m.prop("grave_mound_b", 62, 83.5, cond=on("fate.widow_lan", 1, "=="), solid=False)
    add_if(m, {"merchant_bixi"}, on("fate.bixi", 2, "!=")); add_if(m, {"elder_qiao"}, alive("elder_qiao")); add_if(m, {"widow_lan"}, alive("widow_lan"))
    m.obj("npc", "ferryman", 83.5, 13, sprite="ferryman", dialogue="ferryman", dir=4, **{"if": BEGUN})
    for i, (x, y) in enumerate(((46, 66), (70, 69), (46, 81)), 1): point(m, f"ferry_night_{i}", x, y)

@patch("hermit_clearing")
def hermit(m): add_if(m, {"hermit"}, alive("hermit"))

@patch("cracked_plain")
def plain(m):
    besieged = on("siege.state", 1, "==")
    # the siege lines outside the south and north gates
    for x, y in ((50, 85.5), (61, 85.5), (49, 51.5), (61, 51.5)): m.prop("wooden_barricade", x, y, cond=besieged, solid=False)
    for x, y in ((47, 88), (64, 87.5), (46, 49.5)): m.prop("campfire_lit", x, y, cond=besieged, solid=False)
    m.prop("siege_ladder_rack", 66.5, 85.5, cond=besieged, solid=False)
    for x, y in ((44.5, 90.5), (68, 90)): m.prop("refugee_tent", x, y, cond=besieged, solid=False)
    kinds = {1: [("plains_bandit", 3), ("plains_archer", 2)], 2: [("celestial_guard", 3), ("heaven_elite", 1)], 3: [("clan_warrior", 3), ("fire_imp", 2)]}
    spots = [(52, 86), (58, 87), (55, 89), (49, 88), (62, 88)]
    for k, name in ((1, "bandits"), (2, "magistrate"), (3, "clans")):
        foes = [e for e, n in kinds[k] for _ in range(n)]
        for i, (e, (x, y)) in enumerate(zip(foes, spots), 1):
            m.enemy(f"siege_{name}_{i}", e, x, y, group=f"siege_{name}", once=True, **{"if": besieged + on("siege.kind", k, "==")})
    for i, (x, y, w, h) in enumerate(((53, 79, 5, 1), (53, 54, 5, 1), (35, 66, 1, 3)), 1):
        m.obj("barrier", f"siege_gate_{i}", x, y, w, h, solid=True, dialogue="militia", **{"if": besieged})
    m.obj("npc", "militia_captain", 58, 76.5, sprite="town_guard", dialogue="militia", dir=4, **{"if": BEGUN})
    add_if(m, {"auntie_sui"}, alive("auntie_sui"))
    # the column on the Dry Canal
    col = on("reck.refugees", 0, "==") + BEGUN
    clear(m, 40, 30, 50, 37)
    for x, y in ((42, 32.5), (47.5, 31.5), (44, 36.5)): m.prop("refugee_tent", x, y, cond=col, solid=False)
    m.prop("campfire_lit", 45, 34.4, cond=col, solid=False); m.prop("hand_cart", 49.5, 35.5, cond=col, solid=False)
    m.obj("npc", "headman_wu", 45.5, 33, sprite="headman_wu", dialogue="headman_wu", dir=0, **{"if": col})
    for i, (x, y, d) in enumerate(((42.5, 34.5, 2), (48, 33.5, 6), (41, 36.5, 0)), 1): m.obj("npc", f"column_{i}", x, y, sprite="refugee", dialogue="refugee", dir=d, **{"if": col})
    m.obj("location", "refugee_camp", 38, 28, 14, 10, text="location.refugee_camp")
    # the way east to the Ten Thousand Graves
    clear(m, 104, 40, 111, 43)
    m.obj("exit", "to_graves", 110.9, 40, 1.1, 3, target="ten_thousand_graves", entry="from_plain", **{"if": BEGUN}); m.obj("entry", "from_graves", 108, 41.5, dir=6)
    m.prop("stone_tomb_stele", 106.5, 39.6, solid=False)
    # the dead walk the plain once the Register burns
    for i, (x, y) in enumerate(((30, 70), (80, 60), (96, 84), (22, 20)), 1): m.enemy(f"plain_dead_{i}", "risen_dead", x, y, **{"if": on("reck.register", 1, "==")})
    m.check((55, 91))

# ---------------------------------------------------------------- the scroll map
def volcanoes():
    """The north-west peaks above the Burning West turn to ash and fire."""
    path = ROOT / "assets/ui/scroll_map.png"; im = Image.open(path).convert("RGB"); d = ImageDraw.Draw(im)
    C = {k: tuple(int(v[i:i + 2], 16) for i in (0, 2, 4)) for k, v in dict(rock="5b5e68", rock2="40424c", ink="3a3440", lava="c8483a", glow="e07b5f", ash="837665").items()}
    def peak(x, y, w, h):
        x, y, w, h = x * 2, y * 2, w * 2, h * 2
        pts = [(x - w, y), (x - w * .45, y - h * .7), (x - w * .15, y - h), (x + w * .15, y - h), (x + w * .5, y - h * .6), (x + w, y)]
        d.polygon(pts, fill=C["rock"], outline=C["ink"]); d.polygon([(x + w * .15, y - h), (x + w, y), (x + w * .2, y)], fill=C["rock2"])
        d.line([(x - w * .05, y - h), (x - w * .2, y - h * .55), (x - w * .05, y - h * .2)], fill=C["lava"], width=3)
        d.ellipse((x - w * .25, y - h - 10, x + w * .2, y - h + 2), fill=C["ash"])
    for x, y, w, h in ((150, 92, 20, 26), (196, 96, 22, 30), (172, 74, 18, 22)): peak(x, y, w, h)
    for k in range(9):
        x = 2 * (140 + k * 9); y = 2 * (100 + (k % 3) * 3)
        d.line([(x, y), (x + 8, y + 3), (x + 14, y)], fill=C["glow"], width=2)
    im.save(path)

# ---------------------------------------------------------------- the new maps
def build(tools):
    globals().update({k: v for k, v in tools.items() if not k.startswith("_") and k not in ("build", "install", "on", "off", "patch")})
    ground = json.loads((ROOT / "assets/tiles/ground.json").read_text())
    straw = {int(a): b for a, b in ground["dry"].items()}
    charred = {int(a): b for a, b in json.loads((ROOT / "assets/tiles/reck.json").read_text())["charred"].items()}

    class Land(Map):
        """A land map. look: 'charred' (the Burning West: ash and basalt) or 'dry' (the plains in drought)."""
        def __init__(s, *a, look=None, **k): super().__init__(*a, **k); s.look = {"charred": charred, "dry": straw}.get(look, {})
        def tile(s, v, x, y): g = s.day_tile(v, x, y); return s.look.get(g, g)
        def obj(s, type_, id_, x, y, w=1, h=1, **p):
            if type_ in ("location", "area"): s.objects.append(dict(type=type_, id=id_, x=x, y=y, w=w, h=h, p=p))
            else: super().obj(type_, id_, x, y, w, h, **p)
        def lava(s, id_, x, y, w, h, period, pause, delay=0):
            """A lava flow over the tiles x..x+w, y..y+h. It flows for `pause` ticks of every `period`, `delay` ticks into the cycle."""
            s.objects.append(dict(type="lava", id=id_, x=x, y=y, w=w, h=h, p=dict(period=period, pause=pause, delay=float(delay))))
            s.keep |= {(x + i, y + j) for i in range(w) for j in range(h)}
        def burner(s, id_, x, y): s.obj("shrine", id_, x, y, prop="bronze_ding"); s.block |= {(x - 1, y), (x, y)}
    globals()["Land"] = Land
    burning_west(); iron_fan_palace(); the_furnace(); ten_thousand_graves(); gate_of_shadows(); ambush_ash()

ASH_TREES = ["charred_tree", "charred_tree", "basalt_spire", "lava_rock_a", "lava_rock_b"]
ASH_LITTER = ["burnt_stump", "lava_rock_b", "bones_a", "rock_small"]

def burning_west():
    m = Land("burning_west", 112, 96, "grass", "region", "travel", look="charred", seed=8)
    n = m.n
    road = [(55, 99), (55, 80), (53, 64), (55, 50), (56, 30), (56, 18)]
    market_road = [(53, 62), (40, 58), (26, 54)]
    furnace_road = [(55, 50), (72, 46), (88, 42), (93, 39)]
    m.paint("rock", lambda x, y: n(x, y, 9) > .35 or x > 76 and y > 56 and n(x, y, 6) > -.2)          # basalt fields, the lava country in the south-east
    m.paint("dirt", lambda x, y: 8 <= x <= 32 and 42 <= y <= 64)                                         # the market's trodden ground
    m.paint("slab", lambda x, y: 42 <= x <= 70 and 6 <= y <= 24)                                          # the palace forecourt
    m.paint("dirt", lambda x, y: 82 <= x <= 104 and 32 <= y <= 48)
    for pts, w in ((road, 1.8), (market_road, 1.4), (furnace_road, 1.4)): m.road("dirt", pts, w)
    m.fix(m.v)
    # the Ash Road: three flows cross it, each on its own rhythm
    m.lava("flow_1", 46, 82, 19, 2, 360, 150); m.lava("flow_2", 44, 74, 20, 2, 300, 120, 100); m.lava("flow_3", 46, 67, 16, 2, 420, 180, 230)
    for x, y in ((44.5, 84), (66, 84), (43, 76), (65.5, 76), (45, 69), (63, 69)): m.prop("lava_pool", x, y)
    m.obj("location", "ash_road", 40, 62, 30, 34, text="location.ash_road")
    # before the Reckoning the clans keep the road closed
    m.obj("barrier", "west_closed", 0, 88, 112, 1, solid=True, dialogue="west_closed", **{"if": off("reck.list")})
    for x in range(40, 72, 4): m.prop("lava_rock_b", x + .5, 88.6, cond=off("reck.list"), solid=False)
    m.obj("entry", "from_scroll", 55, 92, dir=4); m.obj("exit", "to_scroll", 49, 94.9, 12, 1.1, target="scroll", entry="burning_west")
    # Wagoner Ruo's burned caravan, and the hounds that pick at it
    for x, y in ((60.5, 87), (63.5, 89.5), (66, 86.5)): m.prop("burnt_cart", x, y)
    m.prop("ash_barrel", 62, 91); m.prop("rice_sacks", 64.5, 91.5)
    m.obj("npc", "wagoner_ruo", 62, 88, sprite="wagoner_ruo", dialogue="wagoner_ruo", dir=6, **{"if": off("ruo.safe") + alive("ruo")})
    for i, (x, y) in enumerate(((74, 86), (78, 82), (73, 79)), 1): m.enemy(f"ash_hound_{i}", "cinder_hound", x, y, group="ash_hounds", once=True)
    m.burner("ash_shrine", 51, 58)
    # Banana Leaf Market, in the west
    burnt, standing = on("reck.west", 3, "=="), on("reck.west", 3, "!=")
    for x, y in ((14, 47), (24, 47), (14, 58), (24, 58)):
        m.prop("market_awning", x, y, "building", cond=standing); m.prop("burnt_house_b", x, y, "building", cond=burnt)
    for x, y in ((9.5, 44), (30.5, 44), (9.5, 61), (31, 61), (19, 43.5), (6.5, 52), (33, 52.5)):
        m.prop("banana_tree_fruit" if (x + y) % 3 < 1.5 else "banana_tree", x, y, cond=standing); m.prop("charred_tree", x, y, cond=burnt, solid=False)
    for x, y in ((18, 51), (21.5, 54.6)): m.prop("market_stall", x, y, cond=standing, solid=False); m.prop("burnt_cart", x, y, cond=burnt, solid=False)
    for x, y, b in ((12, 53, "bones_a"), (27, 49.5, "bones_b"), (20, 60, "ash_barrel"), (16, 45.5, "burnt_stump"), (28.5, 57, "clay_urn_broken"),
                    (11, 57.5, "barrel_broken"), (25, 53.5, "jar_broken"), (19.5, 47.5, "burnt_cart"), (7.5, 48, "burnt_stump"), (31.5, 48.5, "ash_barrel")):
        m.prop(b, x, y, cond=burnt, solid=False)
    m.obj("npc", "grandfather_jiao", 19.5, 52, sprite="grandfather_jiao", dialogue="grandfather_jiao", dir=0, **{"if": standing})
    for i, (x, y, d) in enumerate(((15.5, 50, 2), (24, 51.5, 6), (20, 56.5, 0)), 1): m.obj("npc", f"market_trader_{i}", x, y, sprite="market_trader", dialogue="market_trader", dir=d, **{"if": standing})
    m.obj("location", "banana_market", 6, 42, 28, 22, text="location.banana_market")
    # the Palace of the Iron Fan, in the north
    m.prop("fan_palace", 56, 16, "building")
    m.obj("exit", "to_palace", 55, 16.1, 2, .9, target="iron_fan_palace", entry="door"); m.obj("entry", "from_palace", 56, 18, dir=4)
    for x in (47.5, 50.5): m.prop("bull_banner", x, 19.6)
    for x in (61.5, 64.5): m.prop("fan_banner", x, 19.6)
    m.obj("npc", "clan_hunter", 47, 22, sprite="clan_hunter", dialogue="clan_hunter", dir=2)
    for i, (x, y) in enumerate(((44, 12), (68, 12)), 1): m.obj("npc", f"palace_guard_{i}", x, y, sprite="bull_guard", dialogue="bull_loyalist_post", dir=4)
    shade = stage_is("sworn_brother", "decided") + off("reck.macaque_seen")
    m.obj("area", "macaque_steps", 48, 18, 16, 6, dialogue="macaque_reveal", group="macaque_first", **{"if": shade})
    m.enemy("macaque_shade", "macaque_shade", 56, 22, group="macaque_first", waits=True, once=True, **{"if": shade})
    m.obj("location", "iron_fan_palace", 40, 4, 32, 21, text="location.iron_fan_palace")
    # the Furnace, in the east, and the lava fields below it
    m.prop("furnace_hall", 93, 39, "building")
    m.obj("exit", "to_furnace", 92.5, 39.1, 1.6, .9, target="the_furnace", entry="door"); m.obj("entry", "from_furnace", 93, 41, dir=4)
    for x, y in ((86, 40), (99.5, 40.5), (88.5, 45)): m.prop("lava_pool", x, y)
    m.prop("anvil", 97, 44); m.prop("spear_bundle", 89.5, 37.5); m.prop("quench_trough", 99, 46.5)
    m.obj("location", "the_furnace", 80, 30, 26, 20, text="location.the_furnace")
    m.obj("location", "lava_fields", 76, 56, 34, 36, text="location.lava_fields")
    m.lava("field_1", 84, 64, 3, 18, 360, 160, 60); m.lava("field_2", 96, 60, 3, 20, 300, 130, 200)
    m.obj("chest", "lava_chest", 104, 86, effects=[{"item": ["fire_fruit", 2]}, {"pearls": 120}])
    m.obj("chest", "market_chest", 8, 63, effects=[{"item": ["fire_fruit", 1]}, {"pearls": 60}])
    # the clans and the wild things of the west
    for i, (e, x, y) in enumerate((("clan_warrior", 50, 40), ("clan_warrior", 60, 38), ("fire_imp", 66, 44), ("fire_imp", 78, 46), ("clan_warrior", 84, 50), ("cinder_hound", 92, 72),
                                   ("cinder_hound", 100, 76), ("fire_imp", 90, 82), ("clan_warrior", 36, 70), ("cinder_hound", 28, 76), ("fire_imp", 22, 30), ("clan_warrior", 34, 28),
                                   ("cinder_hound", 80, 20), ("fire_imp", 96, 16)), 1):
        m.enemy(f"west_{i}", e, x, y)
    # ash and stone everywhere else
    m.reserve(lambda x, y: seg(x + .5, y + .5, road) < 3 or seg(x + .5, y + .5, market_road) < 2.5 or seg(x + .5, y + .5, furnace_road) < 2.5)
    m.reserve(lambda x, y: 6 <= x <= 34 and 42 <= y <= 64 or 40 <= x <= 72 and 4 <= y <= 25 or 80 <= x <= 106 and 30 <= y <= 50)
    edge = lambda x, y: min(x, 111 - x, y, 95 - y) - 2.0 - 1.0 * n(x, y, 5)
    m.reserve(lambda x, y: 48 <= x <= 62 and y > 88)
    m.thicket(["basalt_spire", "charred_tree", "lava_rock_a"], lambda x, y: edge(x + .5, y + .5) < 0)
    m.scatter(ASH_TREES, .06, lambda x, y: edge(x, y) > 1, spacing=2.4)
    m.scatter(ASH_LITTER, .05, lambda x, y: True, solid=False)
    closed = [o for o in m.objects if o["id"] == "west_closed"]
    m.objects = [o for o in m.objects if o["id"] != "west_closed"]           # the road is open for the whole of the Reckoning
    m.check((55, 92)); m.objects += closed
    m.save()

def iron_fan_palace():
    m = Land("iron_fan_palace", 40, 24, "slab", "interior", "palace", ambient=.8, boss_seals=True)
    room = lambda x, y: min(x - 2, 37.6 - x, y - 3, 21.5 - y + (6 if 17.5 < x < 22.5 else 0))
    m.fix(m.v)
    m.reserve(lambda x, y: room(x + .5, y + .5) > 1)
    # the house split down the middle: his half west, hers east, a line of screens between with a gap
    for y in range(5, 18):
        if not 9 <= y <= 13: m.prop("imperial_screen", 20, y + 1)
    m.prop("dragon_throne", 10, 6); m.prop("bull_banner", 6.5, 6); m.prop("bull_banner", 13.5, 6); m.prop("weapon_rack", 4, 10); m.prop("spear_bundle", 4.5, 15)
    m.prop("throne_carpet", 10, 12, solid=False)
    m.prop("stone_chair", 30, 6); m.prop("fan_banner", 26.5, 6); m.prop("fan_banner", 33.5, 6); m.prop("bonsai_pine", 35.5, 10); m.prop("lotus_basin", 35.5, 15)
    m.prop("throne_carpet", 30, 12, solid=False)
    m.obj("npc", "bull_demon_king", 10, 8, sprite="bull_demon_king", dialogue="bull_demon_king", group="bull_duel", dir=0, **{"if": off("west.bull_beaten")})
    m.enemy("bull_boss", "bull_demon_king", 10, 8, group="bull_duel", waits=True, once=True, **{"if": off("west.bull_beaten")})
    m.obj("npc", "iron_fan_widow", 30, 8, sprite="iron_fan_widow", dialogue="fan_widow", group="fan_duel", dir=0, **{"if": off("west.fan_beaten")})
    m.enemy("fan_boss", "iron_fan_princess", 30, 8, group="fan_duel", waits=True, once=True, **{"if": off("west.fan_beaten")})
    m.obj("area", "bull_falls", 3, 4, 34, 17, dialogue="bull_beaten", **{"if": on("west.bull_beaten") + off("west.told")})
    m.obj("area", "fan_falls", 3, 4, 34, 17, dialogue="fan_beaten", **{"if": on("west.fan_beaten") + off("west.told")})
    m.obj("entry", "door", 20, 20.5, dir=4); m.obj("exit", "to_west", 17.6, 22.9, 5, 1.1, target="burning_west", entry="from_palace")
    m.reserve(lambda x, y: 18 <= x < 22 and y > 16)
    m.thicket(["lava_rock_a", "basalt_spire"], lambda x, y: room(x + .5, y + .5) < .6)
    m.check((20, 20)); m.save()

def the_furnace():
    m = Land("the_furnace", 40, 24, "soil", "interior", "battle", ambient=.7, look="charred")
    room = lambda x, y: min(x - 2, 37.6 - x, y - 3, 21.5 - y + (6 if 17.5 < x < 22.5 else 0))
    m.paint("rock", lambda x, y: room(x, y) > 4 and m.n(x, y, 4) > .3)
    m.fix(m.v)
    m.reserve(lambda x, y: room(x + .5, y + .5) > 1)
    m.prop("alchemy_furnace", 20, 6); m.prop("lava_pool", 12, 7); m.prop("lava_pool", 28, 7)
    for x in (8, 32): m.prop("anvil", x, 11); m.prop("quench_trough", x, 16)
    for x in (5, 35): m.prop("spear_bundle", x, 8); m.prop("spear_bundle", x, 14)
    m.prop("weapon_rack", 14, 18); m.prop("firewood_pile", 26, 18)
    m.obj("npc", "smith_gang", 20, 9, sprite="smith_gang", dialogue="smith_gang", dir=0)
    hostile = on("reck.west", 1, "!=")
    for i, (e, x, y) in enumerate((("bull_guard", 14, 12), ("bull_guard", 26, 12), ("fire_imp", 10, 16), ("fire_imp", 30, 16)), 1):
        m.enemy(f"furnace_guard_{i}", e, x, y, group="furnace_guards", once=True, **{"if": hostile})
    m.obj("entry", "door", 20, 20.5, dir=4); m.obj("exit", "to_west", 17.6, 22.9, 5, 1.1, target="burning_west", entry="from_furnace")
    m.reserve(lambda x, y: 18 <= x < 22 and y > 16)
    m.thicket(["lava_rock_a", "basalt_spire"], lambda x, y: room(x + .5, y + .5) < .6)
    m.check((20, 20)); m.save()

def ten_thousand_graves():
    m = Land("ten_thousand_graves", 64, 48, "grass", "hub", "white_bone", look="dry", ambient=.72, seed=3)
    n = m.n
    path = [(-2, 24), (14, 24), (26, 20), (38, 18), (48, 12), (50, 9)]
    m.paint("dirt", lambda x, y: n(x, y, 7) > .4)
    m.road("dirt", path, 1.5); m.road("dirt", [(26, 20), (24, 34), (36, 40)], 1.1)
    m.fix(m.v)
    m.obj("entry", "from_plain", 3, 24.5, dir=2); m.obj("exit", "to_plain", 0, 23, 1.1, 3, target="cracked_plain", entry="from_graves")
    m.prop("shadow_gate", 50, 9, "building"); m.block -= {(49, 8), (50, 8)}   # the way in, under the arch
    m.obj("exit", "to_gate", 49, 8.1, 2, .9, target="gate_of_shadows", entry="door"); m.obj("entry", "from_gate", 50, 10.5, dir=4)
    for x in (46.5, 53.5): m.prop("shadow_lantern", x, 10.6)
    m.obj("npc", "clerk_lu", 22, 16, sprite="clerk_lu", dialogue="clerk_lu", dir=4, **{"if": alive("lu")})
    m.burner("graves_shrine", 12, 21)
    m.obj("chest", "grave_chest", 38, 40, effects=[{"item": ["peach", 2]}, {"pearls": 80}])
    m.obj("location", "ten_thousand_graves", 4, 4, 56, 40, text="location.ten_thousand_graves")
    for i, (e, x, y) in enumerate((("risen_dead", 18, 30), ("risen_dead", 30, 26), ("grave_wisp", 34, 14), ("risen_dead", 42, 22), ("grave_wisp", 44, 32),
                                   ("risen_dead", 54, 24), ("grave_wisp", 28, 38), ("risen_dead", 10, 36)), 1):
        m.enemy(f"dead_{i}", e, x, y)
    m.reserve(lambda x, y: seg(x + .5, y + .5, path) < 2.5 or seg(x + .5, y + .5, [(26, 20), (24, 34), (36, 40)]) < 2 or 44 <= x <= 56 and 4 <= y <= 12)
    edge = lambda x, y: min(x, 63 - x, y, 47 - y) - 2 - n(x, y, 5)
    m.reserve(lambda x, y: x < 4 and 22 <= y <= 26)
    m.thicket(["dead_tree", "dry_willow", "rock_spire_small"], lambda x, y: edge(x + .5, y + .5) < 0)
    # the graves in rows, some opened from below
    for y in range(6, 44, 4):
        for x in range(5, 60, 3):
            if (x, y) in m.keep or (x, y) in m.block or n(x, y, 3) < -.35: continue
            k = m.rng.random()
            m.prop("grave_open" if k < .2 else "grave_mound_b" if k < .5 else "grave_mound" if k < .85 else "stone_tomb_stele", x + .5, y + 1)
    m.scatter(["bone_hand", "bones_a", "bones_b", "dry_shrub"], .05, lambda x, y: True, solid=False)
    m.check((3, 24)); m.save()

def gate_of_shadows():
    m = Land("gate_of_shadows", 40, 24, "slab", "interior", "white_bone", ambient=.55, boss_seals=True)
    room = lambda x, y: min(x - 2, 37.6 - x, y - 2, 21.5 - y + (6 if 17.5 < x < 22.5 else 0))
    m.fix(m.v)
    m.reserve(lambda x, y: room(x + .5, y + .5) > 1)
    m.prop("judge_desk", 20, 6.5); m.prop("register_stand", 13, 6); m.prop("register_stand", 27, 6)
    for x in (6, 34): m.prop("shadow_lantern", x, 5); m.prop("shadow_lantern", x, 12)
    m.prop("spirit_screen_wall", 20, 3.6)
    m.obj("npc", "judge_cui", 20, 8, sprite="judge_cui", dialogue="judge_cui", group="judge", dir=0, **{"if": off("reck.register")})
    m.enemy("judge_boss", "judge_cui", 20, 8, group="judge", waits=True, once=True, **{"if": off("reck.register")})
    # Ox-Head and Horse-Face keep the line across the hall
    guard = off("gate.passed")
    m.obj("npc", "ox_head", 16, 15, sprite="ox_head", dialogue="gate_guardians", group="gate_guards", dir=0, **{"if": off("gate.fought")})
    m.obj("npc", "horse_face", 24, 15, sprite="horse_face", dialogue="gate_guardians", group="gate_guards", dir=0, **{"if": off("gate.fought")})
    m.enemy("ox_head_foe", "ox_head", 16, 15, group="gate_guards", waits=True, once=True, **{"if": guard})
    m.enemy("horse_face_foe", "horse_face", 24, 15, group="gate_guards", waits=True, once=True, **{"if": guard})
    m.obj("barrier", "shadow_line", 3, 13, 34, 1, solid=True, dialogue="gate_guardians", **{"if": guard})
    m.obj("entry", "door", 20, 20.5, dir=4); m.obj("exit", "to_graves", 17.6, 22.9, 5, 1.1, target="ten_thousand_graves", entry="from_gate")
    m.reserve(lambda x, y: 18 <= x < 22 and y > 16)
    m.thicket(["cave_spire_medium", "cave_boulder_a", "cave_spire_small"], lambda x, y: room(x + .5, y + .5) < .6)
    m.check((20, 20)); m.save()

def ambush_ash():
    m = Land("ambush_ash", 48, 32, "grass", "encounter", "battle", look="charred", seed=6)
    m.paint("rock", lambda x, y: m.n(x, y, 8) > .3)
    m.road("dirt", [(-2, 18), (14, 16), (30, 18), (50, 14)], 1.6)
    m.fix(m.v)
    m.obj("entry", "start", 14, 16, dir=2)
    for i, (e, x, y) in enumerate((("clan_warrior", 27, 13), ("cinder_hound", 28, 20), ("fire_imp", 33, 16)), 1): m.enemy(f"foe_{i}", e, x, y, group="ambush")
    m.reserve(lambda x, y: math.hypot((x - 23) / 1.5, y - 16) < 8)
    m.scatter(ASH_TREES, .1, lambda x, y: True, spacing=2.2)
    m.scatter(ASH_LITTER, .06, lambda x, y: True, solid=False)
    m.check((14, 16)); m.save()
