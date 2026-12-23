# The Rogue Camp

**Kind:** settlement, hidden · **Region:** sky, Outer Heaven · **Map file:** `outer_heaven`, 96 × 80, the west · **Music:** heaven · **Status:** in the game

![Labelled map](maps/rogue_camp.png)

Huts on a cloud-island west of the market, where Heaven keeps the people it has lost the paperwork for.

## Purpose

- **Teaching:** the drifting cloud: step on when it touches one edge, off when it touches the other.
- **Story:** Heaven's outcasts, and the rebel road. A monkey who slipped the arrest arrives here first. With the herding orders, Elder Xu's camp joins the player against the Thunder Ministry.
- **Mood:** smoky, cheerful and broke.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| `rogue_cloud` | A drifting cloud, every few seconds | The Cloud Market |
| `rogue_camp` entry | Story: the hermit's way up | From the Hermit's Cliffs |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Elder Xu, `elder_xu` | Proof that the rain is being held back | Sets `sky.rogues.allied` when shown the `herding_orders` |
| The lookout | Fewer people falling | Teaches the cloud |
| The cook | Something that is not steam | Leaves if Heaven's guards are led to the camp |

### Enemies

None. If the player betrays the camp to Heaven, `camp_raider` stands where the elder was.

### Rewards

`rogue_shrine`. The rebel ending.

Bringing Elder Xu the herding orders gives 200 essence. It also takes the Thunder General's lightning pillars away (the rogues cut the storm chains), and one of Xu's rogues fights beside the player in the Thunder Hall: 200 health, a 14-damage blow every 100 ticks (Task 7 of the work plan).

### How it changes

Heaven's demand *the rebels* (from *Patrons and Their Price*): lead the guards here and the camp is raided and the alliance ends; lead them to an old camp and Heaven adds two points of debt at the next chapter's end.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The camp's huts and banner |
| Safe spot | Yes | `rogue_shrine` |
| Lead to another place | Yes | Xu names the Thunder Ministry archive |

## Proposals

- **Rogue fighters in the Granary fight.** the camp joining the battle in the Thunder Hall, not only in words.

## Open questions

None yet.
