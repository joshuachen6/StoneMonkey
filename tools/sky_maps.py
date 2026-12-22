"""Maps of Heaven and the way up: Outer and Inner Heaven, the Thunder Hall, the Hall of Judgment, the hermit's cliffs,
and the two places where the demon clans' hunters wait. Called at the end of tools/make_maps.py.

Heaven floats on a sea of cloud. Whoever stands over it falls, so every island, bridge and drifting cloud here is
checked: each way the design documents promise is walked from the arrival points before a map is written."""
import json, math
import sky_art

FLOOR = {"chain_bridge_h_mid", "chain_bridge_h_end_e", "chain_bridge_h_end_w", "chain_bridge_v_mid", "chain_bridge_v_end_n", "chain_bridge_v_end_s", "lotus_cluster_a"}
SOLID = {"celestial_banner", "jade_lamp_post", "cloud_pillar", "sky_dragon_pillar", "crane_statue_left", "crane_statue_right", "stone_lantern_jade", "spirit_spring_basin",
         "medicine_shelf", "jade_chest_closed", "jade_chest_open", "flying_sword_rack", "penjing_large", "urn", "guqin_table", "alchemy_table", "pill_furnace", "pill_jars",
         "talisman_board", "formation_flag_gold", "immortal_peach_tree", "peach_tree", "flying_boat", "lotus_seat", "balustrade_h", "balustrade_v", "cloud_edge_sign"}
NARROW = {"celestial_banner", "jade_lamp_post", "cloud_pillar", "sky_dragon_pillar", "immortal_peach_tree", "peach_tree", "formation_flag_gold", "stone_lantern_jade"}
LOOSE = {"floating_rock_large", "floating_rock_medium", "floating_rock_small", "herb_lingzhi", "shrub_azalea"}    # stand in the clouds, or are only grass

# ---------------------------------------------------------------- conditions
def on(name, value=1, op=">="): return [{"flag": name, "op": op, "value": value}]
def off(name): return on(name, 0, "==")
def wanted(n): return on("sky.warrant", n)
def calm(n): return on("sky.warrant", n, "<")
def stage_is(q, s, op="=="): return [{"stage": [q, s], "op": op}]
SEA_DONE = stage_is("sea_throne", "complete")
ARREST_WAITS = SEA_DONE + off("sky.arrival")
RAIDED = on("heaven.demand.rebels", 1, "==")             # the player led Heaven to the Rogue Camp

def build(tools):
    globals().update({k: v for k, v in tools.items() if not k.startswith("_") and k not in ("build", "on", "off")})
    SOLID_PROPS.update(SOLID); TREES.update(NARROW); FLAT.update(FLOOR); FOOT.update(sky_art.FOOTPRINT)
    extra = json.loads((ROOT / "assets/tiles/sky.json").read_text())
    PARENT.update(cloud="rock", jade="rock", court="jade"); RANK.update(cloud=9, jade=2.4, court=2.2)
    for c, g in extra["wang"].items(): WANG[tuple(c.split(","))] = g
    for kind, tiles in extra["fill"].items(): FILL[kind] = [(g, w, n) for g, w, n in tiles]

    class Sky(Map):
        """A map over the cloud sea. Islands are painted rock on the cloud; jade and court stone pave them."""
        def __init__(s, *a, **k): super().__init__(*a, **k); s.links = []
        def tile(s, v, x, y): return s.day_tile(v, x, y)
        def obj(s, type_, id_, x, y, w=1, h=1, **p):
            if type_ in ("location", "area"): s.objects.append(dict(type=type_, id=id_, x=x, y=y, w=w, h=h, p=p))
            else: super().obj(type_, id_, x, y, w, h, **p)
        def isle(s, x0, y0, x1, y1, r=2.5, kind="rock"):
            """Solid ground on the tiles x0..x1, y0..y1, with rounded corners. The tile beyond each edge is half ground and can be stood on."""
            def inside(x, y):
                if not (x0 <= x <= x1 + 1 and y0 <= y <= y1 + 1): return False
                cx, cy = min(max(x, x0 + r), x1 + 1 - r), min(max(y, y0 + r), y1 + 1 - r)
                return math.hypot(x - cx, y - cy) <= r + .01
            s.paint(kind, inside)
        def pave(s, kind, x0, y0, x1, y1): s.paint(kind, lambda x, y: x0 <= x <= x1 + 1 and y0 <= y <= y1 + 1)
        def vbridge(s, x, y0, y1):
            """A chain bridge two tiles wide, from row y0 to y1 at columns x and x + 1."""
            for y in range(y0, y1 + 1):
                s.bridge |= {(x, y), (x + 1, y)}; s.keep |= {(x - 1, y), (x, y), (x + 1, y), (x + 2, y)}
                s.prop("chain_bridge_v_end_n" if y == y0 else "chain_bridge_v_end_s" if y == y1 else "chain_bridge_v_mid", x + 1, y + 1)
        def hbridge(s, y, x0, x1):
            for x in range(x0, x1 + 1):
                s.bridge.add((x, y)); s.keep |= {(x, y - 1), (x, y), (x, y + 1)}
                s.prop("chain_bridge_h_end_w" if x == x0 else "chain_bridge_h_end_e" if x == x1 else "chain_bridge_h_mid", x + .5, y + 1.25)
        def cloud(s, id_, x, y, w, h, tx, ty, period, pause, a, b):
            """A cloud that drifts between (x, y) and (tx, ty), in tiles. a and b are the ground cells it joins."""
            s.objects.append(dict(type="cloud", id=id_, x=x, y=y, w=w, h=h, p=dict(to_x=tx * T, to_y=ty * T, period=period, pause=pause)))
            s.links.append((a, b))
        def vault(s, id_, x, y, w, h, tx, ty, cond=None):
            """A place to vault from with the growing staff. The staff lands the player at (tx, ty)."""
            s.obj("gap", id_, x, y, w, h, to_x=tx * T, to_y=ty * T, **({"if": cond} if cond else {}))
            s.links.append(((int(x), int(y)), (int(tx), int(ty))))
        def guard(s, id_, x, y, dialogue, at=2, dir=0, kind="celestial_guard", group="", cond=()):
            """One of Heaven's soldiers. Talks while the warrant is below at; fights when it reaches it."""
            s.obj("npc", id_, x, y, sprite="celestial_guard", dialogue=dialogue, dir=dir, stands_for=id_ + "_foe", **{"if": calm(at) + list(cond)})
            s.enemy(id_ + "_foe", kind, x, y, **({"group": group} if group else {}), **{"if": wanted(at) + list(cond)})
        def shrine(s, id_, x, y): s.obj("shrine", id_, x, y, prop="bronze_ding"); s.block |= {(x - 1, y), (x, y)}
        def reach(s, start, flooded=False, closed=(), links=()):
            """Barriers that the player can open (spark gates, curtains, locked doors) count as open here: pass their cells in closed to test them shut."""
            shut = [o for o in s.objects if o["type"] == "barrier" and o["p"].get("solid")]
            for o in shut: o["p"]["solid"] = False
            try: return super().reach(start, flooded, closed, links)
            finally:
                for o in shut: o["p"]["solid"] = True
        def gaps(s):
            base, _ = s.grids(); return {(x, y) for y in range(s.h) for x in range(s.w) if base[y][x] == 3}
        def save(s): s.sky_check(); super().save()
        def sky_check(s):
            """Nothing that must be walked to stands over the cloud sea."""
            g = s.gaps()
            for o in s.objects:
                if o["type"] in ("entry", "npc", "shrine", "chest", "enemy") and (int(o["x"]), int(o["y"])) in g and o["p"].get("enemy") not in ("cloud_beast",):
                    raise SystemExit(f"{s.name}: {o['id']} stands over the cloud sea")
    globals()["Sky"] = Sky
    hermit_cliffs(); outer_heaven(); thunder_hall(); inner_heaven(); hall_of_judgment()
    hunt("hunt_widow", [("iron_fan_widow", 30, 16)]); hunt("hunt_twins", [("red_lantern_twin", 27, 13), ("red_lantern_twin", 33, 19)])
    scroll_marks()

# ---------------------------------------------------------------- the hermit's cliffs: the way up for those who slip away
def hermit_cliffs():
    m = Sky("hermit_cliffs", 44, 40, "cloud", "hub", "mountain", ambient=.95)
    # ledges climb from the south; between them the gaps widen from one tile to three.
    # A ledge painted on tiles a..b can be stood on from a - 1 to b + 1, so a gap of g tiles starts the next ledge at b + g + 3.
    m.isle(16, 32, 30, 37, r=2)          # foot of the cliffs
    m.isle(16, 24, 24, 28, r=1.5)        # one tile up (row 30)
    m.isle(29, 17, 37, 26, r=1.5)        # two tiles across (columns 26-27)
    m.isle(26, 7, 31, 12, r=1.5)         # two tiles up (rows 14-15)
    m.isle(6, 3, 20, 12, r=2)            # three tiles across (columns 22-24): the summit
    m.fix(m.v)
    m.obj("entry", "start", 23, 35, dir=4)
    m.obj("exit", "to_mountain", 21, 38.4, 5, 1, target="flower_fruit_mountain", entry="from_cliffs"); m.reserve(lambda x, y: y > 36 and 20 <= x <= 26)
    m.obj("sign", "cliff_foot", 27, 34, prop="shop_sign_tall", dialogue="cliff_foot")
    m.obj("location", "hermit_cliffs", 4, 2, 34, 36, text="location.hermit_cliffs")
    # the staff can cross every gap; the boots cross the two-tile ones
    m.vault("cliff_gap_1", 18, 31, 4, 1, 20, 27.5); m.vault("cliff_gap_1b", 18, 29, 4, 1, 20, 33)
    m.vault("cliff_gap_2", 25, 24, 1, 3, 30.5, 25); m.vault("cliff_gap_2b", 28, 24, 1, 3, 22, 25.5)
    m.vault("cliff_gap_3", 28, 16, 4, 1, 29.5, 11); m.vault("cliff_gap_3b", 28, 13, 4, 1, 30, 19)
    m.vault("cliff_gap_4", 25, 8, 1, 3, 18, 9); m.vault("cliff_gap_4b", 21, 8, 1, 3, 27.5, 9.5)
    m.enemy("cliff_crane_1", "cloud_beast", 33, 21); m.enemy("cliff_crane_2", "cloud_beast", 28, 10)
    for x, y in ((18, 26), (35, 19), (30, 9)): m.prop("pine_twisted", x, y)
    for x, y in ((29, 36), (17, 33), (35, 25), (8, 4)): m.prop("boulder_a", x, y)
    m.prop("floating_rock_large", 38, 32); m.prop("floating_rock_medium", 6, 26); m.prop("floating_rock_small", 40, 8)
    m.prop("thatch_hut", 10, 7, "building")
    m.obj("npc", "cliff_hermit", 13, 9, sprite="wanderer", dialogue="cliff_hermit", dir=0)
    m.shrine("cliff_shrine", 16, 5)
    m.obj("area", "summit", 6, 3, 15, 10, effects=[{"flag": ["sky.cliffs.climbed", 1]}])
    assert (13, 9) not in m.reach((23, 35)), "hermit_cliffs: the summit can be walked to without crossing a gap"
    m.check((23, 35), links=m.links)
    m.save()

# ---------------------------------------------------------------- Outer Heaven
def outer_heaven():
    m = Sky("outer_heaven", 96, 80, "cloud", "region", "heaven", ambient=1.0, sky=True)
    # islands (tiles, inclusive) and how they join
    m.isle(38, 60, 58, 76, r=3)          # the Southern Gate
    m.isle(34, 30, 62, 50, r=4)          # the Cloud Market
    m.isle(40, 4, 56, 18, r=3)           # the Inner Gate
    m.isle(70, 8, 92, 44, r=4)           # the Thunder Ministry
    m.isle(4, 38, 22, 58, r=4)           # the Rogue Camp
    m.isle(64, 62, 72, 70, r=1)          # the first Drifting Isle
    m.isle(78, 54, 86, 62, r=1)          # the second
    m.isle(82, 68, 90, 76, r=1)          # the third
    m.isle(65, 75, 69, 77, r=1)          # three hidden isles, two tiles out
    m.isle(79, 46, 83, 49, r=1)
    m.isle(91, 55, 94, 59, r=1)
    m.isle(28, 6, 33, 12, r=1.5)         # the Peach Garden wall, west of the Inner Gate
    m.isle(77, 1, 80, 3, r=1)            # the curtain switch, north of the Ministry
    m.pave("jade", 41, 63, 55, 73); m.pave("court", 45, 66, 51, 71)
    m.pave("jade", 37, 33, 59, 47); m.pave("court", 42, 36, 54, 44)
    m.pave("jade", 43, 7, 53, 15)
    m.pave("jade", 73, 11, 89, 41); m.pave("court", 76, 21, 86, 33)
    m.fix(m.v)
    m.vbridge(47, 52, 58); m.vbridge(47, 20, 28)
    m.hbridge(40, 64, 68); m.hbridge(68, 60, 62)
    m.cloud("rogue_cloud", 24, 44, 3, 2, 30, 44, 240, 150, (23, 44), (33, 44))
    m.cloud("isle_cloud_1", 74, 61, 2, 2, 75, 61, 120, 100, (73, 61), (77, 61))
    m.cloud("isle_cloud_2", 84, 64, 2, 2, 84, 65, 120, 100, (84, 63), (84, 67))
    m.obj("location", "outer_heaven", 0, 0, 96, 80, text="location.outer_heaven")

    # --- the Southern Gate: arrivals, the prisoners' pen, Groom Ma's stable and the cloud road down
    m.obj("entry", "from_scroll", 48, 73, dir=4)
    m.obj("location", "southern_gate", 38, 58, 21, 19, text="location.southern_gate")
    m.prop("sky_gate", 48, 62, "building"); m.block -= {(47, 61), (47, 60)}
    for x in (44.5, 51.5): m.prop("sky_dragon_pillar", x, 62.4)
    for x in (42.5, 53.5): m.prop("celestial_banner", x, 64)
    m.guard("gate_guard_1", 46, 63.5, "gate_guard", dir=4, group="southern_gate"); m.guard("gate_guard_2", 49, 63.5, "gate_guard", dir=4, group="southern_gate")
    m.guard("gate_guard_3", 44, 70, "gate_guard", dir=2, at=3)
    m.obj("npc", "captain_lei_gate", 51.5, 66, sprite="captain_lei", dialogue="lei_at_gate", dir=6, **{"if": on("sky.arrival", 2, "!=")})
    m.obj("sign", "cloud_edge", 48, 75.6, prop="cloud_edge_sign", dialogue="cloud_edge", solid=True)
    for y in range(65, 73): m.wall(39, y); m.wall(43, y)          # the sides run the full height, so the corners are walled too
    for x in range(40, 43): m.wall(x, 65); m.wall(x, 72)
    m.walls.pop((43, 68), None); m.block.discard((43, 68))
    m.obj("barrier", "pen_gate", 43, 68, 1, 1, solid=True, prop="spark_gate_v", dialogue="jailer", **{"if": off("sky.paroled") + on("sky.arrival", 1, "==")})   # the jailer stands outside the bars: the gate is where a prisoner calls him
    m.obj("entry", "prison", 41, 69, dir=0)
    m.obj("npc", "jailer", 44.6, 69.5, sprite="celestial_guard", dialogue="jailer", dir=6)
    m.prop("stable", 55, 67, "building")
    m.obj("npc", "groom_ma", 53.6, 69, sprite="groom_ma", dialogue="groom_ma", dir=4)
    m.obj("exit", "stable_door", 54, 67, 2, 1, target="inner_heaven", entry="stables", **{"if": on("sky.stable.open")})
    m.shrine("gate_shrine", 41, 74)
    m.prop("jade_lamp_post", 45.5, 74); m.prop("jade_lamp_post", 50.5, 74)

    # --- the Cloud Market
    m.obj("location", "cloud_market", 34, 30, 29, 21, text="location.cloud_market")
    m.shrine("market_shrine", 45, 46)
    m.prop("market_stall", 39.5, 37); m.prop("market_stall", 57, 37); m.prop("noodle_stall", 39.5, 43.5); m.prop("tea_table", 53, 45); m.prop("tea_table", 55.5, 45)
    m.obj("npc", "cloud_merchant", 39.5, 38.3, sprite="merchant", dialogue="cloud_merchant", dir=0)
    m.obj("npc", "treasurer_qian", 57, 38.3, sprite="court_official", dialogue="heaven_treasurer", dir=0)
    m.obj("npc", "pass_scribe", 51, 41, sprite="scribe", dialogue="pass_scribe", dir=6)
    m.obj("npc", "earth_petitioner", 44, 40, sprite="farmer", dialogue="earth_petitioner", dir=2)
    m.obj("npc", "crane_keeper", 36.6, 46, sprite="palace_lady", dialogue="crane_keeper", dir=2)
    m.obj("npc", "ministry_scribe", 61, 41, sprite="clerk", dialogue="ministry_scribe", dir=6)
    m.guard("market_guard_1", 48, 34, "market_guard", dir=0); m.guard("market_guard_2", 48, 49, "market_guard", dir=4)
    m.guard("market_guard_3", 55, 48.5, "market_guard", at=3)
    for x, y in ((37, 33), (59, 33), (37, 48), (59, 48)): m.prop("jade_lamp_post", x, y)
    m.prop("flying_boat", 62.5, 34.6); m.prop("crane_statue_left", 46, 31.2); m.prop("crane_statue_right", 50, 31.2)
    m.prop("lotus_cluster_a", 48, 41); m.prop("spirit_spring_basin", 48, 39.6)

    # --- the Inner Gate: the way into Inner Heaven
    m.obj("location", "inner_gate", 40, 4, 17, 15, text="location.inner_gate")
    m.prop("moon_gate", 48, 7, "building")
    m.obj("exit", "to_inner", 47, 7, 2, 1, target="inner_heaven", entry="from_outer")
    m.obj("entry", "from_inner", 48, 9.5, dir=4)
    pass_needed = [{"item": "trial_summons", "op": "==", "value": 0}, {"item": "celestial_pass", "op": "==", "value": 0}] + off("sky.envoy.recognized") + off("sky.inner_gate.forced")
    m.obj("barrier", "inner_gate_bar", 46.5, 8, 3, 1, solid=True, prop="spark_gate", **{"if": pass_needed})
    m.guard("inner_guard_1", 45, 9.5, "inner_gate_guard", dir=4, group="inner_gate"); m.guard("inner_guard_2", 51, 9.5, "inner_gate_guard", dir=4, group="inner_gate")
    m.obj("area", "envoy_seen", 43, 10, 11, 6, effects=[{"flag": ["sky.envoy.recognized", 1]}, {"message": "message.envoy_recognized"}],
          **{"if": [{"wearing": "phoenix_cap"}] + on("sea.treasury.phoenix_cap", 1, "==") + off("sky.envoy.recognized")})
    for x in (44, 52): m.prop("celestial_banner", x, 12)
    m.prop("stone_lantern_jade", 43.5, 16); m.prop("stone_lantern_jade", 52.5, 16)
    # the Peach Garden wall: over the cloud with the staff, and in by a door that is never watched
    m.vault("wall_vault", 39, 9, 1, 3, 32, 9.5); m.vault("wall_vault_back", 34, 8, 1, 3, 41, 10)
    m.obj("exit", "to_peach_garden", 29, 6, 2, 1, target="inner_heaven", entry="peach_wall")
    m.obj("area", "wall_trespass", 28, 6, 6, 7, effects=[{"crime": "minor"}, {"message": "message.trespass"}], **{"if": off("sky.peach_wall.used")})
    m.obj("area", "wall_used", 28, 6, 6, 7, effects=[{"flag": ["sky.peach_wall.used", 1]}])
    m.prop("balustrade_h", 30.5, 6); m.prop("balustrade_h", 32.5, 6)

    # --- the Thunder Ministry
    m.obj("location", "thunder_ministry", 70, 8, 23, 37, text="location.thunder_ministry")
    m.prop("thunder_hall_ext", 81, 20, "building")
    m.obj("exit", "to_thunder_hall", 80, 20, 2, 1, target="thunder_hall", entry="from_ministry")
    m.obj("entry", "from_thunder_hall", 81, 22.2, dir=4)
    m.guard("ministry_guard_1", 72, 38.5, "ministry_guard", dir=6); m.guard("ministry_guard_2", 72, 42, "ministry_guard", dir=6)
    m.guard("ministry_guard_3", 79, 23, "ministry_guard", dir=4, at=3); m.guard("ministry_guard_4", 84, 23, "ministry_guard", dir=4, at=3)
    for x, y in ((75, 22), (87, 22), (75, 34), (87, 34)): m.prop("cloud_pillar", x, y)
    m.prop("formation_flag_gold", 78, 36); m.prop("formation_flag_gold", 84, 36)
    m.enemy("yard_spirit_1", "storm_spirit", 80, 30); m.enemy("yard_spirit_2", "storm_spirit", 84, 27)
    # the archive: an alcove in the north-east, behind a curtain of lightning
    for y in range(7, 16): m.wall(85, y)
    for x in range(86, 94): m.wall(x, 16)
    m.walls.pop((85, 13), None); m.block.discard((85, 13))
    curtain = [{"wearing": "golden_chain_mail", "op": "==", "value": 0}, {"item": "archive_key", "op": "==", "value": 0}] + off("sky.ministry.curtain_off")
    m.obj("barrier", "lightning_curtain", 85, 13, 1, 1, solid=True, prop="lightning_curtain_v", **{"if": curtain})
    m.obj("area", "curtain_walk", 84, 12, 3, 3, effects=[{"message": "message.curtain_walk"}], **{"if": [{"wearing": "golden_chain_mail"}] + off("sky.ministry.curtain_off")})
    m.obj("chest", "archive_chest", 89, 10, effects=[{"item": ["herding_orders", 1]}, {"pearls": 80}])
    m.obj("sign", "archive_ledger", 87, 9.6, solid=True, prop="medicine_shelf", dialogue="archive_ledger")
    m.prop("scripture_stand", 91, 11)
    # the side route: down the east edge, through spark gates the Ebb-Tide Staff can drown
    for y in range(17, 38): m.wall(89, y); m.wall(92, y)
    for k, y in enumerate((34, 26, 18), 1):
        m.obj("barrier", f"spark_gate_{k}", 90, y, 2, 1, solid=True, prop="spark_gate", douse=f"sky.ministry.spark_{k}", **{"if": off(f"sky.ministry.spark_{k}")})
        m.obj("sign", f"spark_gate_{k}_out", 90, y, 2, 1, prop="spark_gate_out", dialogue="spark_gate_out", **{"if": on(f"sky.ministry.spark_{k}")})
        m.obj("sign", f"spark_gate_{k}_sign", 91, y + 1.2, dialogue="spark_gate", **{"if": off(f"sky.ministry.spark_{k}")})
    for x in (90, 91): m.walls.pop((x, 16), None); m.block.discard((x, 16))
    m.obj("barrier", "archive_back", 90, 16, 2, 1, solid=True, **{"if": off("sky.ministry.spark_3")})
    m.obj("sign", "curtain_switch", 79.5, 1.6, prop="granary_lever", dialogue="curtain_switch", solid=True, **{"if": off("sky.ministry.curtain_off")})
    m.obj("sign", "curtain_switch_on", 79.5, 1.6, prop="granary_lever_on", dialogue="curtain_switch", solid=True, **{"if": on("sky.ministry.curtain_off")})
    m.vault("switch_vault", 77, 7, 3, 1, 77.5, 3); m.vault("switch_vault_back", 77, 2, 2, 2, 78.5, 9)

    # --- the Rogue Camp
    m.obj("location", "rogue_camp", 4, 38, 19, 21, text="location.rogue_camp")
    m.obj("entry", "rogue_camp", 15, 50, dir=2)
    m.prop("thatch_hut", 9, 44, "building"); m.prop("thatch_hut", 16, 43, "building")
    m.shrine("rogue_shrine", 11, 52)
    m.obj("npc", "elder_xu", 13, 47, sprite="rogue_elder", dialogue="elder_xu", dir=4, **{"if": off("heaven.demand.rebels")})
    m.obj("npc", "rogue_lookout", 21, 45, sprite="rogue", dialogue="rogue_lookout", dir=2, **{"if": off("heaven.demand.rebels")})
    m.obj("npc", "rogue_cook", 7, 49, sprite="rogue", dialogue="rogue_cook", dir=2, **{"if": off("heaven.demand.rebels")})
    m.obj("npc", "camp_raider", 13, 47, sprite="celestial_guard", dialogue="camp_raided", dir=4, **{"if": RAIDED})
    for x, y in ((6, 41), (19, 55), (5, 57)): m.prop("pine_twisted", x, y)
    m.prop("weapon_rack", 18, 49); m.prop("barrel", 6.5, 47); m.prop("sect_banner_indigo", 15, 53)

    # --- the Drifting Isles
    m.obj("location", "drifting_isles", 62, 46, 34, 34, text="location.drifting_isles")
    m.enemy("isle_spirit_1", "storm_spirit", 82, 57, group="isle_spirits"); m.enemy("isle_spirit_2", "storm_spirit", 86, 72, group="isle_spirits")
    m.enemy("isle_spirit_3", "storm_spirit", 84, 74, group="isle_spirits")
    m.enemy("isle_beast_1", "cloud_beast", 68, 66); m.enemy("isle_beast_2", "cloud_beast", 81, 59); m.enemy("isle_beast_3", "cloud_beast", 88, 70)
    m.obj("chest", "isle_chest_1", 67, 76, effects=[{"item": ["star_chart", 1]}, {"pearls": 40}])
    m.obj("chest", "isle_chest_2", 81, 47, effects=[{"item": ["storm_ward", 1]}, {"pearls": 60}])
    m.obj("chest", "isle_chest_3", 92.5, 57, effects=[{"item": ["thunder_stone", 1]}, {"pearls": 90}])
    m.vault("hidden_vault_1", 66, 71, 3, 1, 67, 75.5); m.vault("hidden_vault_1b", 66, 74.2, 3, 1, 67, 70)
    m.vault("hidden_vault_2", 80, 53, 3, 1, 81, 48.5); m.vault("hidden_vault_2b", 80, 49.6, 3, 1, 81, 54)
    m.vault("hidden_vault_3", 87, 56, 1, 2, 92.5, 57.5); m.vault("hidden_vault_3b", 90.2, 56, 1, 2, 84.5, 57.5)
    for x, y in ((66, 64), (85, 56), (88, 75)): m.prop("pine_twisted", x, y)
    for x, y in ((60, 76), (94, 50), (74, 50), (62, 56)): m.prop("floating_rock_large" if (x + y) % 2 else "floating_rock_medium", x, y)
    for x, y in ((26, 30), (14, 22), (66, 50), (30, 70), (8, 70), (90, 4), (2, 12)): m.prop("floating_rock_small" if x % 3 else "floating_rock_medium", x, y)

    # every promise, walked
    gate = (48, 73)
    seen = m.reach(gate, links=m.links)
    for spot, what in (((48, 45), "the market"), ((48, 13), "the Inner Gate"), ((80, 38), "the Ministry yard"), ((13, 49), "the Rogue Camp by cloud"),
                       ((82, 58), "the second isle"), ((86, 72), "the third isle"), ((67, 76), "the first hidden isle"), ((81, 47), "the second hidden isle"),
                       ((92, 57), "the third hidden isle"), ((31, 9), "the Peach Garden wall"), ((77, 3), "the curtain switch"), ((89, 11), "the archive")):
        assert spot in seen, f"outer_heaven: {what} cannot be reached"
    no_links = m.reach(gate)
    for spot, what in (((13, 49), "the Rogue Camp"), ((67, 76), "a hidden isle"), ((31, 9), "the Peach Garden wall"), ((77, 3), "the curtain switch")):
        assert spot not in no_links, f"outer_heaven: {what} can be walked to without a cloud, the staff or the boots"
    closed = {(85, 13), (90, 16), (91, 16)} | {(90 + i, y) for y in (34, 26, 18) for i in (0, 1)}
    assert (89, 11) not in m.reach(gate, closed=closed, links=[l for l in m.links if l[0] != (77, 7)]), "outer_heaven: the archive is open without passing the curtain or the spark gates"
    m.check(gate, ignore=("inner_gate_bar", "pen_gate", "lightning_curtain", "archive_back", "spark_gate_1", "spark_gate_2", "spark_gate_3"), links=m.links)
    m.save()

# ---------------------------------------------------------------- the Thunder Hall
def thunder_hall():
    m = Sky("thunder_hall", 40, 24, "court", "interior", "heaven", ambient=.62, boss_seals=True)
    m.paint("jade", lambda x, y: 1 <= x <= 39 and 2 <= y <= 23)
    m.fix(m.v)
    for x in range(1, 39):
        if x not in (19, 20): m.wall(x, 22)
        m.wall(x, 2)
    for y in range(3, 22): m.wall(1, y); m.wall(38, y)
    m.reserve(lambda x, y: 9 <= x < 31 and 6 <= y < 19)
    m.obj("location", "thunder_hall", 2, 3, 35, 18, text="location.thunder_hall")
    m.obj("exit", "to_ministry", 19, 22.6, 2, 1, target="outer_heaven", entry="from_thunder_hall"); m.obj("entry", "from_ministry", 20, 20, dir=0)
    m.obj("npc", "general_npc", 20, 9, sprite="thunder_general", dialogue="thunder_general", group="thunder_general", dir=0, **{"if": off("sky.general.beaten")})
    m.enemy("thunder_general", "thunder_general", 20, 9, group="thunder_general", waits=True, once=True, **{"if": off("sky.general.beaten")})
    m.enemy("hall_spirit_1", "storm_spirit", 12, 9, group="thunder_general", waits=True, once=True, **{"if": off("sky.general.beaten")})
    m.enemy("hall_spirit_2", "storm_spirit", 28, 9, group="thunder_general", waits=True, once=True, **{"if": off("sky.general.beaten")})
    m.obj("sign", "granary_lever", 20, 4, prop="granary_lever", dialogue="granary_lever", solid=True, **{"if": off("sky.granary.open")})
    m.obj("sign", "granary_lever_on", 20, 4, prop="granary_lever_on", dialogue="granary_open", solid=True, **{"if": on("sky.granary.open")})
    m.obj("sign", "granary_door", 26, 4, prop="lightning_curtain", dialogue="granary_door", solid=True, **{"if": off("sky.granary.open")})
    m.shrine("hall_shrine", 4, 20)
    for x in (6, 14, 26, 34): m.prop("cloud_pillar", x, 6)
    for x in (6, 34): m.prop("cloud_pillar", x, 19)
    m.prop("formation_flag_gold", 12, 4); m.prop("formation_flag_gold", 31, 4)
    m.prop("pill_furnace", 35, 20); m.prop("talisman_board", 33, 3.8)
    m.check((20, 20))
    m.save()

# ---------------------------------------------------------------- Inner Heaven
def inner_heaven():
    m = Sky("inner_heaven", 80, 64, "cloud", "region", "heaven", ambient=1.0, sky=True)
    m.isle(30, 46, 50, 60, r=3)          # the Celestial Steps, where the Inner Gate lets out
    m.isle(28, 4, 54, 26, r=4)           # the Celestial Court
    m.isle(4, 8, 22, 40, r=3)            # the Peach Garden
    m.isle(59, 12, 76, 34, r=3)          # the Hall of Judgment
    m.isle(56, 40, 76, 58, r=3)          # the Ministry of Rain
    m.isle(4, 46, 24, 60, r=3)           # the Heavenly Stables
    m.pave("jade", 33, 49, 47, 57); m.pave("court", 36, 51, 44, 56)
    m.pave("jade", 31, 7, 51, 23); m.pave("court", 35, 13, 47, 21)
    m.pave("jade", 62, 15, 73, 31); m.pave("jade", 59, 43, 73, 55); m.pave("court", 62, 48, 70, 54)
    m.fix(m.v)
    m.vbridge(39, 28, 44); m.hbridge(20, 24, 26); m.hbridge(18, 56, 57); m.vbridge(64, 36, 38); m.hbridge(52, 26, 28)
    m.obj("location", "inner_heaven", 0, 0, 80, 64, text="location.inner_heaven")

    # --- the Celestial Steps
    m.obj("entry", "from_outer", 40, 56, dir=0)
    m.obj("exit", "to_outer", 39, 60.5, 2, 1, target="outer_heaven", entry="from_inner")
    m.reserve(lambda x, y: y >= 58 and 38 <= x <= 41)
    m.shrine("steps_shrine", 35, 55)
    m.guard("steps_guard_1", 37, 50, "court_guard", dir=4); m.guard("steps_guard_2", 43, 50, "court_guard", dir=4)
    for x in (33.5, 46.5): m.prop("celestial_banner", x, 49)
    # guards who see stolen regalia: once each visit (sky.seen_stolen is cleared in Outer Heaven)
    for piece in ("ebb_tide_staff", "golden_chain_mail", "cloud_boots", "phoenix_cap"):
        for spot, (x, y, w, h) in (("steps", (32, 47, 17, 13)), ("stables", (5, 47, 19, 13)), ("garden", (5, 9, 17, 31))):
            m.obj("area", f"stolen_{piece}_{spot}", x, y, w, h, effects=[{"crime": "minor"}, {"flag": ["sky.seen_stolen", 1]}, {"message": "message.stolen_seen"}],
                  **{"if": [{"wearing": piece}] + on(f"sea.treasury.{piece}", 3, "==") + off("sky.seen_stolen")})

    # --- the Celestial Court
    m.obj("location", "celestial_court", 28, 4, 27, 23, text="location.celestial_court")
    m.prop("sky_hall", 41, 12, "building")
    m.obj("npc", "taibai", 41, 15, sprite="taibai", dialogue="taibai", dir=0)
    m.obj("npc", "blessing_attendant", 35, 17, sprite="palace_lady", dialogue="blessing_attendant", dir=2)
    m.obj("npc", "envoy_min", 47.5, 17, sprite="court_minister", dialogue="envoy_min", dir=6)
    m.prop("meditation_pavilion", 32, 8, "building")
    m.obj("npc", "retired_star", 32, 10.5, sprite="retired_star", dialogue="retired_star", dir=4)
    m.guard("court_guard_1", 38, 21, "court_guard", dir=4); m.guard("court_guard_2", 44, 21, "court_guard", dir=4)
    m.guard("court_elite_1", 41, 24, "court_guard", at=3, kind="heaven_elite")
    for x, y in ((33, 13), (49, 13), (33, 22), (49, 22)): m.prop("sky_dragon_pillar", x, y)
    m.prop("crane_statue_left", 38, 17.5); m.prop("crane_statue_right", 44, 17.5); m.prop("penjing_large", 51, 18); m.prop("urn", 30.5, 19)
    m.shrine("court_shrine", 52, 24)

    # --- the Peach Garden: walled, and every peach counted
    m.obj("location", "peach_garden", 4, 8, 19, 33, text="location.peach_garden")
    m.obj("entry", "peach_wall", 8, 12, dir=4)
    for x in range(5, 23): m.wall(x, 9)
    for y in range(10, 40):
        if y not in (20,): m.wall(22, y)
    for k, (x, y) in enumerate(((9, 17), (15, 17), (9, 26), (15, 26), (11, 33), (18, 33)), 1):
        m.prop("immortal_peach_tree", x, y)
        m.obj("sign", f"peach_tree_{k}", x - .5, y, dialogue=f"peach_tree_{k}", **{"if": off(f"sky.peach.{k}")})
    for x, y in ((6, 22), (19, 22), (6, 36), (13, 38)): m.prop("peach_tree", x, y)
    m.obj("npc", "peach_keeper", 20, 21, sprite="palace_lady", dialogue="peach_keeper", dir=2)
    m.guard("garden_guard", 18, 28, "garden_guard", at=2, dir=6)

    # --- the Hall of Judgment
    m.obj("location", "judgment_isle", 59, 12, 18, 23, text="location.judgment_isle")
    m.prop("judgment_hall", 67, 24, "building")
    m.obj("exit", "to_judgment", 66, 24, 2, 1, target="hall_of_judgment", entry="from_inner")
    m.obj("entry", "from_judgment", 67, 26.2, dir=4)
    m.guard("hall_guard_1", 64, 27, "court_guard", dir=4); m.guard("hall_guard_2", 70, 27, "court_guard", dir=4)
    for x in (62, 72): m.prop("celestial_banner", x, 28)

    # --- the Ministry of Rain: the queue that never moves
    m.obj("location", "rain_ministry", 56, 40, 21, 19, text="location.rain_ministry")
    m.prop("rain_ministry", 66, 46, "building")
    m.obj("npc", "lord_shu", 62.5, 49, sprite="lord_shu", dialogue="lord_shu", dir=4)
    m.obj("npc", "clerk_bo", 70, 49.4, sprite="clerk", dialogue="clerk_bo", dir=4)
    for x in (67, 73): m.prop("writing_desk", x, 51)
    m.prop("writing_desk", 70, 50.4)
    for k, (x, y) in enumerate(((59, 53), (60.5, 54.5), (62, 55.5), (63.5, 56.5), (65, 57)), 1):
        m.obj("npc", f"petitioner_{k}", x, y, sprite="farmer" if k % 2 else "elder_man", dialogue="petitioner", dir=0)
    m.obj("chest", "queue_room_chest", 74, 44, effects=[{"item": ["rain_decree", 1]}, {"crime": "major"}, {"message": "message.decree_stolen"}],
          **{"if": [{"item": "rain_decree", "op": "==", "value": 0}] + off("sky.decree.given")})
    m.prop("medicine_shelf", 75.5, 43.6); m.prop("jade_chest_closed", 72.5, 43.4)

    # --- the Heavenly Stables
    m.obj("location", "heavenly_stables", 4, 46, 21, 15, text="location.heavenly_stables")
    m.obj("entry", "stables", 14, 53, dir=2)
    m.prop("stable", 10, 50, "building"); m.prop("stable", 18, 50, "building")
    m.obj("npc", "stable_master", 21, 55, sprite="court_official", dialogue="stable_master", dir=6)
    m.obj("npc", "heavenly_horse", 8, 56, sprite="iron_horse", dialogue="heavenly_horse", dir=2)
    m.obj("exit", "to_gate_stable", 5, 58.5, 2, 1, target="outer_heaven", entry="from_scroll", **{"if": on("sky.stable.open")})
    m.prop("rice_sacks", 12, 57)
    for x, y in ((6, 47), (23, 59)): m.prop("pine_twisted", x, y)
    for x, y in ((26, 32), (54, 34), (2, 44), (78, 8), (52, 62), (28, 62)): m.prop("floating_rock_medium" if x % 2 else "floating_rock_small", x, y)

    start = (40, 56)
    seen = m.reach(start)
    for spot, what in (((41, 16), "the court"), ((15, 22), "the Peach Garden"), ((67, 27), "the Hall of Judgment"), ((64, 52), "the Ministry of Rain"), ((14, 53), "the stables")):
        assert spot in seen, f"inner_heaven: {what} cannot be reached"
    m.check(start)
    m.save()

# ---------------------------------------------------------------- the Hall of Judgment
def hall_of_judgment():
    m = Sky("hall_of_judgment", 40, 24, "court", "interior", "palace", ambient=.8, boss_seals=True)
    m.paint("jade", lambda x, y: 1 <= x <= 39 and 2 <= y <= 23)
    m.fix(m.v)
    for x in range(1, 39):
        if x not in (19, 20): m.wall(x, 22)
        m.wall(x, 2)
    for y in range(3, 22): m.wall(1, y); m.wall(38, y)
    for y in range(3, 11):
        if y != 7: m.wall(30, y)
    for x in range(31, 38): m.wall(x, 11)
    m.reserve(lambda x, y: 6 <= x < 28 and 9 <= y < 21)
    m.obj("location", "hall_of_judgment", 2, 3, 35, 18, text="location.hall_of_judgment")
    m.obj("exit", "to_inner", 19, 22.6, 2, 1, target="inner_heaven", entry="from_judgment"); m.obj("entry", "from_inner", 20, 20, dir=0)
    m.obj("npc", "censor_wen", 17, 5, sprite="censor_wen", dialogue="censor_wen", dir=0)
    m.obj("npc", "taibai_hall", 13, 7, sprite="taibai", dialogue="taibai_hall", dir=2, **{"if": off("sky.taibai.disgraced")})
    m.obj("npc", "erlang_npc", 23, 7, sprite="erlang_shen", dialogue="erlang", group="champion", dir=6)
    m.enemy("erlang_shen", "erlang_shen", 17, 13, group="champion", waits=True, once=True, **{"if": off("sky.champion.beaten")})
    m.prop("dragon_throne", 17, 4.2)
    for x in (9, 25): m.prop("sky_dragon_pillar", x, 8)
    for x in (9, 25): m.prop("sky_dragon_pillar", x, 19)
    m.prop("celestial_banner", 12, 3.8); m.prop("celestial_banner", 22, 3.8)
    # the evidence vault: a locked room where confiscated regalia waits
    m.obj("barrier", "vault_door", 30, 7, 1, 1, solid=True, prop="spark_gate_v", **{"if": off("sky.vault.open")})
    m.obj("sign", "vault_lock", 29, 8, dialogue="vault_lock", **{"if": off("sky.vault.open")})
    m.obj("chest", "evidence_chest", 34, 6, effects=[{"restore": True}, {"flag": ["sky.confiscated", 0]}, {"message": "message.regalia_back"}])
    m.prop("medicine_shelf", 32, 4); m.prop("medicine_shelf", 36, 4); m.prop("jade_chest_closed", 36.5, 9.4)
    m.shrine("judgment_shrine", 4, 20)
    m.check((20, 20), ignore=("vault_door",))
    assert (34, 6) not in m.reach((20, 20), closed={(30, 7)}), "hall_of_judgment: the evidence vault is open without its key"
    m.save()

# ---------------------------------------------------------------- where the hunters wait
def hunt(name, foes):
    m = Map(name, 48, 32, "dirt", "encounter", "battle", ambient=.9)
    m.paint("rock", lambda x, y: math.hypot((x - 24) / 1.6, y - 16) > 12 + 1.4 * m.n(x, y, 4))
    m.road("dirt", [(-1, 16), (49, 16)], 1.2)
    m.fix(m.v)
    m.obj("entry", "start", 15, 16, dir=2)
    for i, (k, x, y) in enumerate(foes, 1): m.enemy(f"{name}_{i}", k, x, y, group=name, waits=False)
    trail = lambda x, y: abs(y + .5 - 16) < 1.6   # an encounter is left by walking off the edge: a trail runs through the ring, east and west
    m.thicket(["pine_twisted", "boulder_a", "dead_tree"], lambda x, y: math.hypot((x + .5 - 24) / 1.6, y + .5 - 16) > 13.5 and not trail(x, y))
    m.check((15, 16))
    seen = m.reach((15, 16))
    assert any(x in (0, m.w - 1) or y in (0, m.h - 1) for x, y in seen), f"{name}: no way off the edge"
    m.save()

# ---------------------------------------------------------------- the scroll map: a road of cloud up to the Southern Gate
def scroll_marks():
    from PIL import ImageDraw
    path = ROOT / "assets/ui/scroll_map.png"; im = Image.open(path).convert("RGB"); d = ImageDraw.Draw(im)
    white, blue, gold = (232, 236, 240), (169, 196, 198), (216, 168, 74)
    for k, (x, y) in enumerate(((300, 70), (316, 58), (332, 48), (346, 38), (362, 30))):
        d.ellipse(((x - 14) * 2, (y - 6) * 2, (x + 14) * 2, (y + 6) * 2), fill=blue); d.ellipse(((x - 12) * 2, (y - 7) * 2, (x + 12) * 2, (y + 3) * 2), fill=white)
    x, y = 380, 24
    d.rectangle(((x - 9) * 2, (y - 10) * 2, (x - 6) * 2, (y + 4) * 2), fill=gold); d.rectangle(((x + 6) * 2, (y - 10) * 2, (x + 9) * 2, (y + 4) * 2), fill=gold)
    d.rectangle(((x - 12) * 2, (y - 13) * 2, (x + 12) * 2, (y - 9) * 2), fill=gold)
    im.save(path)
