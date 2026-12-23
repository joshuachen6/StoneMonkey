# The Cloud Market and the Inner Gate

**Kind:** town · **Region:** sky, Outer Heaven · **Map file:** `outer_heaven`, 96 × 80, the middle and north · **Music:** heaven · **Status:** in the game

![Labelled map](maps/cloud_market.png)

Stalls on clouds, a spring with lotuses, and a ledger for every favor Heaven has ever done. At the north end the Inner Gate decides who is important enough to go on.

## Purpose

- **Teaching:** Heaven's price. Everything here costs pearls or a favor, and the favors are written down.
- **Story:** the patrons' hub. Treasurer Qian keeps Heaven's ledger of debt; the scribe of passes sells a way into Inner Heaven; a petitioner from below shows what the drought costs.
- **Mood:** a busy, polite market where nobody quite looks at the monkey.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| South bridge | Open | The Southern Gate |
| `to_inner` through the Inner Gate | Guarded: `inner_gate_bar` lifts for a `trial_summons`, a `celestial_pass`, a dragon envoy (wearing the Phoenix-Feather Cap given in trust, `envoy_seen`) or after forcing the gate (`inner_gate` cleared) | Inner Heaven, the court steps |
| `wall_vault` over the Peach Garden wall | Power: growing staff. A trespass (minor crime). | Inner Heaven, the Peach Garden |
| East bridge | Open | The Thunder Ministry |
| `rogue_cloud`, west | A drifting cloud | The Rogue Camp |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Cloud merchant | Customers who can pay Heavenly prices | Shop `cloud_market`: peaches, Peaches of Immortality, Storm Ward, Star-Iron Staff, Cloud-Silk Robe. Upgrades up to +5; +4 and +5 take `star_silver`, the sky's upgrade material (one from `isle_chest_3` on the Drifting Isles; one each from *Groom Remembers*, *The Retired Star* and *The Misfiled Village*). |
| Treasurer Qian, `treasurer_qian` | A balanced ledger | Explains Heaven's debt. Takes 300 pearls per point; paying the last point lifts suspended blessings. |
| Scribe of passes | 400 pearls and no questions | Sells the `celestial_pass`, but not to anybody with a warrant |
| Ministry scribe | A better house for his mother | Sells the `archive_key` for 150 pearls |
| Crane-keeper Yu | Her cranes left alone | Points to the three hidden isles |
| A petitioner from below | Rain at home | Shows the drought's cost; goes home when it rains |
| Inner Gate guards | A summons, a pass or an envoy | Talk, or fight if the player forces the gate (a major crime; the warrant goes to at least 2) |

### Enemies

Market and gate guards at warrant 2 or more.

### Rewards

`market_shrine`. Shops.

### How it changes

The petitioner leaves when the rain returns. The gate stays open once forced.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Moon Gate between golden banners |
| Three ways in | Yes | To Inner Heaven: the guarded gate, the wall vault, and Groom Ma's stable road |
| Conflict with a character on each side | Yes | Treasurer Qian keeps Heaven's ledger; the petitioner is what the ledger costs |
| Open fighting space, 20 × 12 | Yes | The market square |
| Safe spot | Yes | `market_shrine` |
| Secret | Yes | The wall vault into the Peach Garden |
| Lead to another place | Yes | The Ministry to the east, the camp to the west, the court to the north |

## Proposals

- **Rising prices.** the merchant's prices could rise with the player's infamy, as *Patrons and Their Price* suggests.

## Open questions

None yet.
