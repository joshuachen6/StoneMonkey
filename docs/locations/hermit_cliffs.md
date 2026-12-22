# The Hermit's Cliffs

**Kind:** small, hidden · **Region:** ground, above Flower Fruit Mountain · **Map file:** `hermit_cliffs`, 44 × 40 · **Music:** mountain · **Status:** in the game

![Labelled map](maps/hermit_cliffs.png)

Ledges of rock climb out of the mist behind the mountain's huts, each gap wider than the last. At the top, an old hermit has been waiting for somebody to stop refusing the sky.

## Purpose

- **Teaching:** the cloud sea. The ledges are the first map with gaps: walking stops at an edge, a fall costs health and puts the player back on firm ground, and the gaps (1, 2, 2 and 3 tiles) can only be crossed with the growing staff or the Cloud-Stepping Boots.
- **Story:** the third way up in *The Arrest*. A player who refuses Captain Lei climbs here and learns the cloud somersault from the hermit, then goes straight to the Rogue Camp, unknown to the court.
- **Mood:** quiet and high, the last of the ground before Heaven.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Cliff path, `to_cliffs` on the mountain | Shown once *The Weight of the Sea* is complete | `start`, the lowest ledge |
| `to_mountain` | Open | Flower Fruit Mountain, `from_cliffs` |
| Ledge gaps, `cliff_gap_1`…`cliff_gap_4b` | Power: growing staff, or boots that stand on air | The next ledge up, or back down |
| The hermit's teaching | Story | Outer Heaven, `rogue_camp`, if the arrest is still waiting |

### People

| Who | Wants | Role |
| --- | --- | --- |
| The hermit, `cliff_hermit` | Somebody to teach before he forgets how | Gives the `cloud` power. If Lei is still waiting at the fork, offers the way up to the Rogue Camp (`sky.arrival` 3). |

### Enemies

Two cloud cranes, `cliff_crane_1` and `cliff_crane_2`. They fly over the gaps and dive hard enough to knock a careless climber off a ledge.

### Rewards

The cloud somersault. `cliff_shrine` at the summit.

### How it changes

Nothing changes here. The summit cannot be reached on foot: the map generator checks that.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The hermit's hut on the summit, above the clouds |
| Safe spot | Yes | `cliff_shrine` |
| Lead to another place | Yes | The hermit sends the player to the Rogue Camp |

## Proposals

- **Wind gusts.** a crosswind on the top ledge that pushes the player toward the edge every few seconds, so that the boots matter.

## Open questions

None yet.
