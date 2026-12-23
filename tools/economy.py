#!/usr/bin/env python3
"""What a player has at each point in the game: one-time pearls and essence, upgrade materials, what there is to buy,
the running pearl balance and the level reached, region by region in play order.

    python3 tools/economy.py                      every side quest done
    python3 tools/economy.py --side none          no side quest done
    python3 tools/economy.py --side a,b,c         only these side quests (quest ids)
    python3 tools/economy.py --side setups.json   a JSON list of quest ids, or {"side": [...]}
    python3 tools/economy.py --json               the same table as JSON, for the tests and other tools
    python3 tools/economy.py --audit              what each region's side content offers, in task 7's five kinds

Reads data/ and maps/ only. How it counts, so the numbers can be checked by hand:

- Regions are lists of maps (REGIONS). Content that a later act adds to an earlier map belongs to the later act's
  region: anything gated on an act-4 quest or a Reckoning flag counts in the Reckoning, act 3 or a sky flag in Outer
  Heaven. A region that does not exist yet (Spirit Terrace, Black Water Mouth, Tushita Palace) prints as empty.
- One-time rewards: chests; placed enemies' first defeat (essence, and pearls at the middle of the drop range); and
  the pearls, essence and items given by dialogue and quests.
- Placed enemies that only appear as punishment (an angry faction, Heaven's warrant, a raised alarm) are left out.
  Where a map has versions of a place for different outcomes (the siege's three armies, say), only the version with
  the most enemies counts.
- A dialogue counts the richest way through it from each start, each node once, so a choice between two rewards
  counts the larger. Quest hooks that move the quest to the same stage are alternative endings, as are hooks on the
  same event: each group counts its larger reward.
- A reward belongs to a quest when the same effects move that quest's stage, or the dialogue is about only that quest
  (its starts and choices test only that quest's stages). Rewards of side quests that are not chosen are left out.
  Rewards that belong to no quest, and every chest and placed enemy, count as main path.
- Things to buy: every weapon, armor and charm a region's shops stock, and the best weapon and armor sold there
  upgraded to +3 (or the shop's limit).
- Levels: essence needed for the next level is round(100 * level^1.5), as Game::essenceForLevel.
"""
import argparse, glob, json, math, os, sys
from collections import defaultdict

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
REGIONS = [   # play order: (id, name, maps)
    ("river", "The river", ["flower_fruit_mountain", "water_curtain_cave", "stone_ferry", "sunken_shrine", "hermit_clearing"]),
    ("spirit_terrace", "Spirit Terrace", ["spirit_terrace"]),
    ("cracked_plain", "Cracked Plain", ["cracked_plain", "granary_cellar"]),
    ("white_bone_ridge", "White Bone Ridge", ["white_bone_ridge", "bone_hall"]),
    ("upper_sea", "Upper Sea", ["upper_sea", "flagship_hold"]),
    ("deep_sea", "Deep Sea", ["deep_sea", "garrison_hall", "imperial_archive", "jade_inn", "palace_throne", "treasury"]),
    ("black_water_mouth", "Black Water Mouth", ["black_water_mouth"]),
    ("outer_heaven", "Outer Heaven", ["outer_heaven", "thunder_hall", "hermit_cliffs"]),
    ("inner_heaven", "Inner Heaven", ["inner_heaven", "hall_of_judgment"]),
    ("tushita_palace", "Tushita Palace", ["tushita_palace"]),
    ("reckoning", "The Reckoning", ["burning_west", "iron_fan_palace", "the_furnace", "ten_thousand_graves", "gate_of_shadows"]),
]
ORDER = [r[0] for r in REGIONS]
NAMES = {r[0]: r[1] for r in REGIONS}
LATE_FLAGS = (("reckoning", ("reck.", "finale.", "siege.", "west.", "hunt.", "ruo.", "epilogue.")),
              ("outer_heaven", ("sky.", "heaven.", "gate.")))
PUNISHMENT = ("angry", "alarm", "warrant", "enemy")       # flags that only bring out enemies to punish the player
ALTERNATIVES = [("catfish_demon", "catfish_deceived"), ("bull_demon_king", "iron_fan_princess")]   # a player fights one of each
MAX_LEVEL = 30
FREE_UPGRADES = 3


def top_price(data, kind):
    """The most a shop asks for an item of this kind: Content::topPrice."""
    best = 0
    for s in data["shops"].values():
        for st in s["stock"]:
            it = data["items"].get(st["item"], {})
            if it.get("kind") == kind: best = max(best, st.get("price") or it.get("price", 0))
    return best


def upgrade_price(data, item, level):
    """Pearls to take an item from level-1 to level. Mirrors Game::upgradeCost: max(25, base x 0.3 x level), to the nearest 5."""
    it = data["items"][item]
    base = it.get("price") or top_price(data, it["kind"])
    return max(25, int(round(base * .3 * level / 5)) * 5)


def essence_for(level): return round(100 * level ** 1.5)


def load_list(path):
    d = json.load(open(path))
    return d if isinstance(d, list) else [d]


def load():
    data = {}
    data["items"] = {i["id"]: i for f in sorted(glob.glob(f"{ROOT}/data/items/*.json")) for i in load_list(f)}
    data["enemies"] = {e["id"]: e for f in sorted(glob.glob(f"{ROOT}/data/enemies/*.json")) for e in load_list(f)}
    data["quests"] = {q["id"]: q for f in sorted(glob.glob(f"{ROOT}/data/quests/*.json")) for q in load_list(f)}
    data["dialogue"] = {}
    for f in sorted(glob.glob(f"{ROOT}/data/dialogue/*.json")):
        d = json.load(open(f))
        for x in (d if isinstance(d, list) else d.get("dialogues", [d])):
            data["dialogue"][x["id"]] = x
    data["shops"] = {s["id"]: s for s in json.load(open(f"{ROOT}/data/shops.json"))}
    data["allies"] = json.load(open(f"{ROOT}/data/allies.json")) if os.path.exists(f"{ROOT}/data/allies.json") else []
    data["powers"] = json.load(open(f"{ROOT}/data/powers.json"))
    data["maps"] = {}
    for f in sorted(glob.glob(f"{ROOT}/maps/*.tmj")):
        m = json.load(open(f)); objs = []
        for l in m["layers"]:
            if l["type"] != "objectgroup": continue
            for o in l["objects"]:
                if not o.get("type"): continue
                p = {x["name"]: x["value"] for x in o.get("properties", [])}
                for k in ("if", "effects"):
                    if isinstance(p.get(k), str): p[k] = json.loads(p[k])
                objs.append(dict(type=o["type"], name=o["name"], p=p))
        data["maps"][os.path.basename(f)[:-4]] = objs
    return data


# ---------------------------------------------------------------- where things belong
def map_region(map_id):
    for rid, _, maps in REGIONS:
        if map_id in maps: return rid
    return None


def later(region, conditions, quests, data):
    """The region content belongs to: a later act's when it is gated on that act."""
    best = ORDER.index(region) if region in ORDER else 0
    for c in conditions or []:
        if "flag" in c:
            for rid, prefixes in LATE_FLAGS:
                if c["flag"].startswith(prefixes): best = max(best, ORDER.index(rid))
        if "stage" in c: quests = list(quests) + [c["stage"][0]]
    for q in quests:
        act = data["quests"].get(q, {}).get("act", 0)
        if act >= 4: best = max(best, ORDER.index("reckoning"))
        elif act == 3: best = max(best, ORDER.index("outer_heaven"))
    return ORDER[best]


def effect_quests(effects): return [e["stage"][0] for e in effects or [] if "stage" in e]


def dialogue_quests(d):
    """Every quest a dialogue's starts, choices and effects mention."""
    out = set()
    def conds(cs):
        for c in cs or []:
            if "stage" in c: out.add(c["stage"][0])
    for s in d.get("starts", []): conds(s.get("if"))
    for n in d.get("nodes", {}).values():
        out.update(effect_quests(n.get("effects")))
        for ch in n.get("choices", []): conds(ch.get("if")); conds(ch.get("shown")); out.update(effect_quests(ch.get("effects")))
    return out


# ---------------------------------------------------------------- rewards
class Bag:
    def __init__(s): s.pearls = 0.0; s.essence = 0.0; s.items = defaultdict(float); s.powers = set()
    def add(s, effects, scale=1):
        for e in effects or []:
            if "pearls" in e and e["pearls"] > 0: s.pearls += e["pearls"] * scale
            if "essence" in e and e["essence"] > 0: s.essence += e["essence"] * scale
            if "item" in e and e["item"][1] > 0: s.items[e["item"][0]] += e["item"][1] * scale
            if "power" in e: s.powers.add(e["power"])
    def value(s): return s.pearls + s.essence + 100 * sum(s.items.values())


def dialogue_rewards(d, data):
    """(bag, quest) pairs: the richest way through the dialogue from each start, each node counted once."""
    nodes = d.get("nodes", {}); counted = set(); found = []
    only = dialogue_quests(d)
    def best(node, seen):
        if node is None or node not in nodes or node in seen: return 0, []
        n = nodes[node]; seen = seen | {node}
        here = Bag(); here.add(n.get("effects")) if node not in counted else None
        own = [(node, None)]
        options = [(0, [])]
        if n.get("choices"):
            options = []
            for i, ch in enumerate(n["choices"]):
                b = Bag(); b.add(ch.get("effects"))
                v, path = best(ch.get("next"), seen)
                options.append((b.value() + v, [(node, i)] + path))
        elif n.get("next"):
            options = [best(n["next"], seen)]
        v, path = max(options, key=lambda o: o[0])
        return here.value() + v, own + path
    for s in d.get("starts", []):
        _, path = best(s.get("node"), set())
        for node, choice in path:
            n = nodes[node]
            effects = n.get("effects") if choice is None else n["choices"][choice].get("effects")
            key = (node, choice)
            if key in counted or not effects: continue
            counted.add(key)
            b = Bag(); b.add(effects)
            if b.value() == 0: continue
            q = effect_quests(effects) or effect_quests(n.get("effects")) or (list(only) if len(only) == 1 else [])
            found.append((b, q[0] if q else None, effects))
    return found


def placed_enemies(objs):
    """Enemies a player meets on one map: no punishment enemies, and only the largest version of each outcome."""
    fights = []
    for o in objs:
        if o["type"] != "enemy": continue
        cs = o["p"].get("if", [])
        if any("reputation" in c and c.get("op") == "<=" for c in cs): continue
        if any("flag" in c and any(w in c["flag"] for w in PUNISHMENT) and c.get("value", 1) != 0 for c in cs): continue
        fights.append(o)
    # versions: a flag tested with == against two or more different non-zero values
    values = defaultdict(set)
    for o in fights:
        for c in o["p"].get("if", []):
            if "flag" in c and c.get("op", ">=") == "==" and c.get("value", 1) != 0: values[c["flag"]].add(c["value"])
    for flag, vs in values.items():
        if len(vs) < 2: continue
        count = {v: sum(1 for o in fights if any(c.get("flag") == flag and c.get("op") == "==" and c.get("value") == v for c in o["p"].get("if", []))) for v in vs}
        keep = max(vs, key=lambda v: count[v])
        fights = [o for o in fights if not any(c.get("flag") == flag and c.get("op") == "==" and c.get("value") in vs - {keep} for c in o["p"].get("if", []))]
    return fights


def collect(data):
    """Every one-time reward: (region, quest or None, kind, bag). kind: chest, enemy, dialogue, quest."""
    out = []
    where = {}                                     # dialogue -> region of the first map that uses it
    for mid, objs in data["maps"].items():
        r = map_region(mid)
        if r is None: continue                     # encounter maps: nothing one-time
        for o in objs:
            dl = o["p"].get("dialogue")
            if dl:
                rr = later(r, o["p"].get("if"), [], data)
                if dl not in where or ORDER.index(rr) < ORDER.index(where[dl]): where[dl] = rr
        for o in objs:
            if o["type"] == "chest":
                b = Bag(); b.add(o["p"].get("effects"))
                out.append((later(r, o["p"].get("if"), [], data), None, "chest", b, {"source": f"chest:{mid}/{o['name']}"}))
        for o in placed_enemies(objs):
            e = data["enemies"][o["p"]["enemy"]]; b = Bag()
            b.essence = e.get("essence", 10); lo, hi = e.get("pearls", [0, 0]); b.pearls = (lo + hi) / 2
            out.append((later(r, o["p"].get("if"), [], data), None, "boss" if e.get("role") == "boss" else "enemy", b, {"enemy": e["id"], "source": f"enemy:{mid}/{o['name']}"}))
    for did, d in data["dialogue"].items():
        for b, q, effects in dialogue_rewards(d, data):
            base = where.get(did) or "river"
            out.append((later(base, [], [q] if q else [], data), q, "dialogue", b, {"stages": stages_of(effects), "dialogue": did, "sets": flags_set(effects), "source": f"dialogue:{did}"}))
    home = {}                                                    # where each enemy is first met
    for r, x, _, _, info in out:
        if "enemy" in info and info["enemy"] not in home: home[info["enemy"]] = r
    for qid, q in data["quests"].items():
        best = {}
        for h in q.get("on", []):
            b = Bag(); b.add(h.get("effects"))
            if b.value() == 0: continue
            region = map_region(h.get("id", "")) or (home.get(h.get("id")) if h["event"] == "enemy_killed" else None)
            if h["event"] == "quest_stage": region = stage_region(data, where, *h["id"].split("."))   # where that stage is reached
            stages = tuple(sorted(tuple(e["stage"]) for e in h.get("effects", []) if "stage" in e))
            key = stages or (h["event"], h.get("id", ""))     # hooks that end in the same stage are alternative endings
            info = {"stages": stages_of(h.get("effects")), "sets": flags_set(h.get("effects")), "source": hook_source(qid, h)}
            if h["event"] == "enemy_killed": info["killed"] = h.get("id")
            if key not in best or b.value() > best[key][1].value(): best[key] = (region, b, info)
        for _, (region, b, info) in best.items():
            out.append((later(region or first_region(qid, data, where), [], [qid], data), qid, "quest", b, info))
    # chests and dialogues that belong to side content (tests/side_quests.json "sources"): a side quest's id, or "optional"
    # for something no setup counts on, such as a reward behind a stat check
    sources = side_file().get("sources", {})
    out = [(r, sources.get(info.get("source"), q), kind, b, info) for r, q, kind, b, info in out]
    # of two bosses a player meets only one, count the one worth more
    for pair in ALTERNATIVES:
        worth = {x[4]["enemy"]: x[3].essence for x in out if x[4].get("enemy") in pair}
        if len(worth) > 1:
            keep = max(worth, key=worth.get)
            out = [x for x in out if x[4].get("enemy") not in pair or x[4]["enemy"] == keep]
            # and what is said only after the other one
            dropped = {d for d, boss in side_file().get("won_from", {}).items() if boss in pair and boss != keep}
            out = [x for x in out if x[4].get("dialogue") not in dropped]
    # a dialogue and a quest hook that set the same stage are two ways to one ending: count the richer
    best, rest = {}, []
    for x in out:
        r, q, kind, b, info = x
        if kind in ("dialogue", "quest") and q and info.get("stages"):
            key = (q, tuple(sorted(info["stages"])))
            if key not in best or b.value() > best[key][3].value(): best[key] = x
        else: rest.append(x)
    return rest + list(best.values()), where


def stage_region(data, where, quest, stage):
    """The earliest region where a dialogue moves a quest to this stage, or None."""
    found = [where[did] for did, d in data["dialogue"].items() if did in where
             for n in d.get("nodes", {}).values() for effects in [n.get("effects")] + [c.get("effects") for c in n.get("choices", [])]
             if [quest, stage] in [e.get("stage") for e in effects or []]]
    return min(found, key=ORDER.index) if found else None


def hook_source(qid, h): return f"hook:{qid}/{h['event']}:{h.get('id', '')}"


def stages_of(effects): return [tuple(e["stage"]) for e in effects or [] if "stage" in e]


def flags_set(effects): return [e["flag"][0] for e in effects or [] if "flag" in e and e["flag"][1]]


def first_region(qid, data, where):
    """A quest's home: the earliest region of a dialogue about it."""
    regions = [where[d] for d, x in data["dialogue"].items() if qid in dialogue_quests(x) and d in where]
    return min(regions, key=ORDER.index) if regions else "river"


def shops_by_region(data, where):
    out = defaultdict(list)
    for did, d in data["dialogue"].items():
        for n in d.get("nodes", {}).values():
            for effects in [n.get("effects")] + [c.get("effects") for c in n.get("choices", [])]:
                for e in effects or []:
                    if "shop" in e and did in where and e["shop"] not in out[where[did]]: out[where[did]].append(e["shop"])
    return out


# ---------------------------------------------------------------- the table
def table(data, side):
    """side: None for every side quest, else a set of the side quests done."""
    rewards, where = collect(data)
    main = {q for q, x in data["quests"].items() if x.get("main")}
    ores = {i for i, x in data["items"].items() if x.get("upgrade_ore")}
    shops = shops_by_region(data, where)
    rows = []; balance = 0.0; level = 1; essence = 0.0
    for rid, name, maps in REGIONS:
        pearls = ess = 0.0; mats = {"main": defaultdict(float), "side": defaultdict(float)}
        for region, q, kind, b, _ in rewards:
            if region != rid: continue
            is_side = q is not None and q not in main
            if is_side and side is not None and q not in side: continue
            pearls += b.pearls; ess += b.essence
            for i, n in b.items.items():
                if i in ores: mats["side" if is_side else "main"][i] += n
        buy, cost = [], 0
        best = {}
        for sid in shops.get(rid, []):
            s = data["shops"][sid]
            for st in s["stock"]:
                it = data["items"].get(st["item"])
                if not it or it.get("kind") not in ("weapon", "armor", "charm"): continue
                price = st.get("price") or it.get("price", 0)
                if st["item"] not in [x[0] for x in buy]: buy.append((st["item"], price)); cost += price
                if it["kind"] in ("weapon", "armor"):
                    v = it.get("multiplier", 1) if it["kind"] == "weapon" else it.get("defense", 0)
                    cap = min(s.get("max_upgrade", 5), FREE_UPGRADES)
                    if it["kind"] not in best or v > best[it["kind"]][1]: best[it["kind"]] = (st["item"], v, cap)
        upgrades = []
        for kind, (iid, v, cap) in sorted(best.items()):
            c = sum(upgrade_price(data, iid, k) for k in range(1, cap + 1)); upgrades.append((iid, cap, c)); cost += c
        balance += pearls - cost
        essence += ess
        while level < MAX_LEVEL and essence >= essence_for(level): essence -= essence_for(level); level += 1
        rows.append(dict(region=rid, name=name, maps=maps, pearls=round(pearls), essence=round(ess),
                         materials={k: {i: round(n, 2) for i, n in v.items()} for k, v in mats.items()},
                         buy=[dict(item=i, price=p) for i, p in buy], upgrades=[dict(item=i, to=t, price=c) for i, t, c in upgrades],
                         cost=cost, balance=round(balance), level=level))
    return rows, rewards


# ---------------------------------------------------------------- setups for the fight tests (task 3 of docs/work_plan.md)
UPGRADE_MULTIPLIER, UPGRADE_DEFENSE = .12, 4          # what one upgrade level adds: Game::UPGRADE_MULTIPLIER, UPGRADE_DEFENSE
SETUPS_FILE = os.path.join(ROOT, "tests", "setups.json")


def side_file():
    return json.load(open(os.path.join(ROOT, "tests", "side_quests.json")))


def shares(before):
    """The side quests of each setup, from a list ranked least to most helpful: (half, quarter)."""
    n = len(before)
    half = before[:math.ceil(n / 2)]                                     # at least half: the least helpful
    k = max(0, math.ceil(n / 4) - 1)                                     # just under a quarter: the most helpful
    quarter = before[n - k:] if k else []
    return half, quarter


def gear(data, pearls, ores, shops_open, max_upgrade, rewards_gear, level):
    """The best weapon and armor these pearls buy, then upgrades, then charms. Returns the choice and the pearls left."""
    items = data["items"]
    def ok(st):          # a shop line that is for sale at this level
        return all(not ("level" in c) or level >= c["level"] for c in st.get("if", []))
    sold = {}
    for sid in shops_open:
        for st in data["shops"][sid]["stock"]:
            it = items.get(st["item"])
            if it and it.get("kind") in ("weapon", "armor", "charm") and ok(st):
                price = st.get("price") or it.get("price", 0)
                sold[st["item"]] = min(price, sold.get(st["item"], price))
    owned = {i: 0 for i in rewards_gear} | {"wooden_staff": 0, "monk_robe": 0}
    def options(kind): return [(i, p) for i, p in list(sold.items()) + list(owned.items()) if items[i].get("kind") == kind]
    best = None
    for w, wp in options("weapon"):
        for a, ap in options("armor"):
            cost = (0 if w in owned else wp) + (0 if a in owned else ap)
            if cost > pearls: continue
            left, wu, au, ore = pearls - cost, 0, 0, ores
            while True:      # upgrade whichever helps more per pearl, until nothing more can be done
                steps = []
                for kind, lvl, item in (("w", wu, w), ("a", au, a)):
                    if lvl >= max_upgrade: continue
                    price = upgrade_price(data, item, lvl + 1)
                    if left >= price and (lvl < 3 or ore > 0): steps.append((kind, price, 1 if lvl >= 3 else 0))   # past +3: pearls and ore
                if not steps: break
                kind, price, o = min(steps, key=lambda x: x[1])
                left -= price; ore -= o
                if kind == "w": wu += 1
                else: au += 1
            score = (items[w].get("multiplier", 1) + UPGRADE_MULTIPLIER * wu) * (1 + (items[a].get("defense", 0) + UPGRADE_DEFENSE * au) / 100)
            if best is None or score > best[0] + 1e-9 or (abs(score - best[0]) < 1e-9 and left > best[5]):
                best = (score, w, wu, a, au, left)
    _, w, wu, a, au, left = best
    charms = sorted((i for i, p in owned.items() if items[i].get("kind") == "charm"), key=lambda i: -items[i].get("price", 0))
    for i, p in sorted(((i, p) for i, p in sold.items() if items[i].get("kind") == "charm" and i not in owned), key=lambda x: -x[1]):
        if len(charms) >= 2: break
        if p <= left: charms.append(i); left -= p
    return dict(weapon=w, weapon_upgrade=wu, armor=a, armor_upgrade=au, charms=charms[:2]), left


def build_setup(data, rewards, where, side, region, chosen, boss=None):
    """What a player has when they reach a boss (or arrive in a region, boss None) having done the chosen side quests."""
    main = {q for q, x in data["quests"].items() if x.get("main")}
    ores = {i for i, x in data["items"].items() if x.get("upgrade_ore")}
    ri = ORDER.index(region)
    entry = next((b for b in side["bosses"] if b["boss"] == boss), {})
    quest = entry.get("quest")
    bosses = {i for i, x in data["enemies"].items() if x.get("role") == "boss"}
    pearls = essence = 0.0; got = defaultdict(float); powers = set()
    for r, q, kind, b, info in rewards:
        idx = ORDER.index(r)
        if idx > ri or (boss is None and idx == ri): continue
        if q is not None and q not in main and q not in chosen: continue
        if boss and idx == ri:
            beaten = set(entry.get("beaten_first", []))
            if (kind == "boss" and info.get("enemy") not in beaten) or (info.get("killed") in bosses and info["killed"] not in beaten): continue
            after = side.get("won_from", {}).get(info.get("dialogue"))
            if after and after not in beaten: continue                     # said only after a boss not yet beaten
            if q == quest: continue                                          # nor anything of the boss's own quest given
        if boss and set(info.get("sets", [])) & set(entry.get("ending_flags", [])): continue   # nor its quest settled another way
        pearls += b.pearls; essence += b.essence; powers |= b.powers
        for i, n in b.items.items(): got[i] += n
    powers = {p for p in powers if p not in side.get("main_powers", {}).get(region, []) or boss is None}   # given at the end of a region
    for reg, ps in side.get("main_powers", {}).items():
        if ORDER.index(reg) < ri: powers |= set(ps)
    flags = {}
    for sq in side["side_quests"]:
        if sq["id"] in chosen: flags.update(sq.get("flags", {})); powers |= set(sq.get("powers", []))
    level, e = 1, essence
    while level < MAX_LEVEL and e >= essence_for(level): e -= essence_for(level); level += 1
    shops = shops_by_region(data, where)
    gated = {sh: sq["id"] for sq in side["side_quests"] for sh in sq.get("shops", [])}
    shops_open = [s for reg in ORDER[:ri + 1] for s in shops.get(reg, [])
                  if (boss or ORDER.index(reg) < ri) and (s not in gated or gated[s] in chosen)]
    max_up = max([min(data["shops"][s].get("max_upgrade", 5), 5) for s in shops_open] or [0])
    reward_gear = [i for i, n in got.items() if n > 0 and data["items"].get(i, {}).get("kind") in ("weapon", "armor", "charm")]
    forge_ores = {data["shops"][s].get("ore") for s in shops_open} - {None}   # each master forge takes only its own material
    g, left = gear(data, pearls, int(sum(n for i, n in got.items() if i in forge_ores)), shops_open, max_up, reward_gear, level)
    peaches = min(3 + int(sum(n for i, n in got.items() if i == "peach")), data["items"]["peach"].get("max", 99))
    return dict(level=level, vitality=(level - 1) // 2, strength=level // 2, **g, peaches=peaches, pearls_left=round(left),
                essence=round(essence), side_quests=sorted(chosen), flags=flags, powers=sorted(powers))


def setups(data):
    side = side_file(); rewards, where = collect(data)
    out = {"about": "Made by tools/economy.py --write-setups from data/, maps/ and tests/side_quests.json. Do not edit by hand.",
           "bosses": {}, "arrival": {}}
    for b in side["bosses"]:
        half, quarter = shares(b["before"])
        out["bosses"][b["boss"]] = {k: build_setup(data, rewards, where, side, b["region"], set(v), b["boss"])
                                    for k, v in (("half", half), ("quarter", quarter), ("none", []))}
    for rid, _, maps in REGIONS:
        if not maps: continue
        before = sorted((q for q in side["side_quests"] if ORDER.index(q["region"]) < ORDER.index(rid)), key=lambda q: (q["help"], q["id"]))
        half, _ = shares([q["id"] for q in before])
        out["arrival"][rid] = build_setup(data, rewards, where, side, rid, set(half))
    return out


def totals(data):
    return (len(data["items"]), len(data["enemies"]), sum(1 for objs in data["maps"].values() for o in objs if o["type"] == "enemy"),
            sum(1 for objs in data["maps"].values() for o in objs if o["type"] == "chest"))


def parse_side(arg, data):
    if arg in (None, "all"): return None
    if arg == "none": return set()
    if os.path.exists(arg):
        d = json.load(open(arg)); d = d.get("side", d) if isinstance(d, dict) else d
        return set(d)
    chosen = set(x for x in arg.split(",") if x)
    unknown = chosen - set(data["quests"])
    if unknown: sys.exit(f"economy: no such quest: {', '.join(sorted(unknown))}")
    return chosen


# ---------------------------------------------------------------- task 7: what side content offers
KINDS = ("weakness", "material", "unique", "ally", "power")
KIND_NAMES = {"weakness": "a boss's weakness", "material": "upgrade material", "unique": "a charm or staff no shop has",
              "ally": "an ally", "power": "a power"}
META = {"id", "name", "text", "icon", "kind", "price", "trait", "regalia"}


def setters(data, where):
    """flag -> [(source, quest, region)] for every effect that sets the flag, as the sources mapping sees them."""
    out = defaultdict(list); sources = side_file().get("sources", {})
    def add(effects, source, quest, region):
        for f in flags_set(effects): out[f].append((source, sources.get(source, quest), region))
    for did, d in data["dialogue"].items():
        qs = dialogue_quests(d)
        for n in d.get("nodes", {}).values():
            for effects in [n.get("effects")] + [c.get("effects") for c in n.get("choices", [])]:
                st = effect_quests(effects)
                q = st[0] if st else (next(iter(qs)) if len(qs) == 1 else None)
                add(effects, f"dialogue:{did}", q, later(where.get(did) or "river", [], [q] if q else [], data))
    for qid, q in data["quests"].items():
        for h in q.get("on", []): add(h.get("effects"), hook_source(qid, h), qid, later(map_region(h.get("id", "")) or first_region(qid, data, where), h.get("if"), [qid], data))
    return out


def unique_item(data, item):
    """A charm or staff with an effect or trait that nothing sold in a shop has."""
    it = data["items"].get(item, {})
    if it.get("kind") not in ("charm", "weapon"): return False
    sold = [data["items"][st["item"]] for sh in data["shops"].values() for st in sh["stock"] if st["item"] in data["items"]]
    if it["kind"] == "weapon": return bool(it.get("trait")) and it["trait"] not in {x.get("trait") for x in sold if x.get("kind") == "weapon"}
    have = {k for x in sold if x.get("kind") == "charm" for k in x if k not in META}
    return any(k not in have for k in it if k not in META)


def audit(data):
    """Region by region: what side quests and optional places give, sorted into task 7's five kinds, and their essence
    against the main quests'. A region passes with three kinds and 40% of the main quests' essence."""
    sf = side_file(); side_ids = {q["id"] for q in sf["side_quests"]}; side_region = {q["id"]: q["region"] for q in sf["side_quests"]}
    is_side = lambda q: q in side_ids or q == "optional"
    rewards, where = collect(data)
    main = {q for q, x in data["quests"].items() if x.get("main")}
    rows = {r: {"region": r, "side_essence": 0, "main_essence": 0, "kinds": defaultdict(set)} for r in ORDER}
    for r, q, kind, b, info in rewards:
        if is_side(q):
            rows[r]["side_essence"] += b.essence
            what = q if q != "optional" else info.get("source", "optional")
            for i, n in b.items.items():
                if data["items"].get(i, {}).get("kind") == "ore": rows[r]["kinds"]["material"].add(f"{i} ({what})")
                if unique_item(data, i): rows[r]["kinds"]["unique"].add(f"{i} ({what})")
            for pw in b.powers: rows[r]["kinds"]["power"].add(f"{pw} ({what})")
        elif q in main or kind == "boss": rows[r]["main_essence"] += b.essence
    flags = setters(data, where); weak = set()
    def credit(conditions, kind, label):
        before = sum(len(x["kinds"][kind]) for x in rows.values())
        for c in conditions:
            if "flag" in c and not c["flag"].startswith("finale."):
                for source, q, region in flags[c["flag"]]:
                    if is_side(q): rows[region]["kinds"][kind].add(f"{label} ({q if q != 'optional' else source})")
            elif "stage" in c and is_side(c["stage"][0]):
                q = c["stage"][0]
                rows[stage_region(data, where, q, c["stage"][1]) or side_region[q]]["kinds"][kind].add(f"{label} ({q})")
        if kind == "weakness" and sum(len(x["kinds"][kind]) for x in rows.values()) > before: weak.add(label)
    for eid, e in data["enemies"].items():
        for w in e.get("weaknesses", []): credit(w["if"], "weakness", eid)
    for a in data["allies"]: credit(a["if"], "ally", a["id"] + " in " + ", ".join(a["bosses"]))
    for p in data["powers"]:   # a power made stronger counts as a power (task 8)
        if p.get("stronger"): credit([{"flag": p["stronger"]}], "power", p["id"] + ", stronger")
    for qid, q in data["quests"].items():
        for h in q.get("on", []):
            if any("add" in e and e["add"][0] == "finale.allies" for e in h.get("effects", [])): credit(h.get("if", []), "ally", "the last stand")
    for x in sf.get("weaknesses", []): rows[x["region"]]["kinds"]["weakness"].add(f"{x['enemy']} ({x['from']})")
    out = []
    missing = sorted({b["boss"] for b in sf["bosses"]} - weak)
    against = None
    for r in ORDER:            # a region with no main quest of its own (task 8's) is side content for the one before it
        if rows[r]["main_essence"]: against = r
        elif against and (rows[r]["side_essence"] or any(rows[r]["kinds"].values())): rows[r]["main_essence"] = rows[against]["main_essence"]; rows[r]["against"] = against
    if missing: out.append({"region": "bosses", "missing": missing, "ok": False})
    for r in ORDER:
        x = rows[r]
        if not x["main_essence"] and not x["side_essence"] and not any(x["kinds"].values()): continue   # a region not built yet (task 8)
        x["side_essence"] = round(x["side_essence"]); x["main_essence"] = round(x["main_essence"])
        x["kinds"] = {k: sorted(v) for k, v in x["kinds"].items() if v}
        x["share"] = round(100 * x["side_essence"] / x["main_essence"]) if x["main_essence"] else 0
        x["ok"] = len(x["kinds"]) >= 3 and x["share"] >= 40
        out.append(x)
    return out


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--side", help="all (default), none, a comma list of quest ids, or a JSON file of them")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--check-totals", metavar="CHECKER", help="run the content checker and fail unless its totals match this tool's")
    ap.add_argument("--write-setups", action="store_true", help="write tests/setups.json, the fight tests' setups")
    ap.add_argument("--check-traits", action="store_true", help="fail if two staffs sold in the same region share a trait")
    ap.add_argument("--check-setups", action="store_true", help="fail unless tests/setups.json is what --write-setups would write")
    ap.add_argument("--audit", action="store_true", help="what each region's side content offers (task 7); fails unless every region has three kinds and 40%% of the main essence")
    a = ap.parse_args()
    data = load(); side = parse_side(a.side, data)
    if a.check_totals:
        import subprocess
        out = subprocess.run([a.check_totals, ROOT], capture_output=True, text=True).stdout
        theirs = next((l for l in out.splitlines() if l.startswith("totals:")), "(no totals line)")
        i, e, p, c = totals(data); ours = f"totals: {i} items, {e} kinds of enemy, {p} placed enemies, {c} chests"
        print(f"checker: {theirs}\neconomy: {ours}")
        sys.exit(0 if theirs == ours else 1)
    if a.check_traits:
        _, where = collect(data); bad = []
        for region, sids in shops_by_region(data, where).items():
            seen = {}
            for sid in sids:
                for st in data["shops"][sid]["stock"]:
                    it = data["items"].get(st["item"], {})
                    if it.get("kind") != "weapon": continue
                    t = it.get("trait")
                    if t in seen and seen[t] != st["item"]: bad.append(f"{region}: {st['item']} and {seen[t]} share the trait {t}")
                    seen[t] = st["item"]
        print("\n".join(bad) or "every region's staffs have different traits")
        sys.exit(1 if bad else 0)
    if a.write_setups or a.check_setups:
        text = json.dumps(setups(data), indent=1) + "\n"
        if a.write_setups: open(SETUPS_FILE, "w").write(text); print(SETUPS_FILE); return
        same = os.path.exists(SETUPS_FILE) and open(SETUPS_FILE).read() == text
        print("tests/setups.json is up to date" if same else "tests/setups.json is out of date: run tools/economy.py --write-setups")
        sys.exit(0 if same else 1)
    if a.audit:
        rows = audit(data)
        if a.json: print(json.dumps(rows, indent=1)); sys.exit(0 if all(r["ok"] for r in rows) else 1)
        for r in rows:
            if r["region"] == "bosses": print("Main bosses with no weakness from side content: " + ", ".join(r["missing"])); continue
            whose = f"{NAMES[r['against']].lower().removeprefix('the ')}'s main quests'" if r.get("against") else "the main quests'"
            print(f"{NAMES[r['region']]}: side essence {r['side_essence']} of {whose} {r['main_essence']} ({r['share']}%), "
                  f"{len(r['kinds'])} kinds{'' if r['ok'] else '  <-- short'}")
            for k in KINDS:
                print(f"  {KIND_NAMES[k] + ':':<30} {'; '.join(r['kinds'].get(k, [])) or '-'}")
        sys.exit(0 if all(r["ok"] for r in rows) else 1)
    rows, _ = table(data, side)
    if a.json: print(json.dumps(rows, indent=1)); return
    print(f"Side quests: {'all' if side is None else ', '.join(sorted(side)) or 'none'}\n")
    print(f"{'Region':<19}{'Pearls':>8}{'Essence':>9}  {'Materials (main / side)':<26}{'To buy':>8}{'Balance':>9}{'Level':>7}")
    for r in rows:
        mats = lambda k: ", ".join(f"{i} {n:g}" for i, n in sorted(r['materials'][k].items())) or "-"
        print(f"{r['name']:<19}{r['pearls']:>8}{r['essence']:>9}  {mats('main') + ' / ' + mats('side'):<26}{r['cost']:>8}{r['balance']:>9}{r['level']:>7}")
    print("\nThings to buy:")
    for r in rows:
        if not r["buy"]: continue
        print(f"  {r['name']}: " + ", ".join(f"{b['item']} {b['price']}" for b in r["buy"]) + "; " +
              ", ".join(f"{u['item']} to +{u['to']} {u['price']}" for u in r["upgrades"]))
    i, e, p, c = totals(data)
    print(f"\ntotals: {i} items, {e} kinds of enemy, {p} placed enemies, {c} chests")


if __name__ == "__main__":
    main()
