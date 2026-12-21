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
    for name, table in (("palace_guard", PALACE_GUARD), ("trench_captain", TRENCH_CAP)):
        for anim, cell, foot, n in (("idle", 22, (11, 20), 4), ("walk", 22, (11, 20), 6), ("attack", 40, (20, 28), 10), ("hurt", 40, (20, 28), 5), ("death", 40, (20, 28), 9)):
            add(name, anim, swap(Image.open(pack / "enemies/guard" / f"{anim}_sheet.png"), table), cell, foot, n)
    add("palace_smith", "idle", swap(Image.open(pack / "enemies/poison/idle_sheet.png"), SMITH_COL), 20, (10, 18), 4)
    add("smuggler", "idle", swap(Image.open(pack / "enemies/assassin/idle_sheet.png"), SMUGGLER_COL), 20, (10, 18), 4)
    # Additional Dragon Palace court cast: Chancellor Gui, Ministers, Officials, Palace Ladies & Golden Honor Guard
    MINISTER_COL = ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68", "e07b5f c8483a 8e2f2a 5f2126") | ramp("e07b5f c8483a 8e2f2a", "f0cf7c d8a84a a8772f")
    OFFICIAL_COL = ramp("90c6aa 5fa58c 3f7a68", "5d668a 414968 2d3149") | ramp("e8dcc4 d2c4a8", "f0cf7c d8a84a")
    LADY_COL = ramp("e07b5f c8483a 8e2f2a 5f2126", "90c6aa 5fa58c 3f7a68 2d3149") | ramp("f0cf7c d8a84a", "f4d4d6 e3a3b0")
    HONOR_GUARD = ramp("e07b5f c8483a 8e2f2a 5f2126", "f0cf7c d8a84a a8772f 6e5039") | ramp("9a7352 6e5039", "c8483a 8e2f2a")
    folk("court_chancellor", "poison", "enemies", (10, 18), skin | robe("e07b5f c8483a 8e2f2a") | ramp("e8dcc4 d2c4a8", "f0cf7c d8a84a"), shell(R["gold"]))
    add("court_minister", "idle", swap(Image.open(peaks / "32x32/heroes/sword_immortal/idle_sheet.png"), MINISTER_COL), 20, (10, 19), 4)
    add("court_official", "idle", swap(Image.open(pack / "enemies/poison/idle_sheet.png"), OFFICIAL_COL), 20, (10, 18), 4)
    add("palace_lady", "idle", swap(Image.open(pack / "heroes/dancer/idle_sheet.png"), LADY_COL), 20, (10, 19), 4)
    add("imperial_guard", "idle", swap(Image.open(pack / "enemies/guard/idle_sheet.png"), HONOR_GUARD), 22, (11, 20), 4)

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
def wreck(seed, w=104, h=52, flip=False):
    """A warship on her keel, planks torn off the ribs."""
    r = random.Random(seed); p = Pen(w, h); c = R["wood"]
    top = lambda x: 20 + 9 * math.sin(math.pi * (x - 4) / (w - 8)) - (10 if x > w - 22 else 5 if x < 14 else 0)
    bot = lambda x: h - 3 - max(0, 10 - x) * 1.1 - max(0, x - (w - 14)) * 1.2
    holes = [(r.uniform(18, w - 26), r.uniform(26, 42), r.uniform(6, 11)) for _ in range(3)]
    for x in half(4, w - 4):
        for y in half(int(top(x)), int(bot(x))):
            if any(math.hypot((x - a) / 1.3, y - b) < q + math.sin(x * 1.7) for a, b, q in holes): p.fine(x, y, INK); continue
            row = (y - int(top(x))) % 6; plank = int(y // 6); long = (x + plank * 11) % 27
            g = speck(int(x * 2) // 7, int(y * 2), plank)
            p.fine(x, y, INK if row == 5.5 or long == 0 else c[2] if row == 5 or g < .10 else c[0] if row == 0 or g > .93 else INK if long in (2, 25) and row == 2.5 else c[1])
    for a, b, q in holes:
        for x in range(int(a - q * 1.2), int(a + q * 1.2), 6): p.line((x, b - q), (x + 1, b + q), c[1], 2)
    for x in range(8, w - 8, 3): p.dot(x, top(x), R["kelp"][r.randrange(2)]); p.dot(x, top(x) + 1, R["kelp"][1])
    p.line((w * .42, top(w * .42)), (w * .36, 2), c[1], 3); p.line((w * .42, top(w * .42)), (w * .36, 2), c[0]); p.line((w * .3, 9), (w * .5, 13), c[1], 1)
    im = p.done(); return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
def mast(lit):
    w, h = 64, 116; p = Pen(w, h); c = R["wood"]
    for x in half(29, 35): p.hair((x, 10), (x, h - 3), c[0] if x < 30.5 else c[1] if x < 33.5 else c[2])
    p.blob(32, h - 4, 7, 3, c)
    for y, arm in ((34, 26), (66, 20)):
        p.rect(32 - arm, y, arm * 2, 3, c[1]); p.rect(32 - arm, y, arm * 2, 1, c[0])
        for x in half(32 - arm + 2, 32 + arm - 2):
            n = int(14 + 7 * math.sin(x * .8) + 5 * math.sin(x * .33))
            for j in half(0, n):
                if not 28 < x < 36 and not (int(x) * 7 + int(j) * 3) % 23 < 2: p.fine(x, y + 3 + j, R["blue"][2] if x % 4 == 0 else rgb("58818c") if (x // 4) % 2 and x % 4 < 2.5 else R["blue"][1 if (x // 4) % 2 else 2] if speck(int(x * 2), int(j * 2) // 3) > .1 else R["navy"][1])
    p.line((32, 24), (12, 34), c[2]); p.line((32, 24), (52, 34), c[2])
    q = R["glow"] if lit else R["iron"]; p.rect(28, 2, 9, 2, R["gold"][2]); p.rect(27, 4, 11, 11, q[1]); p.rect(29, 5, 4, 7, q[0]); p.rect(27, 15, 11, 2, R["gold"][2])
    return p.done()
def lantern(lit):
    p = Pen(14, 30); q = R["glow"] if lit else R["iron"]; p.line((3, 28), (3, 3), R["wood"][1], 2); p.line((3, 3), (9, 3), R["wood"][1])
    p.rect(6, 5, 6, 1, R["gold"][2]); p.rect(6, 6, 6, 7, q[1]); p.rect(7, 7, 2, 4, q[0]); p.rect(6, 13, 6, 1, R["gold"][2]); p.blob(4, 28, 3, 1.2, R["grey"])
    return p.done()
def anchor():
    p = Pen(26, 32); c = R["iron"]; p.line((13, 6), (13, 27), c[1], 2); p.line((13, 6), (13, 27), c[0]); p.line((7, 10), (19, 10), c[0], 1); p.blob(13, 4, 2.6, 2.6, c); p.dot(13, 4, INK)
    for a in range(20, 161, 2): t = math.radians(a); p.dot(13 + math.cos(t) * 10, 18 + math.sin(t) * 10, c[1]); p.dot(13 + math.cos(t) * 9, 18 + math.sin(t) * 9, c[2])
    p.line((3, 21), (1, 17), c[0]); p.line((23, 21), (25, 17), c[0]); return p.done()
def crate(pearls):
    p = Pen(20, 18); c = R["wood"]; p.rect(2, 6, 16, 10, c[1]); p.rect(2, 6, 16, 1, c[0]); p.rect(2, 11, 16, 1, c[2]); p.rect(9, 6, 1, 10, c[2])
    if pearls:
        for x, y in ((4, 5), (7, 4), (10, 5), (13, 4), (15, 5), (9, 3)): p.blob(x, y, 1.4, 1.4, R["white"]); p.dot(x, y - 1, (255, 255, 255))
    return p.done()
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
    p = Pen(16, 14); c = R["wood"]; p.rect(0, 3, 16, 2, c[0]); p.rect(0, 5, 16, 1, c[2]); p.rect(2, 4, 3, 9, c[1]); p.rect(10, 4, 3, 9, c[1]); return p.done(False)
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
    p = Pen(34, 30); c = R["wood"]; p.rect(1, 1, 32, 28, c[1]); p.rect(1, 1, 32, 2, c[0]); p.rect(5, 6, 24, 23, INK)
    for i in range(4): p.rect(7, 10 + i * 5, 20, 2, c[1]); p.rect(7, 10 + i * 5, 20, 1, c[0])
    return p.done()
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
def weapon_pedestal(kind):
    p = Pen(24, 34); p.rect(4, 22, 16, 10, R["jade"][1]); p.rect(4, 22, 16, 2, R["jade"][0]); p.rect(2, 30, 20, 3, R["gold"][1])
    if kind == "halberd":
        p.line((12, 4), (12, 23), R["iron"][0], 2); p.rect(13, 5, 5, 8, R["glow"][0]); p.line((9, 9), (12, 6), R["gold"][0])
    elif kind == "staff":
        p.line((12, 4), (12, 23), R["jade"][0], 2); p.rect(10, 4, 4, 3, R["gold"][0]); p.rect(10, 20, 4, 3, R["gold"][0]); p.dot(12, 12, R["glow"][0])
    elif kind == "cudgel":
        p.line((12, 5), (12, 23), R["iron"][1], 3); p.rect(10, 6, 4, 2, R["gold"][0]); p.rect(10, 14, 4, 2, R["gold"][0]); p.rect(10, 20, 4, 2, R["gold"][0])
    return p.done()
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
def props(peaks, out):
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
            "iron_pillar": pillar(False), "iron_pillar_turned": pillar(True), "wreck_a": wreck(1), "wreck_b": wreck(5, 92, 48, True), "wreck_c": wreck(8, 74, 44), "flagship_mast": mast(True), "flagship_mast_dark": mast(False),
            "green_lantern": lantern(True), "green_lantern_dark": lantern(False), "anchor": anchor(), "pearl_crate": crate(True), "empty_crate": crate(False), "pearl_lamp": pearl_lamp(),
            "stone_chair": chair(), "cave_mural": mural(), "tide_stairs": stairs(), "deck_rail": rail(), "hold_hatch": hatch(), "starfish": shells(0), "sea_shell": shells(1), "sea_snail": shells(2),
            "heart_pillar": heart_pillar(False), "heart_pillar_lit": heart_pillar(True), "abyssal_vent": abyssal_vent(), "jade_lantern": jade_lantern(),
            "ruin_arch": ruin_arch(), "vault_door": vault_door(), "vault_stairs_s": vault_stairs_s(), "sluice_tunnel_e": sluice_tunnel_e(), "drain_culvert_w": drain_culvert_w(), "sky_chart_stele": sky_chart(),
            "treasure_pile": treasure_pile(), "empty_socket": empty_socket(), "armor_stand": armor_stand(), "coral_planter": coral_planter(),
            "dragon_throne": dragon_throne(), "throne_carpet": throne_carpet(), "bookshelf_jade": bookshelf_jade(), "war_table": war_table(),
            "weapon_pedestal_halberd": weapon_pedestal("halberd"), "weapon_pedestal_staff": weapon_pedestal("staff"),
            "weapon_pedestal_cudgel": weapon_pedestal("cudgel"), "weapon_pedestal_empty": weapon_pedestal("empty")}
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
