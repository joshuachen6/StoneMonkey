# Lantern Pass

**Kind:** town · **Region:** ground, White Bone Ridge · **Map file:** `white_bone_ridge`, 96 × 112, the south · **Music:** white_bone · **Status:** in the game

![Labelled map](maps/lantern_pass.png)

A mountain town that lights forty-one lanterns every evening and opens its doors to nobody.

## Purpose

- **Story:** the hub of *Three Faces*. The town fears something that knocks, and one person knows why it does.
- **Teaching:** ask for a name. The kindest solution is open to players who were curious about the monster.
- **Rest:** a shop and a burner before the graves.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South gate | Open | The road and the scroll map |
| North gate | Open | [The Sword Graves](sword_graves.md) |
| West gate | Open, small | The goat path to the ford |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Innkeeper Hong, `innkeeper_hong` | Seven neighbors back | Quest, shop, reward. Knows of the mirror. |
| Abbot Jing, `abbot_jing` | Not to be asked | Calls her a demon. As a boy of nine he held the third door shut. |
| Lamplighter Deng, `lamplighter` | His wife | Side quest |
| A girl with a basket, `basket_girl` | The player's name | The White Bone Lady's first face |

### Three Faces

Sixty winters ago a girl named Bai Lian knocked on three doors in a snowstorm, and nobody opened. She became the White Bone Lady. Wukong later broke her three disguises, left her bones where they fell, and went on. The second stone's cracking woke her. Now she knocks, calls people by name, and keeps those who answer.

| Outcome | How it is reached | Now | Reward |
| --- | --- | --- | --- |
| Fight | Defeat her three faces in White Bone Hall | `underworld` −10, `towns` +10 | White bone staff (×1.62, restores spirit) |
| Talk | Bring Abbot Jing to open the door | `underworld` +15, `towns` +10 | White ribbon (+25 health, +15 spirit), 650 essence, 50 pearls |
| Trick | Show her the bronze mirror | `underworld` −15, `towns` +10 | The mirror with her in it (+16% damage), 650 essence, 60 pearls |

The result is stored in `ridge.faces.outcome` as 1, 2 or 3. In all three the seven come home, and Hong pays 80 pearls and 3 peaches.

**Persuading the abbot** needs the bamboo comb from the graves, and any one of these:

| Way | Where it comes from |
| --- | --- |
| Spirit 4 | Level points |
| `towns` 20 or higher | Helping towns elsewhere |
| Her own words | Asking all three faces for *their* name instead of giving one |
| The third door | Inspecting the child-height wear on the third temple door inside White Bone Hall (`ridge.saw_third_door`) |

The faces are met once each, in order: the girl in the town, an old woman in the graves, an old man before the hall. Each asks for the player's name. Giving it changes how she greets the player in the hall.

### Three Cold Lanterns

Relight three lanterns, in any order: above the north gate, in the graves, before the bridge. The dead will not stand in lamplight, so the guards leave the bridge. Deng gives the everburning wick (faster stamina and +20 health, which no shop charm gives), 30 pearls and 420 essence. With the pass lit, the White Bone Lady cannot use her snow night (see [White Bone Hall](white_bone_hall.md)), and Hunter Yao, who walks the pass at night, comes to the last stand (+1 ally).

### Enemies

None inside the wall.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `pagoda_chest` | 35 pearls, 1 peach | Behind the pagoda |

**Hong's stock:** peach, pilgrim's iron staff 170 (×1.32, reach), quilted snow coat 175 (defense 25, +15 stamina), incense pouch 110 (+20 spirit), red beads from level 3, and upgrades up to level 3. Prices follow `towns`.

### How it changes

| Outcome | What people say and do |
| --- | --- |
| Any | Deng's wife and a boy are back in the street. The dents in the door are filled in, with a peach painted on top. |
| Talk | The abbot lays a place for her on the third day of every month |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The pagoda, the tallest building on the ground |
| Three ways in: guarded, hidden, power or favor | No | Three open gates |
| Conflict with a character on each side | Yes | Hong wants her gone, the abbot knows what the town did |
| Open fighting space, 20 × 12 | No | The street is narrow. Towns on the ground share this exception. |
| Safe spot | Yes | `pass_shrine` |
| Secret | Yes | `pagoda_chest`, and what the abbot leaves out |
| Lead to another place | Yes | Hong's mirror leads to the goat path, the lamplighter to the bridge |

## Proposals

- **Night.** The knocking is only told, never heard. One scene at the inn, with a knock and a choice, would be stronger than any of the dialogue.
- **The mirror as a transformation.** The plan has transformation artifacts. The occupied mirror is the natural first one: take on another face for a short time.

## Open questions

- Should giving away the player's name cost something later, for example at the trial in Heaven?
