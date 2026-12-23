# Black Water Mouth

**Kind:** wilds and lair · **Region:** sea, its own region after the Deep Sea · **Map file:** `black_water_mouth`, 96 × 64 · **Music:** deep sea · **Status:** built

(Labelled map: drawn once the map is built.)

A dark river delta where the Black Water meets the sea. Tuolong, the Dragon King's disgraced nephew, took it from its river god by force. He has strung cold-iron toll gates across every channel, and charges everything that swims through.

## Purpose

- **Story:** the sea's question, who rules and how, asked about one river. Whoever the player set over the sea decides what the palace will do about Tuolong. The river god wants his seat back and has no army.
- **Side content for act 2:** the sea's second region, between the Deep Sea and the sky.
- **Teaching:** currents that the player opens and shuts. Each toll gate is a sluice: its current pushes the player back until the lever is raised, which turns the current to help, as the pillars do in the Trench. The gates are guarded.
- **Ties:** the sea's rulers (the Dragon King, Prince Ao Mo or General Yin), the crab deserter (his brother collects tolls here), and `cold_iron` (the gates are made of it).

## In the game

Opens in act 2, after the Heart Pillar is set (the sea's ruler is chosen). Level on arrival is about 10.

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| The toll channel from the Trench, `from_trench` | Guarded: the first toll gate and its crabs | The Deep Sea, the Trench's east edge |
| The reed maze along the north bank | Hidden: a gap in the reeds the river god's fish use | Behind the second toll gate |
| The ruler's writ | Favor: the sea's ruler gives a writ (see *The River God's Seat*), and the gate crabs stand aside | Straight to Tuolong's hall |

The black plume where the river runs into the sea can be seen from the Trench's east edge, and the toll channel is a marked exit there.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Tuolong, `tuolong` | To be a king somewhere, since his uncle will not make him one | Took the river. The optional boss |
| The river god, `river_god` | His seat back | Lives in a reed hut on the north bank. Gives *The River God's Seat* |
| Toll-crab Pinch, `crab_brother` | To keep his head down | The crab deserter's brother. Gives *The Deserter's Brother* |
| The toll clerk, `toll_clerk` | His ledgers to balance | Keeps Tuolong's books; useful to a trickster |
| Fish families at the gates | To get home | Held until they pay |

### Side quests

**The River God's Seat** (conflict: Tuolong against the river god).

| Way | What the player does | Outcome |
| --- | --- | --- |
| Fight | Fight through the gates and beat Tuolong in his hall | Tuolong flees to the open sea; the river god returns |
| Talk (favor) | Bring a writ from the sea's ruler. The Dragon King recalls his nephew; Ao Mo offers him a post at the palace; General Yin orders him out at spear point | Tuolong leaves without a fight, and how he leaves follows the ruler |
| Trick | Change the toll clerk's ledgers so that they show Tuolong cheating his uncle of the palace's share, and let the clerk send them to the palace | Tuolong flees before the palace comes; the clerk is blamed and goes with him |

Reward: the river god's people defend the mountain. **Ally:** +2 at the last stand. The river god also gives the gate key's metal: one `cold_iron`.

**Toll of the Black Water.** Raise the three toll gates and let the held fish families go home. Each gate is guarded and turns a current when raised. Reward: 350 essence and one `cold_iron`. **Upgrade material.**

**The Deserter's Brother.** Only if the crab deserter escaped (`sea.deserter.outcome`, any way that let him go). Pinch, his brother, collects tolls here. Tell him his brother is free, and he tells the player where Tuolong's scales are loose: the old scar under his left foreleg, where his uncle's guards struck him when he was sent away. Reward: 250 essence. **A boss's weakness:** Tuolong staggers twice as fast and loses his tail sweep.

If the deserter was turned in, Pinch has heard, and he fights at the first gate instead.

Together: an ally, upgrade material and a boss's weakness, three of the five kinds.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `gate_crabs_1` to `_3` | `crab_soldier` ×2, `raider_harpooner` ×1 at each gate | The gates' guards |
| `reed_eels` | `reef_eel` ×3 | Hidden in the reed maze |
| `tuolong` | Tuolong, boss | The one new enemy type. A river dragon: a bite, a tail sweep that runs straight into a bite (task 9: the scar weakness takes away the sweep, and the combo with it), a current he drags the player into, and black water spat in a fan. Phase two at half health: he dives and surfaces under the player's mark. 700 health. Sprite: `eel_captain` until an art pass gives him his own |

Tuolong is optional and counts toward no boss total.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| *The River God's Seat* | +2 allies at the last stand, one `cold_iron` | Any way |
| *Toll of the Black Water* | 350 essence, one `cold_iron` | Raise all three gates |
| *The Deserter's Brother* | 250 essence, Tuolong's weakness | The deserter escaped |
| Beating Tuolong | 800 essence, 120 pearls | The Fight way |
| `toll_chest` | 90 pearls, 2 peaches | Tuolong's strongroom, behind his hall |
| `reed_chest` | 60 pearls | The middle of the reed maze |

### How it changes

- **Tuolong fought:** the gates rust open; the river god's fish trade at the mouth.
- **A ruler's writ:** Tuolong yields and leaves the mouth. Whichever ruler gave the writ, he does not appear at the palace afterwards; the ruler's line in the writ scene says where he went.
- **Trick:** Tuolong and the clerk are gone; the ledgers stay, as a joke the river god tells.
- **The Reckoning:** if the river god's people are allies, they count toward the last stand. The mouth itself does not change at the finale.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The black plume at the river's mouth, and the gates strung across the channels |
| Three ways in: guarded, hidden, power or favor | Yes | The toll channel, the reed maze, the ruler's writ |
| Conflict with a character on each side | Yes | Tuolong against the river god |
| Open fighting space, 20 × 12 | Yes | Tuolong's hall, a flooded courtyard |
| Safe spot | Yes | `mouth_shrine`, in the river god's reed hut |
| Secret | Yes | The reed maze and its chest |
| Lead to another place | Yes | The river god knows where the withheld rain should be falling, and points up at the sky |

**Found without a guide:** visible from the Trench's east edge, and named by Prince Ao Mo ("my cousin Tuolong took a river and calls it a kingdom") Only the prince names him; the barracks sergeant does not.

## Proposals

Not built.

- A sprite of Tuolong's own: a dark river dragon. Until then the eel captain's sprite stands in.

## Open questions

- **Should the writ depend on the ruler?** As drafted, each of the three rulers writes one, so every player has the talk way. If only the Dragon King and Ao Mo would write, General Yin's players would have only fight and trick.
