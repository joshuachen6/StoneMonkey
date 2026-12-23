# White Bone Hall

**Kind:** lair, boss · **Region:** ground, White Bone Ridge · **Map files:** `white_bone_ridge`, the north, and `bone_hall`, 40 × 24 · **Music:** white_bone · **Status:** in the game

The yard:

![Labelled map of the yard](maps/white_bone_hall.png)

The hall:

![Labelled map of the hall](maps/bone_hall.png)

She has carried the three doors up here and hung them on the wall. The people who answered her sit beneath them, waiting to be attended to.

## Purpose

- **Story:** the end of *Three Faces*, explained in [Lantern Pass](lantern_pass.md). It asks whether a monster should be beaten, answered or kept.
- **Testing:** the plan's second ground boss. Three short fights with different rhythms, without a rest between them.

## In the game

### Ways in and out

The yard is reached by the bridge, the ford or the growing staff, described in [The Sword Graves](sword_graves.md). The hall has one door.

### People

| Who | Wants | Role |
| --- | --- | --- |
| The White Bone Lady, `face_npc_1` to `_3` | To be let in | Boss. Always talks first. |
| An old man, `old_father` | Somebody at home | The third face, outside the gate |
| Abbot Jing, `abbot_hall` | To open the door | Here only if persuaded |
| Sleepers, `sleeper_1` to `_3` | To be seen to | Three of the seven |

### Enemies

`yard`, three bone soldiers, stand outside the hall. Inside:

| Face | Health | Attacks | Answer |
| --- | --- | --- | --- |
| The girl with the basket | 190 | Three thrown petals, a slap, a marked twirl | Close in between throws |
| The old woman | 220 | Cane jab, wide sweep, and a marked circle under the player when she calls | Keep moving |
| The White Bone Lady | 340 | Double rake, a rush, three marked lanes for three doors. Below half health, a ring of snow. | Stand between the lanes. Stand close to her inside the ring. |

- Each defeated face becomes the next one at once, and the hall door stays sealed while a face is active (`boss_seals`).
- Each face uses distinct themed visuals: fluttering blossom petals (`basket_petals`), a spectral bone summoning circle (`called_by_name`), three spectral door-wind lanes (`three_doors`), and an icy snowstorm ring (`snow_night`).
- A broken face stays broken (`ridge.faces_broken`), even if the player falls. Coming back, the talk and trick outcomes are still open.
- In an automatic test at level 7, a careful player wins 20 of 20 in one visit with the pass's gear. One who never dodges wins 0 of 10.

**Weakness (Task 7 of the work plan).** Once the three cold lanterns in [Lantern Pass](lantern_pass.md) are lit, the White Bone Lady fights without her snow night.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `hall_chest` | 105 pearls | After any outcome |

### How it changes

After any outcome the hall is empty, the sleepers have gone home, and the yard is quiet.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The bone gate |
| Three ways in: guarded, hidden, power or favor | Yes | Bridge, ford, growing staff |
| Conflict with a character on each side | Yes | The Lady, and Abbot Jing if he comes |
| Open fighting space, 20 × 12 | Yes | The yard and the hall |
| Safe spot | Yes | `yard_shrine` |
| Secret | No | Nothing hidden in the yard or the hall |
| Lead to another place | Yes | `cloud_stele` names Heaven's South Gate and its rain desk. It sets `sky.stele_read`. |

## Proposals

- **Something behind the third door.** It is the obvious place for the missing secret.
- **Harder for strong players.** The automatic player loses little health at level 7. Real players will show whether her numbers should rise.

## Open questions

- Should she appear at the finale? In the talk outcome she could hold a door for the mountain.
