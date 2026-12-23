# Stone Monkey: technical design document

Dec 20, 2026 · @Joshua Chen

## 1. Purpose and scope

This document specifies how Stone Monkey is built: its systems, data, limits and acceptance tests. Numbers marked as starting values are meant to be tuned in play.

**The game:** a 2D top-down action RPG set after *Journey to the West*. A newborn stone monkey grows stronger to protect Flower Fruit Mountain, through dodge-based combat, open exploration and quests with several solutions.

| Content | First playable version | First release (planned) | Built today |
| --- | --- | --- | --- |
| Ground regions | 1 (river region) | 3 | 6: Flower Fruit Mountain, Stone Ferry, Cracked Plain, White Bone Ridge, the Burning West, Spirit Terrace |
| Sea regions | 0 | 2 (Upper Sea, Deep Sea) | 3: Upper Sea, Deep Sea, Black Water Mouth |
| Sky regions | 0 | 2 (Outer Heaven, Inner Heaven) | 3: Outer Heaven, Inner Heaven, Tushita Palace |
| Bosses | 1 (catfish demon) | 7 | 11 main bosses, 16 with the optional ones |
| Elite types | – | – | 15 |
| Minion types | 3 | 10 | 23 |
| Quests | 1 with 3 outcomes | 20 | 36: 11 main, 25 side |
| Powers | 1 | 4 | 2: growing staff, cloud |
| Endings | 0 | 3 | 5 epilogue endings for who rules the mountain: free king, ally of Heaven or the sea, vassal of Heaven or the sea |

The "Built today" column is printed by `tools/count_content.py`, from `data/` and `maps/`. It also counts 154 attacks, 92 items, 10 shops, 269 dialogues and 2,478 English text strings.

**Out of scope for the first release:** multiplayer, voice acting, crafting, randomly generated maps, a physics engine, a custom map editor, and seamless travel between regions.

## 2. Decisions and assumptions

**Confirmed**

- 2D top-down view, built on raylib without a physics engine
- Large ground regions joined by a scroll map, in the style of Fallout 1
- Sea and sky as full worlds, each with its own settlements, wilds, lairs, quests and main story
- Real-time combat with dodges, readable attack patterns and weaker minions
- A new stone-born player character who gains levels, equipment and powers

**Assumed until confirmed**

| Area | Assumption | Cost of changing later |
| --- | --- | --- |
| Language | C++17 | High: affects all code |
| Platforms | Windows, Mac and Linux | Medium |
| Art | Pixel art, 32-pixel tiles drawn at 1280×720 (the logic works in 16-unit tiles on a 640×360 view, drawn at twice the size) | High: affects all art and maps |
| Input | Keyboard and mouse, plus controller | Low if built in from the start |
| Death | Return to the last shrine and keep all items | Low |
| Story deadline | Staged pressure, with no game-ending timer | Medium: affects main quests |
| World sizes | 3 large ground regions, plus 2 medium regions each for sea and sky. Built: 6 ground, 3 sea and 3 sky regions, the largest 128 × 128 tiles | Low until milestone 6 |

## 3. Architecture

The code is split into a logic library and a presentation layer. The logic library runs without a window, so combat, quests and saves can be tested automatically.

*Diagram: Game logic never depends on raylib (System layers. Arrows point to what each part uses.)*

**Rules**

- Presentation reads game state but never changes it. It sends player actions to the logic as commands.
- Systems communicate through an event queue, such as `enemy_killed`, `item_gained` and `location_entered`.
- Randomness comes from one seeded generator, so a recorded fight replays identically.
- Debug tools may change state directly, and are left out of release builds.

| Library | Used for |
| --- | --- |
| [raylib 6.0](https://raysan5.itch.io/raylib/devlog/1497342/raylib-60-released) | Window, input, drawing, audio |
| Tileson | Reading Tiled maps. We draw them ourselves to control draw order. |
| nlohmann/json | Content and save files |
| Dear ImGui with rlImGui | Debug tools only |
| doctest | Automated tests |

Versions are pinned in CMake at milestone 1 and changed only on purpose.

## 4. Main loop and game modes

Logic runs at a fixed 60 ticks per second, while drawing runs as fast as the display allows. All gameplay timings are stored in ticks (60 ticks = 1 second).

```cpp
accumulator += min(frameTime, 5 * TICK);   // never run more than 5 ticks per frame
collectInput(pending);                     // keep presses until a tick uses them
while (accumulator >= TICK) {
    game.update(pending);
    pending.clearPresses();
    accumulator -= TICK;
}
draw(game, accumulator / TICK);            // smooth movement between ticks
```

**Order within a tick:** player commands, enemy decisions, action timers, movement, hit detection, damage, deaths and drops, then quest events.

Modes sit on a stack. Only the top mode receives input.

| Mode | World keeps running? | Opens from |
| --- | --- | --- |
| Title | No | Startup |
| Exploring | Yes | Title, scroll map |
| Scroll map | No, travel time passes instead | Region exits |
| Dialogue | No | Exploring |
| Menu, shop | No | Exploring, dialogue |
| Pause | No | Any mode except title |

Combat is not a separate mode. It happens inside Exploring, so fights start and end without a transition.

## 5. World and maps

Only one map is loaded at a time. Each region is one continuous map containing its towns, wilds and lairs. The scroll map connects the ground regions, while the sea and sky each have two regions joined directly.

*Diagram: Three full worlds, each with settlements, wilds and lairs (The three worlds and what moves between them)*

| Map type | Maximum size (tiles) | Enemies return |
| --- | --- | --- |
| Ground region | 192 × 192 | When the player rests at a shrine |
| Sea or sky region | 128 × 128 (three per world today) | When the player rests at a shrine |
| Interior | 40 × 24 | With its region |
| Encounter | 48 × 32 | New each time |

### What makes each world different

The sea and sky are full worlds, not service stops. Each has settlements, wilds, lairs, shops, side quests and a main story of its own, plus one movement rule found nowhere else. At most a third of a world’s quests come from its rulers. The rest come from ordinary residents, places and discoveries.

|  | Ground | Sea | Sky |
| --- | --- | --- | --- |
| Movement rule | Normal footing | Currents push everyone | Clouds drift, and gaps drop you |
| Main story | Protect the mountain | Steady the failing sea | Find out who is withholding the rain |
| Conflict | Towns against demons | Dragon King, heir and general | Court, ministry and rogue immortals |
| Settlements | Mountain and 3 towns | Pearl Village, Dragon Palace city | Cloud Market, Rogue Camp, Celestial Court |
| Enemies | Demons and bandits | Crab soldiers, eels, drowned sailors | Storm spirits, cloud beasts, celestial guards |
| Special reward | Levels and basic gear | Legendary weapons | Blessings and allies |
| Regions | 3 | 2 | 2 |
| Bosses | 3, including the finale | 2 | 2 |
| Minion types | 4 | 3 | 3 |
| Quests | 8 | 6 | 6 |

### The sea world

**Story:** the sea has been failing since Wukong took the magic staff that steadied it. Currents run wild, fishing grounds die, and the court blames stone monkeys. The player decides how it is steadied and who rules afterward: the Dragon King, his heir, or the general who hates Wukong.

**Upper Sea**

- **Coral Shallows:** open wilds with gentle currents that teach the movement rule
- **Pearl Village:** turtle and fish folk who dive for pearls, with their own shop. Palace taxes are ruining them.
- **Drowned Fleet:** wrecks to explore and loot, ending in the Ghost Admiral boss

**Deep Sea**

- **The Trench:** dark wilds with violent currents, hermits and lost ruins
- **Dragon Palace city:** streets, homes, barracks and a night market around the royal court
- **The Treasury:** a guarded dungeon under the palace, holding the legendary weapons and the second boss

**Side stories include** a drowned sailor who wants a message carried to a ground town, a crab soldier planning to desert, and a giant clam that trades secrets for secrets.

Turning ancient pillars redirects the currents, which opens routes and sweeps enemies out of position. The player walks as usual, protected by a water-repelling charm, so there are no swimming controls.

### The sky world

**Story:** rain is being withheld from the ground, and no one in Heaven admits it. Because Wukong once wrecked this place, you arrive as a suspect. The player uncovers who controls the rain and decides whether to expose them, bargain with them, or join the rogue immortals against the court.

**Outer Heaven**

- **Southern Gate and Cloud Market:** a trading town of minor spirits waiting for permission to enter
- **Drifting Isles:** open wilds on moving clouds, with shrines, nests and hidden gardens
- **Rogue Camp:** immortals who fled the court, with their own shop, quests and version of events
- **Thunder Ministry:** a storm-powered dungeon ending in the Thunder General boss

**Inner Heaven**

- **Peach Garden:** guarded orchards with powerful healing worth stealing
- **Celestial Court:** a city of clerks, servants, soldiers and gods, each with their own problems
- **Hall of Judgment:** where your trial takes place, and where Heaven’s Champion can be fought

**Side stories include** a clerk who misfiled a village out of existence, a retired star that wants to see the ground, and a guard who secretly admired Wukong.

Breaking the law here (attacking, stealing or trespassing) raises a warrant level from 0 to 3. Each level brings stronger patrols. It is cleared by paying a favor, standing trial, or escaping by cloud.

### How the worlds affect each other

- **Sea to ground:** a steadied sea ends the coastal floods, and its ruler decides whether the palace helps defend the mountain.
- **Sky to ground:** returning the rain revives farms and lowers prices. Leaving it blocked worsens droughts and bandit attacks.
- **Ground to both:** how you treated towns and demons changes who welcomes you and what is said at your trial.

### Scroll map travel

- The player moves a marker freely across a painted map. Places appear when a rumor names them or the player passes close by.
- While moving, the game rolls for an encounter once per second. Starting values are a 4–8% chance by area, with at least 10 seconds between encounters.
- An encounter loads a small map. Leaving by any edge returns to the scroll map at the same spot.
- The sea world is reached through water beneath the mountain. The sky world and fast travel need the cloud power.

### Tiled layer rules

| Layer | Type | Purpose |
| --- | --- | --- |
| `ground`, `detail` | Tiles | Drawn below characters |
| `overhead` | Tiles | Drawn above characters, fades when the player is under it |
| `collision` | Tiles | Solid, water, current, gap or open. Also used for pathfinding |
| `spawns`, `npcs` | Objects | Who appears, and under which conditions |
| `triggers`, `exits` | Objects | Quest areas and links to other maps |

Every object that can change has a permanent `id` property, because saves refer to it.

### Requirements for every major location

- A landmark that is recognizable at a glance
- Three ways in: a guarded front, a hidden path, and one opened by a power or favor
- One local conflict with a character on each side
- At least one open fighting space of 20 × 12 tiles
- One safe spot, one secret, and one lead to another place

## 6. Entities, movement and collision

Characters, projectiles and pickups live in fixed-size lists of plain structs. Other systems refer to them by a handle that becomes invalid when the entity is removed, which prevents crashes from stale references.

| Shape | Used for |
| --- | --- |
| Rectangle at the feet | Walking into walls and other solids |
| Circle on the body | Being hit |
| Arc, circle or lane | Attacks |

- **Walls:** move horizontally, resolve, then move vertically, resolve. This gives smooth sliding along walls.
- **Speed limit:** nothing moves more than 12 pixels per tick. That is less than one tile, so nothing can pass through a wall.
- **Crowds:** characters gently push apart instead of blocking each other.
- **Draw order:** characters and tall objects are sorted by the position of their feet.
- **Limits:** 64 active entities per map and 12 enemies in one fight. Enemies more than 1.5 screens away are paused.

**World movement rules**

- **Currents** add a push of 1–3 pixels per tick in the tile’s direction, to characters and projectiles alike. The 12-pixel speed limit still applies.
- **Gaps:** a player who falls loses 15% of maximum health and returns to the last solid tile. Minions knocked into a gap are defeated, while bosses cannot be.
- **Drifting clouds** follow fixed, repeating paths and carry whoever stands on them.
- **Pathfinding** never crosses gaps, and treats currents as three times slower than open ground.

## 7. Combat

The player is always in exactly one state. Attacks cannot be cancelled once started, so timing matters.

*Diagram: Only the dodge makes the player invincible (Player states and what moves between them)*

**Starting values**

| Player action | Windup (ticks) | Active (ticks) | Recovery (ticks) | Stamina | Base damage |
| --- | --- | --- | --- | --- | --- |
| Light attack | 8 | 5 | 14 | 15 | 10 |
| Heavy attack | 20 | 6 | 26 | 30 | 25 |
| Dodge | 0 | 15 invincible | 9 | 25 | – |
| Eat a peach | 36, then heals | – | 9 | 0 | – |

A peach heals 50 health or 45% of maximum health, whichever is more. The player carries at most 5 (task 9 of `docs/work_plan.md`: with 9, a player who never dodged could heal through any fight).

- **Stamina:** starts at 100 and refills at 35 per second, beginning 36 ticks after the last use. Sprinting costs 12 per second.
- **Input buffer:** a button pressed up to 9 ticks early still counts, so controls feel responsive.
- **One hit per swing:** each attack can damage a given target only once.
- **Stagger:** hits fill a hidden meter on each enemy. When it is full, the enemy is stunned for 60 ticks.

### Damage

```text
attack  = base damage × weapon multiplier × (1 + 0.03 × strength)
damage  = attack × 100 / (100 + target defense), minimum 1
```

Example: a base-20 attack with a 1.2 weapon and 10 strength gives 31.2. Against 20 defense, it deals 26.

### Rules that keep attacks fair

- Enemy windups last at least 24 ticks (0.4 seconds), with a distinct pose and sound.
- An attack that stays active longer than 15 ticks cannot be dodged through, so it must be avoidable by moving aside.
- Large attacks mark the ground for their whole windup.
- Enemies stop turning toward the player 6 ticks before an attack becomes active.

## 8. Enemy behavior

All enemies share one state machine and differ only in their data: idle, patrol, chase, circle, attack, staggered, return home and dead.

| Type | Role | Attacks | Hits to defeat, early game |
| --- | --- | --- | --- |
| Rusher | Forces the player to move | 1 quick lunge | 1–2 |
| Spear thrower | Punishes standing still | 1 ranged throw | 1–2 |
| Shield carrier | Blocks from the front | 1 shove | 3 |
| Elite | Teaches a pattern | 3 | About 10 |
| Boss | Tests what was learned | 5–7 over two phases | 25 or more |

- **Choosing an attack:** keep those in range and off cooldown, then pick by weight. The same attack is never used three times in a row.
- **Taking turns:** a shared pool allows two minions to attack at once, or one while a boss is attacking. The others circle.
- **Pathfinding:** A\* on the collision grid, refreshed every 30 ticks and limited to 4 searches per tick. With a clear line of sight, enemies walk straight.
- **Leash:** enemies return home and heal if drawn too far from their area.

Attacks are defined in data:

```json
{
  "id": "catfish_tail_sweep",
  "shape": { "type": "arc", "reach": 72, "degrees": 160 },
  "windup": 48, "active": 8, "recovery": 72,
  "damage": 35, "cooldown": 300, "weight": 3,
  "range": [0, 80], "phase": 1
}
```

## 9. Quests, dialogue and world state

Quests and dialogue are data, and the code contains no quest-specific logic. Both read and change the same two stores: **world flags** and **faction reputation**.

- **World flags** are named numbers, such as `river.catfish.outcome`. Unset flags read as 0.
- **Reputation** runs from −100 to 100 for each faction: `mountain`, `heaven`, `dragon`, `demons`, `towns` and `underworld`. At −50 or below, that faction turns hostile.

| Building block | Options |
| --- | --- |
| Conditions | Flag value, reputation, item held, power known, stat level, quest stage |
| Effects | Set flag, change reputation, give or take item, set quest stage, start fight, open shop, move character |

### Reference quest: The Stolen River

A catfish demon has dammed a town’s river because the town broke its promise of offerings.

| Outcome | Flag value | How it is reached | Later effect |
| --- | --- | --- | --- |
| Fight | 1 | Defeat him at the dam | Weapon gained, `demons` −20 |
| Talk | 2 | Find the carved promise, persuade the elder | He helps defend the mountain, `demons` +15 |
| Trick | 3 | Forge a summons from the Dragon King | He returns angry, `dragon` −15 |

One dialogue choice from this quest:

```json
{
  "text": "This stone says you owe him offerings.",
  "if": [ { "item": "carved_promise" } ],
  "effects": [ { "stage": ["stolen_river", "elder_convinced"] } ],
  "next": "elder_ashamed"
}
```

**Rules**

- Every main quest must be finishable by any character build.
- If a needed character can die, another route must exist.
- Outcomes set shared flags. They never create a separate copy of a map or storyline.

## 10. Progression, inventory and shop

The player earns essence from fights and quests. Each level gives one point to spend on a stat, up to level 30.

```text
essence to next level = round(100 × level ^ 1.5)     level 1: 100     level 5: 1,118     level 10: 3,162
```

| Stat | Per point | Also used for |
| --- | --- | --- |
| Vitality | +15 health (starts at 100) | – |
| Endurance | +5 stamina (starts at 100) | – |
| Strength | +5% attack damage | Moving heavy obstacles |
| Spirit | +5 spirit (starts at 50) | Dialogue checks |

Spirit is spent on powers. Each power works in fights and in the world, so quests can check for it.

| Power | In combat | In the world | Earned from |
| --- | --- | --- | --- |
| Growing staff | Long sweep that clears minions | Cross gaps, press distant switches | First boss |
| Hair clones | Distract minions | Create a diversion | Teacher (not built yet) |
| Transformation | Counter one kind of attack | Sneak in, impersonate | Artifact (not built yet) |
| Cloud | Fast repositioning | Fast travel, reach Heaven | Main quest |

**Equipment:** one staff, one armor and two charms. Items are defined once in data. The inventory stores only an item ID, a count and an upgrade level (0–5).

**Ground shops** sell peaches, basic staffs, simple armor and upgrades up to level 3, all for pearls. Stock depends on level and flags, and prices follow `towns` reputation.

```text
price = base price × (1 − reputation / 400)     from 25% off at 100 to 12.5% extra at −50, then the shop closes
```

**The Dragon Palace** offers legendary weapons and upgrade levels 4 and 5, which pearls cannot buy. Each weapon can be gained in one of three ways:

- **Trust:** reach 40 `dragon` reputation and complete a favor.
- **Trial:** defeat the weapon’s guardian in a formal duel.
- **Theft:** break into the Treasury. This works at any time, but costs 60 `dragon` reputation, which usually turns the palace hostile.

### Expected levels

The level a player is expected to have on arriving in each region: the level of the Half setup there, a player who has done the least helpful half of the side quests before it, with the best gear its pearls buy. `tools/economy.py --write-setups` works these out from the data into `tests/setups.json`, and every fight test for minions and elites uses them. A test fails if the file is out of date with the data.

| Region | Level on arrival | Gear |
| --- | --- | --- |
| The river | 1 | Wooden staff +0, Red robe +0 |
| Cracked Plain | 5 | Iron staff +3, Fish-scale armor +2 |
| Spirit Terrace | 5 | Iron staff +3, Fish-scale armor +2 |
| White Bone Ridge | 6 | Scythe staff +3, Farmer's mail +3 |
| Upper Sea | 7 | Pilgrim's iron staff +3, Farmer's mail +3 |
| Deep Sea | 9 | Reef staff +3, Admiral's coat +2 |
| Black Water Mouth | 11 | Reef staff +5, Dragon-scale armor +4 |
| Outer Heaven | 11 | Reef staff +5, Dragon-scale armor +5 |
| Inner Heaven | 12 | Star-Iron Staff +4, Dragon-scale armor +5 |
| Tushita Palace | 12 | Star-Iron Staff +4, Dragon-scale armor +5 |
| The Reckoning | 13 | Star-Iron Staff +5, Deep-sea cloak +5 |

### Balancing by side quests

Every main boss is measured against three setups from `tests/setups.json`: **Half** (the least helpful half of the side quests before it done), **Quarter** and **None**. A setup's flags bring the weaknesses and allies its side quests earn. `tests/test_boss_balance.cpp` holds each boss to these targets, and `tests/test_side.cpp` checks that each main boss's weakness, found in side content, raises careful play's lowest health by at least 15 points. Elites and hunters are measured in `tests/test_elite_balance.cpp`, and the sea's fights in `tests/test_sea_balance.cpp`, all at Normal difficulty.

| Setup | Careful play | Never dodging | Perfect play |
| --- | --- | --- | --- |
| Half | Wins 8 in 10 or more, lowest health 25% to 50% | Wins 1 in 10 or fewer | Always wins |
| Quarter | Wins 2 in 10 or fewer | Never wins | Wins half the time or more |
| None | Wins 1 in 10 or fewer | Never wins | Wins 3 in 10 or more |

The Half targets are mostly met. The Quarter and None targets are not: the setups differ by little more than a weakness and an upgrade, so their results stay close to Half's (see the task 11 report).

### Upgrades and traits

- **An upgrade level** adds 0.12 to a staff's damage multiplier or 4 to an armor's defense, up to +5.
- **Its price** follows the item: `max(25, round(base price × 0.3 × next level))`, rounded to the nearest 5 pearls. Items with no price use the dearest item of the same kind sold anywhere. Reputation discounts apply.
- **Levels +4 and +5** also need the act's material at its master forge: `cold_iron` at the Palace Forge, `star_silver` at the Cloud Market and `furnace_ore` at the Furnace. The main path gives at most one of each.
- **Upgrades carry over:** a master forge moves an item's levels to another item of the same kind for 25% of the target's upgrade cost.
- **The regalia ceiling:** no item sold in a shop has a higher base value than the regalia piece of its slot. The content checker enforces this.
- **Each staff has one trait:** `reach` (shapes 15% longer), `quick` (light attack windup and recovery 3 ticks shorter), `heavy` (40% more stagger), `sweep` (light arc 30% wider) or `soak` (heavy attacks make the target wet). Armor has none.
- **A peach** heals 50 health or 45% of maximum health, whichever is more. The player carries at most 5.

## 11. Saving

A save stores only what differs from the original content, as versioned JSON. There are three manual slots and one autosave.

| Saved | Not saved |
| --- | --- |
| Save version, play time, random seed | Enemy positions |
| Player stats, items, powers, map and position | Attacks and projectiles in progress |
| World flags, reputation, quest stages | Content definitions |
| Discovered places on the scroll map | Anything that can be recalculated |
| Changed map objects, by permanent ID |  |

- **Autosave:** when entering a map, resting at a shrine, or finishing a quest stage.
- **Manual save:** any time outside combat and dialogue.
- **Safe writing:** write to a temporary file, keep the previous save as a backup, then swap them. A crash never destroys the only copy.
- **Upgrades:** each version change comes with a function that converts the previous version. A save from a newer version is refused with a clear message.
- **Missing content:** an unknown item or flag is skipped and logged, never a crash.

## 12. Content files and project layout

Designers change JSON and Tiled files, never code. Debug builds reload JSON while the game is running.

```text
stone-monkey/
  CMakeLists.txt
  src/
    logic/          combat, ai, quests, world, inventory, save (no raylib)
    presentation/   drawing, animation, audio, menus, input
    debug/          Dear ImGui panels
    main.cpp
  data/
    attacks/  enemies/  items/  quests/  dialogue/
    factions.json   text_en.json
  maps/             Tiled maps and tilesets
  assets/           sprites, sounds, music, fonts
  tests/
```

- **IDs** are lowercase with underscores, unique within their type, and never reused.
- **Text** shown to players lives in `text_en.json` in the finished game, so translation stays possible. The dialogue sample in section 9 shows its text inline for readability.
- **A content checker** runs with every build. It fails on duplicate or unknown IDs, missing files, dialogue that leads nowhere, and quest stages that cannot be reached.

## 13. Interface, tools, testing and performance

**Interface:** a small set of reusable parts (panel, list, item grid, text box, bar) that all work with mouse, keyboard and controller. The picture is drawn at 640×360 and scaled by whole numbers, with borders where it does not fit exactly.

**Accessibility:** remappable controls, adjustable text speed, and optional screen shake. Attack warnings use shape and sound as well as color.

**Debug tools:** edit flags and reputation, teleport, spawn enemies, show hitboxes, slow time, and step one tick at a time.

| Automated test | Checks |
| --- | --- |
| Combat rules | Timing, damage, invincibility, one hit per swing |
| Fight replay | The same seed and inputs give the same result |
| Quest paths | All outcomes of each quest can be completed |
| Save round trip | Save, load and compare. Old versions still open. |

**Performance targets**, on a laptop with integrated graphics:

| Measure | Limit |
| --- | --- |
| Full frame | 16.7 ms (60 frames per second) |
| One logic tick | 4 ms |
| Loading a region | 2 seconds |
| Memory | 512 MB |

Only tiles inside the camera view are drawn, which keeps large regions cheap.

## 14. Milestones and acceptance tests

Each milestone must pass its test before the next begins. Placeholder shapes are used until milestone 5.

| # | Milestone | Systems delivered | Accepted when |
| --- | --- | --- | --- |
| 1 | Combat arena | Main loop, player states, 1 elite, 3 minions, attack data, hitbox view | Combat tests pass, and testers choose to replay it |
| 2 | World | Tiled maps, collision, camera, scroll map, 1 encounter | The player can travel from the mountain to town and survive an ambush |
| 3 | Quest core | Dialogue, flags, reputation, quests, saving | All 3 outcomes of The Stolen River work after a save and reload |
| 4 | Growth | Levels, inventory, equipment, ground shop, growing staff | A level 5 player beats the elite in clearly fewer hits than at level 1 |
| 5 | First playable version | Final-quality art, sound and menus for 1 region | 5 new players finish it without help (**not yet done**: no playtest with new players has been run; see `docs/playtest_guide.md`) |
| 6 | Sea world | Currents, 2 regions, 2 settlements, 2 bosses, 6 quests | The sea story can be finished with each of its 3 rulers |
| 7 | Sky world | Drifting clouds, warrants, 2 regions, 3 settlements, 2 bosses, 6 quests | The rain story can be finished by exposing, bargaining or rebelling |
| 8 | First release | 2 more ground regions, remaining powers and bosses, endings | The first-release list in section 1 is complete and performance targets are met |

### The areas added by the work plan

`docs/work_plan.md` added three areas, each with its own document in `docs/locations/`: **Spirit Terrace** (a ground region: the ruined school on the Mountain of Mind and Heart, reached by the scroll map), **Black Water Mouth** (a sea region, home of the optional boss Tuolong) and **Tushita Palace** (a sky region above the Celestial Court, with the optional Green Ox).

### Documents that extend this plan

| Document | What it adds |
| --- | --- |
| `docs/the_ascent.md` | The sky chapter: the three ways up, the Regalia of the Four Seas, the cloud sea |
| `docs/patrons_and_price.md` | Heaven's and the Dragon King's help, and what it costs |
| `docs/the_reckoning.md` | The last act: the Burning Night, the finale and the epilogue |
| `docs/story_decisions.md` | How the story's open choices were settled |
| `docs/locations/` | One document per location |

## 15. Risks and open questions

| Risk | Response |
| --- | --- |
| Too much content for the team | Finish one region completely, then resize the release from the time it took |
| Boss animation takes too long | Cut the number of bosses before cutting their readability |
| Menus take longer than expected | Build the reusable parts once, in milestone 3 |
| A library does not work with raylib 6.0 | Test each one in the first week of its milestone, before building on it |
| Engine work replaces game work | Build only systems listed in the current milestone |
| Three worlds spread the work too thin | Sea and sky reuse every ground system and add one movement rule each. If time runs short, cut the third ground region first. |

**Questions to answer**

| Question | Needed before |
| --- | --- |
| Who is building this, and with what coding and art experience? | Milestone 1 |
| Is C++17 the right language for the team? | Milestone 1 |
| Pixel art at this resolution, or another style? | Milestone 2, because it sets map scale |
| Does the story use staged time pressure? | Milestone 3 |
| Can the player attack townspeople? | Milestone 3 |
| Final title | Any public page |
