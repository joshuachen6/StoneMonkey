# Water Curtain Cave

**Kind:** small, hidden · **Region:** ground, west coast · **Map file:** `water_curtain_cave`, 40 × 24 interior · **Music:** mountain · **Status:** in the game

![Labelled map](maps/water_curtain_cave.png)

The dry, echoing room behind the waterfall, where the tribe hides and Wukong once kept his chair. The pool at the back tastes of salt, and it is rising.

## Purpose

- **Story:** opens the sea chapter. The plan puts the way to the sea in water beneath the mountain, and this is that water.
- **Reward for the river:** the waterfall came back at the end of *The Stolen River*. Now the player learns what it was hiding.
- **Rest:** a burner beside the way down, so the sea always has a safe place at the top of the stairs.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Behind the waterfall, `to_mountain` | Hidden | Flower Fruit Mountain, `to_cave`. The falls hide a shallow path through the pool. |
| The salt pool, `to_upper_sea` | Closed without the tide pearl | Coral Shallows |

The cave can be entered as soon as the river is freed. While the waterfall is dry, boulders block it, which matches what Old Ape already says about the curtain hiding a cave.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Grandmother Mo, `grandmother_mo` | The young ones kept away from the pool | The oldest monkey alive. Saw Wukong climb out of this pool, dripping, with a staff that was not his. Gives the tide pearl after the raid. |
| Young monkey, `young_monkey` | To touch the pool | Moves here from the mountain after the raid |
| Old Whisker, `whisker_guard` | To be useful | Only after the talk outcome, once *The Stolen River* has ended; until then he stays on the mountain. Sits by the pool and warns that the currents have gone wrong. |

Grandmother Mo tells the sea chapter's opening in three short exchanges: the staff held the sea steady, Wukong took it, and nobody ever took it back.

Two tribe monkeys, `cave_tribe_1` and `cave_tribe_2`, shelter here after the raid. When *The Stolen River* ends, Old Ape sends the player to Mo, which starts *The Pearl Tax*. A finished game from before this chapter gets the same pointer by talking to him again.

After the trick outcome the player can admit to having used the Dragon King's seal. Mo laughs, and warns that fish gossip.

### Enemies

None.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `grandmother_mo` | Tide pearl, the water-repelling charm | Talk to her after the raid is cleared |
| `tide_chest` | 3 peaches, 40 pearls | On a ledge across the pool, with the growing staff |
| `cave_mural` | Nothing to carry | Shows two iron pillars, a great one and a small one |

The tide pearl is a key item. It does not use one of the two charm slots.

### How it changes

| When | What is different |
| --- | --- |
| River freed, before the raid | Mo is here, but only says to go and help Old Ape |
| After the raid | The tribe shelters here, and Mo hands over the tide pearl |
| Sea chapter under way | The pool covers two more rows of floor |

| Sea steadied (`sea.steadied`) | The pool drops below its first line, Young Monkey touches the water, and Mo comments on the sea's new ruler |

### In the Reckoning

The last wave of [the last stand](mountain_siege.md): the Six-Eared Macaque appears beside the stone chair (`macaque_point`). When he falls, the `epilogue` area tells what became of everyone. Grandmother Mo and the young monkey can be taken by the Underworld's list or fall in the finale; Old Whisker, if captured on the Burning Night, comes home after the Macaque falls.

## Plan checklist

Not a major location, so the full list does not apply. It is a secret, a safe spot (`cave_shrine`) and a lead (Coral Shallows). Its landmark is the stone chair, which nobody sits in.

## Proposals

- **Sitting in the chair.** The tribe goes quiet, and one line of Mo's changes for the rest of the game. No other effect.
- **Home improves here first.** If the tribe grows between chapters, this room can show it cheaply with a few more characters and beds.

## Open questions

- Is the Sunken Shrine a second entrance? This design does not need it to be. It could become a one-way shortcut back to the river region.
