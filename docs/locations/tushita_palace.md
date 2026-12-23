# Tushita Palace

**Kind:** lair and halls · **Region:** sky, its own region after Inner Heaven · **Map file:** `tushita_palace`, 96 × 64 · **Music:** heaven · **Status:** built

(Labelled map: drawn once the map is built.)

Laozi's alchemy halls above the court, where Wukong was once sealed in the Eight Trigrams Furnace and ate the pills of immortality. Laozi is away. His two horn boys keep the furnace burning without him, badly, and the spoiled batches have started walking.

## Purpose

- **Story:** part of the rain story. The furnace has to be cooled, and the Ministry of Rain has been sending it the rain that should fall on the ground. Shutting the cooling cistern returns that rain, and puts the furnace at risk.
- **Side content for act 3:** the sky's third region, before the Reckoning.
- **Teaching:** heat. The furnace halls burn on a timer, as the Furnace in the west does, but here the player sets the timer by opening and shutting the cistern's vents.
- **Ties:** the rain story (the cistern), Heaven's warrant (taking pills is a crime, as picking peaches is), and `star_silver` (the furnace refines it from fallen stars).

## In the game

Opens in act 3, once the player has been to the Celestial Court. Level on arrival is about 12.

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| The Ninefold Gate from Inner Heaven, `from_court` | Guarded: two celestial guards ask for a pass | Inner Heaven |
| The cistern pipe | Hidden: the dry pipe the rain runs through, from the Ministry of Rain's yard | The cistern hall, behind the gate |
| The cloud | Power: a cloud-only crossing from the cistern hall over the cloud sea | The drying terraces, beside the halls |

The furnace's smoke pillar stands over the court and can be seen from the Peach Garden. Its gate is also visible at the Celestial Court's north edge.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Gold Horn, `gold_horn` | The furnace kept burning until his master comes home | The elder horn boy. Will keep the rain to cool it |
| Silver Horn, `silver_horn` | To be forgiven for the spoiled batches | The younger horn boy. Gives *Spoiled Batches* |
| The cistern keeper, `cistern_keeper` | His orders, stamped | A Ministry clerk who sends the rain here |
| The Green Ox, `green_ox` | Its freedom, and its master's snare | Laozi's buffalo. Broke its tether when the furnace went untended. The optional boss |

### Side quests

**The Cooling Cistern** (conflict: Gold Horn, who needs the rain for the furnace, against the ground, which needs it to fall).

| Way | What the player does | Outcome |
| --- | --- | --- |
| Fight | Break the cistern's valve. The furnace runs hot, and the halls burn until the player shuts the vents by hand | The rain goes down; Gold Horn hates the player; the furnace cracks, and its star silver is lost |
| Talk | Show Gold Horn the rain decree (from *The Misfiled Village*), which never gave the Ministry the right to send rain here | Gold Horn banks the furnace low and lets the rain go |
| Trick | Restamp the cistern keeper's orders with the Ministry seal so that they send the rain to the ground | The rain goes down; Gold Horn blames the keeper; the stamp is always traced: the warrant rises by 1 the next time the player enters Inner Heaven |

Reward: the rain story moves (the ground gets a share of its rain back, counted with *The Withheld Rain*) and, unless the furnace cracked, Gold Horn gives the furnace's star silver. **Upgrade material:** one `star_silver`.

**Spoiled Batches.** Clear the spoiled elixirs (fire imps) from the drying racks, and bring Silver Horn the one good pill left. He may give it away or take it back to the racks. Reward: 350 essence and the Ninth-Turn gourd. **Unique charm:** +30 health and 10% more essence, a pair no shop has.

Taking a pill from the racks instead is theft: the warrant rises by 1, and the pill is a Peach of Immortality's equal.

**The Snare.** The Green Ox has the Diamond Snare, Laozi's ring that pulls a weapon out of its owner's hands. Win it back by beating the ox, or by leading the ox back to its stall with the drying terrace's sweet grass while it sleeps. Reward: 300 essence. **Power, stronger:** with the snare's lesson, the cloud somersault carries the player twice as far.

Together: upgrade material, a unique charm and a stronger power, three of the five kinds.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `gate_guards` | `celestial_guard` ×2 | The Ninefold Gate; stand aside for a pass |
| `rack_imps` | `fire_imp` ×3, twice | The spoiled batches on the drying racks |
| `green_ox` | The Green Ox, boss | The one new enemy type. Its horn sweep runs straight into a stamp (task 9). A charge, a horn sweep, a stamp that rings the floor, and the snare: once a phase it tugs at the player's staff, and for a few seconds the player fights with bare hands (light blows only). 800 health. Sprite: `bull_demon_king` in a green tint |

The ox is optional and counts toward no boss total. The snare is announced in the windup like any other attack, and the player keeps their staff if they dodge it.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| *The Cooling Cistern* | One `star_silver`, rain to the ground | Talk or trick; the fight way cracks the furnace and gives no silver |
| *Spoiled Batches* | 350 essence, the Ninth-Turn gourd | Clear the racks |
| *The Snare* | 300 essence, a longer cloud somersault | Beat the ox, or lead it home |
| Beating the Green Ox | 900 essence, 100 pearls | The Snare, fought |
| `terrace_chest` | 120 pearls, a Peach of Immortality | The drying terraces, reached by cloud |

### How it changes

- **The cistern, talk:** the furnace burns low and the halls are cool to walk.
- **Fight:** the furnace is cracked and cold; Gold Horn sits by it and will not speak.
- **Trick:** the keeper is dismissed; a new clerk sends the rain where the orders say.
- **The ox led home:** it sleeps in its stall and can be visited. **Beaten:** it is tethered and sore.
- **The Reckoning:** Silver Horn sends a message if he was forgiven, and nothing more.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Eight Trigrams Furnace under its smoke pillar |
| Three ways in: guarded, hidden, power or favor | Yes | The Ninefold Gate, the cistern pipe, the cloud |
| Conflict with a character on each side | Yes | Gold Horn against the ground's need for rain (the cistern keeper carries out the Ministry's side) |
| Open fighting space, 20 × 12 | Yes | The ox's yard behind the stables |
| Safe spot | Yes | `tushita_shrine`, in Silver Horn's room |
| Secret | Yes | The cistern pipe, and the terrace chest |
| Lead to another place | Yes | Gold Horn says his master went west, to the Burning Mountains, which ties to the Reckoning |

**Found without a guide:** visible from the Peach Garden, and from the Celestial Court, whose north edge leads to the Ninefold Gate. No character names it.

## Proposals

Not built.

- A sprite of the Green Ox's own. Until then the Bull Demon King's sprite, tinted, stands in.

## Open questions

- **Is the snare fair?** Losing the staff for a few seconds is new. It is announced and can be dodged, but it changes the player's blows, which no other attack does. The alternative is a heavy pull that only drags the player.
- **Does the cracked furnace matter later?** As drafted it only costs the star silver.
