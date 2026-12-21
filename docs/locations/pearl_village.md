# Pearl Village

**Kind:** town · **Region:** sea, Upper Sea · **Map file:** `upper_sea`, 128 × 128, the north-east · **Music:** sea · **Status:** in the game

![Labelled map](maps/pearl_village.png)

Turtle and fish folk who dive for pearls and are not allowed to keep them. Everyone is counting something.

## Purpose

- **Story:** the hub of the sea's first main quest, *The Pearl Tax*. The player's first look at the palace is its bill.
- **Teaching:** the court is divided. The tax comes from the palace, but not from the king.
- **Rest:** a shop and a burner between the Shallows and the Drowned Fleet.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| West gate, `tax_gate` | Guarded: two crab soldiers and a toll of 20 pearls | Coral Shallows, by `stream_east` |
| Kelp path, south-west | Hidden | Coral Shallows |
| North reef | Power: a gap crossed with the growing staff | The north-west corner of the village, behind the first house |
| Keel tunnel, south | Favor: Diver Zhu shows it, or the Old Clam sells it | Inside the Drowned Fleet |

The gate guards ask for the toll before they fight. After the tax is settled, the gate stands open.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Auntie Gui, `auntie_gui` | To pay, and be left alone | Turtle elder. Gives the quest, and has paid worse taxes than this one. |
| Collector Xie, `collector_xie` | The full amount, by the next tide | Crab officer. Polite, exact, and frightened of whoever sent him. |
| Diver Zhu, `diver_zhu` | To stop paying | Gui's granddaughter. Knows the keel tunnel, and saw the last tax boat sink. |
| Ke, `merchant_ke` | Customers who are not collectors | Shop |

### The Pearl Tax

The currents have ruined the harvest, the last tax boat sank in the Drowned Fleet, and Collector Xie wants it all paid again. The boat's ledger shows that the general's office doubled the tax without telling the Dragon King.

| Outcome | How it is reached | Now | In the Deep Sea |
| --- | --- | --- | --- |
| Fight | Defeat Xie and his guards in the drying yard | `dragon` −15. The village keeps its pearls. | The palace outer gate starts out barred and guarded against the player |
| Talk | Show Xie the ledger from the flagship's hold | `dragon` +10. Xie carries the ledger home. | The king knows, the general knows who told him, and Xie is a contact at court |
| Trick | Fill `tax_chest` with the clam's false pearls | No change. Xie leaves satisfied. | He is blamed when they dissolve, and waits angrily in the Night Market |

The result is stored in `sea.tax.outcome` as 1, 2 or 3, like the river's.

**Showing Xie the ledger** also needs any one of these. Without one, the player can take the ledger back and return, or tell him to burn it. Burning ends the talk outcome, and the other two stay open.

| Way | Where it comes from |
| --- | --- |
| Spirit 4 | Level points |
| `dragon` 0 or higher | Not having used the Dragon King's seal, or having made up for it |
| Zhu's word that the boat sank | Bringing back the knife she left in the wreck of the tax boat, `tax_boat` in the Drowned Fleet. The errand is an addition made while building. |

### Enemies

`tax_guards` (two crab soldiers) hold the west gate, and two more stand with Xie. None attack unless the toll is refused or the fight outcome is chosen. The village is otherwise safe.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `auntie_gui` | 400 essence, and a pearl necklace that restores a little spirit with each defeated enemy | Any outcome |
| `kelp_chest` | 50 pearls, 1 peach | Behind the last house, in the south-east corner |

**Ke's stock, starting values:** peach 14, coral cloak 110, reef staff 160, turtle-shell armor 210, and upgrades for weapons and armor up to level 3, the same limit as on the ground. None of the six factions stands for this village, so prices are fixed, with 10% off once the tax is settled.

### How it changes

| Outcome | What people say and do |
| --- | --- |
| Any | The toll ends, and pearls appear in windows instead of crates |
| Fight | Gui thanks the player and starts packing, just in case |
| Talk | Zhu is told that patience worked, and is furious |
| Trick | The whole village is unnaturally cheerful and asks the player to go away soon |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The shell house, a nautilus three stories high |
| Three ways in: guarded, hidden, power or favor | Yes | Toll gate, kelp path, north reef |
| Conflict with a character on each side | Yes | Collector Xie against Diver Zhu, with Auntie Gui between them |
| Open fighting space, 20 × 12 | Yes | The drying yard, 22 × 13 from (94, 28) |
| Safe spot | Yes | `pearl_shrine` |
| Secret | Yes | `kelp_chest` and the keel tunnel |
| Lead to another place | Yes | The ledger leads to the Drowned Fleet, Xie to Dragon Palace city |

## Proposals

- **Bixi's family.** Bixi shares a name with a dragon's turtle son, and is nervous about the palace. A cousin here could ask how he is doing, and why he left.
- **Diving for pearls.** A short timed errand for Zhu, using two currents. It would be the only task in the village that is simply pleasant.

## Open questions

- Should the village count toward `dragon` reputation at all? Helping it can anger the palace, and pleasing the palace can hurt it.
- Can the player pay the tax for the village? A price of about 500 pearls would be a fourth answer, honest and expensive. It is not in the game.
