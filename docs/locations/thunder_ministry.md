# The Thunder Ministry

**Kind:** lair, boss · **Region:** sky, Outer Heaven · **Map files:** `outer_heaven` (the east), `thunder_hall`, 40 × 24 · **Music:** heaven · **Status:** in the game

![Labelled map](maps/thunder_ministry.png)

The yard where Heaven's weather is made. Storm spirits drift over the flagstones, the archive sits behind a curtain of lightning, and inside the hall the Thunder General keeps the rain-clouds packed into his Granary.

## Purpose

- **Teaching:** water against lightning. The Ebb-Tide Staff's wave wets enemies so they cannot call lightning, washes bolts out of the air and douses the spark gates. The Golden Chain Mail walks through the curtain.
- **Story:** the proof of *The Withheld Rain*: the herding orders in the archive. The rebel ending opens the Granary over the General's body.
- **Mood:** crackling, bright and dangerous; the sound of the sky being put to work.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| West bridge | Guarded: `ministry_guard_1`, `_2` | The yard |
| `to_thunder_hall` | Open; the General waits inside | The Thunder Hall |
| Archive, through `lightning_curtain` | Guarded by lightning: open with the Golden Chain Mail worn, the `archive_key`, or the curtain switched off | `archive_chest`, `archive_ledger` |
| East corridor, `spark_gate_1`…`3`, then `archive_back` | Power: the ebb wave douses each gate | The archive from behind |
| `curtain_switch` isle, `switch_vault` | Power: growing staff | Turns the curtain off |

### People

| Who | Wants | Role |
| --- | --- | --- |
| The Thunder General, `general_npc` | To be weather, and unexplained | Will not talk. With the rogues as allies, the player can challenge him (`thunder_general`). |
| Ministry guards | No visitors | Talk below warrant 2, fight at 2 (the inner pair at 3) |

### Enemies

| Who | Where | Notes |
| --- | --- | --- |
| Storm spirits, `yard_spirit_1`, `_2` | The yard | Keep away, spark from range, call lightning, blink away when cornered (not while wet) |
| The Thunder General | The Thunder Hall | Boss, 900 health, two phases: lightning palm, a column of three strikes called on the player, a dash; in phase two a ring of lightning and a fan of bolts. Two storm spirits fight beside him. |

### Rewards

`herding_orders` and 80 pearls in `archive_chest`. Millet Cross's petition in `archive_ledger` for *The Misfiled Village*. `hall_shrine`.

### How it changes

Doused gates stay doused. After the General falls, `granary_lever` opens the Cloud Granary: the rebel ending of the rain, Heaven −40 and the warrant at 3.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Thunder Hall |
| Three ways in | Yes | To the archive: the curtain (mail, key or switch) and the corridor of spark gates |
| Conflict with a character on each side | Yes | The General holds the rain; Elder Xu's rogues want it freed |
| Open fighting space, 20 × 12 | Yes | The yard, and the hall |
| Safe spot | Yes | `hall_shrine` |
| Secret | Yes | The curtain switch on its lonely rock |
| Lead to another place | Yes | The orders point to the Granary and the court |

## Proposals

- **A drowned General.** fighting the General in rain from the open Granary could keep him wet, so the wave matters in the fight itself.

## Open questions

None yet.
