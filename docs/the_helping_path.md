# The helping path

**Kind:** balance patch, work plan for an implementing agent · **Status:** ready · **Apply after:** `docs/work_plan.md`

A player who is weak at combat can finish Stone Monkey if they go out of their way to earn favor and help others. Talking, trickery and kindness solve every regional conflict, and everyone the player helped stands with them against the Six-Eared Macaque.

## Purpose

- **Effort can replace skill.** Fallout lets a talker finish the game. Stone Monkey should let a helper finish it.
- **The story supports it.** In *Journey to the West*, nobody can tell the real Wukong from the Six-Eared Macaque until everyone who knows the real one is gathered. The fake is defeated by those who know the true monkey king.
- **It completes the side-quest rule.** Players who do the most side content are the ones who earn the most help.

This is not a no-combat mode. The player still needs basic dodging: a short final duel and a few unavoidable fights remain. What changes is how much skill those fights need.

## The goal

| Player | Result at Normal difficulty |
| --- | --- |
| Skilled, little side content | Wins through skill, as `work_plan.md` sets out |
| Weak at combat, helps everyone they can | Wins, facing only a few small fights and a short final duel with many helpers |
| Weak at combat, little side content | Should play on Easy |

## Definitions used in this document

**The clumsy bot.** A new bot setting in `tests/helpers.h`, standing for a player with minimal combat skill:

| Behavior | Setting |
| --- | --- |
| Dodging | Tries to dodge half of the attacks it could dodge, and reacts 12 ticks late |
| Attacking | Attacks whenever an enemy is in reach, with no thought for timing |
| Healing | Eats a peach below 30% health, even mid-fight |
| Moving | Walks toward the nearest enemy, without circling |

**A forced fight.** A fight the player cannot avoid by talking, sneaking, leaving the map, paying or choosing another solution.

**The helping route.** A file, `tests/helping_route.json`, listing the choices a helping player makes in every main and side quest: talk and trick outcomes where they exist, every favor earned, every ally recruited, low infamy, and debts honored. The tests use it to build the helping player's state.

## Task 1: A way past every regional boss without fighting

**Why:** most main conflicts already have a non-combat outcome. The game should guarantee one everywhere except the finale.

**Change**

1. **Audit.** List every main boss and required elite fight, with each way to settle it. Mark which ways need fighting. Report the table.
2. **Where only fighting works, add one other way,** built from systems the game already has: a dialogue check on spirit or reputation, an item found in side content, a favor, a bribe or a trick. Follow the existing three-solution pattern of the quest. Keep each new solution as demanding in effort as the fight is in skill: it should need at least one side quest or a reputation threshold, never only a dialogue choice.
3. **Keep the consequences.** A peaceful outcome changes the world as the quest's other outcomes do, with its own costs. It is never a free skip.
4. Add a test for every main quest that completes it through its non-combat outcome, starting from the helping route's state at that point.

**Done when:** every main boss except the Six-Eared Macaque can be passed without a fight, and each such path has a test.

## Task 2: Fewer forced fights on the road

**Why:** ambushes, guarded gates and wandering enemies force small fights everywhere. A helping player should face few of them.

**Change**

1. **Friends do not ambush.** Fighters of a faction at reputation 40 or higher, including demons with infamy below 20, never start a fight with the player. They talk instead, as Old Whisker's people already do after the talk outcome.
2. **Encounters that are not fights.** When an ambush roll would send only friendly fighters, the scroll map offers a peaceful encounter instead: a traveler, a peddler or a stranded cart. Use the existing encounter maps with characters in place of enemies. Add their lines to `data/text_en.json`.
3. **Escape stays open.** Leaving an encounter map by any edge already returns the player to the scroll map. Keep this true in every encounter.
4. **Count the forced fights.** Add a test that walks the helping route and counts forced fights.

**Target:** on the helping route, the forced fights other than the finale number 5 or fewer across the whole game, each against at most 2 minions, and none against an elite or boss.

**Done when:** the counting test passes, and lists each remaining forced fight by map.

## Task 3: Helpers in the final fight

**Why:** this is the heart of the helping path. The more people the player helped, the more stand with them against the Macaque.

### Who helps

Each helper is earned by an existing outcome, and does one distinct thing. The agent maps each helper to the real flags and quest stages in `data/`. Where no outcome fits exactly, report it instead of inventing one.

| Helper | Earned by | Action in the fight |
| --- | --- | --- |
| Old Whisker | The talk outcome of *The Stolen River* | Floods a third of the arena for 4 seconds. The Macaque cannot dodge in the water. |
| The tribe | A strong mountain: building plots and residents | Hold the Macaque in place for 2 seconds |
| Grandmother Mo | Alive at the finale | Heals the player by 30% of maximum health, once per fight |
| The hermit | Learning the cloud somersault from him | Calls out the real Macaque when he splits, and makes the copies vanish |
| The sea's ruler | A ruler crowned without fighting | A wave that interrupts the Macaque's current attack |
| Heaven's champion | Cleared at the trial, or Heaven's favor | Lightning that pins the Macaque for 3 seconds |
| The crab deserter | *Out of Shell*, any outcome that spares him | Blocks one attack aimed at the player |
| Diver Zhu | *The Pearl Tax* settled in the village's favor | Throws a net that slows the Macaque for 3 seconds |
| The rogue immortals | The rebel road in the sky | A volley that knocks the Macaque back |
| The clans' leader | Backing the Iron Fan Widow or the Bull Demon King, with low infamy | A fan gust or a charge that staggers the Macaque |

The Hundred Nights and the Burning Night can cost helpers. A character who died or left does not come.

### How helpers act

1. **A rhythm, not a crowd.** One helper acts at a time, chosen in turn from those earned. The time between actions is:

```text
seconds between helper actions = max(5, 40 / number of helpers)
```

Two helpers act every 20 seconds, eight every 5 seconds.

2. **Readable.** Each helper calls out before acting, with a line of text and a sound, and their effect is clearly drawn. At most two helpers are on screen at once.
3. **Never in the way.** Helper actions never hurt or block the player.
4. **The player finishes it.** Helpers cannot reduce the Macaque below 10% health. The last blows must be the player's.
5. **He fights back.** In the Macaque's second phase, once per phase, he copies a helper's action against the player, as he copies the player's own habits. This keeps the fight about the Macaque.
6. **Patrons help, at a price.** A patron's army can help as one more helper, and its help adds to that patron's debt, as `docs/patrons_and_price.md` sets out.

### Earlier waves of the last stand

A strong mountain already holds everywhere in the last stand. Make sure the helping route reaches that state, so the player's part in the waves is choosing where helpers stand, not fighting each wave.

**Done when:** every helper on the list works in a test, and the rules above each have a test.

## Task 4: Balance the helping path

**Targets, at Normal difficulty**

| Fight | Setup | Clumsy bot wins | Careful bot wins |
| --- | --- | --- | --- |
| Six-Eared Macaque, both forms | Helping route: every helper | 8/10 or more | 10/10 |
| Six-Eared Macaque, both forms | Half the helpers on the list | 4/10 to 6/10 | 9/10 or more |
| Six-Eared Macaque, both forms | No helpers | 0/10 | As `work_plan.md` sets out |
| Each forced fight from task 2 | Helping route | 9/10 or more | 10/10 |

The level and gear in each setup are those the helping route gives at that point, not the expected levels of `work_plan.md`.

**Change**

1. Add the clumsy bot, the helping-route setup, and a fight test for each row.
2. Tune in this order: helper timing and effects, then the Macaque's second-phase copy of a helper, then the Macaque's damage. Never his health.
3. A skilled player with no helpers must still meet every target `work_plan.md` sets for the Macaque. The helping path must not make the finale easier for players who earned no help.

**Done when:** every row passes.

## Task 5: Let players find the path

**Why:** a path nobody notices does not help anyone.

**Change**

1. **Hints along the way.** At least once per act, a character says plainly that kindness is remembered: for example, Old Ape on the first day, the hermit, and Grandmother Mo before the finale.
2. **A record of who will come.** The character screen gets a short list, "Those who know you", naming every helper earned so far, with one line each on what they will do. It shows no count of missing helpers.
3. **The finale names them.** As the fight begins, each helper present says one line. In the epilogue, each helper's fate is named, as the epilogue already does for residents.
4. All text goes in `data/text_en.json`.

**Done when:** the list appears in the character screen, and each helper has finale and epilogue lines.

## One rule this patch changes

`work_plan.md` task 7 says an ally must never win a boss fight alone. That rule stays for every regional boss. **The finale has its own rule instead:** helpers may bring the Macaque down to 10% health, and the player must finish him. Note this change in `work_plan.md` task 7, and in the "Balancing by side quests" section of `Stone Monkey game plan.md`.

## Out of scope

- A mode with no combat at all. The final duel stays.
- New quests or areas. Helpers come from outcomes that already exist.
- Changing difficulty settings. Easy remains the answer for players weak at combat who skip side content.

## Reporting

After each task, report:

- What changed, by file
- Task 1's audit table, before and after
- Task 2's list of remaining forced fights
- Task 3's map of each helper to its flags and quest stages, and any helper with no fitting outcome
- Task 4's results for every row, before and after tuning
- Any conflict with a design document, quoted
