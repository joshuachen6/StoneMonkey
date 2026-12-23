# Coral Shallows

**Kind:** wilds · **Region:** sea, Upper Sea · **Map file:** `upper_sea`, 128 × 128, the north-west · **Music:** sea · **Status:** in the game

![Labelled map](maps/coral_shallows.png)

Bright sand, red coral and water that will not stand still. The player should remember the first time the ground moved them somewhere useful.

## Purpose

- **Teaching:** currents. First one that helps, then one that blocks, then one the player turns around.
- **Story:** shows that the sea is failing before anyone says so. Half of the coral is white.
- **Mood:** a relief after the raid. The most open and colorful place so far.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Tide stairs, `to_cave` | Open | Water Curtain Cave |
| East stream, `stream_east` | Power: blocked until `pillar_east` is turned | The front gate of Pearl Village |
| Kelp path in the south-east | Hidden | The back of Pearl Village |
| South stream, `stream_south` | Power: blocked until `pillar_west` is turned | The west side of the Drowned Fleet |
| Sand road in the south | Guarded by `road_raiders` | The hull gate of the Drowned Fleet |

### Currents

| Stream | Before | After its pillar is turned |
| --- | --- | --- |
| `stream_lesson` | East, 1 pixel per tick | No pillar. Carries the player gently to the coral arch. |
| `stream_east` | West, 3 | East, 2 |
| `stream_south` | North, 3 | South, 2 |

Pillars turn when the growing staff is set in them as a lever. They are made of the same iron, and hum when the staff comes near. Every outcome of *The Stolen River* gives the staff, so no player can be locked out.

Currents push the player and every ordinary enemy. Bosses are too heavy. A push of 3 is faster than sprinting or dodging into it, and the tests check this. The current anchor halves the push on the player.

### People

| Who | Wants | Role |
| --- | --- | --- |
| The Old Clam, `giant_clam` | Secrets, and only true ones | Trades one secret for another. Start of the side quest *One Secret for Another*. |
| Royal patrol, `shallows_guard_1` and `_2` | To be more than two | Crab soldiers east of the shrine, met before any raider. They tell the player that red is a raider and jade is not. They attack only if the Dragon King is angry (`dragon` ≤ −50). |

**What the clam accepts** is anything the player has really learned. Each secret works once.

| Secret told | Learned from | Cost of telling |
| --- | --- | --- |
| Stone Ferry broke its promise | `old_stele` | None |
| Who forged the summons | Scribe Wen, trick outcome only | `dragon` −5 |
| Where the hermit lives | Finding Hermit's Clearing | The hermit is annoyed, and says so |
| The tax was doubled | `tax_ledger`, in the Drowned Fleet | None |

**What it offers:** a bag of false pearls, the way into the keel tunnel, or the Ghost Admiral's real name.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `arch` | Two reef raiders and a reef eel | At the end of the lesson stream |
| `flat_eels` | Two reef eels | On the sand flat. Hidden until the player is about 4 tiles away, with only a ripple in the sand showing. |
| `road_raiders` | A reef raider, a harpooner and a reef eel | On the road to the Drowned Fleet |
| Loose | `shallows_eel_1`, `shallows_eel_2`, `shallows_raider_1` to `_3` | West beach, the sand flat's edges and near the kelp path |

New types: the **reef raider** cuts twice and shoulders sideways, so currents behind it are a weapon. The **raider harpooner** pulls the player in. Raiders wear dark red rags and never palace jade. The **reef eel** is a rusher that hides until the player is close, and has a 28-tick windup after it appears.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `coral_chest` | 2 peaches, 35 pearls | West beach |
| `drift_chest` | Current anchor, a charm that halves the push of currents, and 20 pearls | A walled ledge north of `stream_east`, open only onto the water. Easiest once the stream is turned. |
| `giant_clam` | One offer per secret; the first secret told also gives 250 essence and a `cold_iron` (*One Secret*) | Behind the white coral, north-east |

### How it changes

| When | What is different |
| --- | --- |
| A pillar is turned | Its stream runs the other way for good, and the enemies near it move |
| Ghost Admiral settled | Fewer drowned things wash ashore, and `road_raiders` leave |

| Sea steadied (`sea.steadied`) | `stream_lesson` stops and color returns to the white coral |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The coral arch, red on one side and white on the other |
| Three ways in: guarded, hidden, power or favor | Yes | These are ways onward: sand road, kelp path, pillars |
| Conflict with a character on each side | No | The clam takes no side. The conflict is in Pearl Village. |
| Open fighting space, 20 × 12 | Yes | The sand flat, 24 × 14 from (28, 28) |
| Safe spot | Yes | `shallows_shrine`, beside the tide stairs |
| Secret | Yes | The clam's hollow and the kelp path |
| Lead to another place | Yes | Smoke from the village, a green lantern over the fleet |

## Proposals

- **A gentle reminder of the sea's size.** A whale's shadow crosses the sand flat once, and is never explained.
- **Clam gossip.** Whatever the player tells the clam, someone in Dragon Palace city repeats later, slightly wrong.

## Open questions

- Do pillars turn back? They do not today, which keeps saves and pathfinding simple.

**Answered while building:** reef eels are plainly wild animals, with no armor and nobody's colors, so they are not mistaken for the river's soldiers.
