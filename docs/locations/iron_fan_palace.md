# The Palace of the Iron Fan

**Kind:** lair, boss · **Region:** ground, the Burning West · **Map files:** `burning_west` (the north), `iron_fan_palace`, 40 × 24 · **Music:** palace · **Status:** in the game

![Labelled map](maps/iron_fan_palace.png) ![The hall](maps/iron_fan_hall.png)

The court of the clans, split down the middle. The Bull Demon King holds the west half of the hall and wants war on Heaven; the Iron Fan Widow, back from hunting the monkey in the sky, holds the east half and wants the west kept out of it. *The Sworn Brother* is decided here.

## Purpose

- **Story:** the Burning West's main quest. Whom the player backs decides who marches at the finale.
- **Testing:** the region's boss, whichever one the player ends up fighting.

## In the game

### Ways in and out

`to_palace` from the forecourt; `to_west` back out. The hall has boss seals.

### People

| Who | Wants | Role |
| --- | --- | --- |
| The Bull Demon King, `bull_demon_king` | War on Heaven, now | Listens below infamy 20. Backing him (`reck.west` = 1) means fighting the Widow; Heaven and the sea then count the player as an enemy, and the clans fight beside the mountain. He gives the Mixed-Iron Cudgel. |
| The Iron Fan Widow, `iron_fan_widow` | The west out of the war | Listens below 20, or below 60 after the Furnace's war orders prove the player is not the Bull's creature. Backing her (`reck.west` = 2) means fighting the Bull, who goes over to the Macaque. She gives the Plantain Fan. Settling the west either way gives one `furnace_ore`, the main path's only one. |
| A clan hunter, `clan_hunter` | To stop dreaming of six toes | Gives the `hunters_report`: two sets of tracks, one with six toes |
| Palace guards | Order | Colour |

At infamy 60 or more neither will talk: the player storms the hall and picks whom to fight. At any infamy below 60 the player can refuse both (`reck.west` = 3): the west burns.

### Enemies

| Who | Notes |
| --- | --- |
| The Bull Demon King (`bull_duel`) | Boss, 1200 health, two phases: a two-blow staff, a long charge, a stomp called on the player, a fan of embers; then a ring quake and fire breath |
| The Iron Fan Widow (`fan_duel`) | Boss, 1000 health: gusts that throw sideways, a double cut, a cyclone called on the player; then ember fans and a three-strike storm |
| The Six-Eared Macaque's shade (`macaque_first`) | Waits on the palace steps once the west is decided. A mirror: it copies the player's habits. Beating it ends the Burning West and starts the Burning Night. |

**Weakness (Task 7 of the work plan).** If Wagoner Ruo is safe (*The Burned Caravan*), she has told the player what the caravan saw, and the Iron Fan Princess cannot raise her storm. The Bull Demon King cannot scatter his embers once *The Furnace* is finished: the smiths told the player how he banks them.

### How it changes

The beaten leader leaves the hall. The shade appears on the steps exactly once.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The hall split by screens |
| Three ways in | Yes | To the leaders: low infamy, proof of loyalty, or force |
| Conflict with a character on each side | Yes | The Bull and the Widow |
| Open fighting space, 20 × 12 | Yes | Each half of the hall |
| Safe spot | No | The fork's shrine |
| Secret | Yes | The six toes in the hunters' report |
| Lead to another place | Yes | The Furnace, the mountain |
