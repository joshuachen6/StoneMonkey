"""Summarises playtest logs (task 15 of docs/work_plan.md): deaths per map and per enemy, time per quest stage, and boss results.
Usage: python tools/playtest_summary.py playtest_2026-12-23.log [more logs...]
The game writes the logs in its saves folder while the "Playtest log" setting is on. Each line is tab-separated key=value fields."""
import sys
from collections import Counter, defaultdict


def seconds(t):
    h, m, s = (int(x) for x in t.split(":"))
    return h * 3600 + m * 60 + s


def read(paths):
    for path in paths:
        with open(path, encoding="utf-8") as f:
            for line in f:
                fields = dict(part.split("=", 1) for part in line.rstrip("\n").split("\t") if "=" in part)
                if "event" in fields:
                    fields["file"] = path
                    yield fields


def main(paths):
    if not paths:
        print(__doc__.strip()); return 1
    by_map, by_enemy, bosses = Counter(), Counter(), defaultdict(list)
    stage_time = defaultdict(list)   # quest stage -> seconds spent in it, until the quest's next stage
    open_stage = {}
    for f in read(paths):
        kind = f["event"]
        if kind == "death":
            by_map[f.get("map", "?")] += 1; by_enemy[f.get("by", "?")] += 1
        elif kind == "quest":
            key = (f["file"], f.get("quest", "?"))
            now = seconds(f.get("time", "0:0:0"))
            if key in open_stage:
                stage, since = open_stage[key]
                stage_time[f"{key[1]}.{stage}"].append(now - since)
            open_stage[key] = (f.get("stage", "?"), now)
        elif kind == "boss":
            bosses[f.get("boss", "?")].append(f)
    print("Deaths per map")
    for k, v in by_map.most_common(): print(f"  {k:28} {v}")
    print("Deaths per enemy or cause")
    for k, v in by_enemy.most_common(): print(f"  {k:28} {v}")
    print("Time per quest stage (minutes: average, longest, runs)")
    for k, v in sorted(stage_time.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        print(f"  {k:40} {sum(v) / len(v) / 60:6.1f} {max(v) / 60:6.1f} {len(v):4}")
    print("Boss fights (won / lost / left; average seconds; average health left when won)")
    for k, fights in sorted(bosses.items()):
        r = Counter(f.get("result") for f in fights)
        won = [int(f.get("health", "0%").rstrip("%")) for f in fights if f.get("result") == "won"]
        secs = [float(f.get("seconds", 0)) for f in fights]
        print(f"  {k:28} {r['won']:3} / {r['lost']:3} / {r['left']:3}   {sum(secs) / len(secs):6.0f}s   {(sum(won) / len(won)) if won else 0:5.0f}%")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
