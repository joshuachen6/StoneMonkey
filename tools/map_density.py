"""Prints props and chests per 1,000 tiles for every region map (task 12 of docs/work_plan.md), and checks Heaven's
targets: at least 60 props and 0.4 chests per 1,000 tiles. Props are image objects of type prop; chests are chest objects.
Usage: python tools/map_density.py [--check]   (--check exits 1 when a Heaven map misses a target)"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
TARGETS = {"outer_heaven": (60, 0.4), "inner_heaven": (60, 0.4)}
bad = []
print(f"{'map':24} {'tiles':>6} {'props':>6} {'/1000':>6} {'chests':>6} {'/1000':>6}")
for p in sorted((ROOT / "maps").glob("*.tmj")):
    d = json.loads(p.read_text())
    props = d.get("properties") or []
    if not any(x["name"] == "kind" and x["value"] == "region" for x in props) and p.stem not in TARGETS: continue
    tiles = d["width"] * d["height"]
    objs = [o for l in d["layers"] if l["type"] == "objectgroup" for o in l["objects"]]
    n = sum(o.get("type") == "prop" for o in objs); ch = sum(o.get("type") == "chest" for o in objs)
    pk, ck = n * 1000 / tiles, ch * 1000 / tiles
    mark = ""
    if p.stem in TARGETS:
        ok = pk >= TARGETS[p.stem][0] and ck >= TARGETS[p.stem][1]; mark = "  meets the target" if ok else "  MISSES the target"
        if not ok: bad.append(p.stem)
    print(f"{p.stem:24} {tiles:6} {n:6} {pk:6.0f} {ch:6} {ck:6.2f}{mark}")
if "--check" in sys.argv and bad: sys.exit(1)
