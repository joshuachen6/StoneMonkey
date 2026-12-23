# Stone Monkey work plan

**Kind:** work plan for an implementing agent · **Based on:** a code review, measurements and two playtests (Easy and Normal), 22 December 2026 · **Status:** ready

This is the complete plan for the next round of work on Stone Monkey. It has seventeen tasks in six phases. Each task says why it matters, what to change, what not to touch, and how to prove it is done. Work through the phases in order. Each task should land as its own change, with the test suite passing.

## What prompted this plan

| Source | Finding |
| --- | --- |
| Code review | 146 of 147 tests pass. The only failure, `content passes its checker`, is caused by `assets/` being absent, which is expected in a fresh clone. |
| Code review | `Stone Monkey game plan.md` no longer describes the game, and `tools/make_maps.py` overwrites changes made in Tiled |
| Fight tests | Many elites and hunters are beaten 10 times out of 10 by a bot that never dodges |
| Easy playtest | The whole game was finished at level 10. The fight tests assume level 15 to 18 in the Reckoning. |
| Easy playtest | Pearls pile up late in the game, and the sea bosses can be beaten easily for end-game gear |
| Normal playtest | The Vault Warden is one of the easiest bosses |
| Normal playtest | There is no reason to upgrade early gear instead of buying better gear |
| Normal playtest | Heaven looks empty, and its drifting clouds are precise and unintuitive |
| Normal playtest | The story can be finished by going straight to each objective. Side content, resources and allies make no difference. |
| Decision | Each world gets one new optional area |

## The side-quest rule

The game's balance is built around how many side quests a player completes:

| Side quests completed | The story at Normal difficulty |
| --- | --- |
| 50% or more | Moderate: a careful player wins |
| 25% to 50% | Hard |
| Under 25% | Possible, but only with extreme skill |

This is a balancing target, not a game rule. **The game never counts side quests.** Nothing in the game reads how many side quests are done, and no boss, reward or dialogue changes because of a count. The thresholds come out of the rewards and the boss difficulty alone, and only the tests check them.

Three principles hold throughout:

1. **Power comes from rewards, never from hidden scaling.** Bosses do not get weaker because the player did side quests. Side quests give the levels, gear, materials, boss weaknesses and allies that make the difference, so the player can see why they got stronger.
2. **Any half counts.** Every 50% of side quests must be enough, not only the most useful half. The tests use the least helpful half.
3. **Counted per boss.** For each main boss, the percentage counts only side quests the player could have finished before reaching it.

## Rules for every task

1. **Run the tests after every change:** `cmake -B build && cmake --build build -j && ctest --test-dir build`. Without `assets/`, the only failure allowed is `content passes its checker`, and only for missing files under `assets/`.
2. **Keep the logic deterministic.** No new randomness outside `Rng`, and no clocks in `src/logic/`. The replay test must keep passing.
3. **All player-facing text goes in `data/text_en.json`.**
4. **Never regenerate an existing map** (task 2).
5. **Do not change design documents** in `docs/` except where a task says so. If a task conflicts with a design document, stop and report the conflict instead of choosing.
6. **Keep the fairness rules** of `Stone Monkey game plan.md` section 7: enemy windups of at least 24 ticks, a distinct pose and sound for each attack, ground marks for large attacks, and no turning toward the player in the last 6 ticks before an attack is active.
7. **Never raise enemy health to make a fight harder.** Longer fights are not harder fights. Tune rest, damage, attacks and stagger instead.
8. **Balance at Normal difficulty,** unless a task says otherwise. Do not change `data/difficulty.json`.
9. **Report numbers.** Every task that changes balance reports its measurements before and after.

## Phase 1: Foundations

### Task 1: An economy and progression tool

**Why:** every later balance task needs to know what a player has at each point in the game.

**Change**

Add `tools/economy.py`. From `data/` and `maps/`, for each region in play order, it prints:

| Column | Meaning |
| --- | --- |
| One-time pearls | Chests, quest and dialogue rewards, and first defeats of placed enemies, at the average of each drop range |
| One-time essence | The same sources, for essence |
| Materials | Each upgrade material found there, split between main path and side content |
| Things to buy | Gear sold there, and upgrading the best weapon and armor sold there to +3 |
| Running balance | Pearls left if the player buys everything listed, carried to the next region |
| Level reached | The level at the end of the region, starting from level 1 |

Order regions as in the game: river, Spirit Terrace once it exists, Cracked Plain, White Bone Ridge, Upper Sea, Deep Sea, Black Water Mouth, Outer Heaven, Inner Heaven, Tushita Palace, and the Reckoning.

The tool can print each column for any chosen set of side quests (task 3).

**Done when:** the tool prints the table, and its totals match the content checker's counts of items and enemies.

### Task 2: Make Tiled the source of the maps

**Why:** `tools/make_maps.py` overwrites any change made in Tiled. Tasks 8 and 12 need many map edits, and making each one in Python is slow and error-prone.

**Change**

1. Make `tools/make_maps.py` refuse to overwrite a map that already exists, unless it is run with `--overwrite <map id>`. The refusal message explains that maps are now edited in Tiled.
2. Update the README sections "Where things are" and "To make the assets again", and `docs/locations/README.md`, to say so.
3. Confirm that the content checker validates hand-edited maps: walls, exits, spawns and the fighting-space rule. List any rule that is only enforced inside the generator, and move it into the checker.

From now on, add objects to existing maps with Tiled, or with a one-off script that only appends objects to existing layers and changes nothing else.

**Done when:** running `tools/make_maps.py` with no arguments changes no file in `maps/`, and the checker enforces every map rule the generator used to guarantee.

### Task 3: Side-quest setups and the perfect bot

**Why:** the side-quest rule is checked by building players who have done a chosen share of side quests and fighting each boss with them.

**Change**

1. **List the side quests, outside the game.** Write `tests/side_quests.json`. It names every side quest and, for each main boss, the side quests a player could have finished before reaching it. Only the tests and `tools/economy.py` read this file. Add nothing to `data/` that marks a quest as side or counts finished quests, and no game code that reads such a count.
2. **Rank each boss's side quests** from least to most helpful, by the levels, gear, materials, weaknesses, allies and powers they give.
3. **Build three setups per main boss,** each with the level, gear, items, weaknesses and allies the player would have, including all main-path content before that boss:

| Setup | Side quests completed | Which ones |
| --- | --- | --- |
| Half | Exactly 50% | The least helpful half |
| Quarter | Just under 25% | The most helpful ones, up to that share |
| None | 0% | None |

The gear in each setup is the best the player could buy with the pearls that setup has, upgraded as far as its pearls and materials allow.

4. **Define the expected level on arrival** for every region as the level of the Half setup when the player arrives there. Write these levels as a table in a new section of `Stone Monkey game plan.md`, "Expected levels". Every fight test for minions and elites uses this table from now on.
5. **Add a perfect bot.** In `tests/helpers.h`, a mistakes setting below zero makes the bot never miss a dodge that an attack's timing allows, and always punish during recovery. It proves that hard setups need skill, not luck.
6. **Change every existing fight test** to read its level and gear from these setups, then run them all and report which pass and which fail. Fix nothing yet: later tasks do.

**Done when:** the setups exist for every main boss, every fight test uses them, and the report lists the results.

## Phase 2: Progression systems

### Task 4: Make levels and materials matter

**Why:** each level point gives 10 health or 3% damage, so five levels barely change a fight.

**Change**

1. **Stronger level points.** Tune the value of each stat point so that a player 5 levels above another, with the same gear, takes at least 20% less time to win a boss fight or loses at least 20% less health. Extend the existing test "a level 5 player beats the elite in clearly fewer hits than at level 1" to one boss per act.
2. **One upgrade material per act.** Levels 4 and 5 already need `cold_iron`. Add two more:

| Act | Material | Unlocks |
| --- | --- | --- |
| 2. The Sea | `cold_iron` (exists) | +4 and +5 at the Palace Forge |
| 3. The Sky | `star_silver` | +4 and +5 at the Cloud Market |
| 4. The Reckoning | `furnace_ore` | +4 and +5 at the Furnace |

The main path gives at most one of each, so reaching +5 needs side content. Add the items to `data/items/` and their text to `data/text_en.json`.

**Done when:** the level test passes for one boss per act, and the economy tool counts each material on the main path and in side content.

### Task 5: Make upgrades a lasting investment

**Why:** upgrades add a flat 0.08 to a weapon's multiplier and 3 to an armor's defense, whatever the item, and cost only 25, 50 and 75 pearls. The next shop item is usually better than an upgraded old one, so upgrades are wasted when gear changes. Separately, some late shop items beat the Regalia of the Four Seas, which `docs/the_ascent.md` promises will pay off.

**Decision:** upgrades become the main way gear grows, and they are never lost. Items are chosen for how they play, not only for a bigger number. The regalia stay the strongest base items in their slots.

**Change**

1. **Upgrades are worth more:** +0.12 multiplier and +4 defense per level, up to +5.
2. **Base values move closer together.** Bring every staff sold in a shop into the range 1.1 to 1.5 and every armor sold into 12 to 50, keeping their order. Regalia and quest rewards keep their values. Report the old and new values in a table.
3. **The regalia ceiling.** No item that can be bought may have a higher base value than the regalia piece of its slot. Add this rule to the content checker (`checkContent` in `src/logic/content.cpp`): for each slot, any item stocked in a shop must not exceed the regalia piece's base value, and the error names the item and both values. Check both charm slots the same way against the Cloud-Stepping Boots and the Phoenix-Feather Cap, and report any charm that beats them.
4. **Upgrades carry over.** A master forge (`palace_forge`, `cloud_market`, `furnace_forge`) can move an item's upgrade levels to another item of the same kind, for 25% of the target's upgrade cost. The old item keeps its base value and drops to +0.
5. **Upgrade prices follow the item.**

```text
upgrade price = max(25, round(base price × 0.3 × next level)), rounded to the nearest 5 pearls
```

Items with no price, such as quest rewards and regalia, use the price of the most expensive item of the same kind sold anywhere. Reputation discounts apply as before. Levels 4 and 5 cost both the act's material and pearls by the same formula.

6. **Each staff gets one trait.** Add a `trait` field to items, and implement this set in the combat code:

| Trait | Effect |
| --- | --- |
| `reach` | Attack shapes 15% longer |
| `quick` | Light attack windup and recovery 3 ticks shorter |
| `heavy` | 40% more stagger per hit |
| `sweep` | Light attack arc 30% wider |
| `soak` | Heavy attacks make the target wet, as the Ebb-Tide Staff's wave does |

Give every staff exactly one trait, so that no two staffs sold in the same region share one. No shop staff may have a trait that the Ebb-Tide Staff's own effect makes redundant. Armor gets no traits.

7. Update the upgrade note in `data/text_en.json`.

**Targets**

- An early staff at +3 is at least as strong as the next shop tier's staff at +0, and the next tier at +3 is still stronger than the early staff at +3.
- A test checks that transferring upgrades keeps the total levels, charges the price, and never moves them between kinds.

**Done when:** the targets pass, every trait has a test, and the checker rule exists and passes.

### Task 6: Stop pearls from piling up

**Why:** resting brings back every defeated enemy with full pearl drops, and late minions drop 10 to 24 pearls each. A few laps around a shrine pay for anything.

**Decision:** resting still brings enemies back, so roads and wilds stay dangerous. Only the first defeat of each enemy pays pearls. Essence is unchanged, so fighting is still worth something.

**Change**

1. Record each placed enemy's first defeat, by its spawn id, in the save. This is separate from `World::defeated`, which resting clears, and is never cleared.
2. An enemy with a recorded first defeat drops no pearls. It keeps its essence and its chance to drop a peach.
3. Enemies in encounter maps are new each time and have no spawn ids. Their pearl drops are reduced to a quarter, rounded down.
4. Saves made before this change start with the new set empty. Add a save version and a migration, following `SaveStore::migrations()`.
5. **List every place pearls can be spent,** with prices, from `data/shops.json` and the `pearls` effects in `data/dialogue/`. Then propose, but do not build, up to five new uses for pearls on Flower Fruit Mountain, each tied to a system that exists: building plots, the finale's defended areas, patron debt or the Hundred Nights. Put both in the report, with suggested prices.

**Target:** with tasks 5 and 6 in place, the economy tool's running balance for the Half setup never exceeds 1.5 times the cost of the next region's things to buy. If it does, report it without adjusting further.

**Done when:** a test defeats a minion, rests, defeats it again and checks that pearls rose only the first time, a save from the previous version loads, and the report contains the spending list and proposals.

## Phase 3: Side content

### Task 7: Make side content worth doing

**Why:** side quests now give 100 to 300 essence, a few pearls, or a single charm. A main boss gives 500 to 3,000 essence. Nothing side content gives changes whether the player can win.

**Change**

1. **Audit.** For every side quest and optional location, list what it gives. Put each reward in one of the five kinds below, or "nothing that matters". Report the table.
2. **The rule:** each region's optional content offers at least three of these five kinds.

| Kind | Example |
| --- | --- |
| A weakness of that region's boss | Like reading the roll for the Ghost Admiral, or ringing the bell for Old Iron |
| Upgrade material | From task 4 |
| A charm or staff with something no shop item has | A trait or effect from task 5 |
| An ally | Fights in that region's boss fight, defends the mountain, or joins the finale |
| A power, or a stronger version of one | A longer cloud somersault, a second hair clone |

3. **A weakness for every main boss.** Some bosses already have one. Give each remaining main boss one optional way to make the fight easier, found in side content. A weakness should raise the careful bot's lowest health by at least 15 points.
4. **Allies in boss fights.** Allies the player has earned can appear in the matching boss fight, drawing attacks and dealing modest damage. At most one ally per fight. An ally must not win alone: with the player standing still, the boss still wins.
5. **More essence from side quests,** so that a region's side content together gives at least 40% as much essence as its main quest.

**Do not:** write new quests in this task. Change rewards and add effects to quests that exist. New side quests come only from task 8. If a region still cannot meet the rule after task 8, report it for a person to decide.

**Done when:** the audit shows every region meeting the rule, and each boss weakness and ally has a test.

### Task 8: One new area per world

**Why:** the side-quest rule needs enough side quests in every world, and there is too little side content today. Each world gets one new optional area, built around side content.

**What every new area has**

- A location design document in `docs/locations/`, written first from `TEMPLATE.md` and meeting the plan checklist
- At least three side quests, each giving at least one of task 7's five reward kinds, and together covering at least three kinds
- One optional elite or boss, which counts toward no main-boss total
- A place on its world's travel map that can be found without a guide: named by at least two characters elsewhere, or visible from a path

**The three areas**

These are starting concepts. The location document may change the details, but not the purpose or the act.

| World | Area | Opens in act | Concept | Ties to |
| --- | --- | --- | --- | --- |
| Ground | **Spirit Terrace** | 1 | The ruined school on the Mountain of Mind and Heart, where Wukong learned his arts. His old schoolmates still live among the ruins, and each guards a piece of what he was taught. | The hermit, the cloud somersault, the hair clones |
| Sea | **Black Water Mouth** | 2 | A dark river delta ruled by the Dragon King's disgraced nephew, who took the river by force and taxes everything that swims through it | The sea's rulers, the crab deserter, `cold_iron` |
| Sky | **Tushita Palace** | 3 | Laozi's alchemy halls, where Wukong was once sealed in the Eight Trigrams Furnace and ate the pills of immortality. Alchemists, spoiled elixirs and the furnace itself, still burning. | The rain story, Heaven's warrant, `star_silver` |

**Change**

1. Write the three location documents. **Show them to a person and stop until they are approved.**
2. Build each new map once with `tools/make_maps.py --overwrite <new map id>`, then edit it by hand as task 2 requires.
3. Write the side quests in `data/quests/` and `data/dialogue/`, following the existing three-solution pattern wherever a quest has a conflict.
4. Add at most one new enemy type per area, and reuse existing ones where they fit.
5. Add the new side quests to `tests/side_quests.json`, and update `docs/locations/README.md`.

**Done when:** each area has an approved document, its side quests can be finished by every solution they offer, its optional fight passes the fight tests, and the content checker passes.

## Phase 4: Combat balance

### Task 9: Make the sea stronger

**Why:** the sea bosses are easy even at the level players arrive, and a player who returns later wins without dodging. A bot that never dodges, with the gear available at each level:

| Enemy | Level 7, reef staff +2 | Level 12, star iron staff +3 | Level 18, star iron staff +3 |
| --- | --- | --- | --- |
| Ghost Admiral | Wins 0/10 | Wins 7/10 | Wins 10/10 |
| Vault Warden | Wins 0/10 | Wins 1/10 | Wins 6/10 |
| General Yin (`sea_general`, elite) | Wins 10/10 | Wins 10/10 | Wins 10/10 |

These fights were measured in the arena from `tests/test_reckoning.cpp`, not the enemies' own maps. The Vault Warden also guards the regalia, the best gear in the game, yet the Normal playtest found it one of the easiest bosses:

| Measure | Vault Warden | Ghost Admiral | Thunder General |
| --- | --- | --- | --- |
| Windups, in ticks | 32 to 52 | 26 to 50 | 34 to 70 |
| Recoveries, in ticks | 38 to 68 | 34 to 58 | 40 to 50 |
| Attacks that follow another | None | `double_cut` | None |

Every Warden attack is slow to start and slow to finish, and none follows another. A player can wait, dodge once and punish every time.

**Decision:** every enemy in the Upper Sea and the Deep Sea becomes stronger, for every visitor, whenever they arrive. There are no separate late versions.

**Change**

1. Raise the danger of every enemy in `data/enemies/sea.json` and `data/enemies/deep_sea.json`, and their attacks in `data/attacks/`, preferring in this order:
    1. Shorter rest between attacks (`rest`)
    2. More damage per hit
    3. One more attack for the elites and bosses, chosen to punish a player who stands still or only attacks
    4. Less time staggered
2. Keep health within 20% of today's values.
3. **The Vault Warden in particular:**
    - Two short combos: `warden_palm_crush` followed by a second palm or a fissure, and `warden_fissure` followed by `warden_falling_arms`. Each follow-up starts within 12 ticks of the first attack's recovery, so the safe window comes after the second attack.
    - Windups of `warden_palm_crush` and `warden_fissure` shortened to 26 to 28 ticks.
    - Every recovery shortened by about a quarter, except on the attacks that end each combo.
    - In phase 2, the Treasury's treasure piles or pillars become hazards, such as falling coins that mark the ground first, so the player cannot circle freely. Use objects already in `maps/treasury.tmj`.

**Targets, measured in each enemy's own map, at the expected level on arrival (task 3)**

| Fight | Careful bot wins | Never-dodging bot wins | Careful bot, lowest health |
| --- | --- | --- | --- |
| Sea minions, in their usual groups | 9/10 or more | 5/10 or fewer | 60% or less on average |
| Sea elites, including General Yin | 8/10 or more | 3/10 or fewer | 70% or less on average |
| Ghost Admiral | 8/10 or more | 1/10 or fewer | 25% to 55% on average |
| Vault Warden | 8/10 or more | 0/10 | 20% to 45% on average, and lower than the Ghost Admiral's |
| Ghost Admiral and Vault Warden, with the end-of-game level and the best gear sold before the Reckoning at +3 | 9/10 or more | 3/10 or fewer | 70% or less on average |

The last row answers the Easy playtest: a player who returns with late gear still has to fight properly.

At Easy, the careful bot must still win at least 9/10 of every sea fight at the expected level on arrival. Extend the existing difficulty test to the sea bosses.

**Done when:** a test checks these targets for every sea enemy, and every existing test still passes.

### Task 10: Make elites and hunters dangerous

**Why:** a bot that never dodges wins every one of these fights. They include the clan hunters, which `docs/patrons_and_price.md` uses to make infamy costly, and Captain Lei, whose fight starts the sky chapter. If they can be beaten without dodging, infamy has no teeth and the arrest is a formality.

| Enemy | Test level | Never dodging wins | Careful bot, lowest health |
| --- | --- | --- | --- |
| `iron_fan_widow` (hunter) | 10 | 10/10 | 89% |
| `red_lantern_twin` ×2 (hunters) | 10 | 10/10 | 31% |
| `captain_lei` | 10 | 10/10 | 100% |
| `heaven_elite` | 10 | 10/10 | 100% |
| `horse_face` | 15 | 10/10 | 92% |
| `macaque_shade` | 15 | 8/10 | 95% |
| `bull_guard` | 15 | 7/10 | 100% |
| `ox_head` | 15 | 6/10 | 90% |

**Change**

1. Add a check to the fight tests for every elite and hunter outside the sea: careful bot wins 8/10 or more, never-dodging bot wins 3/10 or fewer, and the careful bot's lowest health is 70% or less on average. Measure at the expected level on arrival.
2. Tune the enemies that fail, with the same order of preference as task 9.
3. Leave minions outside the sea unchanged. Minions are meant to be beaten easily.

**Done when:** every elite and hunter passes the new check, and every other fight test still passes.

### Task 11: Balance every main boss by side quests completed

**Why:** this is where the side-quest rule is enforced.

**Change**

1. Add a fight test for every main boss, using the three setups from task 3, at Normal:

| Setup | Careful bot wins | Careful bot, lowest health | Never-dodging bot wins | Perfect bot wins |
| --- | --- | --- | --- | --- |
| Half | 8/10 or more | 25% to 50% on average | 1/10 or fewer | 10/10 |
| Quarter | 2/10 or fewer | Under 15% when it wins | 0/10 | 5/10 or more |
| None | 1/10 or fewer | Under 10% when it wins | 0/10 | 3/10 or more |

2. **Tune in this order:** side-quest rewards first (task 7), then boss damage and rest. Never boss health.
3. **Check the other difficulties.** At Easy, the None setup's careful bot must win 5/10 or more. At Hard, the Half setup's careful bot must win 5/10 or more.
4. For the sea bosses, the Half row replaces task 9's arrival targets only where it is stricter.

**Done when:** every main boss meets the Half, Quarter and None rows at Normal, both difficulty checks pass, and a search of `src/` and `data/` finds nothing that counts completed side quests.

## Phase 5: Heaven

### Task 12: Fill Heaven

**Why:** Heaven has about a tenth of the scenery of every other region. It has plenty of people but almost nothing around them.

| Map | Props per 1,000 tiles | Chests per 1,000 tiles |
| --- | --- | --- |
| Stone Ferry | 156 | 0.4 |
| Upper Sea | 76 | 0.3 |
| Deep Sea | 54 | 0.5 |
| Outer Heaven | 10 | 0.5 |
| Inner Heaven | 12 | 0.2 |

**Change**

1. Bring both Heaven maps to at least 60 props per 1,000 tiles, using Immortal Peaks and Jianghu art already in `assets/`.
2. Give each location in `docs/locations/` its landmark, if it is missing, and put something to find within every 20 tiles of walking on the main paths: a chest, a readable stone, a character, a view or a shortcut.
3. Add life that fits the setting: drifting cranes, incense smoke, servants walking set paths, banners that move. Use only what the engine already supports for animated props and walking characters. If something is missing, report it instead of building it.
4. Raise chests to at least 0.4 per 1,000 tiles on both maps. Their contents follow task 7's reward kinds.
5. Keep walking routes, exits and fighting spaces clear, and run the content checker after every change.

**Done when:** a script prints props and chests per 1,000 tiles for every region map, and both Heaven maps meet the targets.

### Task 13: Make the drifting clouds fair

**Why:** the playtest found the clouds precise and unintuitive.

| Cause | Where |
| --- | --- |
| Two of the three drifting clouds are 2 × 2 tiles | `maps/outer_heaven.tmj` |
| Standing on a cloud is tested at a single point under the feet | `Game::onCloud` |
| Without the Cloud-Stepping Boots, the player falls on the first tick off solid ground | `Game::footing` |
| Nothing shows when a cloud is about to move or where it goes | Presentation |

**Change**

1. **Bigger clouds:** every drifting cloud is at least 3 × 3 tiles.
2. **Standing counts the body, not a point.** The player stands on a cloud while their feet rectangle overlaps it by at least a third of its width.
3. **A short grace for everyone.** Every player gets 8 ticks before falling. The boots raise this to 24 ticks.
4. **Show the motion.** A cloud shimmers for the last 45 ticks of its pause, and a faint outline marks the other end of its path while the player is within 6 tiles.
5. **Gentler falls outside combat.** A fall costs 5% of maximum health while no enemy is awake, and 15% during a fight.
6. Update the cloud rules in `docs/locations/drifting_isles.md` and `docs/the_ascent.md`.

**Target:** a bot that boards a cloud when it is beside the ledge, and steps off when it is beside the next one, crosses every cloud route on both Heaven maps in at least 19 of 20 tries, without the boots. Add this as a test.

**Done when:** the bot test passes, and the existing cloud tests pass after updating them to the new rules.

## Phase 6: Before the next playtest

### Task 14: The most useful quality-of-life fixes

From `docs/qol_roadmap.md`, the four smallest items with the largest effect:

| Item | Roadmap section | Done when |
| --- | --- | --- |
| Stat differences on item cards, compared with what is worn | 2.1 | Shop and item screens show the change in color for every stat that differs, including traits |
| Choosing which charm slot to replace | 2.2 | With both slots full, equipping a charm asks which one to replace |
| Pinning a quest to the screen | 4.1 | The pinned quest survives saving and loading |
| Confirming before overwriting a save | 5.1 | Saving over a used manual slot asks first. The autosave never asks. |

Keep the roadmap's file choices, and mark each item done in `docs/qol_roadmap.md`.

### Task 15: A playtest log

**Why:** bots cannot report confusing quests or boring stretches, and the next playtests need data.

**Change**

1. When the setting "Playtest log" is on, the game writes one line per event to `playtest_<date>.log` in the saves folder:

| Event | Recorded |
| --- | --- |
| Death | Map, position, what dealt the last hit, player level, play time |
| Quest stage | Quest, stage, play time |
| Map entered | Map, entry, play time |
| Shop purchase or upgrade | Item, price |
| Boss fight | Boss, result, duration, health left |

The setting is off by default. Writing happens in presentation code, from events the logic already emits. Add any missing events to the logic without changing its behavior. The log never leaves the player's computer.

2. `tools/playtest_summary.py <log files>` prints deaths per map and per enemy, time per quest stage, and boss results.
3. Give `bugs.md` a short template: what happened, where, what the player expected, and a save file if possible.
4. Write `docs/playtest_guide.md`, half a page for whoever runs a session: how to turn on the log, what to watch without helping, and which questions to ask afterward.

**Done when:** a test feeds a scripted run through the logging path and checks that each event type appears with its fields.

### Task 16: Briefs for an artist and a composer

**Why:** the hero is the warrior monk with a monkey head stamped on, and all audio is synthesized by `tools/make_audio.py`. Players notice both first. Replacing them is human work, but a brief makes it faster and cheaper.

**Change**

1. `docs/briefs/hero_sprite.md`: every animation the hero uses, with frame counts, directions, frame size and timing from the code and data, where the feet sit, the palette rule, and which Jianghu sprites to match in style.
2. `docs/briefs/audio.md`: every sound and music track the game plays, from `src/presentation/audio_events.h` and the music calls, with its trigger, length, whether it loops, and its mood. Mark the ten that players hear most.
3. End each brief with a table of any sprite or sound that the code refers to but that has no source.

**Do not:** change any art or audio.

**Done when:** every animation and sound used in the code appears in a brief.

### Task 17: Bring the game plan up to date

**Why:** `docs/locations/README.md` says the plan wins when a document and the plan disagree, but the plan no longer describes the game. This task comes last so the plan describes the game after all the changes above.

**Change**

1. Update `Stone Monkey game plan.md` so that every number about art size, map size, content counts, levels, upgrades and prices matches the code and data. Known differences include 32-pixel tiles at 1280×720 (the plan says 16 pixels at 640×360), 11 main bosses (it says 7), and 32 quests (it says 20), before this plan's additions.
2. Add the sections created by this plan, if they are not already there: "Expected levels", "Balancing by side quests", the upgrade and trait rules, and the new areas.
3. Add a short section listing the documents that extend the plan: `docs/the_ascent.md`, `docs/patrons_and_price.md`, `docs/the_reckoning.md` and `docs/story_decisions.md`.
4. Add `tools/count_content.py`, which prints the content counts used in the plan's first section from `data/` and `maps/`, and name it there.
5. Mark milestone 5's acceptance test, "5 new players finish it without help", as **not yet done**.

**Do not:** change any design decision. This task only makes the plan describe what exists.

**Done when:** every number in the plan matches `tools/count_content.py`, the economy tool or the code.

## Order

| Phase | Tasks | Wait for |
| --- | --- | --- |
| 1. Foundations | 1, 2, 3 | Nothing |
| 2. Progression systems | 4, 5, 6 | Phase 1 |
| 3. Side content | 7, then 8 | Phase 2. Task 8 stops for approval of its three location documents. |
| 4. Combat balance | 9, 10, 11 | Phase 3, so every side quest and reward is in place |
| 5. Heaven | 12, 13 | Task 2. These can run alongside phases 3 and 4. |
| 6. Before the next playtest | 14, 15, 16, 17 | Everything else. Task 17 comes last. |

## Out of scope

- New main quests, regions, main bosses or enemy types, except the three areas in task 8
- Balance changes not described in a task
- Changes to the essence formula or the difficulty settings
- Anything in the open questions of `docs/the_reckoning.md`, `docs/patrons_and_price.md` or `docs/the_ascent.md`

## Reporting

After each task, report:

- What changed, by file
- Every measurement before and after, for tasks that change balance
- Any rule you could not follow, and why
- Any conflict with a design document, quoted

These reports also need:

| Task | Report includes |
| --- | --- |
| 3 | The expected-levels table, and which fight tests pass and fail at those levels |
| 5 | Old and new base values of every shop item |
| 6 | The list of pearl costs, and up to five proposals for new ones |
| 7 | The audit table of side-content rewards |
| 8 | The three location documents, for approval before building |
| 11 | Each main boss's results at Half, Quarter and None |
| 12 | The density table for every region map |
