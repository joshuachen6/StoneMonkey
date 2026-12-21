# Sunken Shrine

**Kind:** lair, elite · **Region:** ground, river · **Map file:** `sunken_shrine`, 40 × 24 interior · **Music:** river · **Status:** in the game

![Labelled map](maps/sunken_shrine.png)

A flooded hall of the Dragon King, dim and lit by stone lanterns, now used as a dining room by eels.

## Purpose

- **Story:** holds the Dragon King's seal, which Scribe Wen needs to forge the summons.
- **Testing:** the first elite. The eel captain has three attacks, which prepares the player for the six of the Catfish Demon.
- **Mood:** the only dark place so far, and the player's first look at the sea's power.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South door, `to_ferry` | Guarded from outside by `shrine_door` | The Red Woods |

### People

Nobody speaks. `shrine_altar` shows two iron pillars, the great one scratched out. It explains [where the growing staff comes from](../story_decisions.md), before or after the player gets it.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `shrine_entry` | An archer on the left, a shield carrier on the right | Splits the player's attention at the entrance |
| `shrine_hall` | `eel_captain` | Between the two pools. Defeated once, he stays defeated. |

The captain has 98 health and gives 120 essence and 25 to 35 pearls.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `seal_chest` | Dragon King's seal, 20 pearls | Beside the stele, past the captain |
| `side_chest` | 45 pearls, 2 peaches | East wall |

### How it changes

After the talk outcome the river soldiers and the eel captain stop fighting and can be talked to. Any already beaten stay gone.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The dragon stele and altar between red banners |
| Three ways in: guarded, hidden, power or favor | No | One door |
| Conflict with a character on each side | No | Nobody to talk to |
| Open fighting space, 20 × 12 | No | The largest clear space is 12 × 7, between the pools |
| Safe spot | No | `woods_shrine` is outside |
| Secret | No | Both chests are visible |
| Lead to another place | Yes | The seal leads to Scribe Wen |

## Proposals

- **Use the pools.** The two square pools only block movement. One could be a way in from the lake, opened by Fisher Gao's favor, and arrive behind the captain.
- **Let the captain talk.** He knows whose shrine this is and who he works for. A price or a bluff for the seal would add a way past him and give the demons' side a voice.
- **Something behind the altar.** A sealed door, readable now and opened in the sea chapter, would turn this into a lead to the Dragon Palace.
- **Fighting space:** keep it tight. An interior can be at most 40 × 24, and the pools make this fight different from the others. I suggest an exception to the rule.

## Open questions

- After the forged summons, does the Dragon Palace come looking for its seal here?
- The plan has the sea reached from beneath the mountain. Is this shrine a second entrance, or only a memory of one?
