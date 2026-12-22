# The Southern Gate

**Kind:** town, entrance · **Region:** sky, Outer Heaven · **Map file:** `outer_heaven`, 96 × 80, the south · **Music:** heaven · **Status:** in the game

![Labelled map](maps/southern_gate.png)

Heaven's front door: a gate of red lacquer between two dragon pillars, a pen for prisoners beside it, and a stable whose groom remembers the first stone monkey.

## Purpose

- **Teaching:** Heaven's warrant. Guards here talk while the warrant is below 2 and fight at 2 or more; the HUD shows the warrant as three seals.
- **Story:** where the arrest ends. A prisoner wakes in the pen with the regalia confiscated, a fighter arrives already wanted, and the cloud edge is the road back down.
- **Mood:** grand, cold and slightly bored. Everything here is older than the player.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| `from_scroll`, the road of cloud | Power: the scroll place `southern_gate` needs the cloud somersault | From the scroll map |
| `cloud_edge` | Power: ride the cloud down. Lowers the warrant by 1. | The scroll map at the Southern Gate |
| `prison` and `pen_gate` | Story: prisoners start here. The barrier lifts when Jailer Gao paroles them. | The gate square |
| `stable_door` | Favor: open once Groom Ma's quest is done | The Heavenly Stables in Inner Heaven |
| North bridge | Open | The Cloud Market |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Jailer Gao, `jailer` | Prisoners who do not cause paperwork | Paroles a prisoner and gives the `trial_summons`, which opens the Inner Gate |
| Captain Lei, `captain_lei_gate` | To have never been embarrassed | Advice for a prisoner; embarrassment for a monkey who slipped past him. Absent if the player beat him. |
| Groom Ma, `groom_ma` | His horses happy again | *The Groom Who Remembers*: drive the storm spirits off the Drifting Isles. Gives a cloud, opens the stable road and testifies at the trial. |
| Gate guards, `gate_guard_1`–`3` | Order | Talk below warrant 2. Fight at 2 (the third at 3). |

### Enemies

None while the warrant is low. At warrant 2 the gate guards become `celestial_guard` enemies (group `southern_gate`).

### Rewards

`gate_shrine`. A cloud from Groom Ma.

### How it changes

The guards turn hostile as the warrant rises. The pen gate opens after parole. Captain Lei disappears once beaten.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Southern Gate between its dragon pillars |
| Three ways in | Yes | The road of cloud, the prisoner's pen, and the stable road from Inner Heaven |
| Conflict with a character on each side | Yes | Captain Lei wants the monkey judged; Groom Ma wants it remembered |
| Open fighting space, 20 × 12 | Yes | The gate square |
| Safe spot | Yes | `gate_shrine` |
| Secret | No |  |
| Lead to another place | Yes | The market to the north and the isles Ma points at |

## Proposals

- **Visiting hours.** prisoners in the pen at night, each with a different crime to read about.

## Open questions

None yet.
