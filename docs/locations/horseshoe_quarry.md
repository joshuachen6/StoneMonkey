# Horseshoe Quarry

**Kind:** lair, elite · **Region:** ground, the Cracked Plain · **Map file:** `cracked_plain`, the north-east, and `granary_cellar`, 40 × 24 · **Music:** cracked_plain · **Status:** in the game

![Labelled map](maps/horseshoe_quarry.png)

A bowl of blue stone with farmers living in it, led by a horse who can name everyone who voted against him.

## Purpose

- **Story:** the other half of *The Empty Granary*. See [Millet Cross](millet_cross.md).
- **Testing:** Old Iron teaches that a charge is a chance. He is open for almost a second after each one.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South gate | Guarded: two bandits and an archer, `quarry_gate` | The road from Millet Cross |
| West cut | Hidden, two tigers | The Cracked Fields |
| Cart track, `cart_track` | Favor: Lookout Hu looks away for a bowl of Auntie Sui's porridge | The empty east |

All three were tested by closing the other two.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Old Iron, `iron_npc` | For somebody in the town to go first | Leader. Talks before he fights. |
| Lookout Hu, `lookout_hu` | Lunch | Had eleven rows of millet before Fang took them |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `old_iron` | Old Iron, two bandits and an archer | Fight only if the player chooses it. The crew leaves when he falls, and stays out of it if he has his bell. |

**Old Iron:** 215 health.

| Attack | Shape | Answer |
| --- | --- | --- |
| Kick | Close arc | Step back, or stand behind him |
| Gallop | Marked lane | Dodge across it, then hit him while he turns |
| Stamp | Marked circle | Leave the circle |

In an automatic test at level 5 with an iron staff, a careful player beats him with his crew in 16 of 20 tries, and in 20 of 20 after giving him the bell.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `quarry_chest` | 60 pearls, 2 peaches | After any outcome |

### How it changes

After any outcome Old Iron, his crew, Hu and the gate guards are gone, and the cart track is clear.

## The granary cellar

![Labelled map](maps/granary_cellar.png)

Three hundred sacks of grain in neat rows, under a starving town.

- **Ways in:** the culvert from the dry canal, hidden, and the granary door once Fang gives in.
- **Enemies:** two bandits digging towards the grain without knowing how close they are, and one tiger.
- **Finds:** `granary_ledger`, needed for both peaceful outcomes. `rain_altar`, receipts for grain from "the Ministry of Rain, third desk", on paper that smells of clouds. They set `sky.rain_receipts` for the sky world. `cellar_chest`, 50 pearls and 2 peaches.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The gate, and the horseshoe of pale stone |
| Three ways in: guarded, hidden, power or favor | Yes | South gate, west cut, cart track |
| Conflict with a character on each side | No | Hu and Old Iron are on the same side. The town holds the other. |
| Open fighting space, 20 × 12 | Yes | The quarry floor |
| Safe spot | Yes | `quarry_shrine`, outside the gate |
| Secret | Yes | The west cut and the cart track |
| Lead to another place | Yes | The cellar's receipts lead to the sky world |

## Proposals

- **A farmer who wants to stay a bandit.** Somebody in the crew who likes this life better would put both sides in the bowl.
- **Convoy aftermath.** In the trick outcome Old Iron says he knows the player's smell now. He could be met once on the scroll map.

## Open questions

- He is an elite, not one of the plan's three ground bosses. Should he have a boss health bar anyway?
