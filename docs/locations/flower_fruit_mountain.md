# Flower Fruit Mountain

**Kind:** home, settlement · **Region:** ground, west coast · **Map file:** `flower_fruit_mountain`, 64 × 48 · **Music:** mountain · **Status:** in the game

![Labelled map](maps/flower_fruit_mountain.png)

The home the whole game is about protecting: a sunny bowl in the forest, with a waterfall that has gone silent. The player should leave it wanting the sound back.

## Purpose

- **Story:** the opening and closing scenes of *The Stolen River*. The player leaves a dry, quiet mountain and returns to a loud one under attack.
- **Teaching:** movement, talking, resting and a first optional fight, with nothing hostile near the start.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South path, `to_scroll` | Open | Scroll map |

A new game starts beside the broken egg at `stone_egg`. Forest closes every other side.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Old Ape, `old_ape` | The water curtain back, because it hides the cave from demons | Gives the quest, reveals Stone Ferry on the scroll map, and ends the chapter. The player can skip him: Stone Ferry also appears when passed on the road. |
| Scout, `scout_monkey` | To see the newcomer survive | Explains dodging and stamina, and points to the practice tiger |
| Young monkey, `young_monkey` | Water | Shows the change in one line |
| Old Whisker, `whisker_guard` | To repay a kindness | Only after the talk outcome, from the raid until *The Stolen River* ends. Then he moves to the pool in the Water Curtain Cave |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| Practice | `grove_tiger`, `west_tiger` | One tiger each, both off the main path |
| Raid, `mountain_raid` | Depends on the outcome, see below | Starts on walking up the south path or talking to Old Ape |

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `hut_chest` | 2 peaches, 15 pearls | West of the huts |
| `grove_chest` | 1 peach, 25 pearls | Past the grove tiger |
| Clearing the raid | `mountain` +20 | |
| Old Ape's last talk | 200 essence | Ends the quest |

### How it changes

The waterfall, pool and stream fill as soon as the river is freed. The raid then follows the player's choice:

| Outcome | Raiders | Meaning |
| --- | --- | --- |
| Fight | 7: three tigers, two archers, a shield carrier and an eel captain | The demons want revenge |
| Talk | 3: three tigers | Old Whisker called all his river folk home, so only beasts come |
| Trick | 5: two tigers, two archers and Old Whisker, Deceived | He found out |

### In the Reckoning

- **The list.** Once the rain is settled, Bailiff Hei waits on the south path (`bailiff_reads`) and reads the Underworld's list: *The Hundred Nights*. Every rest is a night. Marked monkeys who are taken leave a grave by the pool.
- **Old Ape** can write to Heaven or the Dragon King to cross off the next name (3 debt, and the patron's soldiers move in: `garrison_heaven_*` or `garrison_dragon_*`), and builds on the two plots: a watchtower over the south path (600 pearls) and treehouses for refugees (300).
- **The great hall** stands on the west side below the huts: one of the three places to hold in [the last stand](mountain_siege.md). The war drum (`war_drum`) is at the path fork.
- **The Burning Night.** Defending the mountain spawns the attackers here. If the player defends Stone Ferry instead, the mountain holds alone with a watchtower, a garrison or four fighting residents; otherwise it is overrun: the treehouses burn and Old Whisker is carried off.
- **Overrun.** If the mountain falls that night, the treehouses burn, and the ground around them is ash with the trees there charred. The falls and the pool are untouched.
- **The last stand.** Each wave begins at the war drum at the fork in the south path. The quest says so at every wave, and a message after each wave says to strike it again.
- Newcomers live here: refugees, Wagoner Ruo, and Grandfather Jiao if the west burned.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The waterfall, or the dry boulders where it was |
| Three ways in: guarded, hidden, power or favor | No | Only the south path |
| Conflict with a character on each side | No | The raiders never speak |
| Open fighting space, 20 × 12 | Yes | Around the path fork, from (20, 26) |
| Safe spot | Yes | `mountain_shrine` |
| Secret | No | Both chests are in plain sight |
| Lead to another place | Yes | Old Ape and `south_path_sign`, to Stone Ferry |

## Proposals

- **The cave behind the water curtain** is now built: see [Water Curtain Cave](water_curtain_cave.md). It opens at `to_cave` once the river is freed, and Old Ape points to it when the quest ends. Counting it as a secret would bring this location to 5 of 7.
- **A second way up.** A cliff gap crossed with the growing staff would give returning players a shortcut and the raiders a surprising way in.
- **A voice for the raiders.** One line from the eel captain or Old Whisker, Deceived, before the fight would put both sides on the mountain.

## Open questions

- Does the tribe grow as the mountain gets safer, so that home visibly improves between chapters?
- The plan's ending is set on the ground. Is the finale fought here? If so, this map may need to be larger.
