#!/usr/bin/env python3
"""Extra decorative buildings and props for all Ground, Mountain, River, and Sea regions.

Built by kitbashing and recolouring Jianghu & Immortal Peaks 32px art plus 1-pixel
textured custom work so every asset matches the game's exact pixel density, shading,
oblique lighting, and colour ramps.

Called by tools/make_sprites.py after ground_art.build(), or runnable standalone without wiping assets/:
    python3 tools/extra_art.py <Jianghu folder> <Immortal Peaks folder>
"""
import math, pathlib, random, sys
from PIL import Image
from sea_art import FINE, INK, Pen, R, rgb, ramp, swap, outline

# Building collision footprints in tiles (width, depth)
FOOTPRINT = dict(
    mountain_pavilion=[3, 1],
    ferry_moon_gate=[3, 1],
    river_granary=[4, 2],
    stone_watchtower=[3, 2],
    monkey_treehouse=[2, 1],
    dry_farmhouse=[3, 1],
    bandit_tent=[3, 1],
    quarry_crane=[3, 1],
    dry_windmill_well=[3, 1],
    pass_moon_gate=[3, 1],
    bone_pavilion=[3, 1],
    temple_bell_pavilion=[3, 1],
    lantern_gatehouse=[3, 1],
    palace_moon_gate=[3, 1],
    palace_immortal_hall=[6, 2],
    palace_sword_pavilion=[3, 1],
    palace_sect_gate=[3, 1],
    coral_gazebo=[3, 1],
    sunken_cabin=[4, 2],
)

SOLID = {
    "peach_tree_fruiting", "immortal_peach_tree", "tea_awning", "fish_drying_rack",
    "stone_millstone", "firewood_pile", "village_notice_board", "stone_milepost", "campfire_lit",
    "wooden_barricade", "broken_cart", "quarry_cut_blocks", "grain_sacks_tall",
    "dry_fence_h", "dry_fence_v", "trough_empty", "straw_bale", "bandit_brazier", "clay_urn",
    "stone_tomb_stele", "talisman_board", "sword_test_stone", "plum_blossom_poles",
    "incense_table", "frost_lantern_post", "frozen_stump", "tattered_prayer_flags",
    "guqin_table", "penjing_large", "dragon_pillar", "crane_statue_l", "crane_statue_r",
    "palace_balustrade_h", "palace_balustrade_v", "jade_lamp_post", "jade_lamp_short",
    "spirit_spring_basin", "sea_crystal_large", "sea_crystal_small",
    "ship_cannon", "ship_wheel", "sunken_bell", "sea_mine_chain",
    "palace_gong_stand", "imperial_screen", "alchemy_furnace", "medicine_shelf",
    "alchemy_table", "herb_drying_rack",
}

NARROW = {
    "peach_tree_fruiting", "immortal_peach_tree", "stone_milepost", "frost_lantern_post",
    "jade_lamp_post", "jade_lamp_short", "dragon_pillar", "crane_statue_l", "crane_statue_r",
    "sea_crystal_large", "sea_crystal_small", "sea_mine_chain", "stone_tomb_stele",
    "bandit_brazier", "clay_urn", "dry_fence_v", "palace_balustrade_v",
}

FLAT = {"lotus_cluster_a", "lotus_cluster_b", "arch_footbridge", "zigzag_bridge"}

BONE_TAB = (ramp("90c6aa 5fa58c 3f7a68", "e8dcc4 b8aa8f 837665")
            | ramp("e07b5f c8483a 8e2f2a 5f2126", "bcc5c8 8f9ca6 5b5e68 40424c")
            | ramp("f0cf7c d8a84a a8772f", "e4e6e0 bcc5c8 8f9ca6"))
RUSTIC_TAB = (ramp("90c6aa 5fa58c 3f7a68", "8f9ca6 5b5e68 40424c")
              | ramp("456b78 58818c 6f97a0", "6e5039 9a7352 a5705a"))
WALL_SLATE_TAB = (ramp("90c6aa 5fa58c 3f7a68 456b78", "8f9ca6 5b5e68 40424c 3a3440")
                  | ramp("f0cf7c d8a84a", "bcc5c8 8f9ca6"))
DROUGHT_TAB = (ramp("90c6aa 5fa58c 3f7a68", "b8aa8f 9d9079 6b5f52")
               | ramp("9bb07a 80995f 68834e 557046 46603f", "d2c4a8 b8aa8f 9d9079 837665 6b5f52")
               | ramp("e07b5f c8483a 8e2f2a", "a5705a 9a7352 6e5039"))
PALACE_PEAK_TAB = (ramp("e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 2d3149")
                   | ramp("9a7352 6e5039 837665 6b5f52", "8aaeb3 6f97a0 58818c 456b78")
                   | ramp("e8dcc4 d2c4a8 b8aa8f", "e4e6e0 bcd0c8 8aaeb3"))
CORAL_GAZEBO_TAB = (ramp("90c6aa 5fa58c 3f7a68 456b78", "f2b5c0 e3a3b0 c86075 8e384b")
                    | ramp("e07b5f c8483a 8e2f2a 5f2126", "e4e6e0 bcd0c8 8aaeb3 58818c")
                    | ramp("9a7352 6e5039 837665 6b5f52", "e4e6e0 bcd0c8 8aaeb3 456b78"))
ABYSS_CRYSTAL_TAB = (ramp("90c6aa 5fa58c 3f7a68", "c4fff9 6de2d6 3b96b0")
                     | ramp("e3a3b0 b96c84", "90c6aa 5fa58c"))
JADE_STATUE_TAB = (ramp("e8dcc4 d2c4a8 b8aa8f 9d9079", "e4e6e0 bcd0c8 8aaeb3 58818c")
                   | ramp("837665 6b5f52", "456b78 2d3149"))
CRANE_JADE_TAB = ramp("3a3440 3f7a68 5fa58c 8f9ca6", "456b78 6f97a0 bcd0c8 e4e6e0")
VERDIGRIS_TAB = (ramp("a8772f d8a84a f0cf7c", "3f7a68 5fa58c 90c6aa")
                 | ramp("9a7352 6e5039 837665", "5b5e68 40424c 3a3440"))
FISH_RACK_TAB = ramp("e07b5f c8483a 8e2f2a 5f2126", "e4e6e0 8aaeb3 58818c 2d3149")
CRIMSON_TABLE_TAB = ramp("a5705a 9a7352 6e5039", "c8483a 8e2f2a 5f2126")
WATCHTOWER_TAB = (ramp("e07b5f c8483a 8e2f2a 5f2126", "9a7352 6e5039 523c2c 3a3440")
                  | ramp("90c6aa 5fa58c 3f7a68", "8f9ca6 5b5e68 40424c"))

# ---------------------------------------------------------------- 1-pixel Jianghu shading & texture helpers
def open_moon_gate(im):
    """Make the opaque parchment arch opening of moon_gate transparent (including stray dust specks)."""
    im = im.copy(); px = im.load(); w, h = im.size
    seed = (w // 2, h // 2); target = px[seed]
    if target[3] == 0: return im
    stack = [seed]; seen = {seed}
    while stack:
        x, y = stack.pop()
        if px[x, y] != target: continue
        px[x, y] = (0, 0, 0, 0)
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in seen and px[nx, ny] == target:
                seen.add((nx, ny)); stack.append((nx, ny))
    # Clear tiny isolated dust pixels left inside the open arch cavity
    for y in range(42, h - 8):
        for x in range(28, w - 28):
            if px[x, y][3] == 0: continue
            nbr = sum(1 for dx in (-1, 0, 1) for dy in (-1, 0, 1) if (dx or dy) and px[x + dx, y + dy][3] > 0)
            if nbr <= 2: px[x, y] = (0, 0, 0, 0)
    return im

def pass_moon_gate(pack, peaks):
    """Dark-slate moon gate extended 10px on each side with real wall_EW so it fuses flush into town walls."""
    gate = swap(open_moon_gate(Image.open(peaks / "32x32/buildings/moon_gate.png").convert("RGBA")), WALL_SLATE_TAB)
    wall = Image.open(pack / "buildings/walls/wall_EW.png").convert("RGBA")  # 32x84
    # Match wall_EW's warm stone ridge highlight (837665) along the top crest row
    gpx = gate.load()
    for x in range(gate.width):
        if gpx[x, 9][:3] == rgb("8f9ca6"): gpx[x, 9] = rgb("837665") + (255,)
    out = Image.new("RGBA", (gate.width + 20, gate.height), (0, 0, 0, 0))  # 116x84
    out.alpha_composite(wall.crop((0, 0, 10, 84)), (0, 0))
    out.alpha_composite(gate, (10, 0))
    out.alpha_composite(wall.crop((22, 0, 32, 84)), (10 + gate.width, 0))
    return out

def ferry_moon_gate(pack, peaks):
    """Freestanding dark-slate garden moon gate with crisp capped left/right wall ends from wall_E/wall_W."""
    gate = swap(open_moon_gate(Image.open(peaks / "32x32/buildings/moon_gate.png").convert("RGBA")), WALL_SLATE_TAB)
    we = Image.open(pack / "buildings/walls/wall_E.png").convert("RGBA")  # left cap at x=8..14
    ww = Image.open(pack / "buildings/walls/wall_W.png").convert("RGBA")  # right cap at x=18..24
    gpx = gate.load()
    for x in range(gate.width):
        if gpx[x, 9][:3] == rgb("8f9ca6"): gpx[x, 9] = rgb("837665") + (255,)
    out = Image.new("RGBA", (gate.width, gate.height), (0, 0, 0, 0))
    out.alpha_composite(gate, (0, 0))
    out.paste(we.crop((8, 0, 14, 84)), (0, 0))
    out.paste(ww.crop((18, 0, 24, 84)), (gate.width - 6, 0))
    return out

def add_grain(im, seed=1, strength=1):
    """Add crisp 1-pixel Jianghu-style surface dither & plank/stone mottling to flat custom Pen regions."""
    out = im.copy(); px = out.load(); w, h = out.size
    rng = random.Random(seed)
    for y in range(1, h - 1):
        for x in range(1, w - 1):
            r, g, b, a = px[x, y]
            if a < 200 or (r, g, b) == INK: continue
            # Leave bright specular pixels untouched; gently grain broad flat fills
            if px[x - 1, y] == px[x, y] == px[x + 1, y] and px[x, y - 1] == px[x, y] == px[x, y + 1]:
                v = rng.random()
                if v < .16:
                    d = int(round(-18 * strength)) if (x + y * 3) % 2 else int(round(14 * strength))
                    px[x, y] = (max(24, min(250, r + d)), max(20, min(248, g + d)), max(28, min(246, b + d)), a)
                elif v < .22 and (y % 4 == 0):
                    px[x, y] = (max(20, r - 24), max(18, g - 22), max(24, b - 20), a)
    return out

def cast_shadow(im, cx, cy, rx, ry, alpha=78):
    """Composite a crisp pixel-art elliptical ground shadow beneath an object."""
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sq = sh.load(); w, h = im.size
    for y in range(max(0, int(cy - ry - 1)), min(h, int(cy + ry + 2))):
        for x in range(max(0, int(cx - rx - 1)), min(w, int(cx + rx + 2))):
            if ((x - cx) / max(1, rx)) ** 2 + ((y - cy) / max(1, ry)) ** 2 <= 1.0:
                sq[x, y] = (36, 32, 42, alpha)
    sh.alpha_composite(im)
    return sh

def _pix_rect(im, x0, y0, w, h, c):
    px = im.load(); W, H = im.size
    for y in range(max(0, y0), min(H, y0 + h)):
        for x in range(max(0, x0), min(W, x0 + w)):
            px[x, y] = c

# ---------------------------------------------------------------- kitbashed & high-detail buildings
def monkey_treehouse(pack, peaks):
    """Lush Jianghu-style treehouse: real bamboo_hut perched in the boughs of immortal_peach_tree."""
    tree = Image.open(peaks / "32x32/props/peak/immortal_peach_tree.png").convert("RGBA")  # 80x96
    hut = Image.open(pack / "buildings/bamboo_hut.png").convert("RGBA")                   # 86x82
    canvas = Image.new("RGBA", (104, 124), (0, 0, 0, 0))
    # Broad gnarled trunk & lower roots built from real tree trunk (trim stray peaches hanging off trunk sides)
    trunk_crop = tree.crop((14, 48, 66, 96))  # 52x48 gnarled trunk & grassy root mound
    tpx = trunk_crop.load()
    for y in range(0, 26):
        for x in range(52):
            if x < 14 or x > 38: tpx[x, y] = (0, 0, 0, 0)
    canvas.alpha_composite(trunk_crop, (26, 76))
    # Rear lush foliage crown spanning wider than the hut
    canopy = tree.crop((0, 0, 80, 58))
    canvas.alpha_composite(canopy, (4, 8))
    canvas.alpha_composite(canopy.transpose(Image.FLIP_LEFT_RIGHT), (20, 6))
    # Sturdy timber platform, diagonal bough braces & corner rail posts directly under the bamboo hut
    p = Pen(52, 62)
    bark = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    p.rect(10, 38, 32, 3.2, bark[1]); p.rect(10, 38, 32, 1.1, bark[0]); p.rect(10, 40.5, 32, 1, bark[2])
    for x in (11, 18, 34, 40): p.rect(x, 34.5, 1.5, 4, bark[0])
    p.line((15, 41), (22, 48), bark[2], 1.8); p.line((37, 41), (30, 48), bark[2], 1.8)
    # Hanging bamboo rope ladder descending cleanly down the trunk
    p.hair((23, 41), (23, 59), rgb("6e5039")); p.hair((29, 41), (29, 59), rgb("6e5039"))
    for y in range(43, 59, 3):
        p.rect(23.5, y, 5, 1, rgb("d8a84a")); p.hair((23.5, y + 1), (28.5, y + 1), rgb("6e5039"))
    canvas.alpha_composite(add_grain(p.done(), 11))
    # Nestled real Jianghu bamboo_hut (cleanly trimmed of ground grass skirt & scaled with nearest-neighbor)
    hut_body = hut.crop((10, 0, 76, 68)).resize((60, 56), Image.NEAREST)
    canvas.alpha_composite(hut_body, (22, 23))
    # Overhanging top peach-leaf clusters & glowing peaches draping over the bamboo eaves
    top_leaves = tree.crop((8, 0, 72, 32))
    canvas.alpha_composite(top_leaves, (20, 0))
    return canvas

def stone_watchtower(pack):
    """Weathered Jianghu frontier watchtower kitbashed from bell_tower with slate base and crimson war banner."""
    bt = swap(Image.open(pack / "buildings/bell_tower.png").convert("RGBA"), WATCHTOWER_TAB)  # 76x122
    canvas = Image.new("RGBA", (88, 124), (0, 0, 0, 0))
    canvas.alpha_composite(bt, (4, 2))
    # Hang a fluttering crimson frontier watch banner from the upper balcony
    p = Pen(44, 62)
    p.rect(36, 28, 4.5, 16, R["red"][1]); p.rect(36.5, 28, 2, 14, R["red"][0]); p.rect(36, 27, 5, 1.5, R["gold"][1])
    p.rect(37, 34, 2.5, 2.5, R["gold"][0])
    canvas.alpha_composite(add_grain(p.done(), 17))
    return canvas

def bandit_tent():
    """Weathered canvas bandit camp yurt/tent with crisp 1px Jianghu canvas folds, open tied flaps & crates."""
    im = Image.new("RGBA", (88, 76), (0, 0, 0, 0)); px = im.load()
    can = [rgb(c) + (255,) for c in ("e8dcc4", "d2c4a8", "b8aa8f", "9d9079", "6b5f52")]
    red = [rgb(c) + (255,) for c in ("e07b5f", "c8483a", "8e2f2a", "5f2126")]
    wood = [rgb(c) + (255,) for c in ("9a7352", "6e5039", "40424c")]
    ink = INK + (255,)
    # Rounded pavilion-style peaked bandit war tent (smooth 1px pixel silhouette, no blocky stair steps)
    for y in range(18, 66):
        t = (y - 18) / 47.0
        half = int(round(6 + 32 * (t ** 0.85)))
        x0, x1 = 44 - half, 44 + half
        stripe = (y // 9) % 2 == 1 and y < 56
        for x in range(x0, x1 + 1):
            if x == x0 or x == x1 or y == 65:
                px[x, y] = ink; continue
            # Vertical canvas seam ribs radiating from apex
            rel = (x - 44) / max(1, half)
            seam = abs((rel * 3.0) - round(rel * 3.0)) < 0.06 and y > 22
            if stripe:
                c = red[3] if rel < -0.55 else red[2] if rel < -0.05 else red[1] if rel < 0.5 else red[0]
            else:
                c = can[4] if rel < -0.55 else can[3] if rel < -0.05 else can[1] if rel < 0.5 else can[0]
            if seam: c = red[3] if stripe else can[4]
            if y >= 61: c = can[4] if y < 64 else wood[2]  # dusty mud-stained hem
            px[x, y] = c
    # Peaked wood cap & finial with fluttering crimson pennant
    _pix_rect(im, 42, 8, 4, 11, wood[1]); _pix_rect(im, 43, 8, 1, 10, wood[0])
    _pix_rect(im, 41, 7, 6, 2, rgb("d8a84a") + (255,))
    _pix_rect(im, 46, 9, 10, 4, red[1]); _pix_rect(im, 46, 9, 8, 1, red[0]); _pix_rect(im, 54, 10, 4, 2, red[2])
    # Open tied-back triangular tent doorway showing warm shadowed bedroll & crate inside
    for y in range(38, 65):
        span = int(round(3 + (y - 38) * 0.42))
        for x in range(44 - span, 44 + span + 1):
            if x == 44 - span or x == 44 + span:
                px[x, y] = ink
            else:
                px[x, y] = rgb("2b2430") + (255,) if y < 55 else rgb("3a303e") + (255,)
    # Glimpse of wooden supply crate inside doorway
    _pix_rect(im, 39, 55, 8, 8, wood[1]); _pix_rect(im, 39, 55, 8, 2, wood[0]); _pix_rect(im, 39, 62, 8, 1, ink)
    # Tied-back cream canvas flaps framing doorway
    for y in range(40, 64):
        span = int(round(3 + (y - 38) * 0.42))
        for dx in range(1, 5):
            px[44 - span - dx, y] = can[0] if dx < 3 else can[2]
            px[44 + span + dx, y] = can[2] if dx < 3 else can[4]
        px[44 - span - 5, y] = ink; px[44 + span + 5, y] = ink
    # Taut guy-ropes & ground stakes on left/right
    for i in range(10):
        px[12 - i, 56 + i] = can[3]; px[75 + i, 56 + i] = can[4]
    _pix_rect(im, 2, 64, 3, 5, wood[1]); _pix_rect(im, 83, 64, 3, 5, wood[2])
    return cast_shadow(add_grain(im, 21, 1.0), 44, 67, 38, 7)

def quarry_crane(pack):
    """Heavy timber quarry hoist derrick suspending a genuine Jianghu boulder."""
    rock = Image.open(pack / "props/bamboo_river/rock_medium.png").convert("RGBA")  # 32x32
    small = Image.open(pack / "props/bamboo_river/rock_small.png").convert("RGBA")  # 32x16
    p = Pen(44, 54)
    wood = [rgb(c) for c in ("9a7352", "6e5039", "523c2c", "3a3440")]
    # Heavy bolted timber sled base & A-frame mast
    p.rect(5, 45, 30, 5, wood[1]); p.rect(5, 45, 30, 1.5, wood[0]); p.rect(5, 48.5, 30, 1.5, wood[3])
    p.line((10, 45), (16, 11), wood[1], 2.8); p.line((22, 45), (16, 11), wood[2], 2.8)
    p.rect(10, 31, 12, 2.2, wood[0]); p.rect(12, 21, 8, 2.2, wood[0])
    # Iron corner plates
    for bx, by in ((15, 11), (11, 31), (19, 31)): p.rect(bx, by, 2.5, 2.5, R["iron"][2])
    # Angled crane jib boom + iron pulley & braided hemp rope
    p.line((13, 13), (37, 7), wood[0], 2.8); p.line((16, 22), (30, 11), wood[2], 2.0)
    p.blob(35.5, 10.5, 2.5, 2.5, R["iron"]); p.hair((35.5, 13), (35.5, 33), rgb("d2c4a8")); p.hair((36, 13), (36, 33), rgb("9d9079"))
    im = cast_shadow(add_grain(p.done(), 23, 1.2), 40, 100, 32, 7)
    # Composite real Jianghu rock counterweight & suspended limestone boulder in rope harness
    im.alpha_composite(small, (8, 80))
    im.alpha_composite(rock, (56, 60))
    # Rope sling lines around suspended boulder
    _pix_rect(im, 60, 74, 24, 2, rgb("d2c4a8") + (255,))
    _pix_rect(im, 70, 62, 2, 24, rgb("d2c4a8") + (255,))
    return im

def dry_windmill_well(pack):
    """Dry Jianghu stone well paired with a weathered timber shadoof counterweighted sweep."""
    well = Image.open(pack / "props/town/well.png").convert("RGBA")       # 48x64
    small = Image.open(pack / "props/bamboo_river/rock_small.png").convert("RGBA")  # 32x16
    p = Pen(42, 46)
    wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    # Tall forked timber shadoof fulcrum post
    p.rect(14, 17, 3, 25, wood[1]); p.rect(14.5, 17, 1, 25, wood[0]); p.rect(10, 40, 11, 3, wood[2])
    # Counterweighted wooden sweep pole
    p.line((4, 24), (31, 9), wood[0], 2.4); p.line((4, 25), (31, 10), wood[2], .8)
    # Hanging hemp rope & weathered wooden bucket
    p.hair((30, 10), (30, 27), rgb("d2c4a8"))
    p.rect(27, 26, 6, 5.5, wood[1]); p.rect(27, 27, 6, 1, R["iron"][1]); p.rect(27, 30, 6, 1, R["iron"][2])
    p.hair((6, 24), (6, 28), rgb("d2c4a8"))
    im = cast_shadow(add_grain(p.done(), 25, 1.1), 42, 84, 32, 6)
    # Composite real Jianghu stone well base (cropped below roof canopy so it reads as a dry open farm well)
    well_base = well.crop((4, 30, 44, 64))
    im.alpha_composite(well_base, (40, 52))
    im.alpha_composite(small.resize((20, 12), Image.NEAREST), (2, 54))
    return im

def sunken_cabin(pack):
    """Barnacled ship stern cabin with weathered dark planks & glowing aqua stern windows."""
    p = Pen(54, 46)
    hull = [rgb(c) for c in ("837665", "6e5039", "523c2c", "3a3440")]
    trim = R["gold"]; alg = R["jade"]
    # Weathered stern timber hull with alternating plank seams & shaded lower gunwale
    p.rect(6, 20, 42, 22, hull[2]); p.rect(4, 17, 46, 5, hull[1]); p.rect(4, 17, 46, 1.5, hull[0]); p.rect(6, 38, 42, 4, hull[3])
    for y in (23, 27, 31, 35): p.hair((6, y), (48, y), hull[3]); p.hair((6, y + .5), (48, y + .5), hull[1])
    for x in (11, 22, 33, 44): p.hair((x, 20), (x, 42), hull[3])
    # Ornate mullioned captain's stern windows with deep ghostly glow
    for x in (12, 23, 34):
        p.rect(x, 23, 8, 10, trim[2]); p.rect(x + .5, 23, 7, 1, trim[0]); p.rect(x + 1, 24, 6, 8, R["navy"][2])
        p.rect(x + 2, 25, 4, 6, R["glow"][1] if x == 23 else R["blue"][2])
        p.dot(x + 3, 26, R["glow"][0] if x == 23 else R["blue"][1])
        p.hair((x + 4, 24), (x + 4, 32), trim[1]); p.hair((x + 1, 28), (x + 7, 28), trim[1])
    # Shattered stern rail posts & draping sea moss/kelp
    for x in (7, 15, 23, 35, 44): p.rect(x, 11, 2.2, 7, hull[1]); p.rect(x, 11, 1, 7, hull[0])
    p.rect(6, 10.5, 20, 2, hull[0]); p.rect(34, 12.5, 13, 2, hull[2])
    for x, l in ((10, 11), (20.5, 15), (39, 13), (45, 9)):
        p.rect(x, 18, 2.4, l, alg[1]); p.rect(x + .8, 19, 1, l - 2, alg[0]); p.rect(x, 18 + l - 2, 2, 2, alg[2])
    return cast_shadow(add_grain(p.done(), 31, 1.3), 54, 86, 44, 7)

# ---------------------------------------------------------------- kitbashed & high-detail props
def tea_awning(pack):
    """Striped tea-stall awning built directly from Jianghu market_stall."""
    ms = Image.open(pack / "props/town/market_stall.png").convert("RGBA")  # 64x64
    out = ms.copy(); px = out.load(); w, h = out.size
    # Paint crisp cream stripes onto alternating panels of the real Jianghu market canopy
    red_tones = {rgb("c8483a"), rgb("e07b5f"), rgb("8e2f2a")}
    for y in range(10, 32):
        for x in range(8, 56):
            c = px[x, y]
            if c[3] and c[:3] in red_tones and ((x // 7) % 2 == 1):
                px[x, y] = (rgb("e8dcc4") if c[:3] == rgb("e07b5f") else rgb("d2c4a8") if c[:3] == rgb("c8483a") else rgb("9d9079")) + (255,)
    return out

def broken_cart(pack):
    """Weathered broken farm cart derived directly from Jianghu hand_cart with detached wheel."""
    hc = Image.open(pack / "props/town/hand_cart.png").convert("RGBA")  # 64x48
    out = Image.new("RGBA", (72, 52), (0, 0, 0, 0))
    tilted = hc.rotate(12, resample=Image.NEAREST, expand=False)
    out.alpha_composite(tilted, (2, 2))
    # Detached second wheel resting on the dust beside it
    p = Pen(36, 26)
    wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    p.blob(29, 21, 5.2, 2.4, wood); p.blob(29, 21, 2.6, 1.1, (INK, INK, INK)); p.dot(29, 21, wood[0])
    out.alpha_composite(add_grain(p.done(), 33))
    return out

def grain_sacks_tall(pack):
    """Tall stacked pyramid of real Jianghu rice_sacks."""
    rs = Image.open(pack / "props/town/rice_sacks.png").convert("RGBA")  # 48x32
    out = Image.new("RGBA", (54, 48), (0, 0, 0, 0))
    out.alpha_composite(rs, (3, 16))
    top = rs.crop((6, 0, 42, 26))
    out.alpha_composite(top, (9, 3))
    return out

def fruit_basket_peaches(pack):
    """Real Jianghu woven baskets neatly brimming with 1px shaded pink-gold mountain peaches."""
    bk = Image.open(pack / "props/town/baskets.png").convert("RGBA")  # 48x32
    out = bk.copy(); px = out.load()
    hi, mid, sh, leaf, ink = rgb("fff0b8") + (255,), rgb("e07b5f") + (255,), rgb("c8483a") + (255,), rgb("80995f") + (255,), INK + (255,)
    for cx, cy in ((13, 18), (18, 17), (23, 15), (27, 16), (32, 19), (36, 18)):
        for dy in (-2, -1, 0, 1, 2):
            for dx in (-2, -1, 0, 1, 2):
                d2 = dx * dx + dy * dy
                if d2 > 5: continue
                if d2 >= 4: px[cx + dx, cy + dy] = ink
                elif dx <= 0 and dy <= 0: px[cx + dx, cy + dy] = hi
                elif dy >= 1: px[cx + dx, cy + dy] = sh
                else: px[cx + dx, cy + dy] = mid
        px[cx + 1, cy - 2] = leaf
    return out

def village_notice_board(peaks):
    """Timber village notice board built from Immortal Peaks talisman_board with Jianghu slate roof & notices."""
    tb = Image.open(peaks / "32x32/props/sect/talisman_board.png").convert("RGBA")  # 48x48
    out = Image.new("RGBA", (56, 60), (0, 0, 0, 0))
    out.alpha_composite(tb, (4, 10))
    p = Pen(28, 30)
    slate = [rgb(c) for c in ("8f9ca6", "5b5e68", "40424c")]
    # Curved slate shingle roof cap protecting the notices
    p.rect(2, 5, 24, 4, slate[1]); p.rect(3, 4, 22, 2, slate[0]); p.rect(2, 8.5, 24, 1, slate[2])
    for x in range(4, 25, 3): p.hair((x, 4), (x, 9), slate[2])
    out.alpha_composite(add_grain(p.done(), 37))
    return out

def frost_lantern_post(pack):
    """Jianghu stone_lantern dusted with mountain snow/frost on the roof eaves."""
    sl = Image.open(pack / "props/town/stone_lantern.png").convert("RGBA")  # 32x48
    out = sl.copy(); px = out.load(); w, h = out.size
    # Dust the top roof rows with crisp frost-white snow pixels
    for x in range(3, w - 3):
        for y in range(2, 22):
            if px[x, y][3] > 200 and px[x, y - 1][3] == 0:
                px[x, y] = rgb("e4e6e0") + (255,)
                if y + 1 < h and px[x, y + 1][3] > 200:
                    px[x, y + 1] = rgb("bcc5c8") + (255,)
                break
    return out

def incense_table(pack):
    """Crimson lacquered shrine offering table kitbashed from Jianghu writing_desk with bronze censer & peaches."""
    wd = swap(Image.open(pack / "props/sect_courtyard/writing_desk.png").convert("RGBA"), CRIMSON_TABLE_TAB)  # 48x32
    out = Image.new("RGBA", (48, 40), (0, 0, 0, 0))
    out.alpha_composite(wd, (0, 8))
    # Cleanly repaint the rectangular desk surface in deep crimson lacquer (covering ink/scrolls)
    _pix_rect(out, 9, 18, 30, 12, rgb("8e2f2a") + (255,))
    _pix_rect(out, 10, 19, 28, 9, rgb("c8483a") + (255,))
    _pix_rect(out, 10, 18, 28, 1, rgb("e07b5f") + (255,))
    # Bronze tripod censer & 3 glowing joss sticks centered on the altar table
    _pix_rect(out, 20, 16, 8, 6, rgb("d8a84a") + (255,)); _pix_rect(out, 21, 15, 6, 2, rgb("f0cf7c") + (255,))
    _pix_rect(out, 20, 22, 8, 1, INK + (255,)); _pix_rect(out, 19, 16, 1, 6, INK + (255,)); _pix_rect(out, 28, 16, 1, 6, INK + (255,))
    for sx in (22, 24, 26):
        _pix_rect(out, sx, 9, 1, 6, rgb("e8dcc4") + (255,)); _pix_rect(out, sx, 8, 1, 1, rgb("f5a95b") + (255,))
    # Flanking peach offering dish & white-jade offering bowl
    _pix_rect(out, 11, 21, 6, 3, rgb("bcc5c8") + (255,)); _pix_rect(out, 12, 19, 4, 2, rgb("e07b5f") + (255,)); _pix_rect(out, 13, 18, 2, 1, rgb("fff0b8") + (255,))
    _pix_rect(out, 31, 21, 6, 3, rgb("bcc5c8") + (255,)); _pix_rect(out, 32, 19, 4, 2, rgb("e4e6e0") + (255,))
    return out

def stone_millstone():
    p = Pen(24, 20); st = [rgb(c) for c in ("bcc5c8", "8f9ca6", "5b5e68")]
    p.blob(12, 13, 9, 5, st); p.blob(12, 9, 7.5, 4, st); p.dot(12, 9, INK)
    for ang in range(0, 360, 45):
        a = math.radians(ang); p.hair((12 + math.cos(a) * 2, 9 + math.sin(a) * 1.2), (12 + math.cos(a) * 6.5, 9 + math.sin(a) * 3.2), st[2])
    p.line((18, 9), (23, 6), rgb("9a7352"), 1.5)
    return cast_shadow(add_grain(p.done(), 41, 1.1), 24, 34, 19, 6)

def firewood_pile():
    p = Pen(26, 18); bark = rgb("6e5039"); end = rgb("d2c4a8")
    for x, y in ((5, 13), (9, 13), (13, 13), (7, 10), (11, 10), (9, 7)):
        p.blob(x, y, 2.5, 2.0, (end, rgb("a8772f"), bark)); p.dot(x, y, rgb("6e5039"))
    p.rect(18, 10, 6, 6, bark); p.rect(18, 10, 6, 2, end)
    p.line((21, 9), (24, 4), rgb("9a7352"), 1.2); p.rect(19, 8, 3, 2, rgb("bcc5c8"))
    return cast_shadow(add_grain(p.done(), 43), 26, 31, 21, 5)

def stone_milepost():
    p = Pen(14, 22); st = [rgb(c) for c in ("bcc5c8", "8f9ca6", "5b5e68")]
    p.rect(4, 5, 6, 15, st[1]); p.rect(4, 5, 6, 2, st[0]); p.rect(3, 18, 8, 3, st[2])
    for y in (9, 12, 15): p.dot(7, y, st[2])
    p.blob(4, 17, 2.2, 1.5, (rgb("80995f"), rgb("557046"), rgb("46603f")))
    return cast_shadow(add_grain(p.done(), 45, 1.1), 14, 40, 10, 4)

def campfire_lit():
    p = Pen(24, 24); st = [rgb(c) for c in ("8f9ca6", "5b5e68", "40424c")]
    for ang in range(0, 360, 45):
        a = math.radians(ang); p.blob(12 + math.cos(a) * 6.5, 17.5 + math.sin(a) * 3.0, 2.0, 1.5, st)
    p.line((7.5, 18), (16.5, 15.5), rgb("6e5039"), 1.6); p.line((7.5, 15.5), (16.5, 18), rgb("40424c"), 1.6)
    # Sculpted licking tongues of fire instead of a round ball
    p.line((9.5, 17), (8.5, 13.5), rgb("c8483a"), 1.5); p.line((14.5, 17), (15.5, 13.5), rgb("c8483a"), 1.5)
    p.line((11, 17), (10.5, 11.5), rgb("e07b5f"), 1.6); p.line((13, 17), (13.5, 12), rgb("e07b5f"), 1.6)
    p.line((12, 16.5), (12, 10.5), rgb("f5a95b"), 1.8); p.dot(12, 14.5, rgb("fff0b8"))
    # Tripod poles & black iron kettle suspended over the flames
    p.hair((5, 20), (12, 4), rgb("40424c")); p.hair((19, 20), (12, 4), rgb("40424c")); p.hair((12, 4), (12, 9), rgb("5b5e68"))
    p.blob(12, 11.2, 3.0, 2.2, R["iron"]); p.dot(11, 10.2, rgb("bcc5c8"))
    return cast_shadow(add_grain(p.done(), 47), 24, 38, 18, 6)

def wooden_barricade():
    p = Pen(34, 22); wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    p.rect(3, 12, 28, 3, wood[1]); p.rect(3, 12, 28, 1, wood[0])
    for x in (6, 12, 18, 24, 29):
        p.line((x - 2, 19), (x + 2, 4), wood[1], 2.2); p.dot(x + 2, 4, rgb("d2c4a8"))
    return cast_shadow(add_grain(p.done(), 49, 1.2), 34, 38, 28, 5)

def quarry_cut_blocks():
    p = Pen(28, 22); st = [rgb(c) for c in ("bcc5c8", "8f9ca6", "5b5e68")]
    p.rect(3, 12, 12, 8, st[1]); p.rect(3, 12, 12, 2, st[0]); p.rect(3, 18, 12, 2, st[2])
    p.rect(14, 14, 11, 6, st[1]); p.rect(14, 14, 11, 2, st[0])
    p.rect(8, 6, 11, 7, st[0]); p.rect(8, 11, 11, 2, st[1])
    p.line((11, 5), (16, 3), rgb("6e5039"), 1); p.rect(15, 2, 3, 2, R["iron"][1])
    return cast_shadow(add_grain(p.done(), 51, 1.3), 28, 39, 23, 5)

def dry_fence(horiz=True):
    wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    if horiz:
        p = Pen(32, 16)
        for x in (4, 15, 26): p.rect(x, 4, 2.5, 11, wood[1]); p.rect(x, 4, 2.5, 1, wood[0])
        p.rect(2, 7, 28, 2, wood[0]); p.rect(2, 11, 28, 2, wood[1])
        return cast_shadow(add_grain(p.done(), 53, 1.2), 32, 29, 28, 3)
    p = Pen(12, 32)
    p.rect(5, 3, 2.5, 27, wood[1]); p.rect(5, 3, 1, 27, wood[0])
    for y in (5, 15, 25): p.rect(4, y, 4.5, 2.5, wood[2]); p.rect(4, y, 4.5, 1, wood[0])
    return cast_shadow(add_grain(p.done(), 54, 1.2), 12, 60, 8, 4)

def trough_empty():
    p = Pen(26, 16); wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    p.rect(3, 6, 20, 8, wood[1]); p.rect(5, 7, 16, 3, wood[2]); p.rect(3, 6, 20, 1.5, wood[0])
    p.rect(5, 13, 2, 2, wood[2]); p.rect(19, 13, 2, 2, wood[2])
    return cast_shadow(add_grain(p.done(), 55, 1.2), 26, 28, 21, 4)

def straw_bale():
    p = Pen(20, 16)
    p.blob(10, 10, 7.5, 4.5, (rgb("f0cf7c"), rgb("d8a84a"), rgb("a8772f")))
    p.hair((7, 6), (7, 14), rgb("6e5039")); p.hair((13, 6), (13, 14), rgb("6e5039"))
    return cast_shadow(add_grain(p.done(), 57, 1.3), 20, 26, 15, 4)

def bandit_brazier():
    p = Pen(18, 24)
    p.line((5, 22), (8.5, 13), R["iron"][2], 1.5); p.line((13, 22), (9.5, 13), R["iron"][2], 1.5); p.line((9, 22), (9, 14), R["iron"][1], 1.2)
    p.blob(9, 13.5, 5.8, 2.8, R["iron"]); p.rect(4, 12, 10, 1.8, R["iron"][0])
    # Sculpted organic flame crown (no boxy vertical sticks)
    p.blob(9, 11.5, 4.4, 1.6, (rgb("f5a95b"), rgb("c8483a"), rgb("8e2f2a")))
    p.blob(7.5, 9.8, 2.0, 2.2, (rgb("f5a95b"), rgb("e07b5f"), rgb("c8483a")))
    p.blob(10.6, 10.0, 1.9, 2.0, (rgb("f5a95b"), rgb("e07b5f"), rgb("c8483a")))
    p.blob(9, 8.2, 2.2, 2.8, (rgb("fff0b8"), rgb("f5a95b"), rgb("e07b5f")))
    p.dot(9.4, 5.2, rgb("f5a95b")); p.dot(7.5, 6.8, rgb("e07b5f"))
    return cast_shadow(add_grain(p.done(), 59), 18, 44, 12, 4)

def stone_tomb_stele():
    p = Pen(18, 28); st = [rgb(c) for c in ("e4e6e0", "bcc5c8", "5b5e68")]
    p.rect(5, 6, 8, 18, st[1]); p.blob(9, 6, 4, 2.5, st); p.rect(3, 22, 12, 4, st[2])
    p.rect(8, 10, 3, 6, rgb("f0cf7c")); p.dot(9.5, 12, R["red"][1]); p.dot(9.5, 14, R["red"][1])
    return cast_shadow(add_grain(p.done(), 61, 1.2), 18, 51, 14, 4)

def frozen_stump():
    p = Pen(20, 16)
    p.rect(5, 8, 10, 6, rgb("6e5039")); p.blob(10, 8, 5, 2.5, (rgb("e4e6e0"), rgb("bcc5c8"), rgb("8f9ca6")))
    p.dot(7, 11, rgb("e4e6e0")); p.dot(13, 11, rgb("e4e6e0"))
    return cast_shadow(add_grain(p.done(), 63, 1.2), 20, 27, 14, 4)

def tattered_prayer_flags():
    p = Pen(40, 28); wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    p.rect(3, 3, 2.5, 23, wood[1]); p.rect(3.5, 3, 1, 23, wood[0]); p.rect(34.5, 3, 2.5, 23, wood[1]); p.rect(35, 3, 1, 23, wood[0])
    # Draped sagging cord with fuller wind-swept prayer pennants
    pts = [(5, 5), (12, 7.5), (20, 8.8), (28, 7.5), (35, 5)]
    for a, b in zip(pts, pts[1:]): p.hair(a, b, rgb("d2c4a8"))
    cols = [rgb("e4e6e0"), rgb("f0cf7c"), rgb("8aaeb3"), R["red"][1], rgb("e4e6e0")]
    for i, c in enumerate(cols):
        x = 8 + i * 5.2; sag = math.sin((i + .5) / 5 * math.pi) * 3.4
        p.rect(x, 6 + sag, 4.0, 6.2 if i % 2 == 0 else 5.2, c)
        p.dot(x + 2, 8 + sag, rgb("40424c"))
    return cast_shadow(add_grain(p.done(), 65), 40, 52, 34, 4)

def giant_anemone(col_key):
    p = Pen(22, 20); col = R[col_key]
    p.blob(11, 14.5, 7.2, 3.8, (col[1], col[2], R["navy"][2]))
    fronds = [(-6.5, 9.5), (-5.0, 6.8), (-2.8, 5.2), (-0.4, 4.6), (2.2, 5.4), (4.6, 7.0), (6.6, 9.6), (-3.8, 8.5), (3.4, 8.6)]
    for dx, ty in fronds:
        p.line((11 + dx * 0.35, 13.5), (11 + dx, ty), col[0], 1.5)
        p.dot(11 + dx, ty, R["glow"][0] if col_key == "pink" else rgb("fff0b8"))
    return add_grain(p.done(), 67)

def ship_cannon():
    p = Pen(28, 20); wood = [rgb(c) for c in ("6e5039", "523c2c", "3a3440")]
    br = [rgb(c) for c in ("90c6aa", "5fa58c", "40424c")]
    p.rect(6, 11, 14, 6, wood[1]); p.blob(9, 16, 2.5, 2.5, wood); p.blob(17, 16, 2.5, 2.5, wood)
    p.line((7, 10), (24, 6), br[1], 4); p.line((8, 9), (23, 5.5), br[0], 1.2)
    p.blob(6, 10.5, 2.2, 2.2, br); p.dot(24, 6.5, INK)
    return cast_shadow(add_grain(p.done(), 69, 1.2), 28, 35, 22, 5)

def ship_wheel():
    p = Pen(22, 22); wood = [rgb(c) for c in ("9a7352", "6e5039", "40424c")]
    for ang in range(0, 360, 45):
        a = math.radians(ang); p.line((11, 12), (11 + math.cos(a) * 8, 12 + math.sin(a) * 7), wood[0], 1.2)
    p.blob(11, 12, 6, 5.5, wood); p.blob(11, 12, 3.5, 3, (R["navy"][1], R["navy"][1], R["navy"][1]))
    p.blob(11, 12, 1.8, 1.6, R["gold"])
    return cast_shadow(add_grain(p.done(), 71), 22, 37, 15, 4)

def oyster_bed():
    p = Pen(24, 18); sh = (rgb("e4e6e0"), rgb("8aaeb3"), rgb("456b78"))
    p.blob(7, 12, 4.5, 3, sh); p.blob(17, 13, 4.5, 3, sh)
    p.blob(12, 10, 5.5, 3.5, sh); p.blob(12, 9.5, 3.8, 2, R["pink"])
    p.blob(12, 9.5, 1.8, 1.8, (rgb("ffffff"), rgb("e4e6e0"), rgb("bcc5c8")))
    return add_grain(p.done(), 73)

def sea_mine_chain():
    p = Pen(18, 28)
    # Rusted stone anchor weight & curving alternating iron chain links
    p.rect(4.5, 22, 9, 4, R["iron"][2]); p.rect(5.5, 21, 7, 2, R["iron"][1])
    for i, y in enumerate((20.5, 18.2, 16.0, 14.0)):
        cx = 9 + (0.6 if i % 2 else -0.6)
        p.blob(cx, y, 1.5, 1.6, R["iron"]); p.dot(cx, y, INK)
    # Barnacled dark-iron spiked orb
    p.blob(9, 8.8, 5.4, 5.4, R["iron"])
    for ang in range(15, 360, 45):
        a = math.radians(ang); p.line((9 + math.cos(a) * 4.5, 8.8 + math.sin(a) * 4.5), (9 + math.cos(a) * 6.8, 8.8 + math.sin(a) * 6.8), R["iron"][0], 1.2)
    p.dot(7.5, 7.2, R["glow"][0])
    return cast_shadow(add_grain(p.done(), 75, 1.2), 18, 51, 12, 4)

def palace_gong_stand():
    p = Pen(28, 32)
    # Jade plinth & carved upturned crimson-gold Dragon Palace gong frame
    p.rect(3, 27, 22, 3.5, R["jade"][1]); p.rect(4, 26.5, 20, 1.5, R["jade"][0])
    p.rect(5.5, 6, 2.2, 21, R["red"][1]); p.rect(20.3, 6, 2.2, 21, R["red"][1])
    p.rect(3, 5, 22, 3, R["red"][0]); p.line((1.5, 3.8), (5, 5.5), R["gold"][0], 2.0); p.line((26.5, 3.8), (23, 5.5), R["gold"][0], 2.0)
    p.hair((10, 8), (10, 12), R["gold"][1]); p.hair((18, 8), (18, 12), R["gold"][1])
    p.blob(14, 17, 6.5, 6.5, R["gold"]); p.blob(14, 17, 2.6, 2.6, (rgb("fff0b8"), R["gold"][0], R["gold"][1]))
    return cast_shadow(add_grain(p.done(), 77), 28, 59, 22, 5)

def imperial_screen():
    p = Pen(38, 28)
    # Ornate folding Dragon Palace gilded lacquer screen with carved jade wave panels & feet
    for i, x in enumerate((3, 14, 25)):
        y0 = 3.5 if i == 1 else 5.5
        p.rect(x, y0, 10, 20.5, R["gold"][1]); p.rect(x + .5, y0, 9, 1.5, R["gold"][0])
        p.rect(x + 1.2, y0 + 1.5, 7.6, 17.5, R["jade"][2])
        p.blob(x + 5, y0 + 13, 3.2, 2.4, R["jade"]); p.blob(x + 5, y0 + 6.5, 1.8, 1.2, (rgb("fff0b8"), R["gold"][0], R["gold"][1]))
        p.hair((x + 2, y0 + 15.5), (x + 8, y0 + 15.5), R["glow"][0]); p.hair((x + 2.5, y0 + 17.2), (x + 7.5, y0 + 17.2), R["jade"][0])
        p.rect(x + 1, y0 + 20, 2, 2, R["red"][1]); p.rect(x + 7, y0 + 20, 2, 2, R["red"][1])
    return cast_shadow(add_grain(p.done(), 79), 38, 52, 32, 4)

def build(pack, peaks, out):
    """Install all extra buildings and props into out/buildings and out/props."""
    pk = lambda rel: Image.open(peaks / "32x32" / rel).convert("RGBA")
    jh = lambda rel: Image.open(pack / rel).convert("RGBA")
    buildings = {
        "mountain_pavilion": swap(pk("buildings/meditation_pavilion.png"), RUSTIC_TAB),
        "ferry_moon_gate": ferry_moon_gate(pack, peaks),
        "river_granary": swap(pk("buildings/alchemy_pavilion.png"), RUSTIC_TAB),
        "stone_watchtower": stone_watchtower(pack),
        "monkey_treehouse": monkey_treehouse(pack, peaks),
        "dry_farmhouse": swap(pk("buildings/hermit_hut.png"), DROUGHT_TAB),
        "bandit_tent": bandit_tent(),
        "quarry_crane": quarry_crane(pack),
        "dry_windmill_well": dry_windmill_well(pack),
        "pass_moon_gate": pass_moon_gate(pack, peaks),
        "bone_pavilion": swap(pk("buildings/sword_pavilion.png"), BONE_TAB),
        "temple_bell_pavilion": pk("buildings/meditation_pavilion.png"),
        "lantern_gatehouse": swap(pk("buildings/sect_gate.png"), WALL_SLATE_TAB),
        "palace_moon_gate": swap(open_moon_gate(pk("buildings/moon_gate.png")), PALACE_PEAK_TAB),
        "palace_immortal_hall": swap(pk("buildings/immortal_hall.png"), PALACE_PEAK_TAB),
        "palace_sword_pavilion": swap(pk("buildings/sword_pavilion.png"), PALACE_PEAK_TAB),
        "palace_sect_gate": swap(pk("buildings/sect_gate.png"), PALACE_PEAK_TAB),
        "coral_gazebo": swap(pk("buildings/meditation_pavilion.png"), CORAL_GAZEBO_TAB),
        "sunken_cabin": sunken_cabin(pack),
    }
    props = {
        "peach_tree_fruiting": pk("props/peak/peach_tree.png"),
        "immortal_peach_tree": pk("props/peak/immortal_peach_tree.png"),
        "shrub_azalea": pk("props/peak/shrub_azalea.png"),
        "herb_lingzhi": pk("props/peak/herb_lingzhi.png"),
        "lotus_cluster_a": pk("props/sect/lotus_cluster_a.png"),
        "lotus_cluster_b": pk("props/sect/lotus_cluster_b.png"),
        "arch_footbridge": pk("props/sect/arch_footbridge.png"),
        "zigzag_bridge": pk("props/sect/zigzag_bridge.png"),
        "tea_awning": tea_awning(pack),
        "fish_drying_rack": swap(jh("props/town/drying_rack.png"), FISH_RACK_TAB),
        "stone_millstone": stone_millstone(),
        "firewood_pile": firewood_pile(),
        "village_notice_board": village_notice_board(peaks),
        "fruit_basket_peaches": fruit_basket_peaches(pack),
        "stone_milepost": stone_milepost(),
        "campfire_lit": campfire_lit(),
        "wooden_barricade": wooden_barricade(),
        "broken_cart": broken_cart(pack),
        "quarry_cut_blocks": quarry_cut_blocks(),
        "grain_sacks_tall": grain_sacks_tall(pack),
        "dry_fence_h": dry_fence(True),
        "dry_fence_v": dry_fence(False),
        "trough_empty": trough_empty(),
        "straw_bale": straw_bale(),
        "bandit_brazier": bandit_brazier(),
        "clay_urn": pk("props/sect/urn.png"),
        "clay_urn_broken": pk("props/sect/urn_broken.png"),
        "herb_snow_lotus": pk("props/peak/herb_snow_lotus.png"),
        "stone_tomb_stele": stone_tomb_stele(),
        "talisman_board": pk("props/sect/talisman_board.png"),
        "sword_test_stone": pk("props/sect/sword_test_stone.png"),
        "plum_blossom_poles": pk("props/sect/plum_blossom_poles.png"),
        "incense_table": incense_table(pack),
        "frost_lantern_post": frost_lantern_post(pack),
        "frozen_stump": frozen_stump(),
        "tattered_prayer_flags": tattered_prayer_flags(),
        "guqin_table": pk("props/sect/guqin_table.png"),
        "penjing_large": pk("props/sect/penjing_large.png"),
        "dragon_pillar": swap(pk("props/sect/dragon_pillar.png"), PALACE_PEAK_TAB),
        "crane_statue_l": swap(pk("props/sect/crane_statue_left.png"), CRANE_JADE_TAB),
        "crane_statue_r": swap(pk("props/sect/crane_statue_right.png"), CRANE_JADE_TAB),
        "palace_balustrade_h": swap(pk("props/sect/balustrade_h.png"), JADE_STATUE_TAB),
        "palace_balustrade_v": swap(pk("props/sect/balustrade_v.png"), JADE_STATUE_TAB),
        "jade_lamp_post": pk("props/sect/jade_lamp_post.png"),
        "jade_lamp_short": pk("props/sect/jade_lamp_short.png"),
        "spirit_spring_basin": pk("props/peak/spirit_spring_basin.png"),
        "sea_crystal_large": swap(pk("props/sect/spirit_crystals_large.png"), ABYSS_CRYSTAL_TAB),
        "sea_crystal_small": swap(pk("props/sect/spirit_crystals_small.png"), ABYSS_CRYSTAL_TAB),
        "giant_anemone_pink": giant_anemone("pink"),
        "giant_anemone_gold": giant_anemone("gold"),
        "ship_cannon": ship_cannon(),
        "ship_wheel": ship_wheel(),
        "sunken_bell": swap(jh("props/sect_courtyard/bell_frame.png"), VERDIGRIS_TAB),
        "oyster_bed": oyster_bed(),
        "sea_mine_chain": sea_mine_chain(),
        "palace_gong_stand": palace_gong_stand(),
        "imperial_screen": imperial_screen(),
        "alchemy_furnace": pk("props/sect/pill_furnace.png"),
        "medicine_shelf": pk("props/sect/medicine_shelf.png"),
        "alchemy_table": pk("props/sect/alchemy_table.png"),
        "pill_jars": pk("props/sect/pill_jars.png"),
        "herb_drying_rack": pk("props/sect/herb_drying_rack.png"),
    }
    (out / "buildings").mkdir(parents=True, exist_ok=True)
    (out / "props").mkdir(parents=True, exist_ok=True)
    for n, im in buildings.items(): im.save(out / "buildings" / f"{n}.png")
    for n, im in props.items(): im.save(out / "props" / f"{n}.png")
    return len(buildings), len(props)

if __name__ == "__main__":
    if len(sys.argv) != 3: sys.exit(__doc__)
    root = pathlib.Path(__file__).resolve().parent.parent / "assets"
    nb, np_ = build(pathlib.Path(sys.argv[1]) / "PNG/32x32", pathlib.Path(sys.argv[2]) / "PNG", root)
    print(f"extra_art: installed {nb} buildings and {np_} props into {root}")
