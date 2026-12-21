# Location design documents

One document per location. A location is one named place, such as a town, a lair or a stretch of wilds. Several locations can share one map file.

The [game plan](../../Stone%20Monkey%20game%20plan.md) sets the rules for all of them. If a document and the plan disagree, the plan wins and the document needs fixing. Settled story points are in [story decisions](../story_decisions.md).

## Locations in the game

| Location | Kind | Map file | Plan checklist |
| --- | --- | --- | --- |
| [Flower Fruit Mountain](flower_fruit_mountain.md) | Home, settlement | `flower_fruit_mountain` | 4 of 7 |
| [Stone Ferry](stone_ferry_town.md) | Town | `stone_ferry` | 5 of 7 |
| [The Black Dam](black_dam.md) | Lair, boss | `stone_ferry` | 5 of 7 |
| [Western Bamboo](western_bamboo.md) | Wilds | `stone_ferry` | 4 of 7 |
| [The Red Woods](red_woods.md) | Wilds | `stone_ferry` | 4 of 7 |
| [Sunken Shrine](sunken_shrine.md) | Lair, elite | `sunken_shrine` | 2 of 7 |
| [Gao's Landing](gaos_landing.md) | Small | `stone_ferry` | Not required |
| [Hermit's Clearing](hermit_clearing.md) | Small, hidden | `hermit_clearing` | Not required |
| [Road ambushes](road_ambushes.md) | Encounters | `ambush_road`, `ambush_forest` | Not required |
| [Water Curtain Cave](water_curtain_cave.md) | Small, hidden | `water_curtain_cave` | Not required |
| [Coral Shallows](coral_shallows.md) | Wilds | `upper_sea` | 6 of 7 |
| [Pearl Village](pearl_village.md) | Town | `upper_sea` | 7 of 7 |
| [Drowned Fleet](drowned_fleet.md) | Lair, boss | `upper_sea`, `flagship_hold` | 7 of 7 |

The four sea locations hold 3 of the plan's 6 sea quests, 1 of its 2 sea bosses and all 3 of its sea enemy types. The other 3 quests and the second boss are left for the Deep Sea.

The plan asks the checklist of every *major* location. Which ones count as major is my reading, not something the plan says.

## What the checklist shows

| Requirement | Mountain | Stone Ferry | Black Dam | Bamboo | Red Woods | Shrine | Shallows | Pearl Village | Fleet |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Landmark | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes | Yes |
| Three ways in | No | No | Yes | No | No | No | Yes | Yes | Yes |
| Conflict with a character on each side | No | Yes | No | No | No | No | No | Yes | Yes |
| Open fighting space, 20 × 12 | Yes | No | Yes | Yes | No | No | Yes | Yes | Yes |
| Safe spot | Yes | Yes | Yes | No | Yes | No | Yes | Yes | Yes |
| Secret | No | Yes | Yes | Yes | Yes | No | Yes | Yes | Yes |
| Lead to another place | Yes | Yes | No | Yes | Yes | Yes | Yes | Yes | Yes |

- **Three ways in** is the most common gap on the ground. There, only the Black Dam has a guarded front, a hidden path and a way opened by a favor.
- **Fighting space** is missing in the town, the red woods and the shrine. For the town and the shrine I suggest an exception to the rule.
- **Both sides of a conflict** are present in the town, Pearl Village and the fleet. The river quarrel is spread over the town and the dam, so the dam relies on Stone Ferry for its other half.

## Next documents

Named in the plan, not built, and without a document:

| Region | Locations |
| --- | --- |
| Deep Sea | The Trench, Dragon Palace city, The Treasury |
| Outer Heaven | Southern Gate and Cloud Market, Drifting Isles, Rogue Camp, Thunder Ministry |
| Inner Heaven | Peach Garden, Celestial Court, Hall of Judgment |

The plan also has two more ground regions with two more towns, but gives them no names yet.

## How to read and write these

- **In the game** sections describe what the files contain today. **Proposals** and **Open questions** are not built and not decided.
- IDs in `code` are the permanent ones in Tiled, the data files and saves. Positions are tiles from the top left of the map.
- Start a new document from [the template](TEMPLATE.md).
- The labelled maps are made from the real map files. After changing a map, run:

```text
python3 tools/make_maps.py <Jianghu folder> <preview folder>
python3 tools/make_location_pictures.py <preview folder>
```

**Map colors:** red enemy, yellow character, white chest, pink incense burner, blue thing to read, green exit or landing, purple barrier or gap. Outlined boxes are trigger areas. Every enemy and character is shown, even those who appear only at one point in the story. Built walls are missing from these pictures but present in the game.

The pictures contain art from both packs, so they must stay out of public repositories, like `assets/`.
