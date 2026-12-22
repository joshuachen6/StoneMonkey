#!/usr/bin/env python3
"""Synthesises every sound effect and music loop. Needs numpy, and ffmpeg for the music."""
import subprocess, wave
from pathlib import Path
import numpy as np

OUT = Path(__file__).resolve().parent.parent / "assets"
SR = 44100
rng = np.random.default_rng(1)

def t(d): return np.arange(int(SR * d)) / SR
def env(d, a=.005, p=3.0):
    x = t(d); return np.minimum(1, x / a) * np.exp(-p * x / d) * np.minimum(1, (d - x) / .01)
def tone(f0, f1, d, a=.005, p=3.0, shape="sine"):
    f = np.geomspace(f0, f1, int(SR * d)); ph = 2 * np.pi * np.cumsum(f) / SR
    w = np.sin(ph) if shape == "sine" else np.sign(np.sin(ph)) * .4 if shape == "sq" else 2 / np.pi * np.arcsin(np.sin(ph))
    return w * env(d, a, p)
def lowpass(x, fc):
    n = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); return np.fft.irfft(n / (1 + (f / fc) ** 4), len(x))
def noise(d, lo, hi, a=.005, p=3.0):
    x = rng.standard_normal(int(SR * d)); x = lowpass(x, hi) - lowpass(x, lo)
    return x / (abs(x).max() + 1e-9) * env(d, a, p)
def mix(*parts):
    n = max(int(o * SR) + len(p) for o, p in parts); r = np.zeros(n)
    for o, p in parts: i = int(o * SR); r[i:i + len(p)] += p
    return r
def pluck(f, d, bright=.5):
    n = int(SR / f); buf = lowpass(rng.uniform(-1, 1, n * 4), 1500 + 6000 * bright)[:n]
    out = np.empty(int(SR * d)); prev = buf
    for i in range(0, len(out), n):
        out[i:i + n] = prev[:len(out) - i]
        prev = .996 * (.5 * prev + .5 * np.roll(prev, 1))
    x = t(d); out -= out.mean()
    return out / (abs(out).max() + 1e-9) * np.exp(-2.2 * x / d) * np.minimum(1, (d - x) / .03)
def flute(f, d):
    x = t(d); vib = 1 + .006 * np.sin(2 * np.pi * 5.2 * x) * np.minimum(1, x / .3)
    ph = 2 * np.pi * np.cumsum(f * vib) / SR
    w = np.sin(ph) + .28 * np.sin(2 * ph) + .1 * np.sin(3 * ph)
    b = lowpass(rng.standard_normal(len(x)), 3500) * .06
    return (w + b) * np.minimum(1, x / .06) * np.minimum(1, (d - x) / .12) * .6
def drum(f=70, d=.45): return mix((0, tone(f * 2, f, d, .002, 5)), (0, noise(.05, 200, 2200, .001, 4) * .28))
def clack(): return noise(.06, 1200, 6000, .001, 5)
def gong(d=2.5):
    return sum(np.sin(2 * np.pi * 110 * r * t(d)) * np.exp(-t(d) * (1 + i * .8)) for i, r in enumerate((1, 1.48, 2.02, 2.77, 3.4))) * .3

def save(name, x, vol=.7):
    x = x / (abs(x).max() + 1e-9) * vol
    p = OUT / "sounds" / f"{name}.wav"
    with wave.open(str(p), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype("<i2").tobytes())
    return p

def effects():
    save("swing", noise(.16, 500, 3500, .04, 2.5), .35)
    save("swing_heavy", mix((0, noise(.3, 200, 2000, .1, 2.5)), (.05, tone(220, 90, .25) * .4)), .5)
    save("hit", mix((0, noise(.09, 300, 5000, .001, 4)), (0, tone(260, 80, .14, .001) * .9)), .6)
    save("hit_heavy", mix((0, noise(.16, 150, 4000, .001, 4)), (0, tone(190, 45, .3, .001) * 1.2)), .75)
    save("block", mix((0, clack()), (0, tone(900, 820, .18, .001, 4, "tri") * .7), (0, tone(1370, 1300, .12) * .4)), .5)
    save("hurt", mix((0, tone(420, 160, .22, .003, 2, "tri")), (0, noise(.12, 200, 2500) * .6)), .6)
    save("dodge", noise(.22, 300, 1800, .06, 2), .35)
    save("stagger", mix((0, tone(1200, 300, .35, .002, 2)), (.02, tone(1500, 400, .35) * .5), (0, noise(.1, 300, 3000))), .5)
    save("warning", mix((0, tone(740, 760, .1, .004, 1.5, "tri")), (.07, tone(990, 1010, .14, .004, 2, "tri"))), .32)
    save("warning_big", mix((0, tone(95, 150, .6, .08, 1.5, "tri")), (0, gong(.7) * .8), (.0, tone(560, 640, .22, .01, 1.5, "tri") * .5)), .6)
    save("throw", mix((0, noise(.14, 900, 6000, .01, 3)), (0, tone(500, 900, .08) * .4)), .35)
    save("slam", mix((0, tone(130, 32, .6, .001, 3)), (0, noise(.5, 60, 1200, .001, 4))), .85)
    save("splash", noise(.5, 400, 4500, .02, 4), .5)
    save("enemy_die", mix((0, tone(300, 70, .4, .003, 2.5, "tri")), (.03, noise(.3, 200, 2500) * .6)), .55)
    save("pickup", mix((0, tone(880, 900, .09)), (.06, tone(1320, 1330, .16))), .35)
    save("coin", mix((0, tone(1660, 1660, .08)), (.05, tone(2220, 2220, .2))), .28)
    save("eat", mix((0, noise(.07, 800, 5000)), (.14, noise(.07, 700, 4500)), (.28, noise(.07, 600, 4000))), .35)
    save("heal", mix(*[(i * .07, tone(f, f, .35) * .7) for i, f in enumerate((523, 659, 784, 1047))]), .4)
    save("level_up", mix(*[(i * .1, pluck(f, .9)) for i, f in enumerate((392, 440, 523, 659, 784, 1047))], (.5, gong(1.5) * .5)), .6)
    save("quest", mix((0, pluck(392, .8)), (.14, pluck(587, .8)), (.28, pluck(784, 1.2))), .5)
    save("shrine", mix((0, gong(2.5)), (.1, tone(784, 784, 1.5, .1, 3) * .3), (.5, tone(1175, 1175, 1.2, .1, 3) * .2)), .55)
    save("move", tone(620, 640, .04, .002, 3), .2)
    save("select", mix((0, clack() * .5), (0, tone(740, 980, .09))), .3)
    save("cancel", tone(520, 330, .1), .28)
    save("denied", mix((0, tone(200, 180, .1, .003, 2, "sq")), (.11, tone(170, 150, .14, .003, 2, "sq"))), .25)
    save("travel", mix((0, noise(.7, 200, 1800, .3, 2)), (.1, pluck(294, .8) * .5)), .4)
    save("death", mix((0, gong(3)), (0, tone(300, 60, 1.6, .01, 2, "tri"))), .7)
    save("staff", mix((0, tone(180, 620, .28, .02, 1, "tri")), (.1, noise(.4, 300, 3500, .1, 2.5)), (.28, gong(.8) * .7)), .6)
    save("ambush", mix((0, gong(2)), (0, drum()), (.18, drum()), (.36, drum(90))), .7)
    save("tide", mix((0, noise(1.3, 60, 900, .5, 1.5)), (0, tone(70, 180, 1.1, .3, 1.5, "tri") * .8), (.5, noise(.7, 400, 3500, .1, 3) * .5)), .75)
    save("talk", tone(480, 440, .035, .003, 2, "tri"), .15)
    save("zap", mix((0, noise(.18, 2500, 9000, .001, 3)), (0, tone(1800, 600, .2, .001, 3, "sq") * .35), (.05, noise(.12, 3000, 8000, .001, 4) * .6)), .45)
    save("fizzle", mix((0, noise(.45, 1500, 7000, .01, 2.5)), (0, tone(900, 300, .3, .01, 2.5, "tri") * .25)), .4)
    save("cloud", mix((0, noise(.5, 150, 1400, .08, 2)), (0, tone(300, 700, .35, .05, 2) * .3)), .45)
    save("fall", mix((0, tone(700, 120, .7, .01, 1.2)), (.6, noise(.3, 100, 1500, .001, 4) * .7)), .5)
    save("blink", mix((0, tone(1400, 2600, .1, .001, 3)), (.02, noise(.08, 3000, 9000, .001, 4) * .5)), .35)

NOTE = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
def hz(s): return 440 * 2 ** ((NOTE[s[:-1]] + 12 * int(s[-1]) - 57) / 12)

def song(name, bpm, bars, lead, bass, lead_voice, drums=None, drone=None, counter=None, vol=.5):
    beat = 60 / bpm; total = int(bars * 4 * beat * SR); tail = SR * 3
    L = np.zeros(total + tail)
    def add(at, x, v):
        i = int(at * beat * SR); x = x[:max(0, len(L) - i)]; L[i:i + len(x)] += x * v
    def line(txt, voice, v):
        at = 0
        for tok in txt.split():
            n, d = tok.split(":"); d = float(d)
            if n != "-": add(at, voice(hz(n), d * beat), v)
            at += d
        assert abs(at - bars * 4) < 1e-6, (name, at, bars * 4)
    line(lead, lead_voice, .5)
    line(bass, lambda f, d: pluck(f, max(d, 1.2), .15), .55)
    if counter: line(counter, lambda f, d: pluck(f, max(d, .8), .6), .28)
    if drums:
        for b in range(bars):
            for i, ch in enumerate(drums[b % len(drums)]):
                at = b * 4 + i * 4 / len(drums[0])
                if ch == "D": add(at, drum(62), .8)
                if ch == "d": add(at, drum(95, .25), .5)
                if ch == "c": add(at, clack(), .12)
                if ch == "G": add(at, gong(2), .3)
    if drone:
        x = np.arange(total) / SR
        for n in drone.split():
            f = round(hz(n) * total / SR) * SR / total          # whole cycles, so the loop has no click
            L[:total] += .05 * np.sin(2 * np.pi * f * x) * (.7 + .3 * np.sin(2 * np.pi * x * SR / total * 4))
    for d, g in ((.23, .25), (.37, .16), (.51, .1)):             # small room echo
        k = int(d * SR); L[k:] += g * L[:-k]
    L[:tail] += L[total:]; L = L[:total]                         # tails wrap round to the start
    wav = save("_tmp", np.tanh(L * 1.2), vol)
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-c:a", "libvorbis", "-q:a", "4", OUT / "music" / f"{name}.ogg"], check=True)
    wav.unlink()

def music():
    song("mountain", 76, 8,
         "D5:2 E5:1 G5:1 A5:3 G5:1 E5:2 D5:1 B4:1 D5:4 E5:2 G5:1 A5:1 B5:3 A5:1 G5:1 E5:1 D5:2 D5:4",
         "G2:4 D3:4 E3:4 G2:4 C3:4 G2:4 E3:4 G2:4", flute, None, "G2 D3",
         " ".join("G3:.5 D4:.5 G4:.5 B4:.5 D4:.5 G4:.5 B4:.5 D4:.5".split() * 8), .45)
    song("river", 88, 8,
         "A4:1 C5:1 D5:1.5 E5:.5 G5:2 E5:2 D5:1 C5:1 A4:1.5 C5:.5 D5:4 E5:1 G5:1 A5:1.5 G5:.5 E5:2 D5:2 C5:1 D5:1 A4:1.5 G4:.5 A4:4",
         "A2:2 E3:2 A2:2 E3:2 D3:2 A2:2 D3:2 A2:2 C3:2 G2:2 A2:2 E3:2 D3:2 E3:2 A2:2 E3:2",
         lambda f, d: pluck(f, max(1, d * 1.4), .55), ["D...c...d...c.c."], "A2 E3",
         "-:4 E5:.5 D5:.5 C5:.5 A4:.5 -:2 -:4 A4:.5 C5:.5 D5:.5 E5:.5 -:2 -:4 G5:.5 E5:.5 D5:.5 C5:.5 -:2 -:4 E4:.5 G4:.5 A4:.5 C5:.5 -:2", .42)
    song("travel", 96, 8,
         "G4:1.5 A4:.5 C5:2 D5:1.5 E5:.5 G5:2 E5:1 D5:1 C5:1 A4:1 C5:4 A5:1.5 G5:.5 E5:2 G5:1.5 E5:.5 D5:2 C5:1 A4:1 G4:1 A4:1 G4:4",
         "C3:2 G3:2 C3:2 G3:2 A2:2 E3:2 F3:2 C3:2 A2:2 E3:2 G2:2 D3:2 F3:2 C3:2 C3:2 G2:2",
         flute, ["D..cd..cD..cd.cc"], "C3 G3",
         " ".join("C4:.5 E4:.5 G4:.5 E4:.5 A4:.5 G4:.5 E4:.5 G4:.5".split() * 8), .42)
    song("battle", 132, 8,
         "D4:.5 D4:.5 F4:.5 G4:.5 A4:1 G4:.5 F4:.5 D4:1 C5:1 A4:2 G4:.5 G4:.5 A4:.5 C5:.5 D5:1 C5:.5 A4:.5 G4:1 F4:1 G4:2 "
         "D5:.5 D5:.5 C5:.5 A4:.5 C5:1 A4:.5 G4:.5 A4:1 F4:1 D4:2 F4:.5 G4:.5 A4:.5 C5:.5 A4:1 G4:.5 F4:.5 G4:1 A4:1 D4:2",
         " ".join("D2:1 D3:.5 D2:.5 D2:1 A2:1".split() * 4 + "C2:1 C3:.5 C2:.5 C2:1 G2:1".split() * 2 + "D2:1 D3:.5 D2:.5 D2:1 A2:1".split() * 2),
         lambda f, d: pluck(f, max(.5, d), .8), ["D.cdD.d.D.cdd.dc", "D.cdD.d.D.ddddcc"], None, None, .48)
    song("boss", 144, 8,
         "D4:1 D#4:1 D4:1 A3:1 D4:.5 F4:.5 G4:.5 G#4:.5 A4:2 A#4:1 A4:1 G4:1 F4:1 D#4:.5 F4:.5 D#4:.5 C4:.5 D4:2 "
         "D5:1 D#5:1 D5:1 A4:1 C5:.5 A#4:.5 A4:.5 G4:.5 A4:2 F4:.5 G4:.5 A4:.5 A#4:.5 A4:1 F4:1 D#4:1 C4:1 D4:2",
         " ".join("D2:.5 D2:.5 D3:.5 D2:.5 D#2:.5 D2:.5 A2:.5 D2:.5".split() * 8),
         lambda f, d: mixn(pluck(f, max(.6, d), .9), flute(f, d) * .5), ["G.ddD.dcD.ddD.dd", "D.ddD.dcD.ddDddd"], "D2 A2", None, .5)

    song("sea", 66, 8,
         "D4:3 F4:1 G4:2 A4:2 C5:3 A4:1 G4:4 F4:2 G4:1 A4:1 D5:4 C5:2 A4:2 G4:3 F4:1",
         "D2:4 A2:4 F2:4 C3:4 D2:4 A#2:4 F2:4 C3:4", flute, None, "D2 A2",
         " ".join("D4:.5 A4:.5 D5:.5 F5:.5 E5:.5 D5:.5 A4:.5 F4:.5".split() * 4 + "F4:.5 A4:.5 C5:.5 E5:.5 D5:.5 C5:.5 A4:.5 G4:.5".split() * 4), .42)
    song("deep_sea", 58, 8,
         "C4:3 D#4:1 F4:2 G4:2 A#4:3 G4:1 F4:4 D#4:2 F4:1 G4:1 C5:4 A#4:2 G4:2 F4:3 D#4:1",
         "C2:4 G2:4 D#2:4 A#2:4 C2:4 G#2:4 D#2:4 G2:4", flute, ["G...............", "................", "G.......d.......", "................"], "C2 G2",
         " ".join("C4:.5 G4:.5 C5:.5 D#5:.5 D5:.5 C5:.5 G4:.5 D#4:.5".split() * 4 + "D#4:.5 G4:.5 A#4:.5 D5:.5 C5:.5 A#4:.5 G4:.5 F4:.5".split() * 4), .44)
    song("cracked_plain", 82, 8,
         "D4:1.5 F4:.5 A4:2 G4:1.5 F4:.5 D4:2 C4:1 D4:1 F4:1.5 G4:.5 A4:3 -:1 "
         "C5:1.5 A4:.5 G4:1.5 F4:.5 D4:2 C4:1 D4:1 F4:1.5 G4:.5 A4:1 F4:1 D4:3 -:1",
         "D2:4 A2:4 C2:4 D2:4 F2:4 C2:4 A2:4 D2:4",
         lambda f, d: pluck(f, max(1.0, d * 1.3), .42), ["D...c.....c.d...", "D...c...d...c..."], "D2 A2",
         " ".join("-:2 D4:.5 A4:.5 D5:1 -:2 A4:.5 F4:.5 D4:1 -:2 C4:.5 G4:.5 C5:1 -:2 A4:.5 F4:.5 D4:1".split() * 2), .44)
    song("white_bone", 62, 8,
         "E5:3 -:1 F5:1 E5:1 B4:2 C5:2.5 B4:.5 A4:1 B4:3 -:1 "
         "E5:2 G5:1 F5:1 E5:1.5 C5:.5 B4:2 A4:2 G4:1 F4:1 E4:3 -:1",
         "E2:4 B2:4 C3:4 B2:4 E2:4 C3:4 A2:4 E2:4",
         flute, ["G...............", "................", "........c.......", "................"], "E2 B2",
         "-:3 B5:1 -:2 E5:1 -:1 -:3 C5:1 -:2 B4:1 -:1 -:3 G5:1 -:2 F5:1 -:1 -:3 E5:1 -:3 -:1", .42)
    song("heaven", 70, 8,
         "E5:2 G5:1 A5:1 B5:3 A5:1 G5:2 E5:1 D5:1 E5:4 G5:2 A5:1 B5:1 D6:3 B5:1 A5:1 G5:1 E5:2 D5:4",
         "E2:4 B2:4 C3:4 G2:4 A2:4 E2:4 D3:4 E2:4",
         flute, ["G...............", "................", "........G.......", "................"], "E2 B2",
         " ".join("E4:.5 B4:.5 E5:.5 G5:.5 B5:.5 G5:.5 E5:.5 B4:.5".split() * 4 + "C4:.5 G4:.5 C5:.5 E5:.5 D4:.5 A4:.5 D5:.5 F#5:.5".split() * 4), .4)
    song("palace", 74, 8,
         "C5:2 D5:1 E5:1 G5:2.5 E5:.5 D5:1 E5:2 G5:1 A5:1 G5:3 -:1 "
         "A5:2 G5:1 E5:1 D5:1.5 E5:.5 C5:2 D5:1 E5:1 G5:1 E5:1 C5:3 -:1",
         "C3:4 G2:4 A2:4 G2:4 F2:4 C3:4 G2:4 C3:4",
         flute, ["G...............", "........d...c...", "D...............", "........d...c..."], "C3 G3",
         " ".join("C4:.5 G4:.5 C5:.5 E5:.5 G4:.5 C5:.5 E5:.5 G4:.5".split() * 4 + "F4:.5 C5:.5 F5:.5 A5:.5 G4:.5 D5:.5 G5:.5 D5:.5".split() * 2 + "C4:.5 G4:.5 C5:.5 E5:.5 G4:.5 D5:.5 C5:1".split() * 2), .44)

def mixn(a, b):
    r = np.zeros(max(len(a), len(b))); r[:len(a)] += a; r[:len(b)] += b; return r

def reckoning():
    """The Reckoning's sounds. They draw on their own random numbers, so adding them changed nothing that was already made."""
    r = np.random.default_rng(41)
    def hiss(d, lo, hi, a, p):
        x = r.standard_normal(int(SR * d)); x = lowpass(x, hi) - lowpass(x, lo); return x / (abs(x).max() + 1e-9) * env(d, a, p)
    bubbles = mix(*[(o, tone(f, f * .6, .09, .002, 4) * .35) for o, f in ((.15, 210), (.32, 160), (.5, 240), (.7, 180), (.86, 140))])
    save("lava", mix((0, lowpass(hiss(1.2, 20, 260, .25, 1.4), 300) * 1.3), (0, tone(48, 38, 1.2, .2, 1.4, "tri") * .8), (.05, hiss(.9, 900, 5000, .15, 2.2) * .35), (0, bubbles)), .7)

(OUT / "sounds").mkdir(parents=True, exist_ok=True); (OUT / "music").mkdir(exist_ok=True)
if __name__ == "__main__" and "--reckoning" in __import__("sys").argv: reckoning(); print("reckoning audio built")
else: effects(); music(); reckoning(); print("audio built")
