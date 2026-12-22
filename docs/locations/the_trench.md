# The Trench

**Kind:** wilds · **Region:** sea, Deep Sea · **Map file:** `deep_sea`, 128 × 128, the west · **Music:** deep_sea · **Status:** in the game

![Labelled map](maps/the_trench.png)

A cold canyon cut into the seabed, lit only by pale ruins and green thermal vents. The currents here do not carry; they throw.

## Purpose

- **Teaching:** currents under pressure. Two violent streams close the way to the palace and the abyssal sluice until their ancient iron pillars are turned.
- **Story:** shows what the palace's neglect did to the deep wilds, and gives the player the two deep pillars that wake the Heart Pillar in Dragon Palace city.
- **Mood:** the darkest open region so far, between the ghostly fleet above and the lantern-lit palace to the east.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Abyssal steps, `to_upper_sea` | Open | The Drowned Fleet, south of `pillar_fleet` |
| Palace causeway, east | The north stream, then `palace_gate`. The road patrol there is friendly unless the Dragon King is angry. | Dragon Palace city, outer gate |
| Kelp fissure, south-east | Hidden | The back of the Night Market in Dragon Palace city |
| North canal vault, `north_canal_out` | Power: growing staff across the fissure | North-west wall of Dragon Palace city |
| Abyssal sluice, `to_treasury_sluice` | Power or favor: cut into the eastern cliff, blocked until `pillar_trench_south` is turned, or opened from the east after Private Bao's favor | The Treasury, west corridor |

### Currents

| Stream | Before | After its pillar is turned | After the sea is steadied |
| --- | --- | --- | --- |
| `stream_trench_north` | West, 3 | East, 2 | Still |
| `stream_trench_south` | North, 3 | South, 2 | Still |
| `stream_ruin_drift` | South, 1.5 | No pillar. Runs across the western ruin edge. | Still |

Both `pillar_trench_north` and `pillar_trench_south` turn when the growing staff is set in them. Turning both wakes the Heart Pillar in the Royal Court and advances *The Weight of the Sea*.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Hermit Gu, `trench_hermit` | The sea left wild, without palace pillars or kings | Lives beside the sunken archway. Explains the deep pillars, warns against General Yin, and trades lore about Wukong's theft. |
| Scout-Captain Lin, `trench_captain` | The outer ruins cleared and the pillars brought back under court rule | Palace surveyor camped near the eastern ridge. Gives the palace favor for *The Vault of Arms*: clear the raiders at the sunken ruins (`trench_ruins`). Lin talks even to a player the Dragon King wants dead, so this is a way back into favor. |
| Scavenger Peng, `trench_scavenger` | Salvage from the fallen wrecks | Camped by the north-east wreck. Points out the three hidden chests across the Trench. |
| Lost Crab Sentry, `lost_sentry` | To get back to the barracks | Swept off the southern patrol by the violent current. Warns that raiders have taken the sluice basin. |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `trench_entry` | Two reef eels and a reef raider | Wait below the abyssal steps |
| `nw_ruins` | Two drowned sailors and a reef eel | Ambush around the sunken north-west shrine pavilion |
| `trench_ruins` | Three drowned sailors, a reef raider and a raider chief | Hold the Ruin Basin. Clearing them once completes Scout-Captain Lin's favor for the Dragon Palace (`sea.palace.favor`). |
| `trench_eels` | Three reef eels | Block the narrow south-east escape tunnel Private Bao wants to use in *Out of Shell*. |
| `causeway_patrol` | Two crab soldiers and a palace halberdier | The royal road patrol before the palace gate. They talk; they fight only if `dragon` ≤ −50. |
| `sluice_raiders` | A reef raider, a harpooner and a raider chief | Drove the royal patrol from the south basin and live on the approach to the Abyssal Sluice |
| Loose | `trench_sailor_1`, `trench_sailor_2`, `trench_eel_1`, `trench_eel_2` | Patrol the basalt ruins, sunken sword and wrecks |

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `trench_chest` | 2 peaches, 55 pearls | Behind the sunken archway |
| `vent_chest` | 2 peaches, 45 pearls | Behind the north-east thermal vents and shipwreck |
| `trench_secret_chest` | Cold iron, abyssal lantern charm (+20 spirit, +30% current resist), 45 pearls | Across the western fissure with the growing staff (`chasm_out`) |
| `sluice_chest` | Cold iron, 35 pearls | Behind the sunken warship in the south basin |
| `sunken_sword` | Cold iron shard | Pry loose from the colossal sunken blade (`strength` ≥ 4) |
| `trench_captain` | Palace favor (`sea.palace.favor`), `dragon` +15, 250 essence | Clear `trench_ruins` |

### How it changes

| When | What is different |
| --- | --- |
| `pillar_trench_north` or `pillar_trench_south` turned | Its violent stream reverses to carry the player onward |
| `trench_ruins` cleared | The basin stays clear and Lin reports to court |
| `trench_eels` cleared | Private Bao can slip through the fissure if helped |
| Sea steadied (`sea.steadied`) | All Trench currents fall still; Hermit Gu comments on the chosen ruler |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Sunken Archway beside the glowing abyssal vents |
| Three ways in: guarded, hidden, power or favor | Yes | Causeway, kelp fissure, north staff vault and south sluice |
| Conflict with a character on each side | Yes | Hermit Gu wants the deep left wild; Scout-Captain Lin wants it bound back to the court |
| Open fighting space, 20 × 12 | Yes | The Ruin Basin, 24 × 14 from (18, 42) |
| Safe spot | Yes | `trench_shrine`, below the abyssal steps |
| Secret | Yes | `trench_secret_chest` across the fissure and the abyssal sluice to The Treasury |
| Lead to another place | Yes | Palace lantern glow to the east, the sluice to The Treasury, and Hermit Gu naming the Dragon King |

## Proposals

- **Thermal vent bursts.** Periodic bubbles from the vents that nudge characters sideways without dealing damage.
- **Ruined bell.** A sunken temple bell in the basin that rings when struck with the growing staff and pulls nearby eels out of the sand.

## Open questions

- Should Hermit Gu's fourth view (leaving the sea wild) ever become a fourth ending to the sea chapter? The game plan fixes three rulers (King, heir, general), so he remains a critic rather than a claimant.
