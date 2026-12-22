"""Art for the sea: creatures, reef, wrecks and seabed tiles. Used by make_sprites.py.

Neither pack has anything that lives under water. What is here is either drawn from the packs' shared palette
or recoloured from the Immortal Peaks pack (the admiral, the branching corals, the reef rocks).
"""
import json, math, random
from pathlib import Path
from PIL import Image, ImageDraw

def rgb(h): return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))
def ramp(src, dst): return {rgb(a): rgb(b) for a, b in zip(src.split(), dst.split())}
INK = rgb("24202a")
DIRS = ["south", "south-east", "east", "north-east", "north", "north-west", "west", "south-west"]
def facing(d): a = d * math.pi / 4; return math.sin(a), math.cos(a)      # x right, y towards the viewer

R = {k: [rgb(c) for c in v.split()] for k, v in dict(                    # light, middle, dark
    red="e07b5f c8483a 8e2f2a", white="e4e6e0 bcc5c8 8f9ca6", gold="f0cf7c d8a84a a8772f", jade="90c6aa 5fa58c 3f7a68",
    blue="8aaeb3 6f97a0 456b78", navy="5d668a 414968 2d3149", cream="e8dcc4 d2c4a8 9d9079", wood="9a7352 6e5039 3a3440",
    pink="f4d4d6 e3a3b0 b96c84", grey="9d9079 6b5f52 3a3440", iron="8f9ca6 5b5e68 40424c", green="9bb07a 68834e 46603f",
    kelp="5fa58c 3f7a68 456b78", glow="dcfff2 7fe3cc 5fa58c", flesh="f0c9a2 d29f79 a5705a").items()}

def outline(im, colour=INK):
    """A one pixel dark line around everything, as in the packs."""
    px, out = im.load(), im.copy()
    o = out.load()
    for y in range(im.height):
        for x in range(im.width):
            if px[x, y][3]: continue
            if any(0 <= x + a < im.width and 0 <= y + b < im.height and px[x + a, y + b][3] for a, b in ((1, 0), (-1, 0), (0, 1), (0, -1))): o[x, y] = colour + (255,)
    return out
def swap(im, table):
    im = im.convert("RGBA"); px = im.load()
    for y in range(im.height):
        for x in range(im.width):
            p = px[x, y]
            if p[3] and p[:3] in table: px[x, y] = table[p[:3]] + (p[3],)
    return im

# Every shade in use, light to dark within a material. The kit steps along these to add detail without leaving the palette.
CHAINS = [[rgb(c) for c in v.split()] for v in ("e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c 3a3440", "e8dcc4 d2c4a8 b8aa8f 9d9079 837665 6b5f52 3a3440", "fff0b8 f0cf7c d8a84a a8772f 6e5039",
          "e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 456b78", "a9c4c6 8aaeb3 6f97a0 58818c 456b78 414968", "5d668a 414968 2d3149 24283c", "9a7352 6e5039 3a3440",
          "9bb07a 80995f 68834e 557046 46603f", "f0c9a2 d29f79 a5705a", "f4d4d6 e3a3b0 b96c84", "dcfff2 7fe3cc 5fa58c")]
PLACE = {}
for n_, ch_ in enumerate(CHAINS):
    for i_, c_ in enumerate(ch_): PLACE.setdefault(c_, (n_, i_))
PALETTE = sorted({c for ch in CHAINS for c in ch})
def tone(c, step):
    """The same material, a step lighter (-1) or darker (+1)."""
    if c not in PLACE: return c
    n, i = PLACE[c]; return CHAINS[n][max(0, min(len(CHAINS[n]) - 1, i + step))]
def between(a, b):
    """The palette colour closest to halfway between two others, or the first one if nothing is close."""
    m = [(p + q) / 2 for p, q in zip(a, b)]; d = lambda c: sum((p - q) ** 2 for p, q in zip(c, m))
    best = min(PALETTE, key=d); return best if d(best) < 600 else a
def speck(x, y, k=0):
    h = (x * 374761393 + y * 668265263 + k * 1442695041) & 0xffffffff; h = ((h ^ (h >> 13)) * 1274126177) & 0xffffffff
    return ((h ^ (h >> 16)) & 0xffff) / 65535

FINE = 2                                                 # picture pixels per unit: drawings are laid out on a 16-unit tile and drawn at 32 pixels
def half(a, b): return [k / FINE for k in range(round(a * FINE), round(b * FINE))]      # every pixel between two positions
class Pen:
    """Draws in units of a sixteenth of a tile, at twice that resolution."""
    def __init__(s, w, h): s.im = Image.new("RGBA", (round(w * FINE), round(h * FINE))); s.px = s.im.load(); s.w, s.h = s.im.size
    def raw(s, x, y, c):                                 # one picture pixel
        if 0 <= x < s.w and 0 <= y < s.h: s.px[x, y] = tuple(c[:3]) + (255,)
    def fine(s, x, y, c): s.raw(round(x * FINE), round(y * FINE), c)
    def dot(s, x, y, c):
        x, y = round(x * FINE), round(y * FINE)
        for i in range(FINE):
            for j in range(FINE): s.raw(x + i, y + j, c)
    def blob(s, cx, cy, rx, ry, col, edge=False):
        """A shaded ellipse, lit from the top left, in five tones with a broken edge between them."""
        five = (col[0], between(col[0], col[1]), col[1], between(col[1], col[2]), col[2])
        cx, cy, rx, ry = cx * FINE + .5, cy * FINE + .5, rx * FINE + .5, ry * FINE + .5
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                u, v = (x - cx) / max(rx, .5), (y - cy) / max(ry, .5); q = u * u + v * v
                if q > 1.02: continue
                k = u * .5 + v * .85 + (((x + y) % 2) - .5) * .1
                s.raw(x, y, INK if edge and q > .82 and v > .1 else five[0 if k < -.55 else 1 if k < -.3 else 2 if k < .28 else 3 if k < .55 else 4])
    def line(s, a, b, col, width=1):
        n = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * FINE * 2))
        for i in range(n + 1):
            x, y = round((a[0] + (b[0] - a[0]) * i / n) * FINE), round((a[1] + (b[1] - a[1]) * i / n) * FINE)
            for k in range(round(width * FINE)):
                for j in range(FINE): s.raw(x + k, y + j, col)
    def hair(s, a, b, col):                              # a line one picture pixel wide
        n = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * FINE * 2))
        for i in range(n + 1): s.fine(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n, col)
    def rect(s, x, y, w, h, col):
        x, y = round(x * FINE), round(y * FINE)
        for j in range(round(h * FINE)):
            for i in range(round(w * FINE)): s.raw(x + i, y + j, col)
    # -- building materials
    def roof(s, x, y, w, h, across=False):
        """Rows of half-round tiles. The rows run down the roof, or across it when the roof falls to the side."""
        x, y, w, h = (round(v * FINE) for v in (x, y, w, h))
        for j in range(h):
            for i in range(w):
                a, b = (j, i) if across else (i, j)
                col, row = a // 8, (b + (a // 8 % 2) * 3) // 7; r, q = a % 8, (b + (a // 8 % 2) * 3) % 7
                c = R["navy"][2] if r == 7 else R["jade"][0] if r == 1 and q > 1 else R["jade"][1] if r in (0, 1, 2, 3) else R["jade"][2]
                if q == 0 and r != 7: c = rgb("456b78")              # the lip of each tile
                elif speck(col, row, 3) < .16 and r in (2, 3, 4): c = tone(c, 1)      # a few weathered ones
                s.raw(x + i, y + j, c)
    def plaster(s, x, y, w, h):
        """White wall, stained towards the ground."""
        x, y, w, h = (round(v * FINE) for v in (x, y, w, h)); a, b, c = R["white"][0], rgb("bcd0c8"), R["white"][1]
        for j in range(h):
            for i in range(w):
                low = max(0, (j - h * .55) / (h * .45)); n = speck((x + i) // 2, (y + j) // 2, 5)
                s.raw(x + i, y + j, c if n < .10 * low + .012 else b if n < .30 * low + .05 or j < 2 else a)
    def stone(s, x, y, w, h, col=None):
        """A course of cut blocks."""
        col = col or (R["white"][1], R["blue"][0], R["blue"][1]); x, y, w, h = (round(v * FINE) for v in (x, y, w, h))
        for j in range(h):
            for i in range(w):
                row = j // 5; seam = (i + row * 7) % 15 == 14 or j % 5 == 4
                s.raw(x + i, y + j, col[2] if seam else col[1] if speck((i + row * 7) // 15, row, 7) < .35 else col[0])
    def lattice(s, x, y, w, h, light=None):
        """A window: dark frame, lit paper, a fine wooden grid."""
        s.rect(x, y, w, h, R["navy"][2]); x, y, w, h = (round(v * FINE) for v in (x, y, w, h))
        for j in range(2, h - 2):
            for i in range(2, w - 2):
                bar = (i - 2) % 4 == 3 or (j - 2) % 4 == 3
                s.raw(x + i, y + j, R["blue"][2] if bar else (light or R["jade"][0]) if i + j < (w + h) * .55 else tone(light or R["jade"][0], 1))
    def door(s, x, y, w, h):
        """One leaf: boards, two bands, a ring."""
        s.rect(x, y, w, h, R["jade"][2]); X, Y, W, H = (round(v * FINE) for v in (x, y, w, h))
        for j in range(H):
            for i in range(W):
                if i % 4 == 3: s.raw(X + i, Y + j, rgb("456b78"))
                elif i % 4 == 0: s.raw(X + i, Y + j, R["jade"][1])
        for j in (3, H - 5): 
            for i in range(W): s.raw(X + i, Y + j, R["gold"][2] if i % 3 else R["gold"][0])
    def finish(s, grain=.05):
        """Lights the top edge and darkens the bottom edge of every flat part, and roughens large ones."""
        src = s.im.copy(); q = src.load()
        same = lambda a, b: b[3] and (a[:3] == b[:3] or a[:3] in PLACE and b[:3] in PLACE and PLACE[a[:3]][0] == PLACE[b[:3]][0])
        for y in range(s.h):
            for x in range(s.w):
                p = q[x, y]
                if not p[3] or p[:3] == INK or p[:3] not in PLACE: continue
                up = y == 0 or same(p, q[x, y - 1]); down = y == s.h - 1 or same(p, q[x, y + 1]); step = 0
                if down and not up: step = -1
                elif up and not down: step = 1
                elif up and down and speck(x // 2, y, 9) < grain: step = 1 if speck(x // 2, y, 11) < .6 else -1
                if step: s.px[x, y] = tone(p[:3], step) + (255,)
    def done(s, line=True, grain=.05): s.finish(grain); return outline(s.im) if line else s.im

# ---------------------------------------------------------------- creatures: small bodies built from shaded balls
def crab_frame(cell, foot, d, anim, k, n, shell, big=1.0, hat=False):
    """A uniformed Dragon Palace crab soldier (蟹将): lamellar breastplate, helm/official cap, shield-claw & halberd."""
    p = Pen(cell, cell); fx, fy = facing(d); rx, ry = fy, -fx                # r: towards its own right hand
    fall = min(1, k / 5) if anim == "death" else 0
    hurt = [2, 3, 2, 1, 0][min(k, 4)] if anim == "hurt" else 0
    bob = {"idle": [0, 0, 1, 1][k % 4], "walk": [0, 1, 0, 0, 1, 0][k % 6]}.get(anim, 0)
    back = strike = 0
    if anim == "attack": back = [0, 2, 3, 4][k] if k < 4 else 0; strike = {4: 7, 5: 8, 6: 6, 7: 3}.get(k, 0)
    lift = 5 * big * (1 - fall * .6) + bob
    def at(f, r, z): return foot[0] + (fx * f + rx * r) - fx * hurt, foot[1] - 1 + (fy * f + ry * r) * .62 - z - fy * hurt
    parts = []
    for side in (-1, 1):                                                     # legs with dark armored greaves
        for i, a in enumerate((-4, -1, 2)):
            step = math.sin((k / 6 + i / 3 + (side > 0) * .5) * 2 * math.pi) * 1.8 if anim == "walk" else 0
            hip, knee, toe = at(a * .7, side * 4 * big, lift - 1), at(a + step * .5, side * 7.5 * big, lift + 1 + fall * 4), at(a * 1.3 + step, side * 8.5 * big, 0 + fall * 6)
            def leg(hip=hip, knee=knee, toe=toe): p.line(hip, knee, shell[2]); p.line(knee, toe, R["iron"][2])
            parts.append((toe[1] - 20, leg))
    def body():
        x, y = at(0, 0, lift + 1); p.blob(x, y, 6.4 * big, 4.6 * big, shell)
        # Uniformed lamellar armor plate / mandarin robe over carapace
        coat = R["navy"] if hat else R["jade"]
        p.blob(x, y + .6 * big, 5.2 * big, 3.3 * big, coat)
        p.line((x - 4.2 * big, y + 1.2 * big), (x + 4.2 * big, y + 1.2 * big), R["gold"][1], 1)
        if not hat:
            # Crimson soldier sash & gold lamellar studs
            p.line((x - 3.8 * big, y + 2.2 * big), (x + 3.8 * big, y + 2.2 * big), R["red"][1], 1)
            for dx in (-2, 0, 2): p.dot(x + dx * big, y - .2 * big, R["gold"][0])
        else:
            # Gold mandarin rank square (补子) on the front of the official surcoat
            p.rect(round(x - 1.5 * big), round(y - .8 * big), max(2, round(3 * big)), max(2, round(2.5 * big)), R["gold"][0])
            p.dot(x, y, R["red"][1])
        if fall < .5:
            if fy > -.5:                                                     # chin & mouth
                mx, my = at(5 * big, 0, lift - 1.5); p.line((mx - 1.4, my), (mx + 1.4, my), R["cream"][0])
            for s in (-1, 1):
                ex, ey = at(3 * big, s * 2.6, lift + 7 * big); p.line((ex, ey + 3), (ex, ey), INK); p.rect(round(ex) - 1, round(ey) - 1, 2, 2, (255, 240, 184)); p.dot(ex + (fx > .3) - 1 * (fx <= .3) * (s < 0), ey, INK)
            hx, hy = at(-.5, 0, lift + 5.6 * big)
            if hat:
                # Mandarin winged court cap (乌纱帽)
                p.rect(round(hx) - 3, round(hy) - 2, 7, 3, R["navy"][2]); p.rect(round(hx) - 2, round(hy) - 5, 5, 3, R["navy"][1])
                p.line((hx - 7, hy - 1), (hx + 7, hy - 1), R["navy"][2]); p.dot(hx, hy - 4, R["gold"][0]); p.dot(hx, hy - 3, R["gold"][1])
            else:
                # Pointed iron-and-gold imperial soldier helmet (兜鍪) with red plume
                p.rect(round(hx) - 3, round(hy) - 2, 7, 3, R["iron"][1]); p.rect(round(hx) - 2, round(hy) - 4, 5, 2, R["iron"][0])
                p.line((hx - 4, hy), (hx + 4, hy), R["gold"][0]); p.dot(hx, hy - 5, R["gold"][0])
                p.line((hx, hy - 6), (hx - fx * 2, hy - 8), R["red"][0])
    parts.append((foot[1], body))
    def claw(side, size, f, r, z):
        x, y = at(f, r, z); hx, hy = at(2, side * 4 * big, lift)
        def draw():
            p.line((hx, hy), (x, y), shell[2], 2); p.blob(x, y, size + 1, size * .86 + 1, [INK] * 3); p.blob(x, y, size, size * .86, shell)
            tx, ty = at(f + size + 1, r - side * 1.2, z); ux, uy = at(f + size + 1, r + side * 1.8, z)
            p.line((x, y), (tx, ty), shell[0]); p.line((x, y), (ux, uy), shell[1])
            if side == 1:
                # Imperial brass-and-jade shield boss mounted on the big guard claw
                p.blob(x, y, size * .58, size * .52, R["jade"]); p.dot(x, y, R["gold"][0])
            else:
                # Palace polearm / short halberd gripped in the off-claw
                butt = at(f - 5 * big, r - .5, z - 2)
                tip = at(f + 7 * big + strike * .5, r + .5, z + 6 * big - strike * .4)
                p.line(butt, tip, R["wood"][1], 1); p.dot(tip[0], tip[1], R["white"][0])
                p.line(tip, (tip[0] + rx * 2.4, tip[1] + 2.2), R["iron"][0], 1)
                p.dot(tip[0] - fx * 2, tip[1] + 2, R["red"][0])
        parts.append((y + 6, draw))
    claw(1, 3.6 * big, 7 * big - back + strike, 4.4 - strike * .3 + back * .8, lift + (3 if strike or back else 1) - fall * 4)
    claw(-1, 2.5 * big, 6 * big - back * .4, -5.6 * big, lift + 1 - fall * 4)
    for _, f in sorted(parts, key=lambda q: q[0]): f()
    return p.done()

def eel_frame(cell, foot, d, anim, k, n):
    """A uniformed Dragon Palace eel scout (鳗兵): jade-and-bronze armor collars, crested war-band & red pennant."""
    p = Pen(cell, cell); fx, fy = facing(d); rx, ry = fy, -fx; col = R["gold"]
    if anim == "hidden":
        x, y = foot[0], foot[1] - 2; p.blob(x, y, 6.5, 2.6, R["cream"])
        for s in (-1, 1): p.dot(x + s * 2, y - 2 - (k in (1, 2)), INK); p.dot(x + s * 2, y - 1 - (k in (1, 2)), (255, 240, 184))
        return p.done()
    reach = z = bend = 0; amp = 2.4; phase = k / max(1, n) * 2 * math.pi
    if anim == "attack":
        reach = [0, -2, -4, -5, 8, 11, 9, 5, 2, 0][k]; z = [0, 2, 4, 5, 2, 0, 0, 0, 0, 0][k]; phase = k * .5
    if anim == "hurt": reach = [-3, -4, -3, -1, 0][min(4, k)]
    sink = 0
    if anim == "death": amp = 2.4 * (1 - k / 9); sink = min(5, k); phase = 0
    segs = 11; pts = []
    for i in range(segs):
        f = 7 + reach - i * (1.9 + max(0, reach) * .09); w = math.sin(phase + i * .75) * amp * min(1, i / 3)
        h = max(0, 5 + z * max(0, 1 - i / 5) + (2.5 if i < 2 else 0) - i * .25 - sink)
        pts.append((foot[0] + fx * f + rx * w, foot[1] - 1 + (fy * f + ry * w) * .62 - h, i))
    order = sorted(pts, key=lambda q: (q[1] if abs(fy) > .3 else -q[2]))
    for x, y, i in order:
        r = 3.6 if i == 0 else 3.2 if i < 5 else max(1.1, 3.1 - (i - 4) * .33)
        # Segments 1..4 wear fitted jade-and-bronze imperial armor bands (护颈甲)
        seg_col = R["jade"] if i in (1, 2, 3, 4) else col
        p.blob(x, y, r, r * .92, seg_col)
        if i in (1, 2, 3, 4):
            p.dot(x, y - 1, R["gold"][0]); p.dot(x, y + 1, R["navy"][2])
        elif i % 2 and i < 9: p.dot(x, y - 1, col[2]); p.dot(x + 1, y, INK)
        if 0 < i < 9: p.dot(x, y - r - .3, R["red"][0] if i <= 3 else R["jade"][0])   # armored crest & fin
    # Crested bronze brow-helm & streaming crimson scout ribbon on the head
    hx, hy, _ = pts[0]
    p.rect(round(hx) - 3, round(hy) - 4, 7, 2, R["iron"][0]); p.dot(hx, hy - 5, R["gold"][0])
    p.line((hx - fx * 1.5, hy - 4), (hx - fx * 5 - rx * 1.5, hy - 3), R["red"][0])
    if fy > -.6:
        gape = anim == "attack" and 3 <= k <= 6
        for s in ((-1, 1) if fy > .5 else (0,)): p.dot(hx + s * 1.6 + fx, hy - 1.2, INK)
        jx, jy = hx + fx * 3, hy + fy * 1.8 + 1
        p.dot(jx, jy, INK)
        if gape: p.dot(jx + 1, jy, R["red"][1]); p.dot(jx - 1, jy, (228, 230, 224)); p.dot(jx, jy + 1, (228, 230, 224))
    return p.done()

def sheet(cell, frames, draw):
    size = cell * FINE; im = Image.new("RGBA", (size * frames, size * 8))
    for d in range(8):
        for k in range(frames): im.paste(draw(d, k), (k * size, d * size))
    return im

SAILOR = ramp("f0c9a2 d29f79 a5705a", "a9c4c6 8aaeb3 6f97a0") | ramp("9a7352 6e5039 837665 6b5f52", "5fa58c 3f7a68 58818c 456b78") | ramp("c8483a 8e2f2a e07b5f", "456b78 2d3149 6f97a0")
SHEN = SAILOR | ramp("9a7352 6e5039 837665 6b5f52", "d2c4a8 9d9079 8f9ca6 5b5e68")
GHOST = (ramp("f0c9a2 d29f79 a5705a", "dcfff2 7fe3cc 5fa58c") | ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c", "dcfff2 90c6aa 5fa58c 3f7a68 456b78")
         | ramp("e8dcc4 d2c4a8 b8aa8f 9d9079 837665 6b5f52", "dcfff2 a9c4c6 8aaeb3 6f97a0 58818c 456b78") | ramp("e07b5f c8483a 8e2f2a 5f2126", "f0cf7c d8a84a a8772f 6e5039"))
DRAGON_KING = (ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c", "f0cf7c d8a84a a8772f 6e5039 3a3440")
               | ramp("a9c4c6 8aaeb3 6f97a0 58818c 456b78", "90c6aa 5fa58c 3f7a68 2d3149 24283c")
               | ramp("5d668a 414968 2d3149", "e07b5f c8483a 8e2f2a"))
DRAGON_HEIR = (ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68", "dcfff2 90c6aa 5fa58c 3f7a68")
               | ramp("e07b5f c8483a 8e2f2a", "f0cf7c d8a84a a8772f"))
SEA_GENERAL = (ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68", "e07b5f c8483a 8e2f2a 5f2126")
               | ramp("90c6aa 5fa58c 3f7a68", "f0cf7c d8a84a a8772f")
               | ramp("a9c4c6 8aaeb3 6f97a0 456b78", "5d668a 414968 2d3149 24283c"))
WARDEN_COL = (ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c", "90c6aa 5fa58c 3f7a68 456b78 2d3149")
              | ramp("9a7352 6e5039 837665 6b5f52", "f0cf7c d8a84a a8772f 6e5039"))
# Reef raiders: bandits with grey-blue skin and dark red rags. Nothing they wear is palace jade, so nobody takes them for guards.
RAIDER = ramp("d29f79 a5705a", "a9c4c6 6f97a0") | ramp("9a7352 6e5039 837665 6b5f52", "c8483a 8e2f2a 9d9079 5f2126") | ramp("8e2f2a", "d8a84a")
RAIDER_CHIEF = (ramp("f0c9a2 d29f79 a5705a", "a9c4c6 8aaeb3 6f97a0") | ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68", "f5a95b d8a84a a8772f 6e5039")
                | ramp("40424c", "5f2126") | ramp("e07b5f c8483a 8e2f2a 5f2126", "e8dcc4 d2c4a8 9d9079 6b5f52"))
PALACE_GUARD = (ramp("e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 2d3149")
                | ramp("9a7352 6e5039", "d8a84a a8772f"))
TRENCH_CAP = (ramp("e07b5f c8483a 8e2f2a 5f2126", "8aaeb3 6f97a0 456b78 2d3149")
              | ramp("9a7352 6e5039", "bcc5c8 8f9ca6"))
HERMIT_SEA = (ramp("e07b5f c8483a 8e2f2a", "5fa58c 3f7a68 456b78")
              | ramp("5d668a 414968 2d3149", "8aaeb3 6f97a0 456b78"))
KEEPER_COL = (ramp("e07b5f c8483a 8e2f2a", "8aaeb3 6f97a0 456b78")
              | ramp("e4e6e0 bcc5c8", "f0cf7c d8a84a"))
SMITH_COL = (ramp("90c6aa 5fa58c 3f7a68", "8f9ca6 5b5e68 40424c")
             | ramp("f0cf7c d8a84a", "e07b5f c8483a"))
SMUGGLER_COL = (ramp("e07b5f c8483a 8e2f2a", "456b78 2d3149 24283c")
                | ramp("5d668a 414968 2d3149", "5fa58c 3f7a68 2d3149"))

def characters(pack, peaks, out, index):
    def add(name, anim, im, cell, foot, frames):
        (out / name).mkdir(exist_ok=True); im.save(out / name / f"{anim}.png")       # cell and foot in units, the picture at twice that
        assert im.size == (cell * FINE * frames, cell * FINE * 8), (name, anim, im.size, cell, frames)
        index.setdefault(name, {})[anim] = dict(cell=round(cell * FINE), foot=[round(v * FINE) for v in foot], frames=frames)
    for name, shell, big, hat in (("crab_soldier", R["red"], 1.0, False), ("crab_collector", R["navy"], 1.3, True)):
        cell, foot = (40, (20, 30))
        for anim, n in (("idle", 4), ("walk", 6), ("attack", 10), ("hurt", 5), ("death", 9)):
            add(name, anim, sheet(cell, n, lambda d, k: crab_frame(cell, foot, d, anim, k, n, shell if name == "crab_soldier" else R["blue"], big, hat)), cell, foot, n)
    for anim, n in (("idle", 4), ("walk", 6), ("attack", 10), ("hurt", 5), ("death", 9), ("hidden", 4)):
        add("reef_eel", anim, sheet(48, n, lambda d, k: eel_frame(48, (24, 34), d, anim, k, n)), 48, (24, 34), n)
    for name, table in (("drowned_sailor", SAILOR), ("sailor_shen", SHEN)):
        for anim, cell, foot, n in (("idle", 20, (10, 18), 4), ("walk", 20, (10, 18), 6), ("attack", 32, (16, 24.5), 10), ("hurt", 32, (16, 24.5), 5), ("death", 32, (16, 24.5), 9)):
            add(name, anim, swap(Image.open(pack / "enemies/bandit" / f"{anim}_sheet.png"), table), cell, foot, n)
    def from_pack(name, src, table):
        for anim, a in json.loads((pack / "enemies/characters.json").read_text())[src]["anims"].items():
            add(name, anim, swap(Image.open(pack / "enemies" / src / f"{anim}_sheet.png"), table), a["cell"][0] / FINE, [v / FINE for v in a["foot_px"]], a["frames"])
    from_pack("reef_raider", "bandit", RAIDER); from_pack("raider_harpooner", "archer", RAIDER); from_pack("raider_chief", "boss", RAIDER_CHIEF)
    info = json.loads((peaks / "32x32/enemies/characters.json").read_text())["tribulation_elder"]["anims"]
    names = dict(idle="idle", walk="walk", hurt="hurt", death="death", attack_palm="attack_thunder_palm", attack_dash="attack_dash", attack_slam="attack_call_lightning")
    for anim, src in names.items():
        a = info[src]; im = swap(Image.open(peaks / "32x32/enemies/tribulation_elder" / f"{src}_sheet.png"), GHOST)
        add("ghost_admiral", anim, im, a["cell"][0] / FINE, [v / FINE for v in a["foot_px"]], a["frames"])
    # turtle folk carry their shells, and the merchant is a fish
    def folk(name, src, folder, foot, table, extra):
        im = swap(Image.open(pack / folder / src / "idle_sheet.png"), table); cell = im.height // 8
        for d in range(8):
            for k in range(im.width // cell):
                box = (k * cell, d * cell, (k + 1) * cell, (d + 1) * cell); body = im.crop(box); fx, fy = facing(d); p = Pen(cell // FINE, cell // FINE)
                extra(p, foot, fx, fy); add_on = p.done(); c = Image.new("RGBA", (cell, cell))
                for layer in ((body, add_on) if fy < -.2 else (add_on, body)): c.alpha_composite(layer)
                im.paste(c, box)
        add(name, "idle", im, cell // FINE, foot, im.width // cell)
    skin = ramp("f0c9a2 d29f79 a5705a", "9bb07a 80995f 68834e")
    def shell(col):
        def f(p, foot, fx, fy):
            p.blob(foot[0] - fx * 3.4, foot[1] - 7.5, 5.4 - abs(fx) * 1.4, 5.2, col)
            if fy < -.2:
                for a, b in ((0, 0), (-2, -2), (2, -2), (-2, 2), (2, 2)): p.dot(foot[0] - fx * 3.4 + a, foot[1] - 7.5 + b, col[2])
        return f
    def fin(p, foot, fx, fy): p.line((foot[0] - fx * 2, foot[1] - 17), (foot[0] - fx * 4, foot[1] - 13), R["red"][1], 2)
    robe = lambda dst: ramp("90c6aa 5fa58c 3f7a68", dst)
    folk("turtle_elder", "poison", "enemies", (10, 18), skin | robe("e8dcc4 d2c4a8 9d9079"), shell(R["grey"]))
    folk("turtle_man", "poison", "enemies", (10, 18), skin | robe("8aaeb3 6f97a0 456b78"), shell(R["wood"]))
    folk("turtle_diver", "dancer", "heroes", (10, 19), skin | ramp("e07b5f c8483a 8e2f2a 5f2126", "f0cf7c d8a84a a8772f 6e5039"), shell(R["jade"]))
    folk("fish_merchant", "poison", "enemies", (10, 18), ramp("f0c9a2 d29f79 a5705a", "a9c4c6 8aaeb3 58818c") | robe("e07b5f c8483a 8e2f2a"), fin)
    # Deep Sea cast: court, guards, smith, smuggler, hermit and the Vault Warden boss
    all_peaks = json.loads((peaks / "32x32/enemies/characters.json").read_text())
    def peaks_enemy(dst, src, anim_map, table):
        pinfo = all_peaks[src]["anims"]
        for anim, sname in anim_map.items():
            a = pinfo[sname]
            im = Image.open(peaks / f"32x32/enemies/{src}/{sname}_sheet.png")
            add(dst, anim, swap(im, table), a["cell"][0] / FINE, [v / FINE for v in a["foot_px"]], a["frames"])
    peaks_enemy("dragon_king", "tribulation_elder", dict(idle="idle"), DRAGON_KING)
    peaks_enemy("sea_general", "banner_cultivator", dict(idle="idle", walk="walk", attack="attack", hurt="hurt", death="death"), SEA_GENERAL)
    peaks_enemy("vault_warden", "jade_golem", dict(idle="idle", walk="walk", attack="attack", hurt="hurt", death="death"), WARDEN_COL)
    peaks_enemy("trench_hermit", "rogue_cultivator", dict(idle="idle"), HERMIT_SEA)
    add("dragon_heir", "idle", swap(Image.open(peaks / "32x32/heroes/sword_immortal/idle_sheet.png"), DRAGON_HEIR), 20, (10, 19), 4)
    add("treasury_keeper", "idle", swap(Image.open(peaks / "32x32/heroes/talisman_maiden/idle_sheet.png"), KEEPER_COL), 20, (10, 19), 4)
    HONOR_GUARD = ramp("e07b5f c8483a 8e2f2a 5f2126", "f0cf7c d8a84a a8772f 6e5039") | ramp("9a7352 6e5039", "c8483a 8e2f2a")
    for name, table in (("palace_guard", PALACE_GUARD), ("trench_captain", TRENCH_CAP), ("imperial_guard", HONOR_GUARD)):
        for anim, cell, foot, n in (("idle", 22, (11, 20), 4), ("walk", 22, (11, 20), 6), ("attack", 40, (20, 28), 10), ("hurt", 40, (20, 28), 5), ("death", 40, (20, 28), 9)):
            add(name, anim, swap(Image.open(pack / "enemies/guard" / f"{anim}_sheet.png"), table), cell, foot, n)
    add("palace_smith", "idle", swap(Image.open(pack / "enemies/poison/idle_sheet.png"), SMITH_COL), 20, (10, 18), 4)
    add("smuggler", "idle", swap(Image.open(pack / "enemies/assassin/idle_sheet.png"), SMUGGLER_COL), 20, (10, 18), 4)
    # Additional Dragon Palace court cast: Chancellor Gui, Ministers, Officials, Palace Ladies & Golden Honor Guard
    MINISTER_COL = ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68", "e07b5f c8483a 8e2f2a 5f2126") | ramp("e07b5f c8483a 8e2f2a", "f0cf7c d8a84a a8772f")
    OFFICIAL_COL = ramp("90c6aa 5fa58c 3f7a68", "5d668a 414968 2d3149") | ramp("e8dcc4 d2c4a8", "f0cf7c d8a84a")
    LADY_COL = ramp("e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 2d3149") | ramp("f0cf7c d8a84a", "f4d4d6 e3a3b0")
    folk("court_chancellor", "poison", "enemies", (10, 18), skin | robe("e07b5f c8483a 8e2f2a") | ramp("e8dcc4 d2c4a8", "f0cf7c d8a84a"), shell(R["gold"]))
    add("court_minister", "idle", swap(Image.open(peaks / "32x32/heroes/sword_immortal/idle_sheet.png"), MINISTER_COL), 20, (10, 19), 4)
    add("court_official", "idle", swap(Image.open(pack / "enemies/poison/idle_sheet.png"), OFFICIAL_COL), 20, (10, 18), 4)
    add("palace_lady", "idle", swap(Image.open(pack / "heroes/dancer/idle_sheet.png"), LADY_COL), 20, (10, 19), 4)

# ---------------------------------------------------------------- props
def coral(seed, w, h, col, spread=.55, thick=3):
    reach = 0                                            # grown once to see how wide it gets, then again squeezed to fit the picture
    class Tape:
        def line(s, a, b, *_): nonlocal reach; reach = max(reach, abs(b[0] - w / 2 + 1))
        def dot(s, *_): pass
    def grow(x, y, a, length, t):
        nx, ny = x + math.sin(a) * length, y - math.cos(a) * length
        fx, tx = w / 2 + (x - w / 2) * fit, w / 2 + (nx - w / 2) * fit
        p.line((fx, y), (tx, ny), col[2] if t <= 1 else col[1], max(1, t)); p.line((fx, y), (tx, ny), col[0] if t > 1 else col[1])
        if length < 3 or ny < 3: p.dot(tx, ny, col[0]); p.dot(tx + 1, ny, col[0]); return
        for s in (-1, 1): grow(nx, ny, a + s * spread * r.uniform(.6, 1.2), length * r.uniform(.62, .84), t - 1)
    for p, fit in ((Tape(), 1), (Pen(w, h), None)):
        r = random.Random(seed); fit = fit or min(1, (w / 2 - 2) / reach); grow(w / 2, h - 2, r.uniform(-.1, .1), h * .3, thick)
    p.blob(w / 2, h - 2, 3.5, 1.5, R["grey"])
    return p.done()
def fan(col, w=22, h=22):
    p = Pen(w, h)
    for a in range(-60, 61, 8):
        t = math.radians(a); p.hair((w / 2, h - 3), (w / 2 + math.sin(t) * w * .44, h - 3 - math.cos(t) * h * .78), col[1])
    for q in (.3, .45, .6, .72, .84, .95):
        for a in range(-64, 65, 2): t = math.radians(a); p.fine(w / 2 + math.sin(t) * w * .46 * q, h - 3 - math.cos(t) * h * .8 * q, col[0] if a < 10 else col[2])
    p.blob(w / 2, h - 2, 2.5, 1.2, R["grey"]); return p.done()
def kelp(seed, w, h, strands):
    r = random.Random(seed); p = Pen(w, h)
    for s in range(strands):
        x0 = 3 + (w - 6) * (s + .5) / strands; top = r.uniform(1, h * .3); ph = r.uniform(0, 6)
        for y in half(int(top), h - 1):
            x = x0 + math.sin(y * .28 + ph) * 1.6; p.fine(x, y, R["kelp"][0]); p.fine(x + .5, y, R["kelp"][1]); p.fine(x + 1, y, R["kelp"][2])
            if y % 4 == s % 4: sd = 1 if (y // 4) % 2 else -1; p.hair((x + sd, y), (x + sd * 3.5, y - 1.5), R["kelp"][0]); p.hair((x + sd, y + .5), (x + sd * 3, y - .5), R["kelp"][1])
    return p.done()
def arch():
    """The landmark of the shallows: one leg red, the other white."""
    w, h = 104, 76; p = Pen(w, h); r = random.Random(4)
    pts = [(w / 2 - math.cos(math.pi * k / 46) * 38, h - 8 - math.sin(math.pi * k / 46) * 52) for k in range(47)]
    for i, (x, y) in enumerate(pts): p.blob(x, y, 6.5 + 1.5 * math.sin(i * 1.3), 6 + math.sin(i * 1.9), R["red"] if i < 22 + r.randint(-1, 1) else R["white"], True)
    for i in range(2, 45, 3):
        x, y = pts[i]; col = R["red"] if i < 22 else R["white"]; a = math.radians(-90 + 180 * i / 46) + r.uniform(-.3, .3); n = r.uniform(7, 12)
        ex, ey = x + math.sin(a) * n, y - math.cos(a) * n - 3; p.line((x, y - 3), (ex, ey), col[1], 2)
        for s in (-.6, .6): p.line((ex, ey), (ex + math.sin(a + s) * 5, ey - math.cos(a + s) * 5), col[0])
    for x, col in ((14, "red"), (90, "white")): p.blob(x, h - 6, 11, 5, R[col], True)
    return p.done()
def clam():
    p = Pen(44, 34)
    p.blob(22, 25, 19, 7.5, R["blue"]); p.blob(22, 21, 16, 5, R["pink"]); p.rect(9, 18, 26, 3, R["pink"][2])
    p.blob(22, 11, 19, 9, R["blue"])
    for a in range(-4, 5): p.line((22 + a * 1.1, 4), (22 + a * 4.3, 17), R["blue"][2 if a % 2 else 0])
    for a in range(-4, 5): p.dot(22 + a * 4, 18 + (a % 2), R["cream"][0]); p.dot(22 + a * 4, 24 - (a % 2), R["cream"][1])
    p.blob(22, 21, 3.2, 3, R["white"]); p.dot(21, 20, (255, 255, 255))
    for x in (14, 30): p.dot(x, 20, INK); p.dot(x, 19, (255, 240, 184))
    return p.done()
def pillar(turned):
    p = Pen(20, 46); p.blob(10, 42, 8.5, 3, R["grey"]); c = R["iron"]
    for x in half(5, 15): p.hair((x, 8), (x, 41), c[0] if 6 <= x < 7.5 else c[1] if x < 11.5 else c[2])
    for y in (10, 18, 28, 38): p.rect(4, y, 12, 2, R["gold"][1]); p.rect(4, y, 4, 1, R["gold"][0])
    p.blob(10, 7, 5.5, 3, c); p.rect(8, 22, 4, 4, INK)
    if turned:
        for y in (14, 24, 33): p.rect(6, y, 8, 2, R["glow"][1]); p.dot(7, y, R["glow"][0])
    return p.done()
def shell_house():
    """A nautilus three floors high. Its stripes make it readable from far away."""
    w, h = 96, 100; p = Pen(w, h); cx, cy = 47, 48
    for y in half(0, h - 4):
        for x in half(0, w):
            dx, dy = x - cx, y - cy; q = math.hypot(dx, dy); a = math.atan2(dy, dx); edge = 45 - 10 * ((a + math.pi) / (2 * math.pi))
            if q > edge or y > h - 7: continue
            turn = math.log(max(q, 2) / edge) / math.log(.42) + (a + math.pi) / (2 * math.pi); f = turn % 1
            stripe = math.sin(a * 9 + q * .16) > .25 and q > 13
            col = R["flesh"] if stripe else R["cream"]; k = dx * .4 + dy * .8
            n = speck(round(x * 2), round(y * 2)) * 5; p.fine(x, y, INK if f < .025 else col[2] if f < .07 or f > .95 else col[0] if k + n < -9 else between(col[0], col[1]) if k + n < -3 else col[1] if k + n < 20 else between(col[1], col[2]) if k + n < 27 else col[2])
    p.rect(12, 86, 72, 9, R["cream"][2]); p.rect(12, 86, 72, 2, R["cream"][0]); p.rect(38, 68, 20, 27, INK)
    p.rect(40, 70, 16, 25, R["red"][2]); p.rect(41, 71, 6, 24, R["red"][1]); p.rect(49, 71, 6, 24, R["red"][1]); p.dot(46, 83, R["gold"][0]); p.dot(49, 83, R["gold"][0])
    p.rect(34, 65, 28, 3, R["navy"][1]); p.rect(34, 65, 28, 1, R["navy"][0])
    for x, y, q in ((22, 62, 5), (73, 62, 5), (26, 38, 4), (66, 36, 4), (47, 22, 4)):
        p.blob(x, y, q + 1, q + 1, R["wood"]); p.blob(x, y, q - 1, q - 1, R["gold"]); p.line((x - q + 1, y), (x + q - 1, y), R["wood"][1]); p.line((x, y - q + 1), (x, y + q - 1), R["wood"][1])
    return p.done()
def shell_hut(col, seed):
    """A house grown from a cone shell."""
    w, h = 50, 54; p = Pen(w, h)
    for y in half(3, 40):
        wide = 3 + (y - 3) * .56; wob = 1.2 * math.sin(y * .9)
        for x in half(int(25 - wide - wob), int(25 + wide + wob) + 1):
            u = (x - 25) / wide; band = (y + int(u * 3)) % 9
            p.fine(x, y, col[2] if band < 1.4 or u > .78 else col[0] if u < -.3 or 1.4 <= band < 2 else between(col[0], col[1]) if u < -.12 else col[1] if u < .5 else between(col[1], col[2]))
    p.rect(7, 38, 36, 12, R["cream"][1]); p.rect(7, 38, 36, 2, R["cream"][2]); p.rect(7, 48, 36, 2, R["grey"][0])
    dx = 20 if seed else 26; p.rect(dx - 1, 39, 10, 11, INK); p.rect(dx, 40, 8, 10, R["wood"][1]); wx = 34 if seed else 13; p.rect(wx, 42, 5, 4, INK); p.rect(wx + 1, 43, 3, 2, R["gold"][0])
    return p.done()
# ---------------------------------------------------------------- Sunken Imperial Armada (40-ship Ming/Song war-junk fleet)
def _fleet_shadow(im, cx, cy, rx, ry, alpha=84):
    """Elliptical seabed drop shadow beneath sunken hulls and naval props."""
    sh = Image.new("RGBA", im.size, (0, 0, 0, 0)); sq = sh.load(); W, H = im.size
    for y in range(max(0, int(cy - ry - 1)), min(H, int(cy + ry + 2))):
        for x in range(max(0, int(cx - rx - 1)), min(W, int(cx + rx + 2))):
            d = ((x - cx) / max(1.0, rx)) ** 2 + ((y - cy) / max(1.0, ry)) ** 2
            if d <= 1.0: sq[x, y] = (20, 22, 34, alpha if d < 0.72 else alpha // 2)
    sh.alpha_composite(im)
    return sh

def _p1(px, W, H, x, y, c):
    x, y = int(round(x)), int(round(y))
    if 0 <= x < W and 0 <= y < H: px[x, y] = (c[0], c[1], c[2], 255 if len(c) == 3 else c[3])

def _line1(px, W, H, x0, y0, x1, y1, c, thick=1):
    n = max(1, int(max(abs(x1 - x0), abs(y1 - y0)) * 1.6))
    for i in range(n + 1):
        x = int(round(x0 + (x1 - x0) * i / n)); y = int(round(y0 + (y1 - y0) * i / n))
        for dy in range(thick):
            for dx in range(thick): _p1(px, W, H, x + dx, y + dy, c)

def _rect1(px, W, H, x0, y0, w, h, c):
    for y in range(max(0, int(y0)), min(H, int(y0 + h))):
        for x in range(max(0, int(x0)), min(W, int(x0 + w))):
            px[x, y] = (c[0], c[1], c[2], 255 if len(c) == 3 else c[3])

def _hull_shade(x, y, yt, yb, seed, crimson=True, dark_silt=False):
    """Authentic 1-pixel Chinese war-junk hull planking with crimson-gold sheer strake, oak grain, & seabed weathering."""
    dy = y - yt; span = max(1.0, yb - yt); rel = dy / span
    if dy < 2: return rgb("b8aa8f") if not dark_silt else rgb("5b5e68")  # rail cap highlight
    if crimson and 2 <= dy < 8:
        if dy == 7: return rgb("d8a84a") if (x + seed * 3) % 7 != 0 else rgb("f0cf7c")  # gilded trim bead
        if dy == 2: return INK
        g = speck(x // 3, y, seed + 19)
        return rgb("5f2126") if g < .18 else rgb("8e2f2a") if g < .62 else rgb("c8483a")
    row = int(dy) % 6; plank = int(dy) // 6; seam_x = (x + plank * 17 + seed * 11) % 34
    g = speck(x // 4, y, seed + plank * 7)
    # Waterlogged seabed moss & barnacle encrustation along lower strakes
    if rel > 0.78 and speck(x // 2, y // 2, seed + 91) < 0.24:
        return R["kelp"][1] if speck(x, y, seed + 5) < 0.65 else rgb("8aaeb3")
    if row == 5 or seam_x == 0: return INK
    if seam_x in (2, 32) and row == 2: return INK  # iron treenails
    if dark_silt:
        base = (rgb("5d668a"), rgb("414968"), rgb("2d3149"), rgb("24283c"))
        return base[0] if row == 0 and rel < .45 else base[3] if rel > .72 or row == 4 else base[1] if g > .52 else base[2]
    # Rich multi-tone oak planking curving from sunlit upper strakes to deep shadowed bilge
    if rel < 0.35:
        return rgb("a5705a") if row == 0 or g > .88 else rgb("9a7352") if g > .32 else rgb("6e5039")
    if rel < 0.68:
        return rgb("837665") if row == 0 else rgb("6e5039") if g > .22 else rgb("523c2c")
    return rgb("523c2c") if row == 0 else rgb("40424c") if g > .3 else rgb("3a3440")

def _junk_sail(px, W, H, mx, y0, y1, sw_l, sw_r, seed, ghostly=False, tilt=0.0):
    """Crisp 1-pixel Chinese bamboo-batten lugsail (硬帆) with horizontal battens, torn wind-ripped edges & sea sheen."""
    h = max(1, int(y1 - y0))
    for j in range(h):
        y = int(y0 + j); t = j / max(1.0, h)
        cx = mx + tilt * j
        # Gently curved sail belly wider toward lower half
        xl = int(cx - sw_l * (0.76 + 0.28 * math.sin(t * math.pi * 0.85)))
        xr = int(cx + sw_r * (0.76 + 0.28 * math.sin(t * math.pi * 0.85)))
        batten = (j % 11) in (0, 1)
        for x in range(xl, xr + 1):
            # Ragged shredded lower fringe & storm tears
            tear = h - int(11 + 8 * math.sin(x * 0.29 + seed) + 6 * math.cos(x * 0.61 - seed * 2))
            if j > tear: continue
            if speck(x // 3, y // 3, seed + 41) < 0.06 and j > h * 0.32 and not batten: continue
            if x in (xl, xr) or j == 0:
                _p1(px, W, H, x, y, INK); continue
            if batten:
                _p1(px, W, H, x, y, rgb("9a7352") if j % 11 == 0 else rgb("523c2c"))
                continue
            panel = ((x - xl) // 7) % 2; g = speck(x // 2, y // 2, seed + 13)
            if ghostly:
                c = R["glow"][1] if (x - xl < 3 or xr - x < 3) else rgb("8aaeb3") if (panel and g > .25) else rgb("6f97a0") if g > .2 else rgb("456b78")
            else:
                c = rgb("8aaeb3") if (panel and t < .45 and g > .35) else rgb("6f97a0") if panel else rgb("58818c") if g > .2 else rgb("456b78")
            _p1(px, W, H, x, y, c)

def _stern_castle(px, W, H, x0, y0, cw, ch, lit=False, flip=False):
    """Ming warship stern gallery cabin (尾楼) with upturned curved roof tiles, crimson pillars & mullioned windows."""
    # Curved upturned pagoda eaves
    roof_h = max(10, ch // 3)
    for j in range(roof_h):
        t = j / max(1.0, roof_h - 1)
        # upturned eaves flare wider at bottom
        flare = int(5 * t)
        rx0, rx1 = x0 - 3 - flare, x0 + cw + 3 + flare
        for x in range(rx0, rx1 + 1):
            lift = int(max(0, (abs(x - (x0 + cw / 2)) - cw * 0.36) * 0.35))
            yy = y0 + j - lift
            if x in (rx0, rx1) or j == 0 or j == roof_h - 1:
                _p1(px, W, H, x, yy, INK)
            else:
                col = (x - rx0) % 5
                c = rgb("2d3149") if col == 0 else rgb("5fa58c") if col == 1 and j < roof_h - 2 else rgb("3f7a68") if col in (2, 3) else rgb("456b78")
                if j == 1: c = rgb("d8a84a")  # golden ridge crest
                _p1(px, W, H, x, yy, c)
    # Cabin wall & lacquered crimson corner/center pillars
    wy0 = y0 + roof_h - 1; wh = ch - roof_h + 1
    _rect1(px, W, H, x0, wy0, cw, wh, rgb("523c2c"))
    for x in range(x0, x0 + cw):
        _p1(px, W, H, x, wy0, INK); _p1(px, W, H, x, wy0 + wh - 1, INK)
    for y in range(wy0, wy0 + wh):
        _p1(px, W, H, x0, y, INK); _p1(px, W, H, x0 + cw - 1, y, INK)
        for pcol in (x0 + 1, x0 + 2, x0 + cw - 3, x0 + cw - 2):
            _p1(px, W, H, pcol, y, rgb("c8483a") if pcol % 2 == 0 else rgb("8e2f2a"))
    # Mullioned stern windows (eerie spectral teal when lit, deep dark blue when derelict)
    win_n = max(2, (cw - 8) // 11)
    win_w = 7; win_h = max(7, wh - 7)
    step = (cw - 8) // win_n
    for i in range(win_n):
        wx = x0 + 5 + i * step; wy = wy0 + 3
        _rect1(px, W, H, wx, wy, win_w, win_h, rgb("d8a84a"))
        _rect1(px, W, H, wx + 1, wy + 1, win_w - 2, win_h - 2, R["glow"][1] if lit else rgb("2d3149"))
        if lit:
            _rect1(px, W, H, wx + 2, wy + 2, 2, 2, R["glow"][0])
        else:
            _rect1(px, W, H, wx + 2, wy + 2, 2, 2, rgb("456b78"))
        # lattice mullions
        _line1(px, W, H, wx + win_w // 2, wy, wx + win_w // 2, wy + win_h - 1, rgb("8e2f2a"))
        _line1(px, W, H, wx, wy + win_h // 2, wx + win_w - 1, wy + win_h // 2, rgb("8e2f2a"))

def _kelp_drape(px, W, H, x0, y0, length, seed):
    for j in range(length):
        dx = int(round(math.sin(j * 0.42 + seed) * 1.6))
        c = R["kelp"][0] if j < 3 else R["kelp"][1] if j < length - 3 else R["kelp"][2]
        _p1(px, W, H, x0 + dx, y0 + j, c); _p1(px, W, H, x0 + dx + 1, y0 + j, R["kelp"][2])

def wreck(seed, kind="a"):
    """High-detail 1-pixel Ming/Song imperial war-junk shipwrecks in 7 distinct silhouettes."""
    r = random.Random(seed)
    if kind == "keel":
        # Capsized overturned oak keel & arched skeletal hull ribs poking up out of seabed silt
        W, H = 164, 94
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
        # Arched upturned hull spine & dark interior cavity
        for x in range(14, W - 14):
            u = (x - W / 2) / (W * 0.42)
            if abs(u) > 1.0: continue
            yt = int(26 + 34 * (u * u))
            yb = int(H - 12 - 6 * (u * u))
            for y in range(yt, yb):
                if y == yt or y == yb - 1: _p1(px, W, H, x, y, INK); continue
                # Broken gaps showing dark under-hull interior & ribs
                rib_pos = (x - 16) % 13
                broken = 48 < x < 122 and y > yt + 10 + int(6 * math.sin(x * 0.14))
                if broken:
                    if rib_pos in (0, 1, 2):
                        _p1(px, W, H, x, y, rgb("9a7352") if rib_pos == 0 else rgb("6e5039") if rib_pos == 1 else rgb("3a3440"))
                    elif rib_pos == 3:
                        _p1(px, W, H, x, y, INK)
                    elif y < yb - 4:
                        _p1(px, W, H, x, y, rgb("24283c") if (x + y) % 3 else rgb("2d3149"))
                else:
                    _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, seed, crimson=False))
        # Heavy upturned spine keel beam & pale coral / barnacle crust
        for x in range(20, W - 20):
            u = (x - W / 2) / (W * 0.42)
            yt = int(26 + 34 * (u * u))
            _rect1(px, W, H, x, yt - 3, 1, 4, rgb("837665") if x % 5 else rgb("5b5e68"))
            if x % 19 == 0: _kelp_drape(px, W, H, x, yt + 1, r.randint(10, 22), x)
            if x % 17 == 3: _rect1(px, W, H, x, yt - 4, 3, 2, rgb("e4e6e0"))
        return _fleet_shadow(outline(im), W // 2, H - 11, W // 2 - 14, 9)

    if kind == "prow":
        # Snapped Dragon-Prow Half-Hull (断艏) buried in seabed silt, bow thrust skyward
        W, H = 156, 120
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
        # Angled bowsprit & tattered crimson war pennant thrusting top-left
        _line1(px, W, H, 58, 52, 10, 18, rgb("6e5039"), 4)
        _line1(px, W, H, 58, 51, 11, 17, rgb("9a7352"), 2)
        for j in range(18):
            _line1(px, W, H, 16 + j, 24 + j // 3, 16 + j, 38 + int(4 * math.sin(j * 0.5)), rgb("c8483a") if j < 12 else rgb("8e2f2a"))
        # Sweeping bow hull grounded deeply in the seabed, jagged fracture on the right
        for x in range(24, W - 16):
            t = (x - 24) / max(1.0, W - 40)
            frac = int(10 * math.sin(x * 0.45 + seed)) if x > W - 34 else 0
            if x > W - 22 + frac // 2: continue
            yt = int(34 + t * 32 - (16 * (1 - t) ** 2))
            yb = int(H - 12 - max(0, 44 - x) * 0.75)
            if yt >= yb: continue
            for y in range(yt, yb):
                if x > W - 30 and (y + int(x * 0.7)) % 8 < 3: continue  # jagged splintered timbers
                _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, seed, crimson=True))
        # Carved golden Sea-Dragon prow figurehead & painted hull eye
        _rect1(px, W, H, 20, 28, 12, 10, rgb("d8a84a")); _rect1(px, W, H, 15, 30, 7, 5, rgb("f0cf7c"))
        _p1(px, W, H, 18, 31, rgb("c8483a")); _rect1(px, W, H, 24, 25, 6, 4, rgb("a8772f"))
        _rect1(px, W, H, 40, 52, 6, 4, rgb("e4e6e0")); _rect1(px, W, H, 42, 53, 2, 2, INK)
        # Dangling iron anchor chain & kelp
        for i in range(16):
            _p1(px, W, H, 32 + (i % 2), 50 + i * 3, rgb("8f9ca6")); _p1(px, W, H, 33 + (i % 2), 51 + i * 3, rgb("40424c"))
        for kx in (48, 76, 108): _kelp_drape(px, W, H, kx, 56 + (kx - 48) // 3, r.randint(14, 24), kx)
        return _fleet_shadow(outline(im), W // 2 + 8, H - 11, W // 2 - 18, 9)

    if kind == "stern":
        # Sunken Stern Castle Half-Hull (断艉) towering out of the seabed with stern gallery & snapped rudder
        W, H = 160, 132
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
        # Snapped mizzen stub leaning left with shredded batten sail
        _line1(px, W, H, 62, 68, 46, 12, rgb("6e5039"), 4); _line1(px, W, H, 61, 68, 45, 12, rgb("9a7352"), 1)
        _junk_sail(px, W, H, 49, 18, 56, 20, 14, seed + 5, tilt=0.22)
        # Towering stern castle perched on right half
        _stern_castle(px, W, H, 76, 18, 52, 42, lit=False)
        # Lower hull & jagged splintered forward fracture on the left
        for x in range(24, W - 20):
            t = (x - 24) / max(1.0, W - 44)
            yt = int(72 - t * 22)
            yb = int(H - 12 - max(0, (x - (W - 36)) * 1.4))
            for y in range(yt, yb):
                if x < 42 and (y + x) % 8 < 3: continue  # jagged snapped ribs on left
                _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, seed, crimson=True))
        # Shattered rudder post & gilded stern scroll
        _rect1(px, W, H, W - 24, 62, 7, 46, rgb("523c2c")); _rect1(px, W, H, W - 22, 66, 3, 38, rgb("6e5039"))
        for kx in (44, 84, 118): _kelp_drape(px, W, H, kx, 58, r.randint(16, 28), kx)
        return _fleet_shadow(outline(im), W // 2 + 4, H - 11, W // 2 - 16, 9)

    if kind == "distant":
        # Half-Buried Deep-Silt Silhouette Hulk (半沉残船) for dense fleet formation depth
        W, H = 128, 84
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
        # Tilted snapped mast + small tattered rag
        _line1(px, W, H, 56, 44, 44, 6, rgb("40424c"), 3); _line1(px, W, H, 32, 16, 66, 24, rgb("5b5e68"), 2)
        _junk_sail(px, W, H, 49, 16, 44, 14, 14, seed + 7, tilt=0.18)
        for x in range(14, W - 14):
            u = (x - W / 2) / (W * 0.42)
            yt = int(42 + 8 * math.sin(math.pi * (x - 14) / (W - 28)) - (12 if x > W - 36 else 6 if x < 28 else 0))
            yb = int(H - 11 - max(0, 22 - x) * 0.8 - max(0, x - (W - 24)) * 0.9)
            for y in range(yt, yb):
                _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, seed, crimson=False, dark_silt=True))
        for kx in (30, 62, 92): _kelp_drape(px, W, H, kx, 44, r.randint(10, 18), kx)
        return _fleet_shadow(outline(im), W // 2, H - 10, W // 2 - 12, 7, alpha=70)

    # Full-size imperial warships: kind == "a" (Grand War Junk, 224x148), "b" (Heeled Patrol Junk, 204x140), "c" (Scout/Tax Cutter, 168x118)
    cfg = dict(a=(224, 148, True, True, False), b=(204, 140, True, True, True), c=(168, 118, False, False, False))
    W, H, has_castle, two_masts, flip = cfg[kind]
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    # --- Masts, rigging & bamboo-batten junk sails (drawn behind hull sheer)
    mx = int(W * 0.44); my_top = 8 if kind == "a" else 14
    tilt = -0.14 if kind == "b" else -0.08
    # Mainmast + yardarm + rigging shrouds + tattered bamboo-batten sail
    _line1(px, W, H, mx, H - 46, mx + tilt * (H - 46 - my_top), my_top, rgb("6e5039"), 5)
    _line1(px, W, H, mx - 1, H - 46, mx - 1 + tilt * (H - 46 - my_top), my_top, rgb("9a7352"), 2)
    _line1(px, W, H, mx - 24, my_top + 16, mx + 32, my_top + 22, rgb("6e5039"), 3)
    _junk_sail(px, W, H, mx + 2, my_top + 18, H - 56, 26 if kind == "a" else 22, 30 if kind == "a" else 24, seed + 3, tilt=-tilt)
    # Rigging shrouds
    _line1(px, W, H, mx + tilt * (H - 60), my_top + 8, mx - 34, H - 54, rgb("40424c"), 1)
    _line1(px, W, H, mx + tilt * (H - 60), my_top + 8, mx + 40, H - 56, rgb("40424c"), 1)
    # Optional second (fore) mast stub + tattered crimson war pennant
    if two_masts:
        fx = int(W * 0.22); fy_top = 24
        _line1(px, W, H, fx, H - 48, fx - 8, fy_top, rgb("6e5039"), 4)
        _line1(px, W, H, fx - 9, fy_top, fx - 8, fy_top + 10, rgb("9a7352"), 1)
        for j in range(18):
            _line1(px, W, H, fx - 8 + j, fy_top + 2 + j // 5, fx - 8 + j, fy_top + 10 - j // 3 + int(2 * math.sin(j * 0.6)), rgb("c8483a") if j < 12 else rgb("d8a84a"))
        _junk_sail(px, W, H, fx - 4, fy_top + 14, H - 62, 14, 16, seed + 17, tilt=0.14)
    # --- High Stern Castle (尾楼) on right side for cruisers, or curved wicker/timber awning for cutter
    if has_castle:
        cw = 52 if kind == "a" else 46; ch = 42 if kind == "a" else 38
        _stern_castle(px, W, H, W - cw - 16, H - 62 - ch + 2, cw, ch, lit=False)
    else:
        # Curved timber stern cabin awning on scout/tax cutter
        ax0, ay0, aw, ah = W - 56, H - 72, 38, 22
        for x in range(ax0, ax0 + aw):
            arch = int(5 * math.sin(math.pi * (x - ax0) / aw))
            for y in range(ay0 - arch, ay0 + ah):
                c = INK if y == ay0 - arch or x in (ax0, ax0 + aw - 1) else rgb("8e2f2a") if y < ay0 - arch + 6 else rgb("523c2c")
                _p1(px, W, H, x, y, c)
        _rect1(px, W, H, ax0 + 8, ay0 + 6, 8, 8, rgb("2d3149")); _rect1(px, W, H, ax0 + 22, ay0 + 6, 8, 8, rgb("2d3149"))

    # --- Sweeping Curved Chinese War-Junk Hull
    top_y = lambda x: int((H - 64) + 12 * math.sin(math.pi * (x - 10) / (W - 20)) - (16 if x > W - 52 else 11 if x < 30 else 0) + (6 * (x / W - 0.5) if kind == "b" else 0))
    bot_y = lambda x: int(H - 12 - max(0, 26 - x) * 1.15 - max(0, x - (W - 26)) * 1.25)
    # Jagged storm breach(es) exposing curved oak ribs
    breaches = [(int(W * 0.42), H - 36, 17, 13)] if kind == "a" else ([(int(W * 0.34), H - 35, 14, 12), (int(W * 0.62), H - 34, 12, 11)] if kind == "b" else [(int(W * 0.48), H - 31, 11, 9)])
    for x in range(10, W - 10):
        yt, yb = top_y(x), bot_y(x)
        for y in range(yt, yb):
            in_hole = any(((x - bx) / brx) ** 2 + ((y - by) / bry) ** 2 < 1.0 + 0.16 * math.sin(x * 0.4 + seed) for bx, by, brx, bry in breaches)
            if in_hole:
                rib = x % 9
                if rib in (0, 1, 2): _p1(px, W, H, x, y, rgb("9a7352") if rib == 0 else rgb("6e5039") if rib == 1 else rgb("3a3440"))
                elif rib == 3: _p1(px, W, H, x, y, INK)
                else: _p1(px, W, H, x, y, rgb("24283c") if (x + y) % 3 else INK)
                continue
            _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, seed, crimson=True))
    # Iron-rimmed gunports & red round war-shields along waist (for patrol junk)
    for gx in range(int(W * 0.28), int(W * 0.72), 22):
        gy = top_y(gx) + 14
        if not any(abs(gx - bx) < brx + 3 for bx, _, brx, _ in breaches):
            _rect1(px, W, H, gx, gy, 7, 6, INK); _rect1(px, W, H, gx + 1, gy + 1, 5, 4, rgb("2d3149")); _rect1(px, W, H, gx, gy - 1, 7, 1, rgb("d8a84a"))
        if kind == "b":
            sy = top_y(gx) - 2
            _rect1(px, W, H, gx, sy, 8, 7, rgb("c8483a")); _rect1(px, W, H, gx + 2, sy + 2, 4, 3, rgb("d8a84a"))
    # Painted Chinese warship eye emblem (船眼) near the bow & gilded prow horn
    ex, ey = 24, top_y(24) + 12
    _rect1(px, W, H, ex, ey, 7, 5, rgb("e4e6e0")); _rect1(px, W, H, ex + 2, ey + 1, 3, 3, INK); _p1(px, W, H, ex + 2, ey + 1, rgb("f0cf7c"))
    _rect1(px, W, H, 10, top_y(12) - 4, 5, 6, rgb("d8a84a"))
    # Draped kelp garlands & waterlogged moss along upper rails
    for kx in range(22, W - 22, 24):
        _kelp_drape(px, W, H, kx, top_y(kx) + 1, r.randint(10, 22), kx + seed)
    im = _fleet_shadow(outline(im), W // 2, H - 11, W // 2 - 14, 9)
    return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im

def flagship_prow():
    """Colossal curved Chinese Treasure-Ship bow (152x480) attaching flush to west edge of flagship main deck."""
    W, H = 152, 480
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    cy = H // 2  # 240: centerline of the 14-tile-tall deck
    # Tapered forecastle deck + curved thick outer hull bulwarks joining x=W-1 seamlessly
    for y in range(16, H - 24):
        rel = (y - cy) / (H * 0.45)  # -1 at north rail, +1 at south rail
        if abs(rel) > 1.0: continue
        # Parabolic ship-bow taper pointing west
        x_tip = int(42 + 104 * (rel * rel) ** 0.9)
        for x in range(x_tip, W):
            dist_edge = x - x_tip
            if dist_edge < 3:
                _p1(px, W, H, x, y, INK)
            elif dist_edge < 13:
                # Heavy curved crimson-and-gold lacquered bulwark wall
                if dist_edge in (3, 4): c = rgb("d8a84a")
                elif dist_edge < 9: c = rgb("c8483a") if (y // 8) % 2 else rgb("8e2f2a")
                else: c = rgb("523c2c") if dist_edge < 12 else INK
                _p1(px, W, H, x, y, c)
            else:
                # Forecastle deck planking matching terrain.png PLANK tiles exactly
                row = y % 8; plank = y // 8; long = (x + plank * 14) % 46; g = speck(x // 6, y, 7)
                c = rgb("40424c") if row == 7 or long == 0 else rgb("6b5f52") if row == 0 or g < .09 else rgb("9a7352") if g > .96 else rgb("6e5039")
                _p1(px, W, H, x, y, c)
    # Tall south hull sheer wall along the lower curved bow edge (giving 3D vertical ship freeboard)
    for x in range(42, W):
        t = (x - 42) / max(1.0, W - 42)
        y_rail = int(cy + (H * 0.44) * math.sqrt(min(1.0, t)))
        for dy in range(0, 32):
            yy = y_rail + dy
            if yy >= H - 2: break
            _p1(px, W, H, x, yy, _hull_shade(x, yy, y_rail, y_rail + 32, 31, crimson=True))
    # Massive iron-banded bowsprit jutting far west + carved gilded Sea-Dragon figurehead
    _line1(px, W, H, 78, cy - 6, 4, cy - 26, rgb("6e5039"), 10)
    _line1(px, W, H, 78, cy - 8, 5, cy - 28, rgb("9a7352"), 4)
    for bx in (20, 36, 52, 68):
        by = int(cy - 22 + (bx - 20) * 0.28)
        _rect1(px, W, H, bx, by, 3, 12, rgb("40424c"))
    # Carved gilded dragon head & sweeping mane under the bowsprit
    for y in range(cy - 18, cy + 20):
        for x in range(14, 54):
            dx, dy = (x - 36) / 18.0, (y - (cy + 1)) / 15.0
            if dx * dx + dy * dy <= 1.0:
                c = rgb("fff0b8") if dy < -0.5 else rgb("f0cf7c") if dy < 0.0 else rgb("d8a84a") if dy < 0.55 else rgb("a8772f")
                _p1(px, W, H, x, y, c)
    # Dragon snout, horns, glowing teal eye & flared crimson jaw
    _rect1(px, W, H, 6, cy - 4, 14, 8, rgb("f0cf7c")); _rect1(px, W, H, 8, cy + 4, 12, 4, rgb("c8483a"))
    _rect1(px, W, H, 18, cy - 7, 4, 4, R["glow"][0]); _rect1(px, W, H, 19, cy - 6, 2, 2, INK)
    _line1(px, W, H, 32, cy - 16, 46, cy - 30, rgb("f0cf7c"), 3); _line1(px, W, H, 36, cy - 12, 52, cy - 22, rgb("d8a84a"), 2)
    # Tattered crimson-and-gold imperial naval pennant hanging from bowsprit tip
    for i in range(28):
        sway = int(3 * math.sin(i * 0.35))
        _line1(px, W, H, 12 + i, cy - 18 + i // 4, 12 + i, cy + 8 - i // 3 + sway, rgb("c8483a") if i < 20 else rgb("d8a84a"))
    # Heavy hanging iron anchor chains & kelp drapes on bow hull
    for i in range(22):
        _p1(px, W, H, 54 + (i % 2), cy + 24 + i * 4, rgb("8f9ca6")); _p1(px, W, H, 55 + (i % 2), cy + 25 + i * 4, rgb("40424c"))
    for ky in (86, 152, 340, 410): _kelp_drape(px, W, H, 76 + abs(ky - cy) // 3, ky, 18, ky)
    out = outline(im)
    # Keep right joining edge seamless against the flagship's main deck planks
    opx = out.load()
    for y in range(20, H - 24):
        if opx[W - 1, y][:3] == INK and opx[W - 2, y][3] > 0: opx[W - 1, y] = opx[W - 2, y]
    return out

def flagship_stern_tower(south=False, lit=True):
    """Ornate imperial Chinese stern quarter-tower (104x172) flanking the flagship's east stern gangway."""
    W, H = 104, 172
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    # Lower curved hull wall matching HULL freeboard
    for x in range(8, W - 12):
        yt = 78; yb = H - 14 - max(0, (x - (W - 24)) * 1.4)
        for y in range(yt, int(yb)):
            _p1(px, W, H, x, y, _hull_shade(x, y, yt, yb, 77 if south else 71, crimson=True))
    # Two-tiered Chinese naval stern gallery (upper lookout pavilion + lower windowed gallery)
    _stern_castle(px, W, H, 12, 34, 72, 48, lit=lit)
    _stern_castle(px, W, H, 22, 8, 52, 32, lit=lit)
    # Hanging bronze stern lantern on the outer east eave
    q = R["glow"] if lit else R["iron"]
    _line1(px, W, H, 88, 44, 88, 54, rgb("d8a84a"), 2)
    _rect1(px, W, H, 84, 54, 9, 12, q[1]); _rect1(px, W, H, 86, 56, 3, 7, q[0])
    _rect1(px, W, H, 83, 52, 11, 2, rgb("a8772f")); _rect1(px, W, H, 83, 66, 11, 2, rgb("a8772f"))
    # Gilded imperial transom plaque & draped sea-kelp
    _rect1(px, W, H, 32, 92, 32, 12, rgb("8e2f2a")); _rect1(px, W, H, 33, 93, 30, 10, rgb("d8a84a")); _rect1(px, W, H, 35, 95, 26, 6, rgb("5f2126"))
    for kx in (20, 52, 78): _kelp_drape(px, W, H, kx, 82, 22, kx + (9 if south else 1))
    return _fleet_shadow(outline(im), W // 2, H - 12, W // 2 - 10, 8)

def mast(lit, mizzen=False):
    """Monumental Treasure-Ship mainmast (168x260) or companion mizzen mast (120x192) with bamboo-batten sails & ghost lantern."""
    W, H = (120, 192) if mizzen else (168, 260)
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    cx = W // 2
    # Diagonal hemp rigging shrouds & stays
    top_y = 34 if mizzen else 40
    _line1(px, W, H, cx, top_y, 12, H - 24, rgb("40424c"), 1); _line1(px, W, H, cx, top_y, W - 12, H - 24, rgb("40424c"), 1)
    _line1(px, W, H, cx, top_y + 38, 20, H - 20, rgb("5b5e68"), 1); _line1(px, W, H, cx, top_y + 38, W - 20, H - 20, rgb("5b5e68"), 1)
    # Billowing tattered bamboo-batten junk sails (two tiers on mainmast, one grand lugsail on mizzen)
    if mizzen:
        _junk_sail(px, W, H, cx, 58, 134, 42, 46, 29, ghostly=lit)
    else:
        _junk_sail(px, W, H, cx, 64, 140, 62, 66, 11, ghostly=lit)
        _junk_sail(px, W, H, cx, 148, 212, 52, 54, 19, ghostly=lit)
    # Heavy iron-hooped central timber mast & octagonal mast-step base
    mw = 9 if mizzen else 13
    for y in range(top_y - 6, H - 12):
        hoop = (y % 26) in (0, 1, 2)
        for dx in range(-mw // 2, mw // 2 + 1):
            if hoop:
                c = rgb("8f9ca6") if dx < 0 else rgb("40424c")
            else:
                c = INK if abs(dx) == mw // 2 else rgb("9a7352") if dx < -mw // 6 else rgb("6e5039") if dx < mw // 4 else rgb("3a3440")
            _p1(px, W, H, cx + dx, y, c)
    # Octagonal timber & bronze mast-step collar at deck base
    _rect1(px, W, H, cx - mw - 4, H - 20, mw * 2 + 8, 10, rgb("523c2c"))
    _rect1(px, W, H, cx - mw - 2, H - 21, mw * 2 + 4, 3, rgb("9a7352"))
    # Crow's nest lookout basket near top of mast
    ny = 48 if mizzen else 54; nw = 24 if mizzen else 32
    _rect1(px, W, H, cx - nw // 2, ny, nw, 10, rgb("6e5039"))
    _rect1(px, W, H, cx - nw // 2 - 2, ny - 1, nw + 4, 3, rgb("d8a84a"))
    for bx in range(cx - nw // 2 + 3, cx + nw // 2, 5): _line1(px, W, H, bx, ny + 2, bx, ny + 9, INK)
    # Heavy horizontal bamboo yardarms
    yards = [(58, 46)] if mizzen else [(64, 68), (148, 56)]
    for yy, arm in yards:
        _rect1(px, W, H, cx - arm, yy - 2, arm * 2, 5, rgb("6e5039"))
        _rect1(px, W, H, cx - arm, yy - 2, arm * 2, 2, rgb("9a7352"))
        _rect1(px, W, H, cx - arm, yy + 3, arm * 2, 1, INK)
    # Fluttering crimson-and-gold imperial swallowtail war pennant below masthead lantern
    py0 = 36 if mizzen else 40
    for i in range(34 if not mizzen else 26):
        w_ = max(2, 10 - i // 4); sy = int(2.5 * math.sin(i * 0.32))
        if i > (26 if not mizzen else 19) and abs(sy) < 1: continue  # swallowtail notch
        _line1(px, W, H, cx + mw // 2 + i, py0 + sy, cx + mw // 2 + i, py0 + w_ + sy, rgb("c8483a") if i % 6 else rgb("d8a84a"))
    # Ornate bronze pagoda masthead ghost lantern
    ly = 14 if mizzen else 16; lw = 16 if mizzen else 20; lh = 18 if mizzen else 22
    q = R["glow"] if lit else R["iron"]
    _rect1(px, W, H, cx - lw // 2 - 3, ly, lw + 6, 4, rgb("a8772f")); _rect1(px, W, H, cx - lw // 2 - 1, ly - 3, lw + 2, 3, rgb("d8a84a"))
    _rect1(px, W, H, cx - 2, ly - 6, 4, 3, rgb("f0cf7c"))
    _rect1(px, W, H, cx - lw // 2, ly + 4, lw, lh, q[1])
    _rect1(px, W, H, cx - lw // 2 + 3, ly + 6, lw // 2 - 2, lh - 5, q[0])
    _rect1(px, W, H, cx - lw // 2 - 2, ly + 4 + lh, lw + 4, 3, rgb("a8772f"))
    for rx in (cx - lw // 2, cx, cx + lw // 2 - 1): _line1(px, W, H, rx, ly + 4, rx, ly + 4 + lh, rgb("523c2c"))
    out = outline(im)
    # Composite soft spectral lantern halo behind the outlined masthead (zero dark ring artifact!)
    if lit:
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hpx = halo.load()
        gy = 24 if mizzen else 28; rad = 24 if mizzen else 32
        for y in range(max(0, gy - rad), min(H, gy + rad)):
            for x in range(max(0, cx - rad), min(W, cx + rad)):
                d = math.hypot(x - cx, y - gy) / rad
                if d < 1.0: hpx[x, y] = (127, 227, 204, int(82 * (1.0 - d) ** 1.8))
        halo.alpha_composite(out); out = halo
    return _fleet_shadow(out, cx, H - 10, mw + 10, 5)

def lantern(lit):
    """Ornate Ming naval bronze-and-timber hanging ghost lantern (32x64)."""
    W, H = 32, 64
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    # Weathered timber post, stone socket base & curved iron crane arm
    _rect1(px, W, H, 6, 9, 5, 49, rgb("6e5039")); _rect1(px, W, H, 7, 9, 2, 48, rgb("9a7352"))
    _rect1(px, W, H, 3, 55, 11, 5, rgb("5b5e68")); _rect1(px, W, H, 4, 54, 9, 2, rgb("8f9ca6"))
    _rect1(px, W, H, 6, 7, 17, 3, rgb("523c2c")); _rect1(px, W, H, 7, 6, 15, 1, rgb("9a7352"))
    _line1(px, W, H, 10, 16, 16, 10, rgb("40424c"), 2)
    # Pagoda bronze hood & glowing spectral glass housing
    q = R["glow"] if lit else R["iron"]
    _rect1(px, W, H, 19, 10, 2, 3, rgb("a8772f"))
    _rect1(px, W, H, 13, 13, 14, 3, rgb("a8772f")); _rect1(px, W, H, 15, 11, 10, 2, rgb("d8a84a"))
    _rect1(px, W, H, 15, 16, 10, 14, q[1]); _rect1(px, W, H, 17, 18, 4, 9, q[0])
    _rect1(px, W, H, 14, 30, 12, 3, rgb("a8772f")); _rect1(px, W, H, 19, 33, 2, 3, rgb("d8a84a"))
    out = outline(im)
    if lit:
        halo = Image.new("RGBA", (W, H), (0, 0, 0, 0)); hpx = halo.load()
        for y in range(2, 40):
            for x in range(4, 32):
                d = math.hypot(x - 20, y - 22) / 13.5
                if d < 1.0: hpx[x, y] = (127, 227, 204, int(76 * (1.0 - d) ** 1.7))
        halo.alpha_composite(out); out = halo
    return _fleet_shadow(out, 9, 59, 7, 3)

def anchor():
    """Heavy wrought-iron fluke anchor (56x68) with timber cross-stock, coiled rope & barnacles."""
    W, H = 56, 68
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    cx = W // 2
    # Iron ring at top
    for a in range(0, 360, 8):
        t = math.radians(a); _rect1(px, W, H, cx + math.cos(t) * 5 - 1, 9 + math.sin(t) * 5 - 1, 3, 3, rgb("8f9ca6") if math.sin(t) < 0 else rgb("40424c"))
    # Timber cross-stock banded in iron
    _rect1(px, W, H, 10, 17, 36, 6, rgb("6e5039")); _rect1(px, W, H, 10, 17, 36, 2, rgb("9a7352"))
    for bx in (14, 24, 32, 41): _rect1(px, W, H, bx, 17, 2, 6, rgb("40424c"))
    # Central iron shank
    _rect1(px, W, H, cx - 3, 14, 6, 42, rgb("5b5e68")); _rect1(px, W, H, cx - 2, 14, 2, 41, rgb("8f9ca6"))
    # Curved heavy iron arms & broad triangular flukes
    for a in range(18, 163, 2):
        t = math.radians(a)
        ax, ay = cx + math.cos(t) * 20, 38 + math.sin(t) * 19
        _rect1(px, W, H, ax - 2, ay - 2, 5, 5, rgb("5b5e68") if a < 90 else rgb("40424c"))
        _p1(px, W, H, ax - 1, ay - 2, rgb("8f9ca6"))
    # Broad arrow flukes
    for i in range(9):
        _line1(px, W, H, 8 + i, 44 - i, 4 + i, 48 - i // 2, rgb("8f9ca6") if i < 4 else rgb("40424c"), 2)
        _line1(px, W, H, 48 - i, 44 - i, 52 - i, 48 - i // 2, rgb("8f9ca6") if i < 4 else rgb("40424c"), 2)
    # Coiled hemp rope around shank & barnacle flecks
    for ry in (28, 34, 40): _line1(px, W, H, cx - 4, ry, cx + 4, ry + 3, rgb("d2c4a8"), 2)
    for bx, by in ((18, 52), (38, 50), (26, 46)): _rect1(px, W, H, bx, by, 3, 2, rgb("bcc5c8"))
    return _fleet_shadow(outline(im), cx, H - 8, 20, 5)

def crate(pearls):
    """Iron-bound nautical cargo crate (40x36) with weathered oak planking and glistening pearls."""
    W, H = 40, 36
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    _rect1(px, W, H, 5, 12, 30, 19, rgb("6e5039"))
    for y in (12, 18, 24, 30): _rect1(px, W, H, 5, y, 30, 1, INK)
    for y in (13, 19, 25): _rect1(px, W, H, 6, y, 28, 2, rgb("9a7352"))
    # Corner timber braces & iron corner straps
    _rect1(px, W, H, 5, 12, 4, 19, rgb("523c2c")); _rect1(px, W, H, 31, 12, 4, 19, rgb("3a3440"))
    _rect1(px, W, H, 18, 12, 3, 19, rgb("523c2c"))
    for cx_ in (6, 32):
        for cy_ in (14, 27): _rect1(px, W, H, cx_, cy_, 2, 2, rgb("8f9ca6"))
    if pearls:
        for px_, py_ in ((10, 11), (15, 9), (20, 10), (25, 9), (29, 11), (18, 7), (23, 7)):
            _rect1(px, W, H, px_ - 2, py_ - 2, 5, 5, rgb("bcc5c8"))
            _rect1(px, W, H, px_ - 1, py_ - 1, 3, 3, rgb("e4e6e0"))
            _p1(px, W, H, px_ - 1, py_ - 1, (255, 255, 255))
    return _fleet_shadow(outline(im), W // 2, H - 5, 16, 4)

def pearl_lamp():
    p = Pen(12, 22); p.line((6, 20), (6, 9), R["wood"][1], 1); p.blob(6, 20, 3, 1.2, R["grey"]); p.blob(6, 6, 4, 4, R["white"]); p.dot(5, 4, (255, 255, 255)); p.line((3, 10), (9, 10), R["gold"][1]); return p.done()
def chair():
    p = Pen(38, 42); c = R["iron"]
    for x in half(5, 33):
        t = 4 + abs(x - 19) * .4
        for y in half(int(t), 26): p.fine(x, y, c[0] if x < 11 or y < t + 2 else c[1] if x < 27 else c[2])
    p.rect(3, 22, 32, 5, c[0]); p.rect(3, 27, 32, 12, c[1]); p.rect(27, 27, 8, 12, c[2]); p.rect(2, 16, 5, 11, c[0]); p.rect(31, 16, 5, 11, c[2]); p.rect(11, 10, 16, 1, c[2]); p.rect(14, 14, 10, 1, c[2])
    for x in (5, 9, 24, 30): p.dot(x, 26, R["green"][0]); p.dot(x + 1, 26, R["green"][1]); p.dot(x, 27, R["green"][1])
    return p.done()
def mural():
    p = Pen(58, 38); p.rect(1, 1, 56, 36, R["cream"][2]); p.rect(3, 3, 52, 32, R["cream"][1])
    p.rect(16, 5, 7, 24, R["navy"][2]); p.rect(16, 5, 2, 24, R["navy"][0]); p.rect(38, 17, 3, 12, R["navy"][2])
    for y in (8, 16, 25): p.rect(16, y, 7, 1, R["gold"][1])
    for k in range(3):
        for x in half(4, 54): p.fine(x, 28 + k * 2 + math.sin(x * .5 + k) * 1.2, R["blue"][k])
    p.blob(8, 11, 3, 3, R["red"]); p.line((8, 14), (8, 20), R["red"][2]); p.line((8, 15), (13, 12), R["red"][2])   # a monkey reaches for the great one
    for x, y in ((30, 6), (47, 9), (33, 22)): p.dot(x, y, R["cream"][2]); p.dot(x + 1, y + 1, R["cream"][2])
    return p.done()
def stairs():
    p = Pen(48, 40)
    for i in range(6):
        y = 34 - i * 6; w = 44 - i * 3; p.rect(24 - w // 2, y - 5, w, 6, R["cream"][1]); p.rect(24 - w // 2, y - 5, w, 2, R["cream"][0]); p.rect(24 - w // 2, y, w, 1, R["cream"][2])
    p.rect(16, 0, 16, 5, INK); return p.done()
def rail():
    """Ornate imperial flagship bulwark railing (32x32, seamlessly tileable horizontally)."""
    W, H = 32, 32
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    # Continuous crimson-lacquered upper rail & gilded trim
    _rect1(px, W, H, 0, 5, W, 1, INK)
    _rect1(px, W, H, 0, 6, W, 3, rgb("c8483a")); _rect1(px, W, H, 0, 6, W, 1, rgb("e07b5f"))
    _rect1(px, W, H, 0, 9, W, 2, rgb("8e2f2a")); _rect1(px, W, H, 0, 11, W, 1, INK)
    # Lower horizontal timber stringer
    _rect1(px, W, H, 0, 21, W, 4, rgb("6e5039")); _rect1(px, W, H, 0, 21, W, 1, rgb("9a7352")); _rect1(px, W, H, 0, 25, W, 1, INK)
    # Heavy carved balusters with brass bosses
    for bx in (4, 14, 24):
        _rect1(px, W, H, bx, 11, 5, 18, rgb("6e5039")); _rect1(px, W, H, bx + 1, 11, 2, 17, rgb("9a7352"))
        _rect1(px, W, H, bx, 11, 1, 18, INK); _rect1(px, W, H, bx + 4, 11, 1, 18, INK); _rect1(px, W, H, bx, 28, 5, 1, INK)
        _rect1(px, W, H, bx + 1, 7, 3, 2, rgb("f0cf7c"))
    return im
def toll_gate():                                        # seen along its length: a striped bar between two posts
    p = Pen(16, 46)
    for y in range(8, 42): p.rect(6, y, 4, 1, R["red"][1] if y // 5 % 2 else (228, 230, 224))
    for y in (2, 36): p.rect(4, y, 8, 8, R["gold"][1]); p.rect(4, y, 8, 2, R["gold"][0]); p.rect(6, y + 3, 4, 3, INK)
    return p.done()
def vault_gate():                                       # seen from the front: two bronze-bound jade leaves across the Treasury stairs
    p = Pen(52, 34)
    for x0 in (1, 44):
        p.rect(x0, 5, 7, 28, R["cream"][1]); p.rect(x0, 5, 2, 28, R["cream"][0]); p.rect(x0, 2, 7, 4, R["gold"][1]); p.rect(x0, 2, 7, 1, R["gold"][0]); p.rect(x0, 30, 7, 3, R["iron"][2])
    for x0 in (8, 27):
        p.rect(x0, 8, 17, 25, R["jade"][2]); p.rect(x0 + 2, 11, 13, 19, R["jade"][1]); p.rect(x0 + 2, 11, 13, 1, R["jade"][0])
        for y in (8, 19, 31): p.rect(x0, y, 17, 2, R["gold"][1]); p.rect(x0, y, 17, 1, R["gold"][0])
        for y in (14, 25): p.dot(x0 + 4, y, R["gold"][0]); p.dot(x0 + 12, y, R["gold"][0])
    p.rect(25, 8, 2, 25, INK); p.blob(26, 20, 5, 5, R["gold"]); p.blob(26, 20, 2, 2, R["glow"])
    return p.done()
def hatch():
    """Iron-bound flagship companionway hatch (72x64) descending into the dark hold."""
    W, H = 72, 64
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0)); px = im.load()
    # Heavy raised oak coaming frame with iron corner brackets
    _rect1(px, W, H, 4, 4, W - 8, H - 8, rgb("6e5039"))
    _rect1(px, W, H, 4, 4, W - 8, 5, rgb("9a7352")); _rect1(px, W, H, 4, H - 9, W - 8, 5, rgb("523c2c"))
    for bx, by in ((5, 5), (W - 13, 5), (5, H - 13), (W - 13, H - 13)):
        _rect1(px, W, H, bx, by, 8, 8, rgb("40424c")); _rect1(px, W, H, bx + 2, by + 2, 3, 3, rgb("8f9ca6"))
    # Deep shadowed hold opening + heavy oak companionway ladder rungs
    _rect1(px, W, H, 13, 13, W - 26, H - 20, rgb("1d1924"))
    _rect1(px, W, H, 13, 13, W - 26, 4, rgb("2d3149"))
    _rect1(px, W, H, 16, 17, 4, H - 25, rgb("523c2c")); _rect1(px, W, H, W - 20, 17, 4, H - 25, rgb("523c2c"))
    for i in range(4):
        ry = 21 + i * 10
        _rect1(px, W, H, 18, ry, W - 36, 4, rgb("6e5039")); _rect1(px, W, H, 18, ry, W - 36, 2, rgb("9a7352"))
    return outline(im)
def shells(k):
    p = Pen(10, 8)
    if k == 0:
        for a in range(5): t = math.radians(-90 + a * 72); p.line((5, 4), (5 + math.cos(t) * 3.4, 4 + math.sin(t) * 3), R["red"][0])
        p.dot(5, 4, R["gold"][0])
    elif k == 1: p.blob(5, 4, 3, 2.4, R["pink"]); p.line((5, 6), (3, 3), R["pink"][2]); p.line((5, 6), (6, 2), R["pink"][2])
    else: p.blob(4, 5, 2.6, 2, R["cream"]); p.dot(7, 4, R["cream"][2]); p.dot(8, 3, R["cream"][1])
    return p.done()

def heart_pillar(lit):
    p = Pen(32, 68); p.blob(16, 62, 13, 4.5, R["gold"]); c = R["iron"]
    for x in half(8, 24): p.hair((x, 12), (x, 60), c[0] if 9.5 <= x < 12 else c[1] if x < 18.5 else c[2])
    for y in (14, 26, 40, 54): p.rect(6, y, 20, 3, R["gold"][1]); p.rect(6, y, 8, 1, R["gold"][0])
    p.blob(16, 10, 9, 4.5, R["gold"]); p.blob(16, 8, 4.5, 4.5, R["glow"] if lit else R["jade"])
    if lit:
        for y in (20, 33, 47): p.rect(10, y, 12, 3, R["glow"][1]); p.rect(11, y, 5, 1, R["glow"][0])
    else: p.rect(13, 32, 6, 6, INK)
    return p.done()
def abyssal_vent():
    p = Pen(24, 24); p.blob(12, 18, 10, 4.5, R["navy"]); p.blob(12, 14, 7, 5, R["iron"])
    p.blob(12, 10, 4.5, 2.5, R["glow"]); p.dot(11, 9, (255, 255, 255)); p.dot(14, 6, R["glow"][0]); p.dot(10, 4, R["glow"][1])
    return p.done()
def jade_lantern():
    p = Pen(16, 32); p.line((8, 30), (8, 12), R["gold"][1], 2); p.blob(8, 30, 4.5, 1.8, R["jade"])
    p.rect(4, 5, 8, 8, R["glow"][1]); p.rect(5, 6, 3, 5, R["glow"][0]); p.rect(3, 3, 10, 2, R["gold"][1]); p.rect(3, 13, 10, 2, R["gold"][2])
    return p.done()
def ruin_arch():
    w, h = 112, 82; p = Pen(w, h)
    for x0 in (12, 86):
        for x in range(x0, x0 + 14): p.line((x, 22), (x, h - 6), R["jade"][0] if x < x0 + 4 else R["jade"][1] if x < x0 + 10 else R["jade"][2])
        p.blob(x0 + 7, h - 5, 10, 4, R["iron"], True)
    p.rect(10, 14, 92, 10, R["jade"][1]); p.rect(10, 14, 92, 3, R["jade"][0]); p.rect(16, 24, 80, 4, R["gold"][1])
    for x in range(44, 68): p.rect(x, 12, 1, 6, INK if (x % 7 == 0) else R["navy"][2])   # cracked crown
    for x in (20, 92): p.blob(x, 20, 3, 3, R["glow"])
    return p.done()
def vault_door():
    """Massive bronze-and-jade vault entrance built into a stone shrine wall."""
    p = Pen(64, 58)
    # Stone facade & jade tiled roof eaves
    p.rect(2, 16, 60, 40, R["iron"][2]); p.rect(4, 18, 56, 36, R["iron"][1]); p.rect(4, 18, 56, 4, R["iron"][0])
    p.rect(0, 8, 64, 10, R["jade"][2]); p.rect(2, 5, 60, 7, R["jade"][1]); p.rect(6, 2, 52, 4, R["jade"][0]); p.rect(0, 16, 64, 2, R["gold"][1])
    # Flanking stone pilasters
    for x0 in (4, 52):
        p.rect(x0, 18, 8, 36, R["cream"][2]); p.rect(x0, 18, 3, 36, R["cream"][0]); p.rect(x0, 20, 8, 2, R["gold"][1]); p.rect(x0, 50, 8, 4, R["iron"][2])
    # Deep recessed bronze-and-jade double vault doors with stone steps
    p.rect(14, 22, 36, 32, INK); p.rect(16, 24, 15, 28, R["navy"][1]); p.rect(33, 24, 15, 28, R["navy"][1])
    p.rect(18, 26, 11, 24, R["jade"][2]); p.rect(35, 26, 11, 24, R["jade"][2])
    p.rect(16, 24, 32, 2, R["gold"][1]); p.rect(16, 37, 32, 2, R["gold"][1]); p.rect(16, 50, 32, 2, R["gold"][1])
    p.blob(32, 38, 6, 6, R["gold"]); p.blob(32, 38, 3, 3, R["glow"])
    p.rect(12, 53, 40, 4, R["cream"][1]); p.rect(12, 53, 40, 1, R["cream"][0])
    return p.done()
def vault_stairs_s():
    """Grand jade-and-stone staircase descending south into the Dragon Treasury."""
    p = Pen(48, 44)
    # Stone balustrades on west and east
    for x0 in (0, 38):
        p.rect(x0, 2, 10, 40, R["cream"][1]); p.rect(x0, 2, 10, 4, R["jade"][1]); p.rect(x0, 2, 10, 2, R["jade"][0])
        p.rect(x0 + 1, 6, 8, 2, R["gold"][1]); p.rect(x0 + 1, 38, 8, 4, R["iron"][2])
    # Descending stone steps getting darker southward into the vault shadow
    for i in range(6):
        y = 4 + i * 6
        col = R["cream"] if i < 2 else R["blue"] if i < 4 else R["navy"]
        p.rect(10, y, 28, 6, col[1]); p.rect(10, y, 28, 2, col[0]); p.rect(10, y + 5, 28, 1, INK)
    p.rect(10, 38, 28, 6, INK)
    return p.done()
def sluice_tunnel_e():
    """East-facing jade-and-basalt sluice tunnel set flush into the Trench cliff."""
    p = Pen(38, 48)
    p.rect(6, 4, 30, 40, R["navy"][1]); p.rect(10, 2, 26, 44, R["iron"][2])
    p.rect(4, 8, 14, 32, R["jade"][1]); p.rect(4, 8, 14, 3, R["jade"][0]); p.rect(4, 11, 14, 2, R["gold"][1])
    p.rect(8, 13, 22, 24, INK)
    for y in (16, 24, 32): p.dot(6, y, R["glow"][0])
    p.rect(2, 36, 10, 4, R["blue"][1])
    return p.done()
def drain_culvert_w():
    """Drainage culvert embedded in the western Night Market cliff (walk west into it)."""
    p = Pen(38, 46)
    p.rect(2, 4, 28, 38, R["navy"][1]); p.rect(2, 2, 24, 42, R["iron"][2])
    p.rect(18, 8, 14, 30, R["iron"][1]); p.rect(18, 8, 14, 3, R["grey"][0])
    p.rect(10, 13, 20, 24, INK)
    for y in (15, 21, 29, 34): p.line((12, y), (28, y), R["iron"][0], 1)
    p.line((18, 14), (22, 25), R["iron"][0], 1)
    p.rect(24, 36, 12, 4, R["blue"][2])
    return p.done()
def weapon_pedestal(kind, pack=None, peaks=None):
    """Ornate jade-and-gold Dragon Vault weapon rack displaying the actual legendary weapon sprite."""
    p = Pen(26, 36)
    # Stepped golden base & carved sea-jade plinth
    p.rect(2, 31, 22, 4, R["gold"][1]); p.rect(2, 31, 22, 1, R["gold"][0]); p.rect(2, 34, 22, 1, R["gold"][2])
    p.rect(4, 25, 18, 6, R["jade"][1]); p.rect(4, 25, 18, 2, R["jade"][0]); p.rect(4, 30, 18, 1, R["jade"][2])
    # Gold corner clasps on the jade plinth
    for cx in (4, 20): p.rect(cx, 25, 2, 6, R["gold"][1]); p.rect(cx, 25, 2, 1, R["gold"][0])
    # Central ward inlay gem on plinth front (lit when holding a weapon, dim when empty)
    gem = R["glow"][0] if kind != "empty" else R["iron"][2]
    p.rect(11.5, 27, 3, 2.5, R["gold"][2]); p.rect(12, 27.5, 2, 1.5, gem)
    # Twin carved bronze/iron rack posts (left lower, right higher to cradle a 45-degree displayed weapon)
    # Horizontal decorative crossbar & center gold medallion
    p.rect(7, 21, 12, 2, R["navy"][1]); p.rect(7, 21, 12, .5, R["jade"][0])
    p.rect(11.5, 20.5, 3, 3, R["gold"][1]); p.rect(12, 21, 2, 2, R["gold"][0])
    # Left post (x=6..8, y=16..25) & Right post (x=18..20, y=10..25)
    p.rect(6, 16, 2, 9, R["iron"][2]); p.rect(6.5, 16, 1, 9, R["iron"][1])
    p.rect(18, 10, 2, 15, R["iron"][2]); p.rect(18.5, 10, 1, 15, R["iron"][1])
    # Gold base collars where posts meet plinth
    p.rect(5.5, 24, 3, 1.5, R["gold"][1]); p.rect(17.5, 24, 3, 1.5, R["gold"][1])
    # Back horns of the golden U-shaped weapon cradles
    p.rect(5.5, 14.5, 3, 2, R["gold"][1]); p.rect(5.5, 14.5, 1, 1.5, R["gold"][0]); p.rect(7.5, 14.5, 1, 1.5, R["gold"][0])
    p.rect(17.5, 8.5, 3, 2, R["gold"][1]); p.rect(17.5, 8.5, 1, 1.5, R["gold"][0]); p.rect(19.5, 8.5, 1, 1.5, R["gold"][0])
    base = p.done()
    if kind == "empty":
        return base

    # Soft translucent ward aura behind the displayed legendary weapon
    glow_col = {"halberd": rgb("e07b5f"), "staff": rgb("90c6aa"), "cudgel": rgb("f0cf7c")}[kind]
    aura = Image.new("RGBA", base.size, (0, 0, 0, 0))
    aq = aura.load()
    cx, cy = 26, 24
    for y in range(4, 46):
        for x in range(4, 48):
            d = math.hypot((x - cx) / 18.0, (y - cy) / 17.0)
            if d < 1.0:
                a = int((1.0 - d) ** 1.8 * 85)
                aq[x, y] = glow_col + (a,)
    base.alpha_composite(aura)

    # Composite the actual crisp 32x32 item icon onto the twin golden cradles
    icon_paths = {
        "halberd": pack / "icons/weapons/guandao.png" if pack else None,
        "staff": pack / "icons/weapons/jade_blade_sword.png" if pack else None,
        "cudgel": peaks / "32x32/icons/artifacts/ruyi_sceptre.png" if peaks else None,
    }
    ip = icon_paths.get(kind)
    if ip and ip.exists():
        ic = Image.open(ip).convert("RGBA")
        # Extend the Tide-Splitter Halberd's iron-and-gold polearm haft down-left past the cradle
        if kind == "halberd":
            haft = Image.new("RGBA", base.size, (0, 0, 0, 0))
            hq = haft.load()
            for t in range(11):
                hx, hy = 15 - t, 31 + t
                for dx, dy, c in ((0, -1, INK), (1, 0, INK), (-1, 0, INK), (0, 1, INK), (0, 0, R["gold"][1] if t in (0, 1, 9, 10) else R["iron"][1])):
                    if 0 <= hx + dx < base.width and 0 <= hy + dy < base.height:
                        if c != INK or hq[hx + dx, hy + dy][3] == 0:
                            hq[hx + dx, hy + dy] = c + (255,)
            base.alpha_composite(haft)
        # Position icon cleanly spanning left cradle (14,31) to right cradle (38,19)
        ox, oy = {"halberd": (11, 5), "staff": (10, 7), "cudgel": (10, 7)}[kind]
        base.alpha_composite(ic, (ox, oy))
        # Draw crisp front golden cradle clasps overlapping the shaft so the weapon sits IN the rack
        clasp = Image.new("RGBA", base.size, (0, 0, 0, 0))
        cq = clasp.load()
        for fx, fy in ((12, 31), (36, 19)):
            for dy in range(3):
                for dx in range(4):
                    col = R["gold"][0] if dy == 0 else R["gold"][1] if dy == 1 else INK
                    cq[fx + dx, fy + dy] = col + (255,)
        base.alpha_composite(clasp)
    return base
def sky_chart():
    p = Pen(32, 40); p.rect(4, 6, 24, 28, R["gold"][1]); p.rect(6, 8, 20, 24, R["navy"][1])
    p.blob(16, 17, 6, 6, R["glow"]); p.blob(16, 17, 4, 4, R["navy"]); p.dot(16, 17, R["gold"][0])
    for x, y in ((10, 12), (22, 11), (11, 24), (21, 25), (16, 27)): p.dot(x, y, R["glow"][0])
    p.rect(2, 34, 28, 4, R["iron"][1]); return p.done()
def treasure_pile():
    p = Pen(30, 22)
    p.blob(15, 16, 12, 5, R["gold"]); p.blob(10, 14, 6, 4, R["gold"]); p.blob(20, 14, 6, 4, R["gold"]); p.blob(15, 11, 5, 4, R["gold"])
    for x, y, c in ((8, 13, "white"), (12, 10, "glow"), (17, 11, "red"), (21, 13, "white"), (14, 15, "jade"), (18, 16, "glow"), (11, 16, "red")):
        p.blob(x, y, 1.8, 1.5, R[c]); p.dot(x, y - 1, (255, 255, 255))
    return p.done()
def empty_socket():
    p = Pen(36, 26)
    p.blob(18, 15, 15, 8.5, R["iron"], True); p.blob(18, 14, 11, 6, R["gold"]); p.blob(18, 14, 7.5, 4, [INK] * 3)
    for dx, dy in ((-12, 2), (11, -3), (6, 6), (-8, -5)): p.line((18 + dx * .6, 14 + dy * .6), (18 + dx, 14 + dy), INK)
    p.dot(14, 10, R["glow"][0]); p.dot(22, 18, R["glow"][0])
    return p.done()
def armor_stand():
    p = Pen(20, 32); p.line((10, 29), (10, 6), R["wood"][1], 2); p.blob(10, 29, 5, 2, R["iron"])
    p.rect(5, 10, 10, 11, R["jade"][1]); p.rect(5, 10, 10, 2, R["gold"][0]); p.rect(4, 10, 3, 5, R["gold"][1]); p.rect(13, 10, 3, 5, R["gold"][1])
    p.rect(6, 15, 8, 2, R["gold"][1]); p.blob(10, 6, 4, 3.5, R["gold"]); p.dot(10, 5, R["red"][0])
    return p.done()
def dragon_throne():
    """Imperial Jade & Gold Dragon Throne on a two-step dais (56 x 54 px)."""
    p = Pen(56, 54)
    # Two-step white-jade & gold dais
    p.rect(2, 42, 52, 10, R["white"][1]); p.rect(2, 42, 52, 2, R["white"][0]); p.rect(2, 50, 52, 2, R["blue"][1])
    p.rect(8, 36, 40, 8, R["white"][0]); p.rect(8, 42, 40, 2, R["gold"][1])
    p.rect(18, 43, 20, 9, R["red"][1]); p.rect(18, 43, 2, 9, R["gold"][0]); p.rect(36, 43, 2, 9, R["gold"][0])
    # High golden carved dragon-screen backrest (屏风龙椅)
    p.rect(10, 8, 36, 28, R["gold"][2]); p.rect(12, 10, 32, 24, R["jade"][2]); p.rect(14, 12, 28, 20, R["jade"][1])
    # Gold dragon crest & pearl emblem at top of backrest
    p.blob(28, 8, 8, 5, R["gold"]); p.blob(28, 17, 4, 4, R["gold"]); p.dot(28, 17, R["glow"][0])
    for sx in (-1, 1):
        p.line((28 + sx * 4, 15), (28 + sx * 12, 12), R["gold"][0], 2)
        p.line((28 + sx * 12, 12), (28 + sx * 14, 22), R["gold"][1], 2)
        p.rect(28 + sx * 16 - 2, 6, 4, 5, R["gold"][0])
    # Crimson silk throne seat & carved dragon armrests
    p.rect(15, 29, 26, 9, R["red"][1]); p.rect(16, 29, 24, 3, R["red"][0]); p.rect(16, 36, 24, 2, R["gold"][0])
    p.rect(11, 25, 5, 13, R["gold"][1]); p.rect(12, 24, 3, 4, R["gold"][0])
    p.rect(40, 25, 5, 13, R["gold"][1]); p.rect(41, 24, 3, 4, R["gold"][0])
    return p.done()
def throne_carpet():
    """Imperial crimson-and-gold brocade carpet runner (48 x 32 px, flat)."""
    p = Pen(48, 32)
    p.rect(0, 0, 48, 32, R["red"][2]); p.rect(2, 0, 44, 32, R["red"][1])
    p.rect(3, 0, 2, 32, R["gold"][1]); p.rect(43, 0, 2, 32, R["gold"][1])
    for y in (4, 12, 20, 28):
        p.dot(4, y, R["gold"][0]); p.dot(44, y, R["gold"][0])
        p.line((18, y), (30, y), R["red"][0])
    p.blob(24, 16, 6, 4, R["red"]); p.dot(24, 16, R["gold"][0])
    return p.done(False)
def bookshelf_jade():
    """Imperial jade scroll rack packed with golden & ivory scrolls (32 x 36 px)."""
    p = Pen(32, 36)
    p.rect(2, 4, 28, 30, R["wood"][2]); p.rect(4, 6, 24, 26, R["navy"][2])
    p.rect(1, 2, 30, 3, R["jade"][1]); p.rect(2, 2, 28, 1, R["gold"][0])
    for sy in (11, 18, 25):
        p.rect(4, sy, 24, 2, R["wood"][0])
        for sx in range(6, 26, 4):
            c = R["cream"][0] if (sx + sy) % 3 else R["gold"][0] if (sx + sy) % 2 else R["jade"][0]
            p.rect(sx, sy - 4, 3, 4, c); p.dot(sx + 1, sy - 4, R["red"][1])
    return p.done()
def war_table():
    """Tactical sea-chart table for the Garrison Command Hall (48 x 30 px)."""
    p = Pen(48, 30)
    p.rect(4, 20, 4, 8, R["wood"][2]); p.rect(40, 20, 4, 8, R["wood"][2])
    p.rect(2, 6, 44, 16, R["wood"][1]); p.rect(4, 8, 40, 12, R["blue"][2])
    p.blob(14, 14, 6, 4, R["cream"]); p.blob(34, 13, 7, 4, R["jade"])
    p.line((20, 14), (27, 14), R["glow"][0])
    for fx, fy, c in ((13, 12, "red"), (33, 11, "gold"), (36, 15, "gold"), (23, 13, "red")):
        p.line((fx, fy), (fx, fy - 4), R["white"][0]); p.rect(fx + 1, fy - 4, 3, 2, R[c][0])
    return p.done()

def coral_planter():
    p = Pen(24, 28); p.rect(5, 18, 14, 8, R["jade"][1]); p.rect(4, 16, 16, 3, R["gold"][1]); p.rect(6, 24, 12, 2, R["jade"][2])
    p.line((12, 16), (9, 7), R["red"][1], 2); p.line((12, 16), (16, 8), R["red"][1], 2); p.line((12, 16), (12, 5), R["gold"][0], 2)
    for x, y in ((8, 6), (16, 7), (12, 4), (10, 10), (15, 11)): p.blob(x, y, 2, 1.8, R["pink"])
    return p.done()

REEF = ramp("bcc5c8 8f9ca6 5b5e68 40424c", "8aaeb3 6f97a0 456b78 2d3149") | ramp("9bb07a 80995f 68834e 557046 46603f", "e3a3b0 b96c84 5fa58c 3f7a68 456b78")
PALACE_BLDG = (ramp("e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 2d3149")
               | ramp("9a7352 6e5039 837665 6b5f52", "8aaeb3 6f97a0 58818c 456b78")
               | ramp("e8dcc4 d2c4a8 b8aa8f", "e4e6e0 bcd0c8 8aaeb3"))
def props(peaks, out, pack=None):
    P = lambda n: Image.open(peaks / "32x32/props/peak" / f"{n}.png")
    def tint(name, col): im = P(name); return swap(im, {c: rgb(col.split()[min(3, i)]) for i, c in enumerate(rgb(h) for h in "9a7352 6e5039 6b5f52 40424c".split())} | ramp("9bb07a 80995f 68834e 557046 46603f", "9d9079 837665 6b5f52 6b5f52 40424c"))
    def tree(light, mid, dark):                         # the pack's dead tree is mostly ink: colour the branches, then draw a new ink line round them
        im = tint("dead_tree", f"{light} {mid} {dark} {dark}"); q = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if q[x, y][3] and sum(q[x, y][:3]) < 130: q[x, y] = (*rgb(light if (x + y) % 5 == 0 else mid if y < im.height * .6 else dark), 255)
        return outline(im)
    made = {"coral_tree_red": tree("e07b5f", "c8483a", "8e2f2a"), "coral_tree_white": tree("e4e6e0", "bcc5c8", "8f9ca6"), "toll_gate": toll_gate(), "vault_gate": vault_gate(),
            "coral_red_a": coral(1, 24, 26, R["red"]), "coral_red_b": coral(7, 30, 30, R["red"]), "coral_white_a": coral(2, 24, 26, R["white"]), "coral_white_b": coral(9, 30, 30, R["white"]),
            "coral_gold": coral(3, 20, 20, R["gold"]), "coral_pink": coral(12, 20, 18, R["pink"]), "coral_fan_red": fan(R["red"]), "coral_fan_white": fan(R["white"]), "coral_fan_pink": fan(R["pink"], 18, 18),
            "kelp_tall": kelp(1, 20, 44, 3), "kelp_mid": kelp(2, 18, 30, 3), "kelp_short": kelp(3, 14, 14, 3), "coral_arch": arch(), "giant_clam": clam(),
            "iron_pillar": pillar(False), "iron_pillar_turned": pillar(True), **fleet_props(), "pearl_lamp": pearl_lamp(),
            "stone_chair": chair(), "cave_mural": mural(), "tide_stairs": stairs(), "starfish": shells(0), "sea_shell": shells(1), "sea_snail": shells(2),
            "heart_pillar": heart_pillar(False), "heart_pillar_lit": heart_pillar(True), "abyssal_vent": abyssal_vent(), "jade_lantern": jade_lantern(),
            "ruin_arch": ruin_arch(), "vault_door": vault_door(), "vault_stairs_s": vault_stairs_s(), "sluice_tunnel_e": sluice_tunnel_e(), "drain_culvert_w": drain_culvert_w(), "sky_chart_stele": sky_chart(),
            "treasure_pile": treasure_pile(), "empty_socket": empty_socket(), "armor_stand": armor_stand(), "coral_planter": coral_planter(),
            "dragon_throne": dragon_throne(), "throne_carpet": throne_carpet(), "bookshelf_jade": bookshelf_jade(), "war_table": war_table()}
    for n in ("boulder_a", "boulder_b", "rock_spire_small", "rock_spire_medium", "rock_spire_tall", "beast_skull", "giant_sword", "cliff_altar", "cairn"):
        made["reef_" + n.replace("rock_", "")] = swap(P(n), REEF)
    for n in ("boulder_a", "boulder_b", "boulder_mossy", "rock_spire_small", "rock_spire_medium", "rock_spire_tall"): made["cave_" + n.replace("rock_", "")] = P(n).convert("RGBA")
    for n, im in made.items(): im.save(out / f"{n}.png")
def palace_wing(h, east=False):
    """North-south Siheyuan side wing (西厢房 / 东厢房): unified jade-and-white Dragon Palace palette."""
    w = 34; p = Pen(w, h)
    ry1 = h - 20
    p.roof(2, 4, w - 4, ry1 - 4, across=True)
    # Shadowed inner eave overhang & sea-jade veranda facing the courtyard
    p.rect(w - 6, 6, 4, ry1 - 7, R["navy"][2])
    for y in range(10, ry1 - 4, 16):
        p.rect(w - 5, y, 3, 2, R["jade"][1])
        if y + 10 < ry1 - 2:
            p.rect(w - 4, y + 4, 2, 6, R["white"][0])
    mid = (6 + ry1) // 2
    p.rect(w - 5, mid - 5, 4, 10, R["blue"][2]); p.rect(w - 4, mid - 4, 2, 8, R["jade"][1])
    p.rect(2, 4, 2, ry1 - 4, R["navy"][2])
    # North-south main ridge beam + gold finials
    p.rect(15, 2, 4, ry1 - 1, R["white"][1]); p.rect(16, 2, 2, ry1 - 1, R["white"][0])
    p.rect(14, 1, 6, 3, R["gold"][1]); p.rect(15, 1, 4, 2, R["gold"][0])
    p.rect(14, ry1 - 2, 6, 3, R["gold"][1]); p.rect(15, ry1 - 2, 4, 2, R["gold"][0])
    for cx in (1, w - 4): p.rect(cx, 3, 3, 2, R["gold"][0]); p.rect(cx, ry1 - 2, 3, 2, R["gold"][0])
    # South gable wall (山墙): white-jade plaster + slate plinth
    p.plaster(3, ry1 + 1, w - 6, 15)
    p.rect(3, ry1 + 1, 2, 15, rgb("bcd0c8")); p.rect(w - 5, ry1 + 1, 2, 15, rgb("bcd0c8"))
    p.line((3, ry1 + 1), (16, ry1 - 2), R["navy"][2], 2); p.line((w - 4, ry1 + 1), (17, ry1 - 2), R["navy"][2], 2)
    p.stone(3, h - 5, w - 6, 4); p.rect(3, h - 1.5, w - 6, .5, R["navy"][2])
    p.lattice(w / 2 - 4, ry1 + 4, 8, 5)
    im = p.done()
    return im.transpose(Image.FLIP_LEFT_RIGHT) if east else im

def palace_back_hall(w=64):
    """East-west Siheyuan reverse/street hall (倒座房): unified jade roof + white-jade plaster wall."""
    h = 44; p = Pen(w, h)
    p.roof(3, 5, w - 6, 18)
    p.rect(3, 3, w - 6, 3, R["white"][1]); p.rect(4, 3, w - 8, 2, R["white"][0])
    p.rect(2, 1, 5, 4, R["gold"][1]); p.rect(3, 1, 3, 2, R["gold"][0])
    p.rect(w - 7, 1, 5, 4, R["gold"][1]); p.rect(w - 6, 1, 3, 2, R["gold"][0])
    p.rect(1, 21, w - 2, 3, R["navy"][2]); p.rect(1, 20, 4, 2, R["gold"][0]); p.rect(w - 5, 20, 4, 2, R["gold"][0])
    p.plaster(4, 24, w - 8, 15)
    p.rect(4, 24, 3, 15, R["blue"][1]); p.rect(w - 7, 24, 3, 15, R["blue"][1])
    nwin = 3 if w >= 60 else 2
    step = (w - 18) // nwin
    for i in range(nwin):
        wx = 10 + i * step + (step - 8) // 2
        p.lattice(wx, 27, 8, 6); p.rect(wx - 1, 33, 10, 1, R["blue"][1])
    p.stone(3, 38, w - 6, 4); p.rect(3, 41.5, w - 6, 1, R["navy"][2])
    eaves(p, w, 21)
    return p.done()

def palace_zhengfang():
    """Main north Siheyuan hall (正房, 5 tiles wide): unified jade roof, jade-slate pillars, gold plaque & stone steps."""
    w, h = 80, 50; p = Pen(w, h)
    p.roof(3, 5, w - 6, 19)
    p.rect(4, 3, w - 8, 3, R["white"][1]); p.rect(5, 3, w - 10, 2, R["white"][0])
    p.rect(2, 1, 6, 4, R["gold"][1]); p.rect(3, 1, 4, 2, R["gold"][0])
    p.rect(w - 8, 1, 6, 4, R["gold"][1]); p.rect(w - 7, 1, 4, 2, R["gold"][0])
    p.rect(1, 22, w - 2, 3, R["navy"][2]); p.rect(1, 21, 5, 2, R["gold"][0]); p.rect(w - 6, 21, 5, 2, R["gold"][0])
    p.plaster(5, 25, w - 10, 19); p.rect(5, 25, w - 10, 3, R["navy"][2])
    for x in range(7, w - 8, 4): p.rect(x, 26, 2, 1, R["gold"][2]); p.dot(x + .5, 26, R["gold"][0])
    for px in (6, 20, 32, 46, 58, 72): p.rect(px, 26, 2, 18, R["blue"][2]); p.rect(px, 26, 1, 18, R["jade"][1])
    for wx in (10, 23, 50, 62):
        p.lattice(wx, 29, 8, 9); p.rect(wx - .5, 38, 9, 1, R["blue"][1])
    # Central jade-and-gold double doors
    p.rect(34, 28, 12, 16, R["navy"][2]); p.door(35, 29, 4.5, 14); p.door(40.5, 29, 4.5, 14)
    p.dot(38, 36, R["gold"][0]); p.dot(41, 36, R["gold"][0])
    p.rect(34, 25, 12, 3, R["gold"][1]); p.rect(36, 26, 8, 1, R["navy"][2])
    p.stone(3, 43, w - 6, 5); p.rect(3, 47.5, w - 6, 1.5, R["blue"][1])
    p.rect(32, 44, 16, 5, R["white"][0]); p.line((32, 46), (47, 46), R["blue"][1]); p.line((32, 48), (47, 48), R["blue"][1])
    eaves(p, w, 22)
    return p.done()

def palace_erfang():
    """Courtyard-facing Siheyuan ear-room (耳房, 3 tiles wide): unified jade-and-white Dragon Palace palette."""
    w, h = 48, 44; p = Pen(w, h)
    p.roof(3, 5, w - 6, 18)
    p.rect(3, 3, w - 6, 3, R["white"][1]); p.rect(4, 3, w - 8, 2, R["white"][0])
    p.rect(2, 1, 5, 4, R["gold"][1]); p.rect(w - 7, 1, 5, 4, R["gold"][1])
    p.rect(1, 21, w - 2, 3, R["navy"][2]); p.rect(1, 20, 4, 2, R["gold"][0]); p.rect(w - 5, 20, 4, 2, R["gold"][0])
    p.plaster(4, 24, w - 8, 15); p.rect(4, 24, w - 8, 2, R["navy"][2])
    for px in (5, 19, 27, 41): p.rect(px, 25, 2, 14, R["blue"][2]); p.rect(px, 25, 1, 14, R["jade"][1])
    for wx in (9, 31):
        p.lattice(wx, 27, 8, 8); p.rect(wx - .5, 35, 9, 1, R["blue"][1])
    p.rect(21, 27, 6, 12, R["navy"][2]); p.door(22, 28, 4, 10.5); p.dot(24.5, 33, R["gold"][0])
    p.stone(3, 39, w - 6, 4); p.rect(20, 39, 8, 4, R["white"][0]); p.rect(20, 41, 8, .5, R["blue"][1])
    eaves(p, w, 21)
    return p.done()

def siheyuan_gate():
    """Walk-through Siheyuan gatehouse (广亮大门, 3 tiles wide): unified jade roof, gold plaque, jade jambs & drum-stones."""
    w, h = 48, 48; p = Pen(w, h)
    p.roof(2, 5, w - 4, 15)
    p.rect(3, 3, w - 6, 3, R["white"][1]); p.rect(4, 3, w - 8, 2, R["white"][0])
    p.rect(1, 1, 5, 4, R["gold"][1]); p.rect(w - 6, 1, 5, 4, R["gold"][1])
    p.rect(1, 19, w - 2, 3, R["navy"][2]); p.rect(1, 18, 4, 2, R["gold"][0]); p.rect(w - 5, 18, 4, 2, R["gold"][0])
    p.rect(4, 22, w - 8, 5, R["navy"][2]); p.rect(17, 22, 14, 4, R["gold"][1]); p.rect(19, 23, 10, 2, R["navy"][1])
    for lx, rx in ((4, 14), (34, 44)):
        p.plaster(lx, 27, 10, 16); p.stone(lx, 42, 10, 4)
    p.rect(12, 26, 3, 20, R["blue"][2]); p.rect(13, 27, 2, 18, R["jade"][1])
    p.rect(33, 26, 3, 20, R["blue"][2]); p.rect(33, 27, 2, 18, R["jade"][1])
    p.blob(13, 44, 2.5, 2.5, R["white"]); p.blob(35, 44, 2.5, 2.5, R["white"])
    eaves(p, w, 19)
    return p.done()

def eaves(p, w, y):
    """The corners of the eaves turn up, as on the packs' own roofs."""
    for x, d in ((1, 1), (w - 1, -1)):
        for k in range(5): p.rect(x + d * k - (d < 0), y - 3 + k * .5, 1, 1.5, R["navy"][2]); p.dot(x + d * k - (d < 0), y - 3.5 + k * .5, R["gold"][1 if k else 0])

PALACE_ROOF = (ramp("e8dcc4 d2c4a8 b8aa8f 9d9079", "e4e6e0 e4e6e0 bcd0c8 bcc5c8")
               | ramp("e07b5f c8483a 8e2f2a 5f2126", "bcc5c8 8f9ca6 6f97a0 456b78")
               | ramp("9a7352 6e5039 837665 6b5f52", "bcc5c8 6f97a0 8f9ca6 456b78")
               | ramp("bcc5c8 8f9ca6 5b5e68 40424c 3a3440", "e4e6e0 90c6aa 5fa58c 3f7a68 3f7a68")
               | ramp("5d668a 414968 2d3149", "5fa58c 3f7a68 3f7a68"))
PALACE_WALL = (ramp("e8dcc4 d2c4a8 b8aa8f 9d9079", "e4e6e0 e4e6e0 bcd0c8 bcc5c8")
               | ramp("e07b5f c8483a 8e2f2a 5f2126", "e4e6e0 bcd0c8 8aaeb3 456b78")
               | ramp("9a7352 6e5039 837665 6b5f52", "e4e6e0 8aaeb3 bcc5c8 6f97a0")
               | ramp("bcc5c8 8f9ca6 5b5e68 40424c 3a3440", "e4e6e0 bcc5c8 8f9ca6 6f97a0 456b78")
               | ramp("5d668a 414968 2d3149", "8aaeb3 6f97a0 456b78"))
def _palace_town(im, roof_bands):
    """Recolours Jianghu buildings with jade-green roofs and clean white-jade/stone walls matching palace_hall."""
    im = im.convert("RGBA"); px = im.load(); w, h = im.size
    for y in range(h):
        f = y / h
        tab = PALACE_ROOF if any(a <= f < b for a, b in roof_bands) else PALACE_WALL
        for x in range(w):
            p = px[x, y]
            if p[3] and p[:3] in tab: px[x, y] = tab[p[:3]] + (p[3],)
    return im
def buildings(peaks, out):
    for n, im in (("shell_house", shell_house()), ("shell_hut_red", shell_hut(R["red"], 0)), ("shell_hut_blue", shell_hut(R["blue"], 1)), ("shell_hut_gold", shell_hut(R["gold"], 0)),
                  ("palace_wing_w", palace_wing(96, False)), ("palace_wing_e", palace_wing(96, True)),
                  ("palace_wing_w_s", palace_wing(64, False)), ("palace_wing_e_s", palace_wing(64, True)),
                  ("palace_back_hall", palace_back_hall(64)), ("palace_back_hall_s", palace_back_hall(48)),
                  ("palace_erfang", palace_erfang()), ("palace_zhengfang", palace_zhengfang()), ("siheyuan_gate", siheyuan_gate())):
        im.save(out / f"{n}.png")
    B = lambda n: swap(Image.open(peaks / "32x32/buildings" / f"{n}.png"), PALACE_BLDG)
    for dst, src in (("palace_hall", "immortal_hall"), ("palace_pagoda", "pagoda"), ("palace_pavilion", "meditation_pavilion"),
                     ("palace_quarters", "disciple_quarters"), ("palace_gate_arch", "mountain_gate"), ("palace_alchemy", "alchemy_pavilion"),
                     ("palace_vault", "scripture_pavilion"), ("sluice_shrine", "cliff_shrine"), ("trench_hut", "hermit_hut")):
        B(src).save(out / f"{dst}.png")
    for dst, src, bands in (("palace_inn", "inn", ((0, .32), (.54, .65))),
                            ("palace_library", "library", ((0, .30), (.48, .62))),
                            ("palace_teahouse", "teahouse", ((0, .52),)),
                            ("palace_bell", "bell_tower", ((0, .48),)),
                            ("palace_forge", "blacksmith", ((0, .48),)),
                            ("palace_shop_cloth", "shop_cloth", ((0, .48),)),
                            ("palace_shop_pottery", "shop_pottery", ((0, .48),)),
                            ("palace_house_a", "house_a", ((0, .50),)),
                            ("palace_house_b", "house_b", ((0, .48),))):
        _palace_town(Image.open(out / f"{src}.png"), bands).save(out / f"{dst}.png")
FOOTPRINT = dict(shell_house=[5, 2], shell_hut_red=[3, 1], shell_hut_blue=[3, 1], shell_hut_gold=[3, 1],
                 palace_hall=[6, 3], palace_pagoda=[3, 2], palace_pavilion=[3, 2], palace_quarters=[4, 1],
                 palace_gate_arch=[4, 1], palace_alchemy=[4, 2], palace_vault=[4, 2], sluice_shrine=[3, 1], trench_hut=[3, 1],
                 palace_inn=[5, 2], palace_library=[4, 2], palace_teahouse=[4, 1], palace_bell=[3, 2],
                 palace_forge=[4, 1], palace_shop_cloth=[3, 1], palace_shop_pottery=[3, 1], palace_house_a=[3, 1], palace_house_b=[3, 1],
                 palace_wing_w=[2, 5], palace_wing_e=[2, 5], palace_wing_w_s=[2, 3], palace_wing_e_s=[2, 3],
                 palace_back_hall=[4, 1], palace_back_hall_s=[3, 1], palace_erfang=[3, 1], palace_zhengfang=[5, 1], siheyuan_gate=[3, 1])

# ---------------------------------------------------------------- seabed: the pack's terrain in sea colours, then ship planks
SEABED = (ramp("9bb07a 80995f 68834e 557046 46603f", "6f97a0 58818c 456b78 3f7a68 414968")           # grass becomes dim reef floor
          | ramp("e8dcc4 d2c4a8 b8aa8f 9d9079 837665", "e4e6e0 bcd0c8 a3bcb8 8aaeb3 6f97a0")         # sand keeps its light
          | ramp("9a7352 6e5039 6b5f52 a5705a", "5d668a 414968 3a3440 6f97a0")
          | ramp("a9c4c6 8aaeb3 6f97a0 58818c 456b78", "8aaeb3 6f97a0 2d3149 2d3149 24283c"))
def terrain(path):
    day = Image.open(path).convert("RGBA"); w, h = day.size
    out = Image.new("RGBA", (w, h * 2 + 64)); out.paste(day, (0, 0)); out.paste(swap(day.copy(), SEABED), (0, h))
    r = random.Random(2); c = R["wood"]; worn, wood, dark, wet = rgb("6b5f52"), rgb("6e5039"), rgb("40424c"), rgb("456b78")
    for t in range(8):                                                                               # 0-5 deck planks, 6 hull side, 7 dark hold
        damp = {(r.randrange(16), r.randrange(16)) for _ in range(14)} if t in (4, 5) else set()
        for y in range(32):
            for x in range(32):
                if t == 6: q = c[2] if x % 10 >= 8 else dark if y >= 6 and speck(x, y // 5, t) > .06 else wood if y < 6 and x % 10 else worn
                else:
                    row, plank = y % 8, y // 8; long = (x + plank * 14 + t * 10) % 46; g = speck(x // 6, y, t)
                    q = dark if row == 7 or long == 0 else worn if row == 0 or g < .09 else c[0] if g > .97 else dark if long in (3, 43) and row in (2, 5) else wood
                    if (x // 2, y // 2) in damp: q = wet
                out.putpixel((t * 32 + x, h * 2 + y), q + (255,))
    out.save(path)

def fleet_props():
    """All high-detail Sunken Imperial Armada props (7 wreck archetypes + flagship prow/stern/masts + naval gear)."""
    return {
        "wreck_a": wreck(1, "a"), "wreck_b": wreck(5, "b"), "wreck_c": wreck(8, "c"),
        "wreck_prow": wreck(11, "prow"), "wreck_stern": wreck(14, "stern"),
        "wreck_keel": wreck(17, "keel"), "wreck_distant": wreck(21, "distant"),
        "flagship_prow": flagship_prow(),
        "flagship_stern_n": flagship_stern_tower(False, True), "flagship_stern_n_dark": flagship_stern_tower(False, False),
        "flagship_stern_s": flagship_stern_tower(True, True), "flagship_stern_s_dark": flagship_stern_tower(True, False),
        "flagship_mast": mast(True, False), "flagship_mast_dark": mast(False, False),
        "flagship_mizzen": mast(True, True), "flagship_mizzen_dark": mast(False, True),
        "green_lantern": lantern(True), "green_lantern_dark": lantern(False),
        "anchor": anchor(), "pearl_crate": crate(True), "empty_crate": crate(False),
        "deck_rail": rail(), "hold_hatch": hatch(),
    }

if __name__ == "__main__":
    import sys
    out = Path(__file__).resolve().parent.parent / "assets/props"
    out.mkdir(parents=True, exist_ok=True)
    if "--fleet" in sys.argv:
        fp = fleet_props()
        for n, im in fp.items(): im.save(out / f"{n}.png")
        print(f"sea_art: installed {len(fp)} sunken fleet props into {out}")
    else:
        print("usage: python tools/sea_art.py --fleet")
