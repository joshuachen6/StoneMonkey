# Millet Cross

**Kind:** town · **Region:** ground, the Cracked Plain · **Map file:** `cracked_plain`, 112 × 96, the south · **Music:** cracked_plain · **Status:** in the game

![Labelled map](maps/millet_cross.png)

A market town in its third year without rain. The wall is clean, the square is swept, and there is a new lock on the granary.

## Purpose

- **Story:** the hub of the quest *The Empty Granary*, and the first place where the drought is a crime rather than bad weather. It points at Heaven.
- **Teaching:** the person who gives the quest can be the one who caused it.
- **Rest:** a shop and a burner between the two halves of the plain.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South gate | Open | The road and the scroll map, `to_scroll` |
| North gate | Open | The road to Horseshoe Quarry |
| West and east gates | Open | The Cracked Fields, and the empty east |
| Granary door, `cellar_door` | Barred until Magistrate Fang gives in | [The granary cellar](horseshoe_quarry.md#the-granary-cellar) |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Magistrate Fang, `magistrate_fang` | Rain, at any price somebody else pays | Says bandits stole the grain. He hid it, and sends it to a clerk in Heaven as a bribe. |
| Clerk Dou, `clerk_dou` | To write one true number | Knows the culvert. Will speak up against Fang, or forge a convoy. |
| Auntie Sui, `auntie_sui` | To feed people | Noodle stall. Says who the bandits really are, and gives the reward. |
| Smith Ren, `smith_ren` | To make ploughs again | Shop |
| Little Mi, `little_mi` | Her horse | Untied Old Iron on the night of the vote. Side quest. |
| Gate guard, `millet_guard` | Not to go and look | First directions |

### The Empty Granary

The bandits are farmers whose fields Fang took. Their leader is Old Iron, the plough horse the town voted to eat in the first dry winter.

| Outcome | How it is reached | Now | Reward |
| --- | --- | --- | --- |
| Fight | Defeat Old Iron in the quarry | `demons` −10, `towns` +10. The gang goes home. | Ploughshare staff (×1.56) |
| Talk | Make Fang open the granary, then tell Old Iron | `demons` +10, `towns` +15 in all. He and the farmers come home. | Iron's old shoe (+30 stamina), 420 essence, 40 pearls |
| Trick | Dou forges orders for a grain convoy, and the gang chases it out of the province | `demons` −10, `towns` +5 | 420 essence, 50 pearls |

The result is stored in `plain.grain.outcome` as 1, 2 or 3. Auntie Sui then pays 60 pearls and 3 peaches, and names Lantern Pass.

**Making Fang give in** needs the ledger from the cellar, and any one of these:

| Way | Where it comes from |
| --- | --- |
| Spirit 3 | Level points |
| `towns` 15 or higher | Helping towns elsewhere |
| Clerk Dou's word | Asking him, once the player has the ledger |

### The Bell in the Barn

Little Mi wants the bell from the old barn. She can keep it, or send it to Old Iron with the news that she untied him. If he gets it, his gang stands aside and he fights alone. She pays 20 pearls, 200 essence and a `cold_iron` either way. If Old Iron got the bell, he and his herd come to the last stand (+1 ally).

### Enemies

None inside the wall.

### Rewards

**Ren's stock:** peach 18, iron staff (×1.10, heavy), scythe staff 125 (×1.20, sweep), farmer's mail 165 (defense 27), prayer beads, and upgrades up to level 3. Prices follow `towns`. Food costs more here than anywhere else on the ground.

### How it changes

| Outcome | What people say and do |
| --- | --- |
| Any | Dou counts sacks going out. Auntie Sui looks up how to cook millet. |
| Talk | Old Iron stands by the inn, where Fang can see him. Three farmers are back in the square, and the well has a new rope. |

### In the Reckoning

The siege of Millet Cross (*The Siege of Millet Cross*). Lifting it, by any of its three ways, gives one `furnace_ore`. When the player first returns after the list, the town is besieged and its gates are barred (`siege_gate_*`): by Heaven's tax soldiers if Heaven is owed 4 or more, by the clans at infamy 60 or after backing the Bull, otherwise by bandits. Breaking the lines (towns +20) opens the gates; the militia captain then promises spears for the last stand. Auntie Sui is a witness to the double (`sui_account`) and dies in the siege if it still stands when the Register is settled. The granary cellar is a way in during the siege.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The granary, the only building in town in good repair |
| Three ways in: guarded, hidden, power or favor | No | Four open gates. It is a town that has stopped guarding itself. |
| Conflict with a character on each side | Yes | Fang against Auntie Sui, with Clerk Dou between them |
| Open fighting space, 20 × 12 | No | The square is full of stalls. Towns on the ground share this exception. |
| Safe spot | Yes | `millet_shrine` |
| Secret | Yes | The grain under the granary |
| Lead to another place | Yes | Auntie Sui names Lantern Pass. The ledger points to the Ministry of Rain. |

## Proposals

- **Rain at last.** When the sky world returns the rain, the fields could turn green here first. The grass is recoloured, so a green version of the map costs little.
- **A second vote.** After the talk outcome the town could vote on Fang, with Old Iron present.

## Open questions

- After the fight outcome, should Little Mi know who killed her horse? She says nothing about it today.
