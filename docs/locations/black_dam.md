# The Black Dam

**Kind:** lair, boss · **Region:** ground, river · **Map file:** `stone_ferry`, the north center · **Music:** river, then boss · **Status:** in the game

![Labelled map](maps/black_dam.png)

A lonely old catfish behind a very large wall. It looks like a fortress and turns out to be a sulk.

## Purpose

- **Story:** where *The Stolen River* is decided, by fighting, talking or trickery.
- **Testing:** the boss asks for everything the river region taught. He never attacks first, so a player who came to talk is not punished.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Gate in the south wall | Guarded front: four soldiers | North road |
| Gap in the bamboo, west side | Hidden path: two tigers | The old stele in the Western Bamboo |
| Gao's boat, landing at `ferry_landing` | Favor | Gao's Landing, and back by `ferry_back` |

The map tool refuses to build the map if either land route fails or if an unplanned one appears.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Old Whisker, `catfish_npc` | The supper he was promised thirty years ago | Boss, or ally, or victim of a forged letter |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `gate` | Two shield carriers in front, two archers behind | Teaches getting around shields under fire |
| `inner_gate` | `gate_5`, one archer | Inside the wall |
| `catfish_boss` | Old Whisker, the Catfish Demon | 380 health, six attacks. The last two begin at half health. |

**Weakness and ally (Task 7 of the work plan).** With Gao's favor (from [Gao's Landing](gaos_landing.md)), either form of the Catfish fights without the flood ring, and Fisher Gao joins the fight: 110 health, a 7-damage blow every 100 ticks, and he draws about one blow in three. He falls back to his boat when beaten; the Catfish still wins against a player who does nothing.

### Rewards

| Outcome | Gained | Reputation |
| --- | --- | --- |
| Fight | Jawbone staff, 500 essence, 80 pearls | `demons` −20, `towns` +10 |
| Talk | Lotus badge, 500 essence, 40 pearls | `demons` +15, `towns` +10 |
| Trick | 500 essence, 60 pearls | `dragon` −15, `towns` +10 |

Every outcome also gives the growing staff: the iron pillar that held back the river. It is the [little sister of Wukong's staff](../story_decisions.md).

### How it changes

After any outcome the soldiers leave, the dam breaks and the river runs. After the talk outcome Old Whisker stays until the player goes home, and mentions the wine he was sent.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The red gate in a long white wall |
| Three ways in: guarded, hidden, power or favor | Yes | Gate, bamboo path, Gao's boat |
| Conflict with a character on each side | No | The town's side stays in Stone Ferry |
| Open fighting space, 20 × 12 | Yes | 26 × 12, between the barrel and the pole lanterns. The map tool checks it. |
| Safe spot | Yes | `gate_shrine`, on the road below the gate |
| Secret | Yes | The hidden path, which skips the gate fight |
| Lead to another place | No | Old Whisker only mentions the mountain, which the player already knows |

## Proposals

- **Something to find afterward.** The arena is empty once the quest ends. Old Whisker's hoard on the lake bed, uncovered as the water drops, would reward coming back.
- **A lead for every outcome.** Only the talk outcome says here that the pillar came from the sea. After a fight or a trick, the player first hears it from Old Ape.

## Open questions

- What happens to the summoned Old Whisker once he reaches the Dragon Palace? The trick outcome sends him back angry, but the palace also knows its seal was used.
