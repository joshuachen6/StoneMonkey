# Running a playtest

Written for task 15 of `docs/work_plan.md`. Half a page for whoever sits beside the player.

## Before

- In **Settings**, turn on **Playtest log**. The game then writes `playtest_<date>.log` in its saves folder (`~/.local/share/stone-monkey` on Linux, `%APPDATA%\StoneMonkey` on Windows). It records deaths, quest stages, maps entered, purchases and upgrades, and boss fights. The log stays on that computer; copy it off yourself afterward.
- Use a fresh save unless you are testing a later part, and note the difficulty.

## During

- Do not help. If the player is stuck, wait two minutes before saying anything, and write down where it happened and what they tried.
- Watch for, and note with the play time:
  - moments they read a sign or a line of dialogue twice, or skip it;
  - places they walk back and forth looking for the way;
  - deaths they call unfair, and what they say hit them;
  - stretches where they stop talking, or say "again?";
  - anything they try that the game does not allow.

## After

Ask, in this order, without suggesting answers:

1. What were you trying to do just before you stopped?
2. Was there a moment you did not know where to go? Where?
3. Which fight was the hardest? Did it feel fair?
4. Which character do you remember, and why?
5. Was there a part you wanted to skip?
6. What would you tell a friend about the game?

Then run `python tools/playtest_summary.py <log files>` for deaths per map and per enemy, time spent in each quest stage, and boss results.

## Reporting a bug

Write each bug down with:

- **What happened:** what the game did.
- **Where:** the map and roughly where on it, and the play time.
- **Expected:** what the player thought would happen.
- **Save:** a copy of the save file from the saves folder, if possible.
