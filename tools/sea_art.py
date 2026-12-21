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

class Pen:
    def __init__(s, w, h): s.im = Image.new("RGBA", (w, h)); s.px = s.im.load(); s.w, s.h = w, h
    def dot(s, x, y, c):
        x, y = round(x), round(y)
        if 0 <= x < s.w and 0 <= y < s.h: s.px[x, y] = tuple(c[:3]) + (255,)
    def blob(s, cx, cy, rx, ry, col, edge=False):
        """A shaded ellipse, lit from the top left."""
        for y in range(math.floor(cy - ry), math.ceil(cy + ry) + 1):
            for x in range(math.floor(cx - rx), math.ceil(cx + rx) + 1):
                u, v = (x - cx) / max(rx, .5), (y - cy) / max(ry, .5)
                if u * u + v * v > 1.02: continue
                k = u * .5 + v * .85
                s.dot(x, y, INK if edge and u * u + v * v > .72 and v > .1 else col[0] if k < -.38 else col[1] if k < .42 else col[2])
    def line(s, a, b, col, width=1):
        n = max(1, int(max(abs(a[0] - b[0]), abs(a[1] - b[1])) * 2))
        for i in range(n + 1):
            x, y = a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n
            for k in range(width): s.dot(x + k, y, col)
    def rect(s, x, y, w, h, col):
        for j in range(h):
            for i in range(w): s.dot(x + i, y + j, col)
    def done(s, line=True): return outline(s.im) if line else s.im

# ---------------------------------------------------------------- creatures: small bodies built from shaded balls
def crab_frame(cell, foot, d, anim, k, n, shell, big=1.0, hat=False):
    """A soldier crab. The large claw is held in front like a shield."""
    p = Pen(cell, cell); fx, fy = facing(d); rx, ry = fy, -fx                # r: towards its own right hand
    fall = min(1, k / 5) if anim == "death" else 0
    hurt = [2, 3, 2, 1, 0][min(k, 4)] if anim == "hurt" else 0
    bob = {"idle": [0, 0, 1, 1][k % 4], "walk": [0, 1, 0, 0, 1, 0][k % 6]}.get(anim, 0)
    back = strike = 0
    if anim == "attack": back = [0, 2, 3, 4][k] if k < 4 else 0; strike = {4: 7, 5: 8, 6: 6, 7: 3}.get(k, 0)
    lift = 5 * big * (1 - fall * .6) + bob
    def at(f, r, z): return foot[0] + (fx * f + rx * r) - fx * hurt, foot[1] - 1 + (fy * f + ry * r) * .62 - z - fy * hurt
    parts = []
    for side in (-1, 1):                                                     # legs
        for i, a in enumerate((-4, -1, 2)):
            step = math.sin((k / 6 + i / 3 + (side > 0) * .5) * 2 * math.pi) * 1.8 if anim == "walk" else 0
            hip, knee, toe = at(a * .7, side * 4 * big, lift - 1), at(a + step * .5, side * 7.5 * big, lift + 1 + fall * 4), at(a * 1.3 + step, side * 8.5 * big, 0 + fall * 6)
            def leg(hip=hip, knee=knee, toe=toe): p.line(hip, knee, shell[2]); p.line(knee, toe, shell[2])
            parts.append((toe[1] - 20, leg))
    def body():
        x, y = at(0, 0, lift + 1); p.blob(x, y, 6.4 * big, 4.6 * big, shell)
        for a, b in ((-2, -1), (2, -1), (0, -3)): p.dot(x + a * big, y + b * big * .7, shell[0])
        if fall < .5:
            if fy > -.5:                                                     # belly plate and mouth
                mx, my = at(5 * big, 0, lift - 1.5); p.line((mx - 1.4, my), (mx + 1.4, my), R["cream"][0])
            for s in (-1, 1):
                ex, ey = at(3 * big, s * 2.6, lift + 7 * big); p.line((ex, ey + 3), (ex, ey), INK); p.rect(round(ex) - 1, round(ey) - 1, 2, 2, (255, 240, 184)); p.dot(ex + (fx > .3) - 1 * (fx <= .3) * (s < 0), ey, INK)
        if hat and fall < .5:
            hx, hy = at(-.5, 0, lift + 5.6 * big); p.rect(round(hx) - 3, round(hy) - 2, 7, 3, R["navy"][2]); p.rect(round(hx) - 2, round(hy) - 5, 5, 3, R["navy"][1])
            p.line((hx - 7, hy - 1), (hx + 7, hy - 1), R["navy"][2]); p.dot(hx, hy - 4, R["gold"][0]); p.dot(hx, hy - 3, R["gold"][1])
    parts.append((foot[1], body))
    def claw(side, size, f, r, z):
        x, y = at(f, r, z); hx, hy = at(2, side * 4 * big, lift)
        def draw():
            p.line((hx, hy), (x, y), shell[2], 2); p.blob(x, y, size + 1, size * .86 + 1, [INK] * 3); p.blob(x, y, size, size * .86, shell)
            tx, ty = at(f + size + 1, r - side * 1.2, z); ux, uy = at(f + size + 1, r + side * 1.8, z)
            p.line((x, y), (tx, ty), shell[0]); p.line((x, y), (ux, uy), shell[1]); p.dot(x - 1, y - 1, R["cream"][0])
        parts.append((y + 6, draw))
    claw(1, 3.6 * big, 7 * big - back + strike, 4.4 - strike * .3 + back * .8, lift + (3 if strike or back else 1) - fall * 4)
    claw(-1, 2.5 * big, 6 * big - back * .4, -5.6 * big, lift + 1 - fall * 4)
    for _, f in sorted(parts, key=lambda q: q[0]): f()
    return p.done()

def eel_frame(cell, foot, d, anim, k, n):
    """A spotted moray. `hidden` shows only the sand it lies under."""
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
        r = 3.6 if i == 0 else 3.1 if i < 5 else max(1.1, 3.1 - (i - 4) * .33)
        p.blob(x, y, r, r * .92, col)
        if i % 2 and i < 9: p.dot(x, y - 1, col[2]); p.dot(x + 1, y, INK)
        if 0 < i < 9: p.dot(x, y - r - .3, R["green"][1])                   # fin
    if fy > -.6:
        hx, hy, _ = pts[0]; gape = anim == "attack" and 3 <= k <= 6
        for s in ((-1, 1) if fy > .5 else (0,)): p.dot(hx + s * 1.6 + fx, hy - 1.4, INK)
        jx, jy = hx + fx * 3, hy + fy * 1.8 + 1
        p.dot(jx, jy, INK)
        if gape: p.dot(jx + 1, jy, R["red"][1]); p.dot(jx - 1, jy, (228, 230, 224)); p.dot(jx, jy + 1, (228, 230, 224))
    return p.done()

def sheet(cell, frames, draw):
    im = Image.new("RGBA", (cell * frames, cell * 8))
    for d in range(8):
        for k in range(frames): im.paste(draw(d, k), (k * cell, d * cell))
    return im

SAILOR = ramp("f0c9a2 d29f79 a5705a", "a9c4c6 8aaeb3 6f97a0") | ramp("9a7352 6e5039 837665 6b5f52", "5fa58c 3f7a68 58818c 456b78") | ramp("c8483a 8e2f2a e07b5f", "456b78 2d3149 6f97a0")
SHEN = SAILOR | ramp("9a7352 6e5039 837665 6b5f52", "d2c4a8 9d9079 8f9ca6 5b5e68")
GHOST = (ramp("f0c9a2 d29f79 a5705a", "dcfff2 7fe3cc 5fa58c") | ramp("e4e6e0 bcc5c8 8f9ca6 5b5e68 40424c", "dcfff2 90c6aa 5fa58c 3f7a68 456b78")
         | ramp("e8dcc4 d2c4a8 b8aa8f 9d9079 837665 6b5f52", "dcfff2 a9c4c6 8aaeb3 6f97a0 58818c 456b78") | ramp("e07b5f c8483a 8e2f2a 5f2126", "f0cf7c d8a84a a8772f 6e5039"))

def halve(im):
    """32 px art to 16 px: the most common colour of every 2 x 2 block, keeping dark outlines from swallowing small shapes."""
    im = im.convert("RGBA"); out = Image.new("RGBA", (im.width // 2, im.height // 2)); a, b = im.load(), out.load()
    for y in range(out.height):
        for x in range(out.width):
            c = [a[2 * x + i, 2 * y + j] for i in (0, 1) for j in (0, 1)]; full = [q for q in c if q[3] > 100]
            if len(full) < 2: continue
            light = [q for q in full if q[:3] not in (INK, rgb("3a3440"))]
            pick = light if len(light) >= 2 else full
            b[x, y] = max(set(pick), key=pick.count)[:3] + (255,)
    return out

def characters(pack, peaks, out, index):
    def add(name, anim, im, cell, foot, frames):
        (out / name).mkdir(exist_ok=True); im.save(out / name / f"{anim}.png")
        index.setdefault(name, {})[anim] = dict(cell=cell, foot=list(foot), frames=frames)
    for name, shell, big, hat in (("crab_soldier", R["red"], 1.0, False), ("crab_collector", R["navy"], 1.3, True)):
        cell, foot = (40, (20, 30))
        for anim, n in (("idle", 4), ("walk", 6), ("attack", 10), ("hurt", 5), ("death", 9)):
            add(name, anim, sheet(cell, n, lambda d, k: crab_frame(cell, foot, d, anim, k, n, shell if name == "crab_soldier" else R["blue"], big, hat)), cell, foot, n)
    for anim, n in (("idle", 4), ("walk", 6), ("attack", 10), ("hurt", 5), ("death", 9), ("hidden", 4)):
        add("reef_eel", anim, sheet(48, n, lambda d, k: eel_frame(48, (24, 34), d, anim, k, n)), 48, (24, 34), n)
    for name, table in (("drowned_sailor", SAILOR), ("sailor_shen", SHEN)):
        for anim, cell, foot, n in (("idle", 20, (10, 18), 4), ("walk", 20, (10, 18), 6), ("attack", 32, (16, 24), 10), ("hurt", 32, (16, 24), 5), ("death", 32, (16, 24), 9)):
            add(name, anim, swap(Image.open(pack / "enemies/bandit" / f"{anim}_sheet.png"), table), cell, foot, n)
    info = json.loads((peaks / "32x32/enemies/characters.json").read_text())["tribulation_elder"]["anims"]
    names = dict(idle="idle", walk="walk", hurt="hurt", death="death", attack_palm="attack_thunder_palm", attack_dash="attack_dash", attack_slam="attack_call_lightning")
    for anim, src in names.items():
        a = info[src]; small = peaks / "16x16/enemies/tribulation_elder" / f"{src}_sheet.png"
        im = Image.open(small) if small.exists() else halve(Image.open(peaks / "32x32/enemies/tribulation_elder" / f"{src}_sheet.png"))
        im = swap(im, GHOST); cell = a["cell"][0] // 2
        add("ghost_admiral", anim, im, cell, [v // 2 for v in a["foot_px"]], a["frames"])
    # turtle folk carry their shells, and the merchant is a fish
    def folk(name, src, folder, foot, table, extra):
        im = swap(Image.open(pack / folder / src / "idle_sheet.png"), table); cell = im.height // 8
        for d in range(8):
            for k in range(im.width // cell):
                box = (k * cell, d * cell, (k + 1) * cell, (d + 1) * cell); body = im.crop(box); fx, fy = facing(d); p = Pen(cell, cell)
                extra(p, foot, fx, fy); add_on = p.done(); c = Image.new("RGBA", (cell, cell))
                for layer in ((body, add_on) if fy < -.2 else (add_on, body)): c.alpha_composite(layer)
                im.paste(c, box)
        add(name, "idle", im, cell, foot, im.width // cell)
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

# ---------------------------------------------------------------- props
def coral(seed, w, h, col, spread=.55, thick=3):
    r = random.Random(seed); p = Pen(w, h)
    def grow(x, y, a, length, t):
        nx, ny = x + math.sin(a) * length, y - math.cos(a) * length
        p.line((x, y), (nx, ny), col[2] if t <= 1 else col[1], max(1, t)); p.line((x, y), (nx, ny), col[0] if t > 1 else col[1])
        if length < 3 or ny < 3: p.dot(nx, ny, col[0]); p.dot(nx + 1, ny, col[0]); return
        for s in (-1, 1): grow(nx, ny, a + s * spread * r.uniform(.6, 1.2), length * r.uniform(.62, .84), t - 1)
    grow(w / 2, h - 2, r.uniform(-.1, .1), h * .3, thick); p.blob(w / 2, h - 2, 3.5, 1.5, R["grey"])
    return p.done()
def fan(col, w=22, h=22):
    p = Pen(w, h)
    for a in range(-60, 61, 12):
        t = math.radians(a); p.line((w / 2, h - 3), (w / 2 + math.sin(t) * w * .44, h - 3 - math.cos(t) * h * .78), col[1])
    for q in (.4, .62, .82):
        for a in range(-64, 65, 3): t = math.radians(a); p.dot(w / 2 + math.sin(t) * w * .46 * q, h - 3 - math.cos(t) * h * .8 * q, col[0] if a < 10 else col[2])
    p.blob(w / 2, h - 2, 2.5, 1.2, R["grey"]); return p.done()
def kelp(seed, w, h, strands):
    r = random.Random(seed); p = Pen(w, h)
    for s in range(strands):
        x0 = 3 + (w - 6) * (s + .5) / strands; top = r.uniform(1, h * .3); ph = r.uniform(0, 6)
        for y in range(int(top), h - 1):
            x = x0 + math.sin(y * .28 + ph) * 1.6; p.dot(x, y, R["kelp"][1]); p.dot(x + 1, y, R["kelp"][2])
            if y % 4 == s % 4: sd = 1 if (y // 4) % 2 else -1; p.dot(x + sd * 2, y, R["kelp"][0]); p.dot(x + sd * 3, y - 1, R["kelp"][0])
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
    for x in range(5, 15): p.line((x, 8), (x, 41), c[0] if x < 8 else c[1] if x < 12 else c[2])
    for y in (10, 18, 28, 38): p.rect(4, y, 12, 2, R["gold"][1]); p.rect(4, y, 4, 1, R["gold"][0])
    p.blob(10, 7, 5.5, 3, c); p.rect(8, 22, 4, 4, INK)
    if turned:
        for y in (14, 24, 33): p.rect(6, y, 8, 2, R["glow"][1]); p.dot(7, y, R["glow"][0])
    return p.done()
def shell_house():
    """A nautilus three floors high. Its stripes make it readable from far away."""
    w, h = 96, 100; p = Pen(w, h); cx, cy = 47, 48
    for y in range(h - 4):
        for x in range(w):
            dx, dy = x - cx, y - cy; q = math.hypot(dx, dy); a = math.atan2(dy, dx); edge = 45 - 10 * ((a + math.pi) / (2 * math.pi))
            if q > edge or y > h - 7: continue
            turn = math.log(max(q, 2) / edge) / math.log(.42) + (a + math.pi) / (2 * math.pi); f = turn % 1
            stripe = math.sin(a * 9 + q * .16) > .25 and q > 13
            col = R["flesh"] if stripe else R["cream"]; k = dx * .4 + dy * .8
            p.dot(x, y, col[2] if f < .07 or f > .95 else col[0] if k < -9 else col[1] if k < 24 else col[2])
    p.rect(12, 86, 72, 9, R["cream"][2]); p.rect(12, 86, 72, 2, R["cream"][0]); p.rect(38, 68, 20, 27, INK)
    p.rect(40, 70, 16, 25, R["red"][2]); p.rect(41, 71, 6, 24, R["red"][1]); p.rect(49, 71, 6, 24, R["red"][1]); p.dot(46, 83, R["gold"][0]); p.dot(49, 83, R["gold"][0])
    p.rect(34, 65, 28, 3, R["navy"][1]); p.rect(34, 65, 28, 1, R["navy"][0])
    for x, y, q in ((22, 62, 5), (73, 62, 5), (26, 38, 4), (66, 36, 4), (47, 22, 4)):
        p.blob(x, y, q + 1, q + 1, R["wood"]); p.blob(x, y, q - 1, q - 1, R["gold"]); p.line((x - q + 1, y), (x + q - 1, y), R["wood"][1]); p.line((x, y - q + 1), (x, y + q - 1), R["wood"][1])
    return p.done()
def shell_hut(col, seed):
    """A house grown from a cone shell."""
    w, h = 50, 54; p = Pen(w, h)
    for y in range(3, 40):
        half = 3 + (y - 3) * .56; wob = 1.2 * math.sin(y * .9)
        for x in range(int(25 - half - wob), int(25 + half + wob) + 1):
            u = (x - 25) / half; band = (y + int(u * 3)) % 9
            p.dot(x, y, col[2] if band < 2 or u > .72 else col[0] if u < -.25 else col[1])
    p.rect(7, 38, 36, 12, R["cream"][1]); p.rect(7, 38, 36, 2, R["cream"][2]); p.rect(7, 48, 36, 2, R["grey"][0])
    dx = 20 if seed else 26; p.rect(dx - 1, 39, 10, 11, INK); p.rect(dx, 40, 8, 10, R["wood"][1]); wx = 34 if seed else 13; p.rect(wx, 42, 5, 4, INK); p.rect(wx + 1, 43, 3, 2, R["gold"][0])
    return p.done()
def wreck(seed, w=104, h=52, flip=False):
    """A warship on her keel, planks torn off the ribs."""
    r = random.Random(seed); p = Pen(w, h); c = R["wood"]
    top = lambda x: 20 + 9 * math.sin(math.pi * (x - 4) / (w - 8)) - (10 if x > w - 22 else 5 if x < 14 else 0)
    bot = lambda x: h - 3 - max(0, 10 - x) * 1.1 - max(0, x - (w - 14)) * 1.2
    holes = [(r.uniform(18, w - 26), r.uniform(26, 42), r.uniform(6, 11)) for _ in range(3)]
    for x in range(4, w - 4):
        for y in range(int(top(x)), int(bot(x))):
            if any(math.hypot((x - a) / 1.3, y - b) < q + math.sin(x * 1.7) for a, b, q in holes): p.dot(x, y, INK); continue
            row = (y - int(top(x))) % 6
            p.dot(x, y, c[2] if row == 5 or (x + (y // 6) * 11) % 27 == 0 else c[0] if row == 0 else c[1])
    for a, b, q in holes:
        for x in range(int(a - q * 1.2), int(a + q * 1.2), 6): p.line((x, b - q), (x + 1, b + q), c[1], 2)
    for x in range(8, w - 8, 3): p.dot(x, top(x), R["kelp"][r.randrange(2)]); p.dot(x, top(x) + 1, R["kelp"][1])
    p.line((w * .42, top(w * .42)), (w * .36, 2), c[1], 3); p.line((w * .42, top(w * .42)), (w * .36, 2), c[0]); p.line((w * .3, 9), (w * .5, 13), c[1], 1)
    im = p.done(); return im.transpose(Image.FLIP_LEFT_RIGHT) if flip else im
def mast(lit):
    w, h = 64, 116; p = Pen(w, h); c = R["wood"]
    for x in range(29, 35): p.line((x, 10), (x, h - 3), c[0] if x < 31 else c[1] if x < 34 else c[2])
    p.blob(32, h - 4, 7, 3, c)
    for y, half in ((34, 26), (66, 20)):
        p.rect(32 - half, y, half * 2, 3, c[1]); p.rect(32 - half, y, half * 2, 1, c[0])
        for x in range(32 - half + 2, 32 + half - 2):
            n = int(14 + 7 * math.sin(x * .8) + 5 * math.sin(x * .33))
            for j in range(n):
                if not 28 < x < 36 and not (x * 7 + j * 3) % 23 < 2: p.dot(x, y + 3 + j, R["blue"][1 if (x // 4) % 2 else 2])
    p.line((32, 24), (12, 34), c[2]); p.line((32, 24), (52, 34), c[2])
    q = R["glow"] if lit else R["iron"]; p.rect(28, 2, 9, 2, R["gold"][2]); p.rect(27, 4, 11, 11, q[1]); p.rect(29, 5, 4, 7, q[0]); p.rect(27, 15, 11, 2, R["gold"][2])
    return p.done()
def lantern(lit):
    p = Pen(14, 30); q = R["glow"] if lit else R["iron"]; p.line((3, 28), (3, 3), R["wood"][1], 2); p.line((3, 3), (9, 3), R["wood"][1])
    p.rect(6, 5, 6, 1, R["gold"][2]); p.rect(6, 6, 6, 7, q[1]); p.rect(7, 7, 2, 4, q[0]); p.rect(6, 13, 6, 1, R["gold"][2]); p.blob(4, 28, 3, 1.2, R["grey"])
    return p.done()
def anchor():
    p = Pen(26, 32); c = R["iron"]; p.line((13, 6), (13, 27), c[1], 2); p.line((13, 6), (13, 27), c[0]); p.line((7, 10), (19, 10), c[0], 1); p.blob(13, 4, 2.6, 2.6, c); p.dot(13, 4, INK)
    for a in range(20, 161, 5): t = math.radians(a); p.dot(13 + math.cos(t) * 10, 18 + math.sin(t) * 10, c[1]); p.dot(13 + math.cos(t) * 9, 18 + math.sin(t) * 9, c[2])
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
    for x in range(5, 33):
        t = 4 + abs(x - 19) * .4
        for y in range(int(t), 26): p.dot(x, y, c[0] if x < 11 or y < t + 2 else c[1] if x < 27 else c[2])
    p.rect(3, 22, 32, 5, c[0]); p.rect(3, 27, 32, 12, c[1]); p.rect(27, 27, 8, 12, c[2]); p.rect(2, 16, 5, 11, c[0]); p.rect(31, 16, 5, 11, c[2]); p.rect(11, 10, 16, 1, c[2]); p.rect(14, 14, 10, 1, c[2])
    for x in (5, 9, 24, 30): p.dot(x, 26, R["green"][0]); p.dot(x + 1, 26, R["green"][1]); p.dot(x, 27, R["green"][1])
    return p.done()
def mural():
    p = Pen(58, 38); p.rect(1, 1, 56, 36, R["cream"][2]); p.rect(3, 3, 52, 32, R["cream"][1])
    p.rect(16, 5, 7, 24, R["navy"][2]); p.rect(16, 5, 2, 24, R["navy"][0]); p.rect(38, 17, 3, 12, R["navy"][2])
    for y in (8, 16, 25): p.rect(16, y, 7, 1, R["gold"][1])
    for k in range(3):
        for x in range(4, 54): p.dot(x, 28 + k * 2 + math.sin(x * .5 + k) * 1.2, R["blue"][k])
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

REEF = ramp("bcc5c8 8f9ca6 5b5e68 40424c", "8aaeb3 6f97a0 456b78 2d3149") | ramp("9bb07a 80995f 68834e 557046 46603f", "e3a3b0 b96c84 5fa58c 3f7a68 456b78")
def props(peaks, out):
    P = lambda n: Image.open(peaks / "16x16/props/peak" / f"{n}.png")
    def tint(name, col): im = P(name); return swap(im, {c: rgb(col.split()[min(3, i)]) for i, c in enumerate(rgb(h) for h in "9a7352 6e5039 6b5f52 40424c".split())} | ramp("9bb07a 80995f 68834e 557046 46603f", "9d9079 837665 6b5f52 6b5f52 40424c"))
    def tree(light, mid, dark):                         # the pack's dead tree is mostly ink: colour the branches, then draw a new ink line round them
        im = tint("dead_tree", f"{light} {mid} {dark} {dark}"); q = im.load()
        for y in range(im.height):
            for x in range(im.width):
                if q[x, y][3] and sum(q[x, y][:3]) < 130: q[x, y] = (*rgb(light if (x + y) % 5 == 0 else mid if y < im.height * .6 else dark), 255)
        return outline(im)
    made = {"coral_tree_red": tree("e07b5f", "c8483a", "8e2f2a"), "coral_tree_white": tree("e4e6e0", "bcc5c8", "8f9ca6"), "toll_gate": toll_gate(),
            "coral_red_a": coral(1, 24, 26, R["red"]), "coral_red_b": coral(7, 30, 30, R["red"]), "coral_white_a": coral(2, 24, 26, R["white"]), "coral_white_b": coral(9, 30, 30, R["white"]),
            "coral_gold": coral(3, 20, 20, R["gold"]), "coral_pink": coral(12, 20, 18, R["pink"]), "coral_fan_red": fan(R["red"]), "coral_fan_white": fan(R["white"]), "coral_fan_pink": fan(R["pink"], 18, 18),
            "kelp_tall": kelp(1, 20, 44, 3), "kelp_mid": kelp(2, 18, 30, 3), "kelp_short": kelp(3, 14, 14, 3), "coral_arch": arch(), "giant_clam": clam(),
            "iron_pillar": pillar(False), "iron_pillar_turned": pillar(True), "wreck_a": wreck(1), "wreck_b": wreck(5, 92, 48, True), "wreck_c": wreck(8, 74, 44), "flagship_mast": mast(True), "flagship_mast_dark": mast(False),
            "green_lantern": lantern(True), "green_lantern_dark": lantern(False), "anchor": anchor(), "pearl_crate": crate(True), "empty_crate": crate(False), "pearl_lamp": pearl_lamp(),
            "stone_chair": chair(), "cave_mural": mural(), "tide_stairs": stairs(), "deck_rail": rail(), "hold_hatch": hatch(), "starfish": shells(0), "sea_shell": shells(1), "sea_snail": shells(2)}
    for n in ("boulder_a", "boulder_b", "rock_spire_small", "rock_spire_medium", "rock_spire_tall"): made["reef_" + n.replace("rock_", "")] = swap(P(n), REEF)
    for n in ("boulder_a", "boulder_b", "boulder_mossy", "rock_spire_small", "rock_spire_medium", "rock_spire_tall"): made["cave_" + n.replace("rock_", "")] = P(n).convert("RGBA")
    for n, im in made.items(): im.save(out / f"{n}.png")
def buildings(out):
    for n, im in (("shell_house", shell_house()), ("shell_hut_red", shell_hut(R["red"], 0)), ("shell_hut_blue", shell_hut(R["blue"], 1)), ("shell_hut_gold", shell_hut(R["gold"], 0))): im.save(out / f"{n}.png")
FOOTPRINT = dict(shell_house=[5, 2], shell_hut_red=[3, 1], shell_hut_blue=[3, 1], shell_hut_gold=[3, 1])

# ---------------------------------------------------------------- seabed: the pack's terrain in sea colours, then ship planks
SEABED = (ramp("9bb07a 80995f 68834e 557046 46603f", "6f97a0 58818c 456b78 3f7a68 414968")           # grass becomes dim reef floor
          | ramp("e8dcc4 d2c4a8 b8aa8f 9d9079 837665", "e4e6e0 bcd0c8 a3bcb8 8aaeb3 6f97a0")         # sand keeps its light
          | ramp("9a7352 6e5039 6b5f52 a5705a", "5d668a 414968 3a3440 6f97a0")
          | ramp("a9c4c6 8aaeb3 6f97a0 58818c 456b78", "8aaeb3 6f97a0 2d3149 2d3149 24283c"))
def terrain(path):
    day = Image.open(path).convert("RGBA"); w, h = day.size
    out = Image.new("RGBA", (w, h * 2 + 32)); out.paste(day, (0, 0)); out.paste(swap(day.copy(), SEABED), (0, h))
    r = random.Random(2); c = R["wood"]
    for t in range(8):                                                                               # 0-5 deck planks, 6 hull side, 7 dark hold
        for y in range(16):
            for x in range(16):
                if t == 6: q = c[2] if x % 5 == 4 else rgb("6e5039") if y < 3 else rgb("40424c")
                else:
                    row = y % 4; seam = (x + (y // 4) * 7 + t * 5) % 23 == 0
                    q = rgb("40424c") if row == 3 or seam else rgb("6b5f52") if row == 0 else rgb("6e5039") if (x * 3 + y * 5 + t) % 11 else rgb("6b5f52")
                    if t in (4, 5) and r.random() < .06: q = rgb("456b78")
                out.putpixel((t * 16 + x, h * 2 + y), q + (255,))
    out.save(path)
