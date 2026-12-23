"""Maps of the later ground regions: the Cracked Plain and White Bone Ridge. Called at the end of tools/make_maps.py.

The painting tools (Map, seg, noise) are make_maps.py's own; build() borrows them. Every promise the design
documents make about ways in, safe ground and secrets is tested here, so a map that breaks one is never written."""
import json, math
import ground_art

SOLID = {"plough", "dead_tree", "dry_willow", "unlit_lamp", "sword_grave_a", "sword_grave_b", "pine_twisted", "pine_leaning", "cloud_stele", "cairn", "beast_skull", "giant_sword",
         "boulder_a", "boulder_b", "rock_spire_small", "rock_spire_medium", "rock_spire_tall", "crane_nest", "cliff_altar", "bagua_mirror_stand", "censer_tall", "sect_banner_white",
         "scripture_stand", "weiqi_table", "spirit_screen_wall", "tea_table_stone", "drain_culvert_w", "horse_bell",
         "third_door_house", "third_door_waxed", "third_door_temple"}
NARROW = {"dead_tree", "dry_willow", "pine_twisted", "pine_leaning", "giant_sword", "rock_spire_small", "rock_spire_medium", "rock_spire_tall", "boulder_a", "boulder_b", "beast_skull", "cloud_stele", "bagua_mirror_stand"}
FLOOR = {"chain_bridge_v_mid", "chain_bridge_v_end_n", "chain_bridge_v_end_s", "herb_bed_tilled"}

GRAIN, FACES = "plain.grain.outcome", "ridge.faces.outcome"
def on(name, value=1, op=">="): return [{"flag": name, "op": op, "value": value}]
def off(name): return on(name, 0, "==")

def build(tools):
    globals().update({k: v for k, v in tools.items() if not k.startswith("_") and k not in ("build", "GRAIN", "FACES")})
    SOLID_PROPS.update(SOLID); TREES.update(NARROW); FLAT.update(FLOOR); FOOT.update(ground_art.FOOTPRINT)
    extra = json.loads((ROOT / "assets/tiles/ground.json").read_text())
    PARENT["rock"] = "grass"; RANK["rock"] = 2.5
    for c, g in extra["rock"].items(): WANG[tuple(c.split(","))] = g
    FILL["rock"] = [(g, 1.0 if i else 6.0, f"rock_{i}") for i, g in enumerate(extra["fill"])]
    straw = {int(a): b for a, b in extra["dry"].items()}

    class Ground(Map):
        """A land map. dry=True lays straw-coloured tiles wherever there would be grass."""
        def __init__(s, *a, dry=False, **k): super().__init__(*a, **k); s.dry = dry
        def tile(s, v, x, y): g = s.day_tile(v, x, y); return straw.get(g, g) if s.dry else g
        def obj(s, type_, id_, x, y, w=1, h=1, **p):
            if type_ in ("location", "area"): s.objects.append(dict(type=type_, id=id_, x=x, y=y, w=w, h=h, p=p))      # only a name: scenery may stand in it
            else: super().obj(type_, id_, x, y, w, h, **p)
        def box(s, x0, y0, x1, y1): return {(x, y) for x in range(x0, x1) for y in range(y0, y1)}
        def burner(s, id_, x, y): s.obj("shrine", id_, x, y, prop="bronze_ding"); s.block |= {(x - 1, y), (x, y)}
        def open_ground(s, x0, y0, x1, y1, w=20, h=12):
            return any(not (s.box(a, b, a + w, b + h) & s.block) for a in range(x0, x1 - w + 1) for b in range(y0, y1 - h + 1))
    globals()["Ground"] = Ground; globals()["ROCK_FILL"] = extra["fill"]
    cracked_plain(); granary_cellar(); white_bone_ridge(); bone_hall(); spirit_terrace()
    pocket("ambush_fields", True, [("bandit", 27, 13), ("bandit", 28, 20), ("bandit_archer", 33, 16)], ["dead_tree", "dry_willow", "dry_shrub"], 5)
    pocket("ambush_pass", False, [("bone_soldier", 27, 13), ("bone_soldier", 28, 20), ("tiger", 32, 16)], ["pine_twisted", "rock_spire_small", "boulder_a"], 6)
    scroll_marks()

# ---------------------------------------------------------------- the Cracked Plain
def cracked_plain():
    m = Ground("cracked_plain", 112, 96, "grass", "region", "cracked_plain", dry=True)
    n = m.n
    canal = [(-3, 12), (16, 16), (33, 22), (41, 33), (28, 47), (25, 62), (17, 78), (15, 99)]
    quarry = lambda x, y: math.hypot((x - 84) / 1.45, y - 21) - 12.6 - .7 * n(x, y, 4)
    field = lambda x, y, x0, y0, x1, y1: x0 <= x <= x1 and y0 <= y <= y1
    FIELDS = [(3, 28, 19, 40), (3, 47, 17, 60), (30, 84, 45, 91), (82, 48, 96, 58), (99, 48, 109, 60), (82, 64, 94, 76), (97, 66, 109, 78), (62, 84, 78, 92)]
    m.paint("dirt", lambda x, y: n(x, y, 8) > .5)                                              # ground that has given up
    for f in FIELDS: m.paint("soil", lambda x, y: field(x, y, *f))
    m.paint("slab", lambda x, y: 37 <= x <= 72 and 56 <= y <= 78)
    m.paint("rock", lambda x, y: quarry(x, y) < 1.5)
    for pts, w in (([(55, 99), (55, 79)], 1.7), ([(55, 56), (56, 46), (66, 41), (82, 41), (84, 34)], 1.6), ([(34, 67), (20, 66), (10, 64)], 1.3), ([(74, 67), (96, 62), (106, 44), (108, 21)], 1.4), ([(56, 46), (42, 41), (24, 26)], 1.1)):
        m.road("dirt", pts, w)
    m.road("sand", canal, 3.3, wobble=.7)
    m.paint("mud", lambda x, y: seg(x, y, canal) < 1.9 + .5 * n(x, y, 4) and m.v[x, y] == "sand")
    m.fix(m.v)

    # --- the town wall: a gate north and south, a small one in the west
    for x in range(35, 75):
        if not 53 <= x <= 57: m.wall(x, 54); m.wall(x, 79)
    for y in range(55, 79):
        if y not in (66, 67, 68): m.wall(35, y)
        if y not in (66, 67, 68): m.wall(74, y)
    m.prop("bell_tower", 44, 60, "building")
    m.prop("sect_hall", 64, 62, "building")                                                    # the granary
    m.prop("inn", 42, 70, "building"); m.prop("blacksmith", 67, 74, "building"); m.prop("shop_cloth", 40, 77.6, "building"); m.prop("house_a", 49, 60, "building"); m.prop("house_b", 71, 69, "building"); m.prop("house_a", 61, 78, "building")
    m.prop("well", 55, 68); m.obj("sign", "dry_well", 54, 67, 2, 1, dialogue="dry_well")
    m.prop("noodle_stall", 48, 71); m.prop("tea_table", 51, 73); m.prop("bench", 52.5, 74.4, solid=False); m.prop("rice_sacks", 59.6, 63); m.prop("rice_sacks", 68.6, 63); m.prop("hand_cart", 70, 65); m.prop("weapon_rack", 71, 75)
    m.prop("pole_lantern", 52.5, 56.6); m.prop("pole_lantern", 58.5, 56.6); m.prop("pole_lantern", 52.5, 77.4); m.prop("pole_lantern", 58.5, 77.4); m.prop("jar_large", 38, 72); m.prop("barrel", 38, 66); m.prop("drying_rack", 39, 63.6); m.prop("plough", 71, 77)
    m.prop("lion_statue_l", 61.5, 64); m.prop("lion_statue_r", 66.5, 64); m.prop("dry_willow", 46.6, 65); m.prop("dry_willow", 60, 72)
    m.prop("market_stall", 41, 66); m.prop("baskets", 43.4, 72); m.prop("laundry_line", 69, 71, solid=False); m.prop("baskets", 63, 71.6); m.prop("jar_covered", 46, 61.6, solid=False); m.prop("bench", 57, 62.6, solid=False); m.prop("rice_sacks", 57, 60); m.prop("dry_willow", 38.4, 58.4); m.prop("sect_banner_red", 59.6, 61); m.prop("jar_broken", 63, 67, solid=False)
    # Courtyard framing and market clutter to break up the open slab square
    m.prop("water_jar", 53.5, 68.4); m.prop("baskets", 56.8, 68.4); m.prop("hand_cart", 43, 63); m.prop("empty_crate", 46, 75.5); m.prop("empty_crate", 47.4, 75.8)
    m.prop("barrel", 64, 76); m.prop("barrel_broken", 65.4, 76.2, solid=False); m.prop("shop_sign_tall", 45, 70); m.prop("shop_sign_wide", 64.5, 73.5)
    m.prop("dry_shrub", 37.5, 74.5, solid=False); m.prop("dry_shrub", 72, 62, solid=False); m.prop("tea_table", 45, 73.5); m.prop("stone_lantern", 53, 64); m.prop("stone_lantern", 58, 70)
    m.prop("village_notice_board", 51.5, 57.5); m.prop("tea_awning", 50.5, 76.8); m.prop("stone_millstone", 60.5, 61.5); m.prop("grain_sacks_tall", 68.2, 61.5)
    m.prop("trough_empty", 42.5, 75.5); m.prop("firewood_pile", 37.6, 70.5); m.prop("clay_urn", 38.5, 75.0); m.prop("clay_urn_broken", 63.0, 77.0, solid=False); m.prop("straw_bale", 70.0, 76.6)
    m.prop("stone_milepost", 52.8, 86.0)
    m.obj("npc", "magistrate_fang", 64, 64, sprite="magistrate", dialogue="magistrate_fang", dir=0)
    m.obj("npc", "clerk_dou", 58, 66, sprite="clerk", dialogue="clerk_dou", dir=6)
    m.obj("npc", "auntie_sui", 48, 72, sprite="cook", dialogue="auntie_sui", dir=0)
    m.obj("npc", "smith_ren", 66, 75, sprite="smith", dialogue="smith_ren", dir=0)
    m.obj("npc", "little_mi", 45, 66, sprite="child", dialogue="little_mi", dir=1)
    m.obj("npc", "millet_guard", 58, 82, sprite="town_guard", dialogue="millet_guard", dir=0)
    for i, (x, y) in enumerate(((50, 66), (57, 71), (52, 70)), 1): m.obj("npc", f"plain_farmer_{i}", x, y, sprite="farmer", dialogue="plain_farmer", dir=(1, 7, 4)[i - 1], **{"if": on(GRAIN, 2, "==")})
    m.obj("npc", "iron_home", 40, 74, sprite="iron_horse", dialogue="iron_home", dir=2, **{"if": on(GRAIN, 2, "==")})
    m.burner("millet_shrine", 57, 74)
    m.obj("location", "millet_cross", 36, 55, 38, 24, text="location.millet_cross")
    # the cellar's front door belongs to Fang; the culvert belongs to whoever crawls
    m.prop("hold_hatch", 69.5, 61.6, solid=False)
    m.obj("barrier", "cellar_door", 69, 60, 2, 1, dialogue="cellar_door", **{"if": off("plain.cellar_open")})
    m.obj("exit", "to_cellar", 69, 60.2, 2, .7, target="granary_cellar", entry="stairs", **{"if": on("plain.cellar_open")}); m.obj("entry", "from_cellar", 70, 63, dir=0)
    # Embed the culvert doorway into rocky embankment masonry so it does not float on bare dirt
    m.prop("boulder_b", 31.8, 49.4, solid=False); m.prop("boulder_a", 30.6, 48.3, solid=False); m.prop("rock_small", 32.1, 50.6, solid=False)
    m.prop("drain_culvert_w", 30.5, 50); m.obj("exit", "to_culvert", 29.7, 50, 1.6, .8, target="granary_cellar", entry="culvert"); m.obj("entry", "from_culvert", 30, 52.6, dir=0)

    # --- the fields
    for f in FIELDS:
        x0, y0, x1, y1 = f
        for y in range(y0 + 1, y1):
            for x in range(x0 + 1, x1):
                if y % 2 == 0 and (x, y) not in m.keep and m.v[x, y] == "soil" and m.rng.random() < .75: m.prop(m.rng.choice(["dry_stalks_a", "dry_stalks_b", "dry_stalks_c"]), x + .5, y + 1, solid=False)
        m.keep |= m.box(x0, y0, x1 + 1, y1 + 1)
    for x, y in ((11, 34), (90, 53), (103, 72), (70, 88)): m.prop("straw_dummy", x, y)
    m.prop("plough", 90, 70); m.prop("pier_house", 9, 65, "building"); m.prop("fallen_log", 13, 68); m.prop("jar_broken", 7, 69, solid=False)
    # Drought farmhouses, well-sweeps, split-rail fences, and broken carts across the Cracked Fields
    m.prop("dry_farmhouse", 12, 43.5, "building"); m.prop("dry_farmhouse", 94, 65, "building")
    m.prop("dry_windmill_well", 15, 63, "building"); m.prop("dry_windmill_well", 88, 60, "building")
    for fx, fy in ((5, 41.8), (11, 41.8), (84, 59.8), (90, 59.8), (33, 83.2), (39, 83.2)): m.prop("dry_fence_h", fx, fy)
    m.prop("dry_fence_v", 20.5, 33); m.prop("dry_fence_v", 20.5, 37)
    m.prop("broken_cart", 22.5, 55.5); m.prop("broken_cart", 64.5, 49.0); m.prop("straw_bale", 8, 63.5); m.prop("straw_bale", 92, 66.5); m.prop("trough_empty", 11.5, 66.0)
    m.prop("horse_bell", 6.5, 67.4)
    m.obj("sign", "barn_bell", 6, 66.4, dialogue="barn_bell", **{"if": off("plain.bell_taken")})
    m.enemy("barn_tiger_1", "tiger", 12, 71, group="barn"); m.enemy("barn_tiger_2", "tiger", 6, 73, group="barn")
    m.obj("chest", "barn_box", 5, 63, effects=[{"pearls": 30}, {"item": ["peach", 1]}])
    m.obj("location", "cracked_fields", 2, 26, 20, 52, text="location.cracked_fields")
    m.enemy("field_bandit_1", "bandit", 24, 36, group="field"); m.enemy("field_archer_1", "bandit_archer", 20, 43, group="field")
    m.enemy("canal_tiger_1", "tiger", 36, 28); m.enemy("canal_tiger_2", "tiger", 28, 49); m.enemy("canal_tiger_3", "tiger", 19, 84)
    m.enemy("east_bandit_1", "bandit", 97, 61, group="east"); m.enemy("east_bandit_2", "bandit", 101, 63, group="east")
    m.enemy("road_bandit", "bandit", 60, 43, group="road"); m.enemy("road_archer", "bandit_archer", 64, 44, group="road")
    # the milestone field: a note under the scarecrow, for people who look at scarecrows
    m.obj("sign", "scarecrow", 10.5, 33, dialogue="scarecrow")
    m.obj("chest", "field_chest", 107, 83, effects=[{"pearls": 80}])
    m.enemy("far_tiger", "tiger", 104, 82)

    # --- Horseshoe Quarry
    gate = lambda x, y: 81 <= x <= 86 and y > 28
    side = lambda x, y: x < 72 and 19 <= y <= 21
    track = lambda x, y: x > 96 and 20 <= y <= 22
    m.reserve(lambda x, y: quarry(x + .5, y + .5) < 0 or gate(x, y) and y < 42)
    m.reserve(lambda x, y: seg(x + .5, y + .5, [(35, 23), (48, 19), (60, 20), (70, 20)]) < 1.5 or 98 <= x <= 109 and 20 <= y <= 22)
    ring = {(x, y) for x in range(58, 110) for y in range(1, 40) if 0 <= quarry(x + .5, y + .5) < 3.4 and not gate(x, y) and not side(x, y) and not track(x, y)}
    for x, y in sorted(ring):
        m.block.add((x, y)); m.keep.add((x, y))
        if (x * 2 + y) % 3 == 0: m.prop(m.rng.choice(["rock_large", "boulder_b", "boulder_a", "rock_spire_small", "rock_medium"]), x + .5, y + 1)
    m.prop("gate_paifang", 84, 36, "building"); m.block -= {(x, y) for x in (83, 84) for y in (34, 35)}; m.block |= {(x, y) for x in (81, 82, 85, 86) for y in (34, 35)}
    m.prop("sect_banner_red", 80, 38.6); m.prop("sect_banner_red", 88, 38.6); m.prop("war_drum", 91, 30); m.prop("rice_sacks", 73, 13); m.prop("rice_sacks", 75, 12); m.prop("barrel", 93, 12); m.prop("bamboo_hut", 77, 11.6, "building"); m.prop("bamboo_hut", 91, 11, "building")
    m.prop("weapon_rack", 97, 15); m.prop("plough", 84, 11); m.prop("pole_lantern", 74, 28); m.prop("pole_lantern", 95, 27)
    # Quarry perimeter camp clutter, stone blocks, and barricades (kept outside the 20 x 12 central arena)
    m.prop("empty_crate", 72, 15.5); m.prop("barrel", 71.5, 24); m.prop("barrel_broken", 73, 25.5, solid=False); m.prop("hand_cart", 96, 25.5)
    m.prop("empty_crate", 95, 13.5); m.prop("baskets", 80, 11.4); m.prop("rock_medium", 70, 29); m.prop("rock_medium", 97, 28.5)
    m.prop("jar_large", 88, 11.4); m.prop("bench", 78, 12.6, solid=False); m.prop("rock_small", 76, 30, solid=False); m.prop("rock_small", 93, 29, solid=False)
    m.prop("bandit_tent", 73.5, 12.2, "building"); m.prop("bandit_tent", 95.0, 12.2, "building")
    m.prop("quarry_crane", 96.5, 17.5, "building")
    m.prop("quarry_cut_blocks", 71.5, 26.8); m.prop("quarry_cut_blocks", 94.5, 28.5)
    m.prop("wooden_barricade", 78.5, 37.5); m.prop("wooden_barricade", 89.5, 37.5)
    m.prop("bandit_brazier", 79.0, 35.5); m.prop("bandit_brazier", 89.0, 35.5); m.prop("bandit_brazier", 72.5, 22.0); m.prop("bandit_brazier", 95.5, 22.5)
    m.prop("campfire_lit", 76.2, 13.8); m.prop("campfire_lit", 92.2, 13.2); m.prop("straw_bale", 86.2, 11.2); m.prop("trough_empty", 82.0, 11.2)
    before = off(GRAIN)
    m.obj("npc", "iron_npc", 84, 16, sprite="iron_horse", dialogue="old_iron", group="old_iron", dir=0, **{"if": before})
    m.enemy("old_iron", "iron_horse", 84, 16, group="old_iron", waits=True, once=True, **{"if": before})
    for i, (k, x, y) in enumerate((("bandit", 78, 18), ("bandit", 90, 18), ("bandit_archer", 76, 22)), 1):
        m.enemy(f"crew_{i}", k, x, y, group="old_iron", waits=True, once=True, **{"if": before + off("plain.bell_given")})
    for i, (k, x, y) in enumerate((("bandit", 82, 39), ("bandit", 87, 39), ("bandit_archer", 90, 41)), 1): m.enemy(f"quarry_gate_{i}", k, x, y, group="quarry_gate", **{"if": before})
    m.enemy("side_tiger_1", "tiger", 52, 20, group="side"); m.enemy("side_tiger_2", "tiger", 56, 18, group="side")
    m.obj("npc", "lookout_hu", 108, 25, sprite="bandit", dialogue="lookout_hu", dir=0, **{"if": before})
    m.obj("barrier", "cart_track", 104, 20, 1, 3, solid=True, dialogue="cart_track", prop="hand_cart", **{"if": off("plain.track_open") + before})
    m.obj("chest", "quarry_chest", 97, 21, effects=[{"pearls": 60}, {"item": ["peach", 2]}], **{"if": on(GRAIN)})
    m.burner("quarry_shrine", 73, 45)
    m.obj("location", "horseshoe_quarry", 72, 10, 26, 24, text="location.horseshoe_quarry")
    m.obj("sign", "plain_sign", 58, 50, prop="shop_sign_tall", dialogue="plain_sign")

    m.obj("exit", "to_scroll", 50, 94.9, 10, 1.1, target="scroll", entry="cracked_plain"); m.obj("entry", "from_scroll", 55, 91, dir=4)
    # --- dead trees and dust
    edge = lambda x, y: min(x, 111 - x, y, 95 - y) - 2.0 - 1.0 * n(x, y, 5)
    m.reserve(lambda x, y: y > 88 and 51 <= x <= 59)
    m.thicket(["dead_tree", "dry_willow", "boulder_a", "dead_tree"], lambda x, y: edge(x, y) < 0 and seg(x, y, canal) > 3.6)
    m.block |= {(x, y) for x in range(112) for y in range(96) if edge(x, y) < 0 and seg(x, y, canal) <= 3.6}
    for x, y in ((1, 12), (2, 15), (13, 94), (16, 95), (18, 94)): m.prop("rock_large", x, y)
    wild = lambda x, y: quarry(x, y) > 5 and seg(x, y, canal) > 3.8 and not (33 <= x <= 76 and 52 <= y <= 81)
    m.scatter(["dead_tree", "dry_willow"], .035, wild, spacing=3)
    m.scatter(["dry_shrub", "dry_shrub_wide", "rock_small", "dry_stalks_c"], .06, wild, solid=False)
    m.scatter(["rock_small", "rock_medium", "jar_broken", "bones_a"], .05, lambda x, y: seg(x, y, canal) < 2.6, solid=False)

    start, inside = (55, 91), (84, 20)
    m.check(start, ("to_cellar", "from_cellar"))
    front, culvert, cart = m.box(81, 34, 87, 36), m.box(60, 18, 73, 23), m.box(104, 20, 105, 23)
    assert inside in m.reach(start, closed=culvert | cart), "the quarry gate is blocked"
    assert inside in m.reach(start, closed=front | cart), "the hidden way into the quarry is blocked"
    assert inside not in m.reach(start, closed=front | culvert), "there is an unplanned way into the quarry"
    assert (98, 21) in m.reach(inside) and (107, 21) in m.reach(start), "the cart track does not reach both sides"
    assert m.open_ground(70, 10, 98, 32), "the quarry has no open 20 x 12 fighting space"
    m.save()

def cellar_walls(m, x0, y0, x1, y1, doors=()):
    for x in range(x0, x1 + 1):
        for y in (y0, y1):
            if (x, y) not in doors: m.wall(x, y)
    for y in range(y0 + 1, y1):
        for x in (x0, x1):
            if (x, y) not in doors: m.wall(x, y)

def granary_cellar():
    m = Ground("granary_cellar", 40, 24, "soil", "interior", "cracked_plain", ambient=.7)
    m.paint("dirt", lambda x, y: False)
    m.paint("grass", lambda x, y: False)
    cellar_walls(m, 3, 3, 36, 20, {(3, 12), (3, 13), (19, 3), (20, 3)})
    for y in range(4, 20):
        if y not in (11, 12, 13): m.wall(13, y)
        if y not in (6, 7): m.wall(27, y)
    m.block |= {(x, y) for x in range(40) for y in range(24) if not (3 <= x <= 36 and 3 <= y <= 20) and not (x < 3 and y in (12, 13)) and not (y < 3 and x in (19, 20))}
    m.keep |= m.block
    m.obj("exit", "to_town", 19, 1, 2, 1, target="cracked_plain", entry="from_cellar", **{"if": on("plain.cellar_open")}); m.obj("entry", "stairs", 20, 5, dir=0)
    m.obj("barrier", "locked_door", 19, 3, 2, 1, solid=True, dialogue="locked_door", **{"if": off("plain.cellar_open")})
    m.obj("exit", "to_canal", 0, 12, 1, 2, target="cracked_plain", entry="from_culvert"); m.obj("entry", "culvert", 4, 13, dir=2)
    # the sealed grain: rows and rows of it
    for y in (6, 8, 10, 14, 16, 18):
        for x in (15.6, 18, 22, 24.4):
            if not (y < 9 and 17 < x < 23): m.prop("rice_sacks", x, y)
    for y in (6, 9, 16, 19): m.prop("rice_sacks", 5.5, y); m.prop("jar_large", 11.5, y)
    m.prop("pole_lantern", 16, 12); m.prop("pole_lantern", 25, 12); m.prop("pole_lantern", 29, 5); m.prop("pole_lantern", 34, 18); m.prop("stone_lantern", 5, 11)
    m.prop("writing_desk", 32, 8); m.obj("sign", "granary_ledger", 31, 7, 2, 1, dialogue="granary_ledger"); m.prop("scroll_shelf", 29.5, 11); m.prop("censer_tall", 34.5, 7); m.prop("bench", 32, 9.4, solid=False)
    m.obj("sign", "rain_altar", 31, 15, 2, 1, dialogue="rain_altar"); m.prop("cliff_altar", 32, 16)
    m.prop("grain_sacks_tall", 15.6, 5.4); m.prop("grain_sacks_tall", 24.4, 18.6); m.prop("grain_sacks_tall", 5.5, 13.0)
    m.prop("clay_urn", 11.5, 12.5); m.prop("clay_urn_broken", 33.5, 18.8, solid=False); m.prop("incense_table", 34.5, 15.6)
    m.enemy("cellar_bandit_1", "bandit", 9, 8, group="diggers", **{"if": off(GRAIN)}); m.enemy("cellar_bandit_2", "bandit", 9, 17, group="diggers", **{"if": off(GRAIN)}); m.enemy("cellar_tiger", "tiger", 22, 12)
    m.obj("chest", "cellar_chest", 34, 11, effects=[{"pearls": 50}, {"item": ["peach", 2]}])
    m.obj("location", "granary_cellar", 14, 4, 13, 16, text="location.granary_cellar")
    m.scatter(["jar_broken", "rock_small", "mushrooms"], .04, lambda x, y: 4 <= x <= 35 and 4 <= y <= 19, solid=False)
    m.check((4, 13), ("to_town",)); m.save()

# ---------------------------------------------------------------- White Bone Ridge
def white_bone_ridge():
    m = Ground("white_bone_ridge", 96, 112, "grass", "region", "white_bone", ambient=.86)
    n = m.n
    climb = [(48, 114), (48, 76), (46, 66), (52, 56), (48, 46), (48, 14)]
    goat = [(31, 82), (20, 78), (13, 66), (12, 50), (9, 38), (12, 26), (24, 20), (36, 18)]
    river_y = lambda x: 36 + 1.6 * n(x, 0, 14)
    ridge = lambda x, y: min(x - 5, 91 - x) + 3 * n(x, y, 7)                                     # below 0: cliff
    m.paint("rock", lambda x, y: y < 71 + 5 * n(x, y, 9) and n(x, y, 7) > -.62 + max(0, y - 52) * .035 or ridge(x, y) < 3)
    m.paint("soil", lambda x, y: 41 < y < 70 and n(x + 60, y, 6) > .42 and m.v[x, y] == "grass")
    m.paint("slab", lambda x, y: 34 <= x <= 63 and 80 <= y <= 97)
    m.road("dirt", climb, 1.6); m.road("dirt", goat, 1.0); m.road("dirt", [(52, 56), (66, 52), (76, 46)], 1.1)
    m.paint("rock", lambda x, y: 34 <= x <= 62 and 9 <= y <= 27)
    gulf = lambda x, y: abs(y - river_y(x))
    m.paint("sand", lambda x, y: gulf(x, y) < 4.0); m.paint("shallow", lambda x, y: gulf(x, y) < 3.2); m.paint("river", lambda x, y: gulf(x, y) < 2.6 and not 6 <= x <= 13)
    m.fix(m.v)
    # the chain bridge
    for x in (47, 48):
        for y in range(31, 42): m.bridge.add((x, y)); m.keep.add((x, y))
    for y in range(31, 42):
        for x in (48,): m.prop("chain_bridge_v_end_n" if y == 31 else "chain_bridge_v_end_s" if y == 41 else "chain_bridge_v_mid", x, y + 1)
    m.block |= {(x, y) for x in (46, 49) for y in range(31, 42)}

    # --- Lantern Pass
    m.prop("pass_gate", 48.5, 101, "building"); m.block -= m.box(47, 99, 50, 101)
    for x in list(range(30, 47)) + list(range(51, 68)): m.wall(x, 100)
    for y in range(78, 100): m.wall(67, y)
    for y in range(78, 100):
        if y not in (81, 82, 83): m.wall(30, y)
    for x in list(range(30, 47)) + list(range(50, 68)): m.wall(x, 77)
    m.prop("pagoda", 61, 85, "building"); m.prop("green_hall", 54, 84, "building"); m.prop("inn", 38, 85, "building"); m.prop("green_quarters", 38, 92, "building"); m.prop("thatch_hut", 58, 93, "building"); m.prop("thatch_hut", 64, 95, "building"); m.prop("thatch_hut", 36, 98, "building")
    for x, y in ((45, 79.4), (51, 79.4), (43, 87), (53, 89), (45, 98.6), (52, 98.6), (57, 87)): m.prop("stone_lantern", x, y)
    # Anchor the street lantern string between paired pole lanterns so it never floats
    m.prop("pole_lantern", 46.25, 91.0); m.prop("pole_lantern", 49.75, 91.0); m.prop("lantern_string", 48, 90, overhead=True)
    m.prop("bell_frame", 58.5, 87); m.prop("scripture_stand", 51.6, 85.6); m.prop("weiqi_table", 42.6, 95); m.prop("jar_large", 34, 87); m.prop("market_stall", 35, 81.4); m.prop("censer_tall", 57, 85.4); m.prop("baskets", 60, 94.4); m.prop("tea_table_stone", 40, 96.6); m.prop("rice_sacks", 41.4, 86); m.prop("laundry_line", 62, 91, solid=False); m.prop("sect_banner_white", 50.6, 84); m.prop("wind_chime_post", 43, 81, solid=True); m.prop("jar_covered", 56, 92.4, solid=False)
    m.prop("hand_cart", 33, 94); m.prop("pine_leaning", 65.5, 89); m.prop("bonsai_pine", 42.5, 91)
    # Break up the open Lantern Pass slab courtyard with benches, tea tables, planters, and temple framing
    m.prop("bench", 42, 88.5, solid=False); m.prop("bench", 54.5, 90.5, solid=False); m.prop("tea_table", 35.5, 89.5); m.prop("noodle_stall", 42.5, 97)
    m.prop("empty_crate", 33.5, 83.5); m.prop("barrel", 34, 85); m.prop("water_jar", 52.5, 97); m.prop("bonsai_pine", 61.5, 87.5); m.prop("stone_lantern", 36, 93.5); m.prop("stone_lantern", 63, 88)
    m.prop("sect_banner_white", 57.4, 84); m.prop("herb_bed_tilled", 62.5, 93.5)
    m.prop("pass_moon_gate", 48.5, 78.0, "building"); m.block -= m.box(47, 76, 50, 79)
    m.prop("temple_bell_pavilion", 64.5, 86.2, "building")
    m.prop("talisman_board", 51.8, 87.6); m.prop("incense_table", 55.6, 86.5); m.prop("guqin_table", 42.5, 93.2); m.prop("penjing_large", 35.5, 85.5); m.prop("penjing_large", 59.0, 89.2)
    m.prop("tea_awning", 39.8, 97.4); m.prop("firewood_pile", 32.8, 96.5); m.prop("village_notice_board", 52.5, 91.5); m.prop("plum_blossom_poles", 62.0, 97.6)
    for fx, fy in ((45.5, 83.5), (51.5, 83.5), (45.5, 95.0), (51.5, 95.0)): m.prop("frost_lantern_post", fx, fy)
    m.obj("npc", "innkeeper_hong", 38, 87, sprite="innkeeper", dialogue="innkeeper_hong", dir=0)
    m.obj("npc", "abbot_jing", 54, 86, sprite="abbot", dialogue="abbot_jing", dir=0, **{"if": off("ridge.abbot_coming")})
    m.obj("npc", "abbot_home", 54, 86, sprite="abbot", dialogue="abbot_jing", dir=0, **{"if": on("ridge.abbot_coming") + on(FACES)})
    m.obj("npc", "lamplighter", 46, 82, sprite="lamplighter", dialogue="lamplighter", dir=0)
    m.obj("npc", "basket_girl", 49, 93, sprite="basket_girl", dialogue="face_girl", dir=0, **{"if": off("ridge.met_girl") + off(FACES)})
    m.obj("npc", "lamplighter_wife", 44, 83, sprite="widow", dialogue="returned_wife", dir=2, **{"if": on(FACES)})
    m.obj("npc", "returned_boy", 55, 95, sprite="child", dialogue="returned_boy", dir=6, **{"if": on(FACES)})
    m.obj("sign", "door_marks", 58, 93, dialogue="door_marks")
    m.burner("pass_shrine", 49, 87)
    m.obj("location", "lantern_pass", 31, 78, 36, 22, text="location.lantern_pass")
    m.obj("chest", "pagoda_chest", 65, 80, effects=[{"pearls": 35}, {"item": ["peach", 1]}])

    # --- the Sword Graves, and three lanterns that have gone out
    graves = lambda x, y: math.hypot((x - 67) / 1.7, y - 57) < 14.5
    m.reserve(lambda x, y: 58 <= x <= 78 and 51 <= y <= 63)                           # clear ground for a fight
    m.prop("giant_sword", 78, 49); m.obj("sign", "giant_sword", 77.5, 48, dialogue="giant_sword")
    for i, (x, y) in enumerate(((43, 71), (56, 55), (45, 44)), 1):
        m.obj("sign", f"lantern_{i}", x, y, prop="unlit_lamp", solid=True, dialogue=f"lantern_{i}", **{"if": off(f"ridge.lantern_{i}")})
        m.prop("stone_lantern", x + .5, y + 1, cond=on(f"ridge.lantern_{i}"))
    m.obj("npc", "hunter_yao", 38, 60, sprite="hunter", dialogue="hunter_yao", dir=2)
    m.burner("graves_shrine", 35, 62); m.prop("thatch_hut", 34, 59, "building"); m.prop("drying_rack", 38.6, 57.4)
    m.prop("campfire_lit", 31.8, 61.5); m.prop("firewood_pile", 31.5, 58.5)
    m.prop("sword_test_stone", 81.2, 49.0); m.prop("frozen_stump", 40.5, 66.0); m.prop("frozen_stump", 58.0, 68.5)
    for sx, sy in ((58, 49), (66, 48), (78, 64), (52, 65)): m.prop("stone_tomb_stele", sx, sy)
    for lx, ly in ((76, 45), (22, 34), (85, 54)): m.prop("herb_snow_lotus", lx, ly, solid=False)
    m.prop("tattered_prayer_flags", 42.0, 41.6); m.prop("tattered_prayer_flags", 54.0, 41.6)
    m.obj("npc", "old_mother", 71, 58, sprite="bone_widow", dialogue="face_mother", dir=0, **{"if": on("ridge.met_girl") + off("ridge.met_mother") + off(FACES)})
    m.obj("npc", "old_father", 45, 28, sprite="elder_man", dialogue="face_father", dir=0, **{"if": on("ridge.met_mother") + off("ridge.met_father") + off(FACES)})
    m.obj("location", "sword_graves", 42, 44, 42, 26, text="location.sword_graves")
    dead = off(FACES)
    for i, (k, x, y) in enumerate((("bone_soldier", 62, 52), ("bone_soldier", 74, 55), ("bone_soldier", 70, 62)), 1): m.enemy(f"grave_{i}", k, x, y, group="graves", **{"if": dead})
    m.enemy("slope_tiger_1", "tiger", 55, 70); m.enemy("slope_tiger_2", "tiger", 28, 68); m.enemy("goat_tiger_1", "tiger", 13, 54, group="goat"); m.enemy("goat_tiger_2", "tiger", 16, 48, group="goat")
    guards = dead + [{"flag": "ridge.lanterns_told", "op": "==", "value": 0}]
    for i, (x, y) in enumerate(((46, 45), (51, 45), (48, 43)), 1): m.enemy(f"bridge_{i}", "bone_soldier", x, y, group="bridge", **{"if": guards})
    m.obj("chest", "graves_chest", 82, 58, effects=[{"item": ["snow_comb", 1]}, {"pearls": 25}])
    # the goat path passes a shrine nobody sweeps, framed with cairns and unlit lanterns
    m.prop("cliff_shrine", 14, 60, "building"); m.prop("unlit_lamp", 12, 61.2); m.prop("cairn", 16.5, 61.2); m.prop("cairn", 11.5, 58.6)
    m.obj("chest", "mirror_chest", 16, 23, effects=[{"item": ["bronze_mirror", 1]}, {"pearls": 20}]); m.prop("bagua_mirror_stand", 14.4, 23.6)
    # the narrow place: one long step for a staff that grows
    m.reserve(lambda x, y: 72 <= x <= 78 and (26 <= y <= 31 or 41 <= y <= 47) or seg(x + .5, y + .5, [(75, 28), (62, 24), (50, 22)]) < 1.6)
    m.obj("gap", "gulf_out", 74, 41, 3, 1, to_x=75.5 * T, to_y=30.4 * T); m.obj("gap", "gulf_back", 74, 30, 3, 1, to_x=75.5 * T, to_y=42.6 * T)

    # --- White Bone Hall
    m.reserve(lambda x, y: 36 <= x <= 61 and 13 <= y <= 27)
    m.prop("bone_gate", 48.5, 29, "building"); m.block -= m.box(47, 27, 50, 29)
    m.prop("bone_hall_ext", 48.5, 12.6, "building"); m.block -= m.box(47, 12, 50, 13)
    m.obj("exit", "to_hall", 47.6, 12.2, 1.8, .7, target="bone_hall", entry="door"); m.obj("entry", "hall_door", 48.5, 14.4, dir=0)
    for x, y in ((40, 13), (57, 13), (44, 13.2), (53, 13.2)): m.prop("sect_banner_white", x, y)
    for x, y in ((42, 27.6), (55, 27.6), (42, 13.8), (55, 13.8)): m.prop("stone_lantern", x, y)
    for x, y in ((38, 25), (61, 24)): m.prop("beast_skull", x, y)
    m.prop("cairn", 36.5, 20); m.prop("cairn", 61.5, 20)
    m.prop("bone_pavilion", 25.0, 16.5, "building"); m.prop("bone_pavilion", 68.5, 18.0, "building")
    for fx, fy in ((45.2, 27.8), (51.8, 27.8)): m.prop("frost_lantern_post", fx, fy)
    m.prop("stone_tomb_stele", 36.2, 17.0); m.prop("stone_tomb_stele", 61.6, 17.0)
    m.prop("tattered_prayer_flags", 37.5, 13.5); m.prop("tattered_prayer_flags", 59.8, 13.5)
    m.prop("herb_snow_lotus", 36.5, 26.2, solid=False); m.prop("herb_snow_lotus", 61.5, 26.2, solid=False)
    for i, (x, y) in enumerate(((42, 20), (55, 20), (49, 17)), 1): m.enemy(f"yard_{i}", "bone_soldier", x, y, group="yard", **{"if": dead})
    m.burner("yard_shrine", 38, 15)
    m.obj("location", "white_bone_hall", 36, 12, 26, 16, text="location.white_bone_hall")
    m.prop("cloud_stele", 60, 16); m.obj("sign", "cloud_stele", 59, 15, 2, 1, dialogue="cloud_stele")

    m.obj("exit", "to_scroll", 43, 110.9, 11, 1.1, target="scroll", entry="white_bone_ridge"); m.obj("entry", "from_scroll", 48, 107, dir=4)
    # --- cliffs and trees
    m.reserve(lambda x, y: y > 102 and 45 <= x <= 51)
    m.block |= {(x, y) for x in range(96) for y in range(4)}
    town = lambda x, y: 29 <= x <= 68 and 76 <= y <= 101
    m.thicket(["rock_spire_medium", "rock_spire_tall", "rock_spire_small", "boulder_b", "boulder_a"], lambda x, y: (ridge(x + .5, y + .5) < 0 or y < 7 + 2 * n(x, y, 5)) and gulf(x, y) > 3.4)
    m.block |= {(x, y) for x in range(96) for y in range(112) if ridge(x + .5, y + .5) < 0}
    m.thicket(["pine_tree", "pine_twisted", "pine_tree"], lambda x, y: y > 108 - 2 * n(x, y, 5) or (y > 74 and not town(x, y) and (x < 27 or x > 70) and seg(x, y, goat) > 2.4))
    m.thicket(["rock_spire_medium", "rock_spire_small", "boulder_b"], lambda x, y: 28 <= y <= 31 and (x < 46 or x > 50) and x > 14 and gulf(x, y) > 3.6)
    wild = lambda x, y: not town(x, y) and gulf(x, y) > 5 and not (34 <= x <= 63 and 11 <= y <= 28)
    m.scatter(["sword_grave_a", "sword_grave_b", "sword_grave_c", "cairn"], .11, lambda x, y: graves(x, y) and wild(x, y), spacing=2)
    m.scatter(["dead_tree", "pine_twisted", "pine_leaning", "boulder_a"], .035, lambda x, y: wild(x, y) and y < 74, spacing=3)
    m.scatter(["pine_tree", "pine_twisted"], .06, lambda x, y: wild(x, y) and y >= 74, spacing=2.4)
    m.scatter(["shrub_juniper", "rock_small", "shrub_tall_grass", "bones_b"], .05, wild, solid=False)
    m.scatter(["bones_a", "bones_b"], .05, lambda x, y: 36 <= x <= 61 and 14 <= y <= 27, solid=False)

    start, yard = (48, 107), (48, 22)
    m.check(start, ("gulf_back",) if (75, 30) not in m.reach(start) else ())
    bridge, ford = m.box(47, 34, 49, 38), m.box(4, 33, 18, 40)
    assert yard in m.reach(start, closed=ford), "the chain bridge does not reach the hall"
    assert yard in m.reach(start, closed=bridge), "the goat path does not reach the hall"
    assert yard not in m.reach(start, closed=bridge | ford), "there is an unplanned way over the gulf"
    assert (75, 29) in m.reach(yard) and (75, 43) in m.reach(start), "the staff's crossing leads nowhere"
    assert m.open_ground(56, 46, 86, 68), "the graves have no open 20 x 12 fighting space"
    assert m.open_ground(36, 13, 62, 28), "the yard has no open 20 x 12 fighting space"
    m.save()

def bone_hall():
    m = Ground("bone_hall", 40, 24, "canal", "interior", "white_bone", ambient=.74, boss_seals=True)
    m.paint("slab", lambda x, y: 4 <= x <= 36 and 2 <= y <= 19 or 17 <= x <= 23 and 19 <= y <= 24)
    m.fix(m.v)
    # Replace the surrounding canal water with dark mountain rock outside the hall walls
    for y in range(24):
        for x in range(40):
            inside = (4 <= x <= 35 and 2 <= y <= 19) or (17 <= x <= 22 and 19 <= y <= 23)
            if not inside:
                m.detail[(x, y)] = ROCK_FILL[(x * 7 + y * 13) % len(ROCK_FILL)]
                m.block.add((x, y))
    cellar_walls(m, 4, 2, 35, 19, {(x, 19) for x in range(18, 22)})
    for y in range(20, 24): m.wall(17, y); m.wall(22, y)
    # three doors she once knocked on, carried up here stone by stone
    for i, (x, prop_name) in enumerate(((10, "third_door_house"), (20, "third_door_waxed"), (30, "third_door_temple")), 1):
        m.prop(prop_name, x, 4.6); m.obj("sign", f"third_door_{i}", x - 1, 3.6, 2, 1, dialogue=f"third_door_{i}")
    for x in (6, 15, 25, 34): m.prop("stone_lantern", x, 5)
    for x in (6, 34): m.prop("stone_lantern", x, 18.4)
    for x in (12.5, 27.5): m.prop("sect_banner_white", x, 4.6)
    for i, (x, y) in enumerate(((6, 9), (6, 12), (33, 9)), 1): m.obj("npc", f"sleeper_{i}", x, y, sprite=("widow", "child", "farmer")[i - 1], dialogue="sleeper", dir=0, **{"if": off(FACES)})
    m.obj("npc", "abbot_hall", 17, 17, sprite="abbot", dialogue="abbot_hall", dir=4, **{"if": on("ridge.abbot_coming") + off(FACES)})
    for i, (who, sprite) in enumerate((("bone_girl", "basket_girl"), ("bone_mother", "bone_widow"), ("bone_lady", "bone_lady")), 1):
        now = off(FACES) + on("ridge.faces_broken", i - 1, "==")
        m.obj("npc", f"face_npc_{i}", 20, 8, sprite=sprite, dialogue="bone_lady", group=f"face_{i}", dir=0, **{"if": now})
        m.enemy(f"face_{i}", who, 20, 8, group=f"face_{i}", waits=True, once=True, **{"if": now})
    m.reserve(lambda x, y: 8 <= x <= 31 and 5 <= y <= 18)
    m.obj("chest", "hall_chest", 33, 6, effects=[{"pearls": 105}], **{"if": on(FACES)})
    m.prop("jar_broken", 8, 17, solid=False); m.prop("bones_a", 31, 16.5, solid=False); m.prop("bones_b", 9, 8, solid=False)
    m.prop("incense_table", 15, 4.8); m.prop("incense_table", 25, 4.8)
    m.prop("frost_lantern_post", 8.2, 5.4); m.prop("frost_lantern_post", 31.8, 5.4)
    m.prop("guqin_table", 33.2, 14.5); m.prop("clay_urn_broken", 7.0, 16.0, solid=False)
    m.obj("entry", "door", 20, 21, dir=4); m.obj("exit", "to_ridge", 18, 23.2, 4, .8, target="white_bone_ridge", entry="hall_door")
    assert m.open_ground(8, 5, 32, 19), "the hall has no open 20 x 12 fighting space"
    m.check((20, 21)); m.save()

# ---------------------------------------------------------------- encounters and the scroll map
def pocket(name, dry, foes, trees, seed):
    m = Ground(name, 48, 32, "grass", "encounter", "battle", seed=seed, dry=dry)
    m.paint("soil" if dry else "rock", lambda x, y: m.n(x, y, 8) > (.2 if dry else -.2))
    m.road("dirt", [(-2, 17), (14, 16), (32, 17), (50, 15)], 1.6); m.fix(m.v)
    m.obj("entry", "start", 14, 16, dir=2)
    for i, (k, x, y) in enumerate(foes, 1): m.enemy(f"foe_{i}", k, x, y, group="ambush")
    m.reserve(lambda x, y: math.hypot((x - 23) / 1.5, y - 16) < 8)
    m.scatter(trees, .1, lambda x, y: True, spacing=2); m.scatter(["dry_shrub", "dry_stalks_c", "rock_small"] if dry else ["bones_a", "rock_small", "shrub_juniper"], .06, lambda x, y: True, solid=False)
    m.check((14, 16)); m.save()

# ---------------------------------------------------------------- Spirit Terrace (task 8 of docs/work_plan.md; docs/locations/spirit_terrace.md)
SWEPT = [{"stage": ["sweeping_steps", "complete"], "op": "<"}]
def spirit_terrace():
    """The ruined school on the Mountain of Mind and Heart. The Three Hundred Steps climb from the south to the courtyard before the
    lecture hall; the Patriarch's rooms behind the hall open only from the back gate in the pine grove; a gorge cuts off the bell tower."""
    m = Ground("spirit_terrace", 72, 56, "grass", "region", "mountain", seed=31)
    n = m.n
    edge = lambda x, y: min(x - 2, 69 - x, y - 2, 53 - y) + 1.4 * n(x, y, 6)
    gorge = lambda x, y: abs(x - 51 - .6 * n(3, y, 5))
    steps = [(30, 56), (30, 44), (31, 38), (30, 30)]
    m.paint("soil", lambda x, y: edge(x, y) < 2.5)
    m.paint("rock", lambda x, y: gorge(x, y) < 4.6 and edge(x, y) > -1)
    m.paint("sand", lambda x, y: gorge(x, y) < 3.4); m.paint("shallow", lambda x, y: gorge(x, y) < 2.9); m.paint("river", lambda x, y: gorge(x, y) < 2.3)
    m.paint("leaves", lambda x, y: 4 <= x <= 20 and 4 <= y <= 15 and n(x, y, 5) > -.3)
    m.road("slab", steps, 1.4, wobble=0)
    m.road("dirt", [(30, 42), (22, 42), (14, 43)], 1.1)
    m.road("dirt", [(21, 22), (14, 18), (14, 9), (22, 6)], 1.0)
    m.road("dirt", [(43, 23), (47, 23)], 1.0); m.road("dirt", [(55, 23), (61, 21)], 1.0)
    m.paint("slab", lambda x, y: 21 <= x <= 43 and 16 <= y <= 29)
    m.paint("slab", lambda x, y: 25 <= x <= 39 and 4 <= y <= 9)
    m.fix(m.v)
    m.obj("location", "spirit_terrace", 0, 0, 72, 56, text="location.spirit_terrace")

    # --- the Three Hundred Steps, the sweeper's hut and the shrine at the top
    m.obj("exit", "to_scroll", 27, 55, 7, 1, target="scroll", entry="spirit_terrace"); m.obj("entry", "from_scroll", 30, 51, dir=0)
    m.reserve(lambda x, y: 26 <= x <= 34 and y >= 50)
    for y in (48, 40, 33): m.prop("stone_lantern", 27.5, y); m.prop("stone_lantern", 33.5, y)
    m.prop("gate_paifang", 30, 37.6, "building"); m.block -= m.box(29, 34, 32, 38)
    for i, (x, y) in enumerate(((29, 47), (32, 45), (30, 43)), 1): m.enemy(f"steps_tiger_{i}", "tiger", x, y, group="steps_low", **{"if": SWEPT})
    for i, (x, y) in enumerate(((29, 35), (32, 33), (31, 31)), 1): m.enemy(f"steps_tiger_{i + 3}", "tiger", x, y, group="steps_high", **{"if": SWEPT})
    m.prop("bamboo_hut", 39, 33, "building"); m.prop("firewood_pile", 41.5, 33.6); m.prop("baskets", 36.5, 33.6)
    m.burner("terrace_shrine", 35, 32)
    m.obj("npc", "sweeper", 38, 35, sprite="elder_man", dialogue="sweeper", dir=6)

    # --- the lower terraces, where looters camp
    m.prop("bandit_tent", 15, 40, "building"); m.prop("campfire_lit", 18.5, 44); m.prop("broken_cart", 11.5, 45); m.prop("empty_crate", 21, 46); m.prop("barrel", 12, 41.5)
    for x, y in ((9, 38), (23, 38), (9, 48)): m.prop("tattered_prayer_flags", x, y)
    m.enemy("looter_1", "bandit", 16, 44, group="terrace_looters", **{"if": SWEPT}); m.enemy("looter_2", "bandit", 20, 42, group="terrace_looters", **{"if": SWEPT})
    m.enemy("looter_3", "bandit_archer", 13, 46, group="terrace_looters", **{"if": SWEPT}); m.enemy("looter_4", "bandit_archer", 22, 45, group="terrace_looters", **{"if": SWEPT})

    # --- the courtyard and the lecture hall
    m.reserve(lambda x, y: 22 <= x <= 42 and 17 <= y <= 28)
    m.prop("sect_hall", 32, 16, "building")
    m.obj("sign", "hall_door", 31, 16, 2, 1, dialogue="hall_door")
    for x in (24, 40): m.prop("sect_banner_white", x, 16.4); m.prop("stone_lantern", x - .5 if x < 30 else x + .5, 30)
    m.prop("wing_chun_dummy", 21.5, 26); m.prop("wing_chun_dummy", 42.6, 26); m.prop("weapon_rack", 44.6, 19); m.prop("scripture_stand", 20.6, 19)
    calm = on("terrace.ming", 0, "==")
    m.obj("npc", "ming_npc", 32, 20, sprite="old_monkey", dialogue="brother_ming", group="brother_ming", dir=4, **{"if": calm})
    m.enemy("brother_ming", "brother_ming", 32, 20, group="brother_ming", waits=True, once=True, **{"if": calm})
    m.obj("npc", "ming_teacher", 29, 18, sprite="old_monkey", dialogue="brother_ming", dir=4, **{"if": on("terrace.ming", 2, "==")})
    m.obj("npc", "ming_at_gate", 28, 31, sprite="old_monkey", dialogue="brother_ming", dir=4, **{"if": on("terrace.ming", 3, "==")})
    m.obj("npc", "sister_lan", 26, 21, sprite="palace_lady", dialogue="sister_lan", dir=4)
    taught = on("terrace.ming", 2, "==") + [{"stage": ["lecture_hall", "complete"], "op": "=="}]
    for i, (x, y) in enumerate(((27, 19), (35, 19), (31, 22)), 1): m.obj("npc", f"pupil_{i}", x, y, sprite="child", dialogue="terrace_pupil", dir=0, **{"if": taught})

    # --- the pine grove, the back gate and the Patriarch's rooms behind the hall
    m.obj("location", "patriarch_rooms", 25, 3, 15, 7, text="location.patriarch_rooms")
    for x in range(24, 41): m.wall(x, 3); m.wall(x, 10)
    for y in range(4, 10):
        m.wall(40, y)
        if y != 6: m.wall(24, y)
    gate = dict(type="barrier", id="back_gate", x=24, y=6, w=1, h=1, p={"solid": True, "dialogue": "back_gate", "prop": "third_door_temple", "if": off("terrace.gate_open")})
    m.objects.append(gate)
    m.obj("sign", "back_gate_open", 23, 7, dialogue="back_gate_open", **{"if": on("terrace.gate_open")})
    m.prop("library", 32, 8, "building")
    m.obj("sign", "patriarch_desk", 27, 5, dialogue="patriarch_desk", solid=True, prop="writing_desk")
    m.prop("meditation_cushion_gold", 36, 7, solid=False); m.prop("bonsai_pine", 38.5, 5); m.prop("scroll_shelf", 26.5, 9)
    m.obj("sign", "ridge_stele", 37, 9, dialogue="ridge_stele", solid=True, prop="cloud_stele", **{"if": [{"power": "cloud"}]})
    m.reserve(lambda x, y: 16 <= x <= 24 and 5 <= y <= 8)
    for x, y in ((8, 6), (11, 12), (18, 12), (6, 10), (17, 5)): m.prop("pine_twisted", x, y)

    # --- the gorge, the broken bridge, and the bell tower on the east terraces
    m.prop("cairn", 46.5, 21.4); m.prop("fallen_log", 46.5, 25.2)
    m.obj("npc", "bell_keeper", 44, 24, sprite="abbot", dialogue="bell_keeper", dir=2)
    m.reserve(lambda x, y: 44 <= x <= 58 and 21 <= y <= 25)
    m.obj("gap", "bridge_out", 46, 22, 2, 2, to_x=56.5 * T, to_y=23 * T); m.obj("gap", "bridge_back", 55, 22, 2, 2, to_x=45.5 * T, to_y=23 * T)
    m.prop("bell_tower", 62, 18.6, "building")
    m.obj("sign", "third_watch_bell", 62, 19, dialogue="third_watch_bell")
    m.obj("chest", "bell_chest", 66, 22, effects=[{"pearls": 40}, {"item": ["peach", 2]}])
    m.prop("mountain_pavilion", 63, 30, "building"); m.prop("pine_leaning", 58.5, 27); m.prop("crane_statue_l", 59, 19.6)

    # --- the mountain around it all
    wild = lambda x, y: edge(x + .5, y + .5) < .5 and not (26 <= x <= 34 and y >= 49)
    m.thicket(["pine_tree", "pine_tree", "rock_spire_medium", "pine_twisted", "boulder_a"], wild)
    m.thicket(["rock_spire_small", "boulder_b"], lambda x, y: 3.4 <= gorge(x + .5, y + .5) < 4.4 and not 20 <= y <= 26)
    m.scatter(["pine_tree", "bamboo_dense", "shrub_round"], .05, lambda x, y: (x < 21 and 16 <= y <= 36) or (x > 56 and y > 26) or (x < 19 and y < 15))
    m.scatter(LITTER, .05, lambda x, y: True, solid=False)

    start, links = (30, 51), [((46, 23), (56, 23))]
    gate["p"]["solid"] = False   # the back gate opens to three knocks at night
    m.check(start, ("bridge_back",), links=links)
    inside = m.reach(start, links=links)
    gate["p"]["solid"] = True
    assert (28, 8) in inside, "the back gate does not lead into the Patriarch's rooms"
    assert (28, 8) not in m.reach(start, links=links), "there is an unplanned way into the Patriarch's rooms"
    assert (62, 22) not in m.reach(start), "there is a way round the gorge"
    if not m.open_ground(21, 16, 44, 30):
        print("\n".join("".join("#" if (x, y) in m.block else "." for x in range(18, 47)) for y in range(14, 32)))
        raise SystemExit("spirit_terrace: the courtyard has no open 20 x 12 space")
    m.save()

def scroll_marks():
    """Paints the two regions and their connecting roads onto the finished scroll map."""
    path = ROOT / "assets/ui/scroll_map.png"; im = Image.open(path).convert("RGB"); d = Brush(im); r = random.Random(9)
    paper, dust, ink, straw, road = (232, 220, 196), (210, 196, 168), (58, 52, 64), (168, 119, 47), (156, 108, 72)
    # Dashed travel roads from Stone Ferry (470, 150) to Cracked Plain (486, 300) and White Bone Ridge (256, 112)
    def dashed(pts):
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            dist = math.hypot(x1 - x0, y1 - y0)
            steps = max(1, int(dist / 9))
            for k in range(steps):
                if k % 2: continue
                t0, t1 = k / steps, min(1.0, (k + .65) / steps)
                d.line((x0 + (x1 - x0) * t0, y0 + (y1 - y0) * t0, x0 + (x1 - x0) * t1, y0 + (y1 - y0) * t1), fill=road, width=2)
    dashed([(470, 164), (476, 212), (484, 260)])
    dashed([(454, 146), (392, 134), (328, 122), (282, 114)])
    d.ellipse((450, 262, 556, 338), fill=paper); d.ellipse((456, 268, 550, 332), fill=dust)
    for _ in range(30):                                                                          # cracks and stubble
        x, y = r.randrange(462, 540), r.randrange(274, 326)
        if abs(x - 486) < 26 and 272 < y < 302: continue
        if r.random() < .5: d.line((x, y, x + r.randint(3, 8), y + r.randint(-3, 3)), fill=(131, 118, 101))
        else: d.line((x, y, x - 1, y - 4), fill=straw); d.line((x + 2, y, x + 3, y - 4), fill=straw)
    def put(name, x, y, k):
        i = IMG["buildings"][name]; i = i.resize((round(i.width * k), round(i.height * k)), 0); im.paste(i, (round(x * 2 - i.width / 2), round(y * 2 - i.height)), i)
    put("bell_tower", 472, 300, .55); put("house_a", 494, 300, .55); put("house_b", 510, 306, .5)
    # Soft organic mountain clearing behind Lantern Pass & Sword Graves (no hard rectangle cut)
    d.ellipse((222, 86, 290, 124), fill=paper); d.ellipse((228, 92, 284, 120), fill=(220, 212, 198))
    put("pagoda", 262, 112, .42); put("thatch_hut", 244, 112, .6)
    for x in (232, 238, 276, 282): d.line((x, 114, x, 108), fill=ink); d.line((x - 2, 110, x + 2, 110), fill=ink)     # swords in the ground
    im.save(path)
