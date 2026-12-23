# The Treasury

**Kind:** lair, boss · **Region:** sea, Deep Sea · **Map file:** `treasury`, 40 × 24 interior · **Music:** deep_sea, then boss · **Status:** in the game

![Labelled map](maps/the_treasury.png)

A bronze-and-jade vault beneath the palace, built to hold weapons heavy enough to measure seas. Every rack is watched by something that has never slept.

## Purpose

- **Testing:** the Vault Warden, the second of the sea's two bosses. Combines sweeping palm crushes, shock-fissures, hollow seismic rings, retargeting falling weapons, radial jade shards, and four-way tide crosses with reversing vault currents in phase two.
- **Reward:** holds the Dragon Palace's three legendary weapons, each reachable by **Trust**, **Trial** or **Theft** as laid out in the game plan.
- **Lead:** holds an ancient celestial chart pointing to Heaven's Southern Gate and the Cloud Market.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Grand Vault Doors, `to_palace` | Guarded front (north) | Dragon Palace city, Grand Vault Stairs |
| Abyssal sluice, `to_sluice` | Power or favor (west) | The Trench, eastern cliff of the south basin |
| Smuggler's drain, `to_drain` | Hidden (east) | Dragon Palace city, western Night Market cliff |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Keeper Shi, `treasury_keeper` | The rules kept: only the King's writ or a formal Trial may touch the racks | Stands near the north entrance. Explains the three legendary weapons and grants the **Royal Vault Writ** (`vault_writ`) when the player has `dragon` ≥ 40 and `sea.palace.favor` (Trust). |
| Smuggler Miao, `smuggler_miao` | The palace humbled and the racks looted | Hides beside the east drain. Explains how to pry open a weapon pedestal right away (Theft), and warns that the court will never forgive it. |
| The Vault Warden, `warden_npc` | To test whoever claims a royal weapon | Ancient jade-and-bronze guardian standing before the dais. Accepts the Royal Vault Writ cleanly, or begins the formal Trial boss fight. |

### The Vault of Arms

Three legendary weapons rest on the south dais:
- **Tide-Splitter Halberd** (`tide_halberd`, ×1.85 damage, stamina recovery)
- **Jade Dragon Staff** (`jade_dragon_staff`, ×1.72 damage, spirit)
- **Abyssal Iron Cudgel** (`abyssal_cudgel`, ×1.78 damage, defense and health)

Each can be gained by any of the three methods in section 10 of the game plan:

| Method | `sea.treasury.method` | Requirement | Result |
| --- | --- | --- | --- |
| Trust | 1 | `dragon` ≥ 40 and `sea.palace.favor` (clear `trench_ruins` for Scout-Captain Lin) | Keeper Shi issues `vault_writ`. The Warden bows aside; claim a weapon honorably with no fight. |
| Trial | 2 | Challenge `warden_npc` and defeat `vault_warden` in the central vault | `dragon` +10, 900 essence, 120 pearls, `cold_iron`. The racks unlock honorably. |
| Theft | 3 | None — pry any rack open at any time | Gain the weapon immediately, at a cost of `dragon` −60 (which usually turns the palace hostile and closes the Palace Forge), and the alarm: guards attack at once, and reinforcements follow. |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `vault_front` | Two palace halberdiers | Guard the north vault approach if `dragon` ≤ −50 (otherwise stand aside as non-hostile sentries) |
| `vault_side` | Two crab soldiers | Guard the west and east hoard corridors if `dragon` ≤ −50 |
| `vault_alarm` | A palace guard, a vault guard and two crab soldiers | Attack on the first theft |
| `vault_reinforcements` | A palace guard and two crab soldiers | Come down the front stairs once the first wave is beaten |
| `vault_alarm_halberd`, `_staff`, `_cudgel` | A palace guard and a crab soldier each | Attack when that weapon is the second or third one stolen |
| Loose | `vault_eel` | Reef eel lurking in the flooded north-east vault corner |
| `vault_warden` | The Vault Warden (`vault_warden`) + two Palace Vault Guards (`vault_guard`) | 620 health boss with six attacks across two phases, flanked by two Palace Vault Guards who fight alongside it during the Trial of Arms. The three exits stay shut until the fight is settled (`boss_seals` on the map). Phase two begins at half health and wakes opposing currents along the north and south vault aisles. |

**The Vault Warden's attacks, starting values in ticks:**

| Attack | Windup | Active | Recovery | Damage | What it asks |
| --- | --- | --- | --- | --- | --- |
| Stone palm crush | 27 | 6 | 29 | 48 | Wide 210° sideways sweep; dodge through or step back. Combo: a second palm or the fissure follows 8 ticks into the recovery; the safe window comes after it |
| Fissure cleave | 28 | 8 | 33 | 27 | Sidestep the long marked shock-fissure. Combo: the falling armory follows 8 ticks into the recovery; the safe window comes after it |
| Seismic ring | 46 | 10 | 45 | 60 | Hollow shockwave ring (`inner_reach` 42, `reach` 115); step **inward** inside the ring to stay safe and punish |
| Falling armory | 40 | 6, twice (gap 34) | 54 | 14 each | Keep moving across two retargeting spectral weapon drops |
| Jade shrapnel nova, phase two | 44 | 4 | 38 | 42 | Weave between or dodge through 8 radial jade shards |
| Cruciform tide, phase two | 52 | 10 | 51 | 57 | Stand in one of the four diagonal quadrants between the beams as both vault currents reverse |

**Weakness (Task 7 of the work plan).** Knowing the sluice from the crab deserter floods the vault floor: the Vault Warden fights without his falling arms, and his blows land at 70% of their strength.

**Falling coins (task 9).** In phase two the hoard spills from the ceiling: four strips in line with the hall's dragon pillars (`coin_fall_1` to `_4`) glint for 90 ticks, then heap with coins for 100 ticks, on a 360-tick cycle staggered so about one is down at a time. The heap blocks the floor, and whoever stands there when it falls loses a fifth of their health and is thrown clear. The strips stop the player circling freely between the two currents.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `rack_halberd`, `rack_staff`, `rack_cudgel` | Legendary weapons | Trust, Trial or Theft |
| Defeating `vault_warden` | 900 essence, 120 pearls, `cold_iron` | Trial |
| Finishing *The Dragon Armory* | 400 essence | Any way that ends the quest |
| `vault_secret_chest` | `cold_iron`, abyssal pearl charm (+15% damage, +15 spirit), 75 pearls | North-west alcove across a staff vault (`vault_gap_out`) |
| `vault_gold_chest` | 90 pearls, 2 peaches | South-east treasure hoard near Smuggler Miao |
| `vault_iron_chest` | `cold_iron`, 35 pearls | South-west vault niche near `treasury_shrine` |
| `pillar_socket` | Nothing to carry | The cracked bronze ring where Sun Wukong pulled out the Great Iron Pillar |
| `sky_chart` | Nothing to carry | Names the Southern Gate, the Cloud Market, and the withheld rain of Outer Heaven |

### How it changes

| When | What is different |
| --- | --- |
| Weapon taken from a rack | That pedestal turns empty |
| `vault_writ` shown or Trial won | The Warden steps aside and Keeper Shi congratulates the player |
| Theft committed | `dragon` drops by 60, Keeper Shi cries alarm, the Warden's two flank guards leave their posts and `vault_alarm` attacks. The palace turns hostile if `dragon` ≤ −50 |
| Both alarm waves beaten, or the player leaves | The alarm ends (`sea.treasury.alarm` = 2). The exits stay open throughout, so running is an answer |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The three glowing weapon pedestals beneath the Vault Warden |
| Three ways in: guarded, hidden, power or favor | Yes | Grand Vault Doors, Smuggler's drain, Abyssal sluice |
| Conflict with a character on each side | Yes | Keeper Shi (duty and law) against Smuggler Miao (theft) |
| Open fighting space, 20 × 12 | Yes | The Central Vault, 22 × 13 from (9, 6) |
| Safe spot | Yes | `treasury_shrine`, in the west sluice alcove |
| Secret | Yes | `vault_secret_chest` behind the north-west staff vault |
| Lead to another place | Yes | `sky_chart`, pointing to Outer Heaven and the withheld rain |

## Proposals

- **One weapon at a time, or all three?** Today, Trust or Trial opens all three racks as a full reward for mastering the sea chapter, while Theft lets a bold thief grab one and run (or risk another). A tighter rule could limit Trust to one chosen weapon while Trial unlocks the full armory.
- **A chase outside.** The alarm ends at the exits. A patrol could also wait outside the Smuggler's Drain in the Night Market.

## Open questions

- Should the Vault Warden react if the player comes back wearing a stolen weapon? Currently it still offers the Trial to clear your name with the racks.
