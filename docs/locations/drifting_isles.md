# The Drifting Isles

**Kind:** wilds · **Region:** sky, Outer Heaven · **Map file:** `outer_heaven`, 96 × 80, the south-east · **Music:** heaven · **Status:** in the game

![Labelled map](maps/drifting_isles.png)

Islands of rock loose in the cloud sea, joined by a chain bridge and two drifting clouds, with storm spirits roosting on the far ones and three smaller isles that nobody can walk to.

## Purpose

- **Teaching:** every way of crossing the cloud sea at once: a bridge, two clouds on different rhythms, and gaps of two tiles for the staff or the boots.
- **Story:** Groom Ma's storm spirits (`isle_spirits`) and Old Star Ling's lost chart.
- **Mood:** open sky and wind.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Chain bridge from the market | Open | The first isle |
| `isle_cloud_1`, `isle_cloud_2` | Drifting clouds | The second and third isles |
| `hidden_vault_1`…`3b` | Power: growing staff or boots | The hidden isles |

**Cloud rules (task 13 of the work plan).** Every drifting cloud is at least 3 × 3 tiles, and the player walks on it like ground; walking still stops at its edge. The feet stand on a cloud while a third of their width overlaps it. Anyone may stand on air for 8 ticks before falling; the Cloud-Stepping Boots raise this to 24. A cloud shimmers for the last 45 ticks of its pause, and while the player is within 6 tiles a faint outline marks the other end of its path. A fall costs 5% of maximum health while no enemy is awake and 15% during a fight. A bot that boards a cloud beside the ledge and steps off beside the next crosses all three routes 20 times in 20, without the boots (`tests/test_clouds.cpp`).

### People

Nobody lives here.

### Enemies

| Who | Notes |
| --- | --- |
| Storm spirits, `isle_spirit_1`–`3` | Group `isle_spirits`, Groom Ma's quest |
| Cloud cranes, `isle_beast_1`–`3` | Fly over the gaps; their dive knocks the player back, sometimes off the edge |

### Rewards

| Where | What |
| --- | --- |
| `isle_chest_1` | Old Star Ling's `star_chart`, 40 pearls |
| `isle_chest_2` | `storm_ward`, 60 pearls |
| `isle_chest_3` | `star_silver` (the sky's upgrade material, for +4 and +5 at the Cloud Market), 90 pearls |

### How it changes

The spirits do not come back once cleared.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The flying boat moored on the first isle |
| Three ways in | Yes | Bridge, clouds and vaults |
| Open fighting space, 20 × 12 | Yes | The second isle |
| Secret | Yes | Three hidden isles |
| Lead to another place | Yes | The chart leads back to the court |

## Proposals

- **A cloud that drifts away.** a cloud that does not come back, for a timed crossing.

## Open questions

None yet.
