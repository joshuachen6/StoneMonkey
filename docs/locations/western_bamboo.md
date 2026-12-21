# Western Bamboo

**Kind:** wilds · **Region:** ground, river · **Map file:** `stone_ferry`, the west side · **Music:** river · **Status:** in the game

![Labelled map](maps/western_bamboo.png)

Dense bamboo around a stone nobody in town wants to discuss. The forest feels closed, and rewards the player who pushes into it.

## Purpose

- **Story:** holds the carved promise, which the talk outcome depends on.
- **Exploring:** the first place that hides something behind something else: a path behind the stele, and an islet behind a power.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| West road, from the crossroads | Guarded by the stele group | North road and Stone Ferry |
| Narrow path behind the stele | Hidden | The Black Dam |
| Side path off the hidden path | Hidden | The pond and its islet |

### People

Nobody lives here. `old_stele` speaks for the dead: forty family names under a promise, the first of them Qiao.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `stele` | A tiger and a shield carrier | The tiger rushes while the shield blocks |
| `hidden` | Two tigers | On the path to the dam |
| Loose | `bamboo_tiger`, `bamboo_archer` | South, near the chest |

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `old_stele` | Carved promise | Read it and take the tablet, until the river is freed |
| `bamboo_chest` | 40 pearls, 1 peach | The far south-west |
| `islet_chest` | Jade pendant, 60 pearls | Cross `islet_out` with the growing staff |

### How it changes

The stele's text points to the hidden path instead. After the talk outcome the river soldiers here stop fighting and can be talked to.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The dragon stele between two stone lanterns |
| Three ways in: guarded, hidden, power or favor | No | Guarded and hidden, but the growing staff only opens the islet |
| Conflict with a character on each side | No | The argument about the stele happens in town |
| Open fighting space, 20 × 12 | Yes | South of the stele, from (7, 44) |
| Safe spot | No | The nearest burner is `gate_shrine` |
| Secret | Yes | The hidden path and the islet |
| Lead to another place | Yes | The tablet leads to Elder Qiao, the stele to the lake and the dam |

## Proposals

- **A keeper of the stele.** Someone who still leaves rice cakes here in secret would give the promise a living voice and make a natural safe spot. It could be the start of a side quest.
- **A reason to return.** After the talk outcome, offerings could appear at the stele.

## Open questions

- Is the islet's reward strong enough? It is the only thing in the game that needs the growing staff, so it is where players learn that the power works outside fights.
