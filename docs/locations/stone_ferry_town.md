# Stone Ferry

**Kind:** town · **Region:** ground, river · **Map file:** `stone_ferry`, 112 × 96, the south half · **Music:** river · **Status:** in the game

![Labelled map](maps/stone_ferry_town.png)

A ferry town with no river: two paved squares, joined by a bridge over a ditch. Everyone is polite about the disaster, and nobody mentions that they caused it.

## Purpose

- **Story:** the hub of *The Stolen River*. All three outcomes can be learned about here by talking to different people.
- **Teaching:** asking around pays off. The elder's version is incomplete, and his neighbors correct it.
- **Rest:** the only shop in the game, and an incense burner between trips.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South road, `to_scroll` | Open, one tiger | Scroll map |
| North road | Open, past the guard | Crossroads, the Black Dam, the western bamboo |
| East road | Open | The Red Woods |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Elder Qiao, `elder_qiao` | The river back, and the broken promise forgotten | Names the demon. Can be persuaded once the tablet is found. |
| Widow Lan, `widow_lan` | The truth told | Points to the old stele: the talk outcome |
| Scribe Wen, `scribe_wen` | Work, and deniability | Points to the seal and forges the summons: the trick outcome |
| Bixi, `merchant_bixi` | Pearls | Shop |
| Town guard, `town_guard` | To stay here | Explains shield carriers and the gate: the fight outcome |

**Persuading Elder Qiao** needs the carved promise and any one of these:

| Way | Where it comes from |
| --- | --- |
| Spirit 2 | Level points |
| An offering basket | Bixi's shop, or `barn_chest` for free |
| `towns` 10 | Clearing the tigers at Gao's Landing |

### Enemies

`road_tiger_1` prowls the south road. `bed_tiger_3` lives in the dry riverbed and leaves when the water returns. The squares themselves are safe.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `barn_chest` | Offering basket, 10 pearls | Behind the house in the south-east |

**Bixi's stock:** peach 12, offering basket 25, oiled cloak 60, prayer beads 70, iron staff 90, coral beads 90 (from level 3), fish-scale armor 150 (from level 4), and upgrades for weapons and armor up to level 3. The basket is only sold while it is useful. Prices follow `towns` reputation, so helping the town makes everything cheaper.

### How it changes

| Outcome | What people say and do |
| --- | --- |
| Any | The river fills, the bed tigers leave, and `towns` rises by 10 |
| Talk | Qiao reports that Old Whisker came to breakfast and nobody screamed |
| Trick | Wen panics. The palace is asking merchants who used its seal, and Bixi is not looking at anyone. |

### In the Reckoning

The Burning Night: if the player defends the mountain, Stone Ferry burns. The town burns: every house, the inn, the teahouse, the potter's and the river granary become ruins, the trees around it are charred and the grass is ash, and the stalls are wreckage. The stone buildings (the sect hall, the smithy, the gate, the watchtower and the library over the shrine stairs) stand. The one who died that night is buried by the river. Bixi leaves for good (and his shop with him), and one elder dies: Elder Qiao if the river was settled Widow Lan's way (the old promise), otherwise Widow Lan. Elder Qiao and Widow Lan can also be the price of Judge Cui's bargain. If the player defends the ferry, the attackers come here instead (`ferry_night_*`).

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The great hall between stone lions, and the bridge over the ditch |
| Three ways in: guarded, hidden, power or favor | No | Three roads, but all open |
| Conflict with a character on each side | Yes | Elder Qiao hides the promise, Widow Lan wants it read |
| Open fighting space, 20 × 12 | No | The largest clear space is 11 × 21 |
| Safe spot | Yes | `town_shrine` |
| Secret | Yes | `barn_chest`, which saves buying the basket |
| Lead to another place | Yes | Lan, Wen and Qiao each name a different place, and so does `crossroads_sign` |

## Proposals

- **Leave the two unmet points alone.** A friendly town needs neither a guarded front nor a battlefield. I suggest the plan should ask them only of hostile places.
- **Side quests for residents.** The plan wants 8 ground quests and only one exists. Wen's apology letters, the abandoned `barn_chest` and the empty inn are ready starting points.
- **Signs of drought.** The plan ties withheld rain to failing farms and higher prices. A few dry fields south of town would show that later.

## Open questions

- Can the player attack townspeople? The plan leaves this open, and today it is impossible.
- Should taking the basket from `barn_chest` count as stealing? Nobody reacts now.
