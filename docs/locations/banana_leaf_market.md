# Banana Leaf Market

**Kind:** town · **Region:** ground, the Burning West · **Map file:** `burning_west` (the west), 112 × 96 · **Music:** travel · **Status:** in the game

![Labelled map](maps/banana_leaf_market.png)

The clans' trading ground: awnings under banana trees, fire fruit and fire-rat cloaks, and Grandfather Jiao, who decides who may trade. It is also where the player can prove that the burnings were not theirs.

## Purpose

- **Story:** reputation made concrete. The market trades only under a sponsor, and Grandfather Jiao is the one person in the west who will weigh evidence. Clearing the player's name lowers infamy by 20.
- **Testing:** gathering proof across two regions while witnesses are still alive.

## In the game

### Ways in and out

The market road from the fork.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Grandfather Jiao, `grandfather_jiao` | Roads kept, and the truth | Sponsors anyone with infamy under 20 on sight, or after the `ash_hounds` are cleared. Opens the `banana_market` shop. Weighs evidence: the hunters' report, plus Ruo's or Auntie Sui's account, with that witness alive. If the west burns he moves to the mountain (`jiao_home`) and still hears the proof there. |
| Market traders | Sales | Colour |

### Enemies

None in the market.

### Rewards

The `banana_market` shop: peaches (twice the price once every refugee was taken in), fire fruit, the Ash-Walker's Cloak. Upgrades up to +4; +4 takes `furnace_ore`. `market_chest`.

### How it changes

Backing neither leader (`reck.west` = 3) burns the market: the awnings become ruins, the banana trees charred trunks, the stalls wreckage among the bones, and the traders are gone.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The banana trees |
| Three ways in | No | |
| Conflict with a character on each side | Yes | Jiao's trust against the rumours the Macaque spread |
| Open fighting space, 20 × 12 | Yes | |
| Safe spot | No | The fork's shrine is close |
| Secret | No | |
| Lead to another place | Yes | Jiao sends the player for proof in both regions |
