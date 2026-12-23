"""Prints the content counts used in the first section of `Stone Monkey game plan.md` (task 17 of docs/work_plan.md),
from data/ and maps/. Usage: python tools/count_content.py"""
import json
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA, MAPS = ROOT / "data", ROOT / "maps"


def load_all(folder):
    out = []
    for p in sorted((DATA / folder).glob("*.json")):
        d = json.loads(p.read_text(encoding="utf-8"))
        out += d if isinstance(d, list) else [d]
    return out


def main():
    maps = Counter()
    sizes = {}
    for p in sorted(MAPS.glob("*.tmj")):
        d = json.loads(p.read_text(encoding="utf-8"))
        props = {x["name"]: x["value"] for x in d.get("properties", [])}
        world = "sea" if props.get("sea") else "sky" if props.get("sky") else "ground"
        kind = props.get("kind", "?")
        maps[(world, kind)] += 1
        if kind == "region": sizes[p.stem] = (d["width"], d["height"], d["tilewidth"])
    enemies = load_all("enemies")
    roles = Counter(e.get("role") for e in enemies)
    main_bosses = [b["boss"] for b in json.loads((ROOT / "tests" / "side_quests.json").read_text())["bosses"]]
    quests = load_all("quests")
    dialogues = load_all("dialogue")
    epilogue = next((x for x in dialogues if x.get("id") == "epilogue"), None)
    endings = 0
    if epilogue:   # who rules the mountain at the end: the epilogue lines chosen by the patrons' debts
        endings = sum(1 for n in epilogue["nodes"].values() if any("debt" in c.get("flag", "") for c in n.get("if", [])))
    items = load_all("items")
    attacks = load_all("attacks")
    text = json.loads((DATA / "text_en.json").read_text(encoding="utf-8"))
    powers = json.loads((DATA / "powers.json").read_text(encoding="utf-8"))
    shops = json.loads((DATA / "shops.json").read_text(encoding="utf-8"))

    print(f"{'content':34} count")
    for world in ("ground", "sea", "sky"):
        print(f"{world + ' regions':34} {maps[(world, 'region')]}")
    for (world, kind), n in sorted(maps.items()):
        if kind != "region": print(f"{world + ' ' + kind + ' maps':34} {n}")
    print(f"{'main bosses':34} {len(main_bosses)}")
    print(f"{'all bosses (main and optional)':34} {roles['boss']}")
    print(f"{'elite types':34} {roles['elite']}")
    print(f"{'minion types':34} {roles['minion']}")
    print(f"{'quests':34} {len(quests)}  ({sum(1 for q in quests if q.get('main'))} main, {sum(1 for q in quests if not q.get('main'))} side)")
    print(f"{'powers':34} {len(powers)}")
    print(f"{'endings (who rules the mountain)':34} {endings}")
    print(f"{'items':34} {len(items)}")
    print(f"{'shops':34} {len(shops)}")
    print(f"{'attacks':34} {len(attacks)}")
    print(f"{'dialogues':34} {len(dialogues)}")
    print(f"{'English text strings':34} {len(text)}")
    print("region map sizes (tiles):")
    for k, (w, h, t) in sorted(sizes.items()): print(f"  {k:30} {w} x {h}  ({t}-pixel tiles)")


if __name__ == "__main__":
    main()
