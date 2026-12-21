# The Red Woods

**Kind:** wilds · **Region:** ground, river · **Map file:** `stone_ferry`, the east side · **Music:** river · **Status:** in the game

![Labelled map](maps/red_woods.png)

A forest in permanent autumn, held by river soldiers who are guarding something they do not understand.

## Purpose

- **Story:** the approach to the Sunken Shrine, and so to the trick outcome.
- **Difficulty:** more archers and more open ground than the bamboo. It asks the player to close distance.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| East road | Open | Stone Ferry |
| Road over the north bridge | Open | The crossroads |
| North track | Open | Gao's Landing |
| Shrine door, `to_shrine` | Guarded | Sunken Shrine |

### People

Nobody. `crossroads_sign` and Scribe Wen both describe the place before the player arrives.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `shrine_door` | A shield carrier and an archer | Must be passed to enter the shrine |
| Loose | `wood_archer_2`, `wood_tiger_1`, `wood_tiger_2`, `wood_tiger_3` | Spread between the road and the south |

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `boulder_chest` | Coral beads, 30 pearls | Move `boulder` with Strength 3 or the growing staff |

### How it changes

After the talk outcome the river soldiers at the shrine door stop fighting. They stay at their posts and can be talked to. Soldiers already beaten stay gone. After the other outcomes nothing changes.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The shrine building at the end of the lantern path |
| Three ways in: guarded, hidden, power or favor | No | Three roads, all open |
| Conflict with a character on each side | No | No characters |
| Open fighting space, 20 × 12 | No | The largest clear space is 18 × 16 |
| Safe spot | Yes | `woods_shrine` |
| Secret | Yes | The ring of rocks behind `boulder` |
| Lead to another place | Yes | The road leads to the Sunken Shrine and Gao's Landing |

## Proposals

- **Let the other outcomes reach the soldiers too.** After the fight there could be more of them. This uses conditions the map already supports.
- **A deserter.** An eel soldier hiding in the woods would give the demons a voice, fill the conflict gap, and offer another way into the shrine. It also mirrors the crab soldier who wants to desert in the sea world.
- **Two more tiles of clearing** beside `woods_shrine` would meet the fighting-space rule.

## Open questions

- Why is it always autumn here? The scroll map calls the wider area the Autumn Hills. This could hint at Heaven's neglect of the weather, which the sky story is about.
