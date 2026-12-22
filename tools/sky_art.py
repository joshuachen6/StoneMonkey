"""Art for Heaven and the Ascent. Called by tools/make_sprites.py after ground_art.

Everything is cut, recoloured or drawn with the two packs' own palette: the Immortal Peaks cloud sea, jade and court
stone, its cultivators and beasts in celestial colours, and the Regalia of the Four Seas."""
import json, math
from PIL import Image
from sea_art import FINE, INK, R, Pen, ramp, rgb, swap, weapon_pedestal

T = 32
FOOTPRINT = dict(sky_hall=[6, 3], judgment_hall=[6, 3], sky_gate=[3, 1], moon_gate=[3, 1], thunder_hall_ext=[4, 2], rain_ministry=[4, 2],
                 alchemy_pavilion=[4, 2], sword_pavilion=[3, 2], meditation_pavilion=[3, 2], stable=[4, 1], sky_pagoda=[3, 2])

# ---------------------------------------------------------------- terrain
def terrain(peaks, tiles):
    """Adds the cloud sea, jade paving and court stone to the shared sheet. sky.json says where they went."""
    path = tiles / "terrain.png"; im = Image.open(path).convert("RGBA")
    box = lambda g: (g % 16 * T, g // 16 * T, g % 16 * T + T, g // 16 * T + T)
    free = [g for g in range(im.height // T * 16) if im.crop(box(g)).getextrema()[3][1] == 0]
    def place(tile): g = free.pop(0); im.paste(tile, box(g)); return g
    wang, fill = {}, {}
    src = peaks / "32x32/tiles"
    for name in ("peak_cloud_rock", "sect_jade_rock", "xover_court_jade"):
        info = json.loads((src / f"{name}.json").read_text()); sheet = Image.open(src / f"{name}.png").convert("RGBA")
        names = {k: v["terrain"] for k, v in info["terrains"].items() if k in ("lower", "upper")}
        for t in info["tileset_data"]["tiles"]:
            c = [names[t["corners"][k]] for k in ("NW", "NE", "SW", "SE")]; b = t["bounding_box"]
            if len(set(c)) > 1: wang[",".join(c)] = place(sheet.crop((b["x"], b["y"], b["x"] + T, b["y"] + T)))
    index = json.loads((src / "tiles_index.json").read_text())["strips"]
    for kind in ("cloud", "jade", "court"):
        strip = Image.open(src / f"variants/{kind}.png").convert("RGBA"); vs = index[kind]["variants"]
        weights = index[kind].get("weights") or [1] * len(vs)
        fill[kind] = [[place(strip.crop((i * T, 0, i * T + T, T))), w, v] for i, (v, w) in enumerate(zip(vs, weights)) if not v.startswith("detail")]
    im.save(path)
    (tiles / "sky.json").write_text(json.dumps(dict(wang=wang, fill=fill)))

# ---------------------------------------------------------------- colours
GOLD = "fff0b8 f0cf7c d8a84a a8772f"
CELESTIAL = ramp("e07b5f c8483a 8e2f2a 5f2126", GOLD) | ramp("5b5e68 40424c 3a3440", "e4e6e0 bcc5c8 8f9ca6") | ramp("6e5039 9a7352", "414968 5d668a")
LEI = ramp("5d668a 414968 5b5e68 e4e6e0 bcc5c8 8f9ca6 2d3149", "e4e6e0 bcc5c8 d8a84a fff0b8 f0cf7c a8772f 8f9ca6")
STORM = ramp("3a3440 8f9ca6 5f2126 8e2f2a 40424c c8483a f0c9a2 2d3149", "2d3149 a9c4c6 414968 5d668a 414968 7fe3cc bcc5c8 24283c")
BEAST = ramp("9a7352 c8483a 8e2f2a", "f0cf7c 7fe3cc 5fa58c")
THUNDER = ramp("414968 5d668a 2d3149 e4e6e0 bcc5c8 8f9ca6", "5f2126 8e2f2a 3a3440 dcfff2 a9c4c6 6f97a0")
ERLANG = ramp("90c6aa 5fa58c 3f7a68 5d668a 414968 2d3149", "f0cf7c d8a84a a8772f c8483a 8e2f2a 5f2126")
TAIBAI = ramp("414968 5d668a 2d3149", "e4e6e0 bcc5c8 8f9ca6")
SHU = ramp("90c6aa 5fa58c 3f7a68 e4e6e0 bcc5c8", "8aaeb3 6f97a0 456b78 a9c4c6 8aaeb3")
GROOM = ramp("d8a84a a8772f", "8aaeb3 6f97a0")
STAR = ramp("e4e6e0 bcc5c8 8f9ca6 90c6aa 5fa58c 3f7a68", "5d668a 414968 2d3149 f0cf7c d8a84a a8772f")
JUDGE = ramp("f4d4d6 e3a3b0 b96c84", "e07b5f c8483a 8e2f2a")
ROGUE = ramp("5f2126 8e2f2a c8483a", "3f7a68 5fa58c 90c6aa")
WIDOW = ramp("f4d4d6 e3a3b0 b96c84 e07b5f", "bcc5c8 8f9ca6 5b5e68 c8483a")
TWIN = ramp("414968 2d3149 5d668a 3a3440", "c8483a 8e2f2a e07b5f 5f2126")

def characters(pack, peaks, out, index):
    def add(name, anim, im, cell, foot, frames):
        (out / name).mkdir(exist_ok=True); im.save(out / name / f"{anim}.png")
        assert im.size == (cell * FINE * frames, cell * FINE * 8), (name, anim, im.size, cell, frames)
        index.setdefault(name, {})[anim] = dict(cell=round(cell * FINE), foot=[round(v * FINE) for v in foot], frames=frames)
    def sheet(path, table): return swap(Image.open(path).convert("RGBA"), table)
    def from_table(name, folder, table, anims, colours):
        for anim, theirs in anims.items():
            a = table[theirs]
            add(name, anim, sheet(folder / f"{theirs}_sheet.png", colours), a["cell"][0] / FINE, [v / FINE for v in a["foot_px"]], a["frames"])
    pack_info = json.loads((pack / "enemies/characters.json").read_text())
    peaks_info = json.loads((peaks / "32x32/enemies/characters.json").read_text())
    hero = lambda n: json.loads((peaks / f"32x32/heroes/{n}/characters.json").read_text())["anims"]
    fight = dict(idle="idle", walk="walk", attack="attack", hurt="hurt", death="death")
    from_table("celestial_guard", pack / "enemies/guard", pack_info["guard"]["anims"], fight, CELESTIAL)
    from_table("captain_lei", peaks / "32x32/enemies/banner_cultivator", peaks_info["banner_cultivator"]["anims"], fight, LEI)
    from_table("storm_spirit", peaks / "32x32/enemies/rogue_cultivator", peaks_info["rogue_cultivator"]["anims"], fight, STORM)
    from_table("cloud_beast", peaks / "32x32/enemies/spirit_crane", peaks_info["spirit_crane"]["anims"], dict(idle="idle", walk="fly", attack="attack", hurt="hurt", death="death"), BEAST)
    from_table("thunder_general", peaks / "32x32/enemies/tribulation_elder", peaks_info["tribulation_elder"]["anims"],
               dict(idle="idle", walk="walk", hurt="hurt", death="death", attack_palm="attack_thunder_palm", attack_dash="attack_dash", attack_slam="attack_call_lightning"), THUNDER)
    from_table("erlang_shen", peaks / "32x32/heroes/sword_immortal", hero("sword_immortal"), dict(fight, attack_cast="cast"), ERLANG)
    from_table("iron_fan_widow", peaks / "32x32/heroes/talisman_maiden", hero("talisman_maiden"), dict(fight, attack_cast="cast"), WIDOW)
    from_table("red_lantern_twin", pack / "enemies/assassin", pack_info["assassin"]["anims"], fight, TWIN)
    # people who only talk
    def folk(name, path, colours, cell, foot): add(name, "idle", sheet(path, colours), cell, foot, 4)
    folk("taibai", peaks / "32x32/enemies/tribulation_elder/idle_sheet.png", TAIBAI, 32, [v / FINE for v in peaks_info["tribulation_elder"]["anims"]["idle"]["foot_px"]])
    folk("lord_shu", peaks / "32x32/heroes/sword_immortal/idle_sheet.png", SHU, 20, (10, 19))
    folk("groom_ma", pack / "heroes/monk/idle_sheet.png", GROOM, 20, (10, 19))
    folk("retired_star", peaks / "32x32/heroes/sword_immortal/idle_sheet.png", STAR, 20, (10, 19))
    folk("censor_wen", peaks / "32x32/heroes/talisman_maiden/idle_sheet.png", JUDGE, 20, (10, 19))
    folk("rogue_elder", peaks / "32x32/enemies/rogue_cultivator/idle_sheet.png", {}, 20, (10, 18))
    folk("rogue", peaks / "32x32/enemies/rogue_cultivator/idle_sheet.png", ROGUE, 20, (10, 18))

# ---------------------------------------------------------------- icons and the regalia stands
def icons(pack, peaks, out):
    I = lambda p: Image.open(p).convert("RGBA")
    made = {
        "weapons_ebb_tide_staff": swap(I(pack / "icons/weapons/staff_iron.png"), ramp("8f9ca6 5b5e68 40424c 9a7352 6e5039 bcc5c8 e4e6e0", "90c6aa 5fa58c 3f7a68 6f97a0 456b78 a9c4c6 dcfff2")),
        "armour_golden_chain_mail": swap(I(pack / "icons/armour/general_armour.png"), ramp("8f9ca6 5b5e68 40424c 3a3440 e07b5f c8483a 8e2f2a 5f2126 bcc5c8", "f0cf7c d8a84a a8772f 6e5039 fff0b8 f0cf7c d8a84a a8772f fff0b8")),
        "armour_cloud_boots": swap(I(pack / "icons/armour/cloth_boots.png"), ramp("9a7352 6e5039 3a3440 837665 6b5f52 d2c4a8 b8aa8f 9d9079", "e4e6e0 bcc5c8 8f9ca6 bcc5c8 8f9ca6 e4e6e0 bcc5c8 a9c4c6")),
    }
    for n, im in made.items(): im.save(out / f"{n}.png")
    return made

def stand(icon, aura):
    """An empty Treasury stand with one piece of regalia resting on its cradles, in a soft glow."""
    base = weapon_pedestal("empty")
    glow = Image.new("RGBA", base.size); q = glow.load(); c = rgb(aura)
    for y in range(base.height):
        for x in range(base.width):
            d = math.hypot((x - 26) / 18, (y - 24) / 17)
            if d < 1: q[x, y] = c + (int((1 - d) ** 1.8 * 85),)
    base.alpha_composite(glow); base.alpha_composite(icon, (10, 6))
    return base

# ---------------------------------------------------------------- props
def spark_gate(lit):
    """Two bronze posts with a fence of sparks between them. Doused, the posts are dark and wet."""
    p = Pen(32, 30)
    for x in (2, 26):
        p.rect(x, 4, 4, 24, R["iron"][1]); p.rect(x, 4, 1, 24, R["iron"][0]); p.rect(x - 1, 2, 6, 3, R["gold"][1] if lit else R["iron"][2])
        p.blob(x + 2, 2, 2, 1.6, R["glow"] if lit else R["navy"])
    if lit:
        for k, y in enumerate((8, 13, 18, 23)):
            pts = [(6, y)] + [(6 + i * 4, y + (2 if (i + k) % 2 else -2)) for i in range(1, 5)] + [(26, y)]
            for a, b in zip(pts, pts[1:]): p.line(a, b, rgb("dcfff2") if k % 2 else rgb("7fe3cc"))
    else:
        for x, y in ((9, 26), (16, 27), (22, 26)): p.blob(x, y, 3, 1, R["blue"])
    return p.done()

def spark_gate_v(lit):
    """The same gate turned to fit a doorway in a north-south wall: a post at the far end of the gap, a stub at the near end, the sparks between."""
    p = Pen(12, 44)                         # the bottom edge is the gap's near edge; the gap itself is the 16 units above it
    p.rect(3, 15, 6, 14, R["iron"][1]); p.rect(3, 15, 2, 14, R["iron"][0]); p.rect(2, 12, 8, 3, R["gold"][1] if lit else R["iron"][2])
    p.blob(6, 12, 2, 1.6, R["glow"] if lit else R["navy"])
    p.rect(3, 37, 6, 7, R["iron"][1]); p.rect(3, 37, 2, 7, R["iron"][0]); p.rect(2, 35, 8, 3, R["gold"][1] if lit else R["iron"][2])
    p.blob(6, 35, 2, 1.6, R["glow"] if lit else R["navy"])
    if lit:
        for k, x in enumerate((3, 6, 9)):
            pts = [(x, 18)] + [(x + (2 if (i + k) % 2 else -2), 18 + i * 4) for i in range(1, 4)] + [(x, 35)]
            for a_, b_ in zip(pts, pts[1:]): p.line(a_, b_, rgb("dcfff2") if k % 2 else rgb("7fe3cc"))
    else:
        for y in (25, 31): p.blob(6, y, 2, 1, R["blue"])
    return p.done()

def curtain():
    """A wall of crawling lightning hung from a gold rail: three tiles wide."""
    p = Pen(48, 40)
    p.rect(0, 2, 48, 3, R["gold"][1]); p.rect(0, 2, 48, 1, R["gold"][0])
    for x in (1, 45): p.rect(x, 2, 2, 36, R["iron"][1])
    for k in range(9):
        x = 4 + k * 5; y = 5
        while y < 36:
            nx = x + (2 if (k + y) % 3 == 0 else -2 if (k + y) % 3 == 1 else 0); ny = y + 4
            p.line((x, y), (nx, ny), rgb("dcfff2") if k % 2 else rgb("7fe3cc")); x, y = nx, ny
    return p.done()

def curtain_v():
    """The curtain turned to hang across a doorway in a north-south wall: a gold rail along the gap, lightning crawling down from it."""
    p = Pen(14, 44)
    p.rect(5, 10, 4, 34, R["iron"][1]); p.rect(5, 10, 1, 34, R["iron"][0])   # the rail's shadow on the floor
    p.rect(1, 8, 12, 3, R["gold"][1]); p.rect(1, 8, 12, 1, R["gold"][0]); p.rect(1, 38, 12, 3, R["gold"][1]); p.rect(1, 38, 12, 1, R["gold"][0])
    for k, x in enumerate((2, 5, 7, 9, 12)):
        y = 11
        while y < 38:
            nx = x + (2 if (k + y) % 3 == 0 else -2 if (k + y) % 3 == 1 else 0); nx = max(1, min(13, nx)); ny = min(y + 4, 38)
            p.line((x, y), (nx, ny), rgb("dcfff2") if k % 2 else rgb("7fe3cc")); x, y = nx, ny
    return p.done()

def lever(on):
    p = Pen(16, 22); p.rect(3, 16, 10, 5, R["iron"][1]); p.rect(3, 16, 10, 1, R["iron"][0])
    a, b = ((8, 17), (13, 6)) if on else ((8, 17), (3, 6))
    p.line(a, b, R["wood"][1], 2); p.blob(*b, 2, 2, R["gold"] if on else R["red"])
    return p.done()

def cloud_edge_sign():
    p = Pen(20, 30); p.rect(9, 8, 2, 20, R["wood"][1]); p.rect(2, 4, 16, 9, R["cream"][1]); p.rect(2, 4, 16, 2, R["cream"][0])
    for x in (5, 9, 13): p.blob(x, 9, 2.4, 1.6, R["white"])
    p.blob(10, 28, 5, 1.5, R["white"])
    return p.done()

def props(pack, peaks, out, icon):
    P = lambda n: Image.open(peaks / "32x32/props" / f"{n}.png").convert("RGBA")
    made = {"spark_gate": spark_gate(True), "spark_gate_out": spark_gate(False), "spark_gate_v": spark_gate_v(True), "spark_gate_v_out": spark_gate_v(False), "lightning_curtain": curtain(), "lightning_curtain_v": curtain_v(), "granary_lever": lever(False), "granary_lever_on": lever(True),
            "cloud_edge_sign": cloud_edge_sign(),
            "regalia_stand_staff": stand(icon["weapons_ebb_tide_staff"], "90c6aa"), "regalia_stand_mail": stand(icon["armour_golden_chain_mail"], "f0cf7c"),
            "regalia_stand_boots": stand(icon["armour_cloud_boots"], "e4e6e0"),
            "regalia_stand_cap": stand(Image.open(peaks / "32x32/icons/beast/phoenix_feather.png").convert("RGBA"), "e07b5f"), "regalia_stand_empty": weapon_pedestal("empty"),
            "celestial_banner": swap(P("sect/sect_banner_white"), ramp("90c6aa 5fa58c 3f7a68", GOLD.rsplit(" ", 1)[0]))}
    for n in ("peak/peach_tree", "peak/immortal_peach_tree", "peak/floating_rock_large", "peak/floating_rock_medium", "peak/floating_rock_small", "peak/stone_lantern_jade",
              "peak/chain_bridge_h_mid", "peak/chain_bridge_h_end_e", "peak/chain_bridge_h_end_w", "peak/spirit_spring_basin", "peak/herb_lingzhi", "peak/shrub_azalea",
              "sect/cloud_pillar", "sect/dragon_pillar", "sect/crane_statue_left", "sect/crane_statue_right", "sect/jade_lamp_post", "sect/jade_lamp_short", "sect/formation_flag_gold",
              "sect/balustrade_h", "sect/balustrade_v", "sect/flying_boat", "sect/lotus_cluster_a", "sect/lotus_seat", "sect/talisman_board", "sect/medicine_shelf", "sect/pill_furnace",
              "sect/jade_chest_closed", "sect/jade_chest_open", "sect/flying_sword_rack", "sect/penjing_large", "sect/urn", "sect/guqin_table", "sect/alchemy_table", "sect/pill_jars"):
        made[n.split("/")[1]] = P(n)
    made["sky_dragon_pillar"] = made.pop("dragon_pillar")   # tools/extra_art.py recolours "dragon_pillar" for the Dragon Palace; Heaven keeps its jade one
    for n, im in made.items(): im.save(out / f"{n}.png")

def buildings(peaks, out):
    B = lambda n: Image.open(peaks / "32x32/buildings" / f"{n}.png").convert("RGBA")
    red = ramp("90c6aa 5fa58c 3f7a68", "e07b5f c8483a 8e2f2a")
    dark = ramp("90c6aa 5fa58c 3f7a68 e4e6e0 bcc5c8", "5d668a 414968 2d3149 8f9ca6 5b5e68")
    blue = ramp("90c6aa 5fa58c 3f7a68", "8aaeb3 6f97a0 456b78")
    for dst, im in (("sky_hall", B("immortal_hall")), ("judgment_hall", swap(B("immortal_hall"), red)), ("sky_gate", B("sect_gate")), ("moon_gate", B("moon_gate")),
                    ("thunder_hall_ext", swap(B("scripture_pavilion"), dark)), ("rain_ministry", swap(B("alchemy_pavilion"), blue)), ("alchemy_pavilion", B("alchemy_pavilion")),
                    ("sword_pavilion", B("sword_pavilion")), ("meditation_pavilion", B("meditation_pavilion")), ("stable", swap(B("disciple_quarters"), ramp("90c6aa 5fa58c 3f7a68", "9a7352 6e5039 3a3440"))),
                    ("sky_pagoda", B("pagoda"))):
        im.save(out / f"{dst}.png")

def build(pack, peaks, out, index):
    characters(pack, peaks, out / "sprites", index); terrain(peaks, out / "tiles")
    icon = icons(pack, peaks, out / "icons"); props(pack, peaks, out / "props", icon); buildings(peaks, out / "buildings")

if __name__ == "__main__":       # adds this art to an assets folder that already exists
    import sys
    from pathlib import Path
    root = Path(__file__).resolve().parent.parent / "assets"; idx = json.loads((root / "sprites/index.json").read_text())
    if (root / "tiles/sky.json").exists(): sys.exit("this art is already there; run tools/make_sprites.py to build everything again")
    build(Path(sys.argv[1]) / "PNG/32x32", Path(sys.argv[2]) / "PNG", root, idx); (root / "sprites/index.json").write_text(json.dumps(idx, indent=1))
