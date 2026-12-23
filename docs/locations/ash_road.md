# The Ash Road and the Lava Fields

**Kind:** wilds · **Region:** ground, the Burning West · **Map file:** `burning_west` (the south and south-east), 112 × 96 · **Music:** travel · **Status:** in the game

![Labelled map](maps/ash_road.png)

The way into the Burning West: a dirt road through burned grass and basalt, crossed three times by lava that comes and goes on its own rhythm. At its foot lies Wagoner Ruo's burned salt caravan, and the cinder hounds that pick at it.

## Purpose

- **Teaching:** timing. Each flow glows before it runs, is a wall while it runs, and burns and throws out whoever is caught in it (a fifth of their health). The three flows on the road keep different rhythms, so crossing is reading three clocks at once.
- **Story:** the first witness to the double. Ruo saw the monkey king burn his wagons on a night the player was somewhere else.
- **Mood:** heat, ash and a long view north to the palace.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| `to_scroll`, the south edge | Open, once the list has come; before that `west_closed`, a line of lava across the whole map, turns the player back | The scroll map |
| The road north | Open, across `flow_1`…`flow_3` | The fork, the market, the palace, the Furnace |
| The lava fields | Across `field_1` and `field_2`, long north–south flows | `lava_chest` |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Wagoner Ruo, `wagoner_ruo` | His salt back, or at least the truth | A witness to the double. Gives `ruo_account`. Can be sent to Flower Fruit Mountain, where he lives (`ruo_home`) and later testifies. If he is still on the road at the Burning West's end, he dies. |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `ash_hounds` | Three cinder hounds | Fast biters with a pouncing lunge. Clearing them earns Banana Leaf Market's sponsorship (*The Burned Caravan*). |
| Loose | Clan warriors, fire imps, cinder hounds | Fire imps throw embers from range and burst at the player's feet |

### Rewards

`ruo_account`; one `furnace_ore` for clearing the `ash_hounds`; the market's sponsorship; `lava_chest` (fire fruit, 120 pearls); `ash_shrine` at the fork.

### How it changes

The road is closed until Bailiff Hei reads the list. Ruo leaves for the mountain if asked; if not, he dies at the Burning West's end.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The burned caravan; the lava across the road |
| Three ways in | No | One road; the fields are a detour |
| Conflict with a character on each side | No | |
| Open fighting space, 20 × 12 | Yes | The fork |
| Safe spot | Yes | `ash_shrine` |
| Secret | Yes | The chest in the lava fields |
| Lead to another place | Yes | Ruo points to the market and the mountain |

## Open questions

- Should a flow ever catch an enemy that chases the player into it? It does now (non-bosses lose 30%), which rewards luring.
