# The Celestial Court

**Kind:** town, court · **Region:** sky, Inner Heaven · **Map file:** `inner_heaven`, 80 × 64, the middle · **Music:** heaven · **Status:** in the game

![Labelled map](maps/celestial_court.png)

The Hall of Heaven on its golden isle, with crane statues, dragon pillars, and officials who speak in long, cold, perfectly balanced sentences.

## Purpose

- **Teaching:** patrons. The Hall of Blessings sells Heaven's favor by the piece, and every piece is a point of debt.
- **Story:** Taibai Jinxing's bargain (a title and rain, for four favors), the Dragon King's envoy and the Summons, and Old Star Ling's testimony.
- **Mood:** beautiful and bloodless. The court is the Dragon Palace's literary voice made colder.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Long bridge from the steps | Guarded: `steps_guard_1`, `_2` | `from_outer`, the court steps and the Inner Gate |
| West bridge | Open | The Peach Garden |
| East bridge | Open | The Isle of Judgment |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Taibai Jinxing, `taibai` | Peace, which is expensive | Offers the title `celestial_title` and rain: `heaven.debt` +4, the bargain ending of the rain |
| Attendant of Blessings | Grateful customers | Shop `blessings`: three blessings, each a point of Heaven's debt and five of infamy. They stop working while Heaven's blessings are suspended. |
| Envoy Min of the West Sea, `envoy_min` | The stolen regalia back | Takes back stolen pieces (each pleases the palace). When both debts are 4 or more, brings the Summons: defend the Dragon King, testify against him, or refuse. |
| Old Star Ling, `retired_star` | His chart | *The Retired Star*: bring the `star_chart` from the hidden isle and he testifies, and gives one `star_silver` |
| Court guards and a golden guard | Bows | Fight at warrant 2; the golden guard (`heaven_elite`) at 3 |

### Enemies

Only the guards, as the warrant rises. A monkey seen wearing stolen regalia on the steps, in the garden or in the stables raises the warrant.

### Rewards

`court_shrine`. Blessings. The title.

### How it changes

Taibai is disgraced in the Expose ending and leaves the hall.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Hall of Heaven |
| Three ways in | Yes | The steps, the Peach Garden and the stables |
| Conflict with a character on each side | Yes | Taibai wants the monkey bought; Old Star Ling wants the truth told |
| Open fighting space, 20 × 12 | Yes | The court square |
| Safe spot | Yes | `court_shrine` |
| Secret | No |  |
| Lead to another place | Yes | The Hall of Judgment and the Ministry of Rain |

## Proposals

- **The Jade Emperor.** an audience in the hall for the finale.

## Open questions

None yet.
