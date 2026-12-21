#!/usr/bin/env python3
"""Moves text written directly in the data files into data/text_en.json and leaves a key in its place.

Write new dialogue inline, then run this. Text that is already a key is left alone.
"""
import json, re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
TEXT = DATA / "text_en.json"
strings = json.loads(TEXT.read_text()) if TEXT.exists() else {}
is_key = lambda s: s in strings or re.fullmatch(r"[a-z0-9_]+(\.[a-z0-9_]+)+", s)

def move(owner, field, key):
    s = owner.get(field)
    if not s or is_key(s): return
    base, n = key, 2
    while key in strings and strings[key] != s: key, n = f"{base}_{n}", n + 1
    strings[key] = s
    owner[field] = key

def slug(s): return re.sub(r"[^a-z0-9]+", "_", s.lower()).strip("_")[:40]

def messages(effects, prefix):
    for e in effects: move(e, "message", f"{prefix}.message")

def visit(kind, d):
    base = f"{kind}.{d['id']}"
    if kind == "dialogue":
        for nid, n in d["nodes"].items():
            if n.get("speaker"): move(n, "speaker", f"speaker.{slug(n['speaker'])}")
            move(n, "text", f"{base}.{nid}")
            messages(n.get("effects", []), f"{base}.{nid}")
            for i, c in enumerate(n.get("choices", []), 1):
                move(c, "text", f"{base}.{nid}.choice{i}")
                move(c, "locked", f"{base}.{nid}.locked{i}")
                messages(c.get("effects", []), f"{base}.{nid}.choice{i}")
        return
    move(d, "name", f"{base}.name"); move(d, "text", f"{base}.text")
    for s in d.get("stages", []): move(s, "text", f"{base}.{s['id']}")
    for i, h in enumerate(d.get("on", []), 1): messages(h["effects"], f"{base}.on{i}")

def dump(v, depth=0):
    """Compact JSON: anything short stays on one line."""
    one = json.dumps(v, ensure_ascii=False)
    if len(one) + depth * 2 <= 150 or not isinstance(v, (dict, list)): return one
    pad, end = "  " * (depth + 1), "  " * depth
    if isinstance(v, list): return "[\n" + ",\n".join(pad + dump(x, depth + 1) for x in v) + "\n" + end + "]"
    return "{\n" + ",\n".join(pad + json.dumps(k) + ": " + dump(x, depth + 1) for k, x in v.items()) + "\n" + end + "}"

for path, kind in [(p, k) for k, g in (("dialogue", "dialogue/*.json"), ("item", "items/*.json"), ("quest", "quests/*.json"),
                   ("faction", "factions.json"), ("power", "powers.json"), ("shop", "shops.json")) for p in sorted(DATA.glob(g))]:
    doc = json.loads(path.read_text())
    for d in doc if isinstance(doc, list) else [doc]: visit(kind, d)
    path.write_text(dump(doc) + "\n")
scroll = json.loads((DATA / "scroll_map.json").read_text())
for p in scroll["places"]: move(p, "name", f"place.{p['id']}")
for a in scroll["areas"]: move(a, "name", f"area.{a['id']}")
(DATA / "scroll_map.json").write_text(dump(scroll) + "\n")
TEXT.write_text(json.dumps(dict(sorted(strings.items())), indent=1, ensure_ascii=False) + "\n")
print(len(strings), "strings")
