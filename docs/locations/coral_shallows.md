# Coral Shallows

**Kind:** wilds · **Region:** sea, Upper Sea · **Map file:** `upper_sea`, 128 × 128, the north-west · **Music:** sea (new) · **Status:** designed

![Layout sketch](maps/coral_shallows.png)

Bright sand, red coral and water that will not stand still. The player should remember the first time the ground moved them somewhere useful.

## Purpose

- **Teaching:** currents. First one that helps, then one that blocks, then one the player turns around.
- **Story:** shows that the sea is failing before anyone says so. Half of the coral is white.
- **Mood:** a relief after the raid. The most open and colorful place so far.

## Design

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Tide stairs, `to_cave` | Open | Water Curtain Cave |
| East stream, `stream_east` | Power: blocked until `pillar_east` is turned | The front gate of Pearl Village |
| Kelp path in the south-east | Hidden | The back of Pearl Village |
| South stream, `stream_south` | Power: blocked until `pillar_west` is turned | The west side of the Drowned Fleet |
| Sand road in the south | Guarded by `road_crabs` | The hull gate of the Drowned Fleet |

### Currents

| Stream | Before | After its pillar is turned |
| --- | --- | --- |
| `stream_lesson` | East, 1 pixel per tick | No pillar. Carries the player gently to the coral arch. |
| `stream_east` | West, 3 | East, 2 |
| `stream_south` | North, 3 | South, 2 |

Pillars turn when the growing staff is set in them as a lever. They are made of the same iron, and hum when the staff comes near. Every outcome of *The Stolen River* gives the staff, so no player can be locked out.

### People

| Who | Wants | Role |
| --- | --- | --- |
| The Old Clam, `giant_clam` | Secrets, and only true ones | Trades one secret for another. Start of the side quest *One Secret for Another*. |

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
| `arch` | Two crab soldiers | At the end of the lesson stream, facing away |
| `flat_eels` | Two reef eels | On the sand flat. They lunge out of cover. |
| `road_crabs` | Two crab soldiers and a reef eel | On the road to the Drowned Fleet |
| Loose | `shallows_eel_1`, `shallows_crab_1` | West beach, and near the kelp path |

New types: the **crab soldier** guards its front and shoves sideways, so currents behind it are a weapon. The **reef eel** is a rusher that hides until the player is close, and needs the usual 24-tick windup after it appears.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `coral_chest` | 2 peaches, 35 pearls | West beach |
| `drift_chest` | Current anchor, a charm that halves the push of currents | North-east ledge, from `stream_east` once it is turned |
| `giant_clam` | One offer per secret | Behind the white coral, north-east |

### How it changes

| When | What is different |
| --- | --- |
| A pillar is turned | Its stream runs the other way for good, and the enemies near it move |
| Ghost Admiral settled | Fewer drowned things wash ashore, and `road_crabs` leave |
| Sea steadied | `stream_lesson` stops, and color returns to the white coral |

## Plan checklist

| Requirement | Planned? | How |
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

- Is a push of 3 pixels per tick faster than sprinting? It must be, or the blocked streams can simply be walked through.
- Do pillars turn back? This design says no, which keeps saves and pathfinding simple.
- Eels already serve as river soldiers. Should reef eels share their look, or be plainly wild animals?
