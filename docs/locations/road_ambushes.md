# Road ambushes

**Kind:** encounters · **Region:** ground, scroll map · **Map files:** `ambush_road` and `ambush_forest`, 48 × 32 each · **Music:** battle · **Status:** in the game

Old Post Road:

![Labelled map of the road](maps/road_ambush.png)

Autumn Hills:

![Labelled map of the forest](maps/forest_ambush.png)

Two small battlefields that interrupt travel. They make the road feel dangerous without making it a chore.

## Purpose

- **Story:** without the water curtain, "things have grown bold".
- **Teaching:** fighting a mixed group, and that leaving a fight is allowed.

## In the game

### When they happen

| Scroll map area | Chance per second of travel | More likely map |
| --- | --- | --- |
| Autumn Hills, the north-east | 7% | `ambush_forest`, 2 to 1 |
| Old Post Road, everywhere else | 5% | `ambush_road`, 2 to 1 |

At least 10 seconds pass between two encounters. The first one is not left to chance: it comes 3.5 seconds into the first journey, always on `ambush_road`.

### Ways in and out

The player starts on the road in the west, at `start`. Leaving by any edge returns to the same spot on the scroll map, even in the middle of the fight.

### Enemies

| Map | Who | What it asks |
| --- | --- | --- |
| `ambush_road` | Two tigers and an archer | Dodge the rush, then reach the archer |
| `ambush_forest` | A shield carrier, an archer and a tiger | Get behind the shield while the others press |

### Rewards

Only what the enemies drop: essence, a few pearls and sometimes a peach. The enemies are new each time.

### How it changes

It does not. The quest outcome has no effect on who attacks.

## Plan checklist

Not a major location, so the full list does not apply. Both maps have the open 20 × 12 fighting space.

## Proposals

- **Encounters that are not fights.** A stranded cart, a pilgrim, or a peddler with one odd item would keep the player curious when the scroll map stops.
- **Let reputation show.** With `demons` high after the talk outcome, river soldiers could let the player pass. With it low, they could bring an eel captain.
- **More layouts.** Two maps repeat quickly. A bridge and a ruined post station would fit the road.

## Open questions

- Do ambushes still happen once the player has the cloud power, or does it skip them all?
- The plan says rain withheld by Heaven brings more bandits. Bandits do not exist yet. Would they replace the river soldiers here?
