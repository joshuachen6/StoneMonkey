# Drowned Fleet

**Kind:** lair, boss · **Region:** sea, Upper Sea · **Map files:** `upper_sea`, 128 × 128, the south, and `flagship_hold`, 24 × 16 interior · **Music:** sea, then boss · **Status:** in the game

![Labelled map](maps/drowned_fleet.png)

Warships on the seabed, still in formation. Their crews never got the order to stop.

The story says forty ships. The map shows all forty — the colossal dragon-prowed flagship at the center and 39 imperial war-junk wrecks (upright cruisers, heeled patrol junks, cutters, snapped prows, stern castles, capsized keels, and silted outer hulks) arrayed in battle formation across the seabed.

## Purpose

- **Story:** what Wukong's theft cost. The fleet sank the day he took the staff, in the first wave of the unsteady sea.
- **Testing:** the Ghost Admiral, the first of the sea's two bosses. He asks the player to fight on ground that moves.
- **Progress:** he guards `pillar_fleet`, the only way to calm the stream that closes the Deep Sea.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Hull gate, north | Guarded front: three of the crew | The sand road from Coral Shallows |
| Keel tunnel, north-east | Hidden, or shown as a favor | Pearl Village |
| `stream_south`, north-west | Power: `pillar_west` in the Shallows | Coral Shallows |
| Door on the flagship, `to_hold` | Open | `flagship_hold` |
| `to_deep_sea`, south | Closed until `pillar_fleet` is turned | The Trench in the Deep Sea (`deep_sea`, entry `from_upper_sea`) |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Sailor Shen, `sailor_shen` | His family told that he is not coming home | Drowned, polite, and the only one who knows he is dead. Start of the side quest *Word to the Shore*. |
| The Ghost Admiral, `admiral_npc` | A final order, or a monkey to blame | Boss |

**Word to the Shore:** Shen gives the player his `name_tag` to carry to a ground town. This design sends it to Fisher Gao at Gao's Landing, as his document suggests. Returning with Gao's answer lets Shen rest. He leaves behind the bronze whistle, a charm that makes dodging cost less stamina.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `hull_gate` | Three drowned sailors and a reef raider | The sailors throw while the raider closes in |
| `wreck_row` | Two drowned sailors and a reef eel | Between the western wrecks, across a weak current |
| `deck_crew` | Four drowned sailors | Join the boss fight, unless the roll has been read |
| `ghost_admiral` | The Ghost Admiral | 540 health, seven attacks. The last three begin at half health. |

New type: the **drowned sailor** throws a harpoon on a chain. A hit pulls the player closer, so distance is not safety.

**The Admiral's attacks, starting values in ticks:**

| Attack | Windup | Active | Recovery | Damage | What it asks |
| --- | --- | --- | --- | --- | --- |
| Saber cut | 26 | 6 | 34 | 58 | Dodge through |
| Triple cut | 26 | 6, thrice | 46 | 42 each | Wait out all three slashes before countering |
| Anchor swing | 44 | 10 | 54 | 84 | Move out of the wide marked circle, or dodge through |
| Boarding charge | 36 | 24 | 48 | 72 | Step aside. It is too long to dodge through. |
| Ghost volley, phase two | 36 | 4 | 38 | 52 | Weave between or dodge through 3 pulling harpoons |
| Broadside, phase two | 50 | 12 | 48 | 72 | Stand between the marked lanes |
| Turn of the tide, phase two | 44 | 8 | 58 | 64 | Both strips reverse. Use them. |

In phase two a current runs along the north and south rails, three rows each and in opposite directions. It pushes everyone in it by 1 pixel per tick, except the Admiral. The eight rows in the middle stay calm, so he can always be reached.

Stepping onto the main deck starts his first words. The stern rail behind him, `deck_gate`, stays chained until he is settled. The hatch to the hold is on the stern deck, which can be reached from the east without meeting him.

In tests (task 9 of the work plan), a careful player with the Half setup wins 15 of 20 fights against the whole crew, and 20 of 20 after reading the roll. Alone, at the expected level on arrival, careful play beats him 10 of 10 and a player who never dodges 0 of 10. The deck crew is four sailors.

### Ways to settle him

He attacks monkeys on sight, but only aboard the flagship. The fight can be made easier or avoided:

| Way | What it needs | Result |
| --- | --- | --- |
| Fight | Nothing | He falls with his crew. They fade without rest. |
| Read the roll | `muster_roll`, from the hold | The crew answer to their names and stand down. The Admiral fights alone. |
| Give the order | The roll, and his real name from the Old Clam | He gives up his saber, salutes, and the whole fleet goes dark |

The result is stored in `sea.fleet.outcome` as 1, 2 or 3.

**Weakness (Task 7 of the work plan).** If *Word to Shore* is finished, Shen's whistle has called the crew home, and the Admiral fights without his ghost volley, staggers half again as fast, and his blows land at a quarter of their strength.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| Settling the Admiral, any way | 700 essence, 100 pearls, the Admiral's coat (armor) | |
| `hold_chest` | `tax_ledger`, 40 pearls | In the hold, beside the sunken tax boat's cargo |
| `muster_roll` | The names of the crew | On the desk in the hold |
| `tax_boat` | Zhu's knife, for Pearl Village | In the eastern wreck |
| `captain_chest` | 60 pearls, 2 peaches | Eastern wreck |
| `mast_chest` | 50 pearls | Western wreck, with the growing staff laid across the broken hull |

No legendary weapon is found here. The plan keeps those in the Treasury.

### How it changes

| When | What is different |
| --- | --- |
| Admiral defeated in the fight | The lanterns stay lit, and a few sailors still wander |
| Roll read, or order given | The crew are gone. After the order, every lantern is out but Shen's. |
| `pillar_fleet` turned | The southern stream calms, and the way to the Trench opens |
| Shen at rest | His lantern goes out too |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The flagship's mast, upright, with a green lantern |
| Three ways in: guarded, hidden, power or favor | Yes | Hull gate, keel tunnel, `stream_south` |
| Conflict with a character on each side | Yes | The Admiral holds the crew to their duty, and Shen wants to be let go |
| Open fighting space, 20 × 12 | Yes | The flagship's deck, 26 × 14 from (60, 98) |
| Safe spot | Yes | `lantern_shrine`, under a lantern the crew will not approach |
| Secret | Yes | The keel tunnel and `mast_chest` |
| Lead to another place | Yes | The ledger leads back to Pearl Village, the pillar to the Trench |

## Proposals

- **The transformation power.** The plan gives it to an artifact without a place. The Admiral's mask could be that artifact, and a borrowed face would suit a chapter about the court.
- **Forty lanterns.** Each wreck has one. If the crew is laid to rest, they go out one at a time while the player walks home.

## Open questions

- The order lets the player skip a boss entirely. Is that acceptable for one of only seven? If not, the Admiral could ask for a formal duel first.
- Is `upper_sea` too full? Three locations share one 128 × 128 map. If it feels cramped, the fleet is the one to move out.

**Answered while building:** he recognizes the player's staff. It is the first thing he shouts about.
