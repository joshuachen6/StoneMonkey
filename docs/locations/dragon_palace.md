# Dragon Palace city

**Kind:** town · **Region:** sea, Deep Sea · **Map file:** `deep_sea`, 128 × 128, the east (interiors: `palace_throne`, `jade_inn`, `imperial_archive`, `garrison_hall`) · **Music:** deep_sea outdoors, palace indoors, then boss/battle · **Status:** in the game

![Labelled map](maps/dragon_palace.png)

Jade roofs, gold lanterns and crab barracks built round a quiet court that no longer agrees on who is king.

## Purpose

- **Story:** the hub of the sea's finale, *The Weight of the Sea*, and the side quest *Out of Shell*. Resolves the three-way conflict between the Dragon King, Prince Ao Mo and General Yin, as well as the fallout from *The Stolen River* (forged summons) and *The Pearl Tax* (Collector Xie).
- **Progression:** Master Tie's forge offers weapon and armor upgrades to levels 4 and 5 (requiring cold iron, which pearls cannot buy), and the Night Market provides deep-sea supplies.
- **Choice:** how the player treated Pearl Village and the Treasury changes whether the city welcomes them or bars its gates.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| Outer gate, `palace_gate` | Guarded: open on arrival unless the player fought Xie (`sea.tax.outcome == 1`) or `dragon` is −50 or below; Collector Xie (`sea.tax.outcome == 2`) vouches the player through | The Trench causeway |
| Kelp fissure, south-west | Hidden | The Trench, into the back of the Night Market |
| North canal vault, `north_canal_out` | Power: growing staff across the canal wall | The Trench, north ridge |
| Grand Vault Stairs, `to_treasury_front` | Guarded front, barred by `vault_gate` and `vault_stairs_guards` until fought through or opened with Palace Favor (`sea.palace.favor` + `dragon` ≥ 40) | The Treasury, north entrance |
| Smuggler's drain, `to_treasury_drain` | Hidden, cut into the western Night Market cliff behind crates | The Treasury, east corridor |
| Jade Dragon Hall doors, `to_throne` | Imperial audience hall at north center of Royal Court | `palace_throne`, Jade Dragon Throne Hall |
| Jade Tide Inn doors, `to_jade_inn` | The large courtyard house in the north-east | `jade_inn`, Jade Tide Inn & Teahouse |
| Imperial Archive doors, `to_archive` | East Imperial Side-Court library | `imperial_archive`, Imperial Archive & Scriptorium |
| Garrison Command doors, `to_garrison` | The garrison's courtyard house in the north-west | `garrison_hall`, Garrison Command Hall |

### People

| Who | Wants | Role |
| --- | --- | --- |
| Dragon King Ao Guang, `dragon_king` | The sea steadied by the old harmony, and his small iron pillar back | Ruler of the East Sea, enthroned inside the **Jade Dragon Throne Hall** (`palace_throne`). Asks for the growing staff on first meeting (refusing is always possible), remembers the forged summons, and represents Ruler 1. |
| Chancellor Gui, `court_chancellor`, & Court Officials | Order in the court | Turtle Prime Minister, Minister of Tides, Imperial Scribe, Court Chamberlain, Lady Pearl, and four Golden Honor Guards inside `palace_throne`; plus Ministers, Censors, Noble Ladies, Pagoda Monk, a weaver, Couriers, and Avenue Guards across the city's courtyards and lanes. |
| Innkeeper Su (`jade_inn`), Captain Feng (`garrison_hall`) and Archivist Wen (`imperial_archive`) | Local life and records | Run the city's visitable interiors alongside off-duty guards, pearl brokers, the Coral Bard, uniformed Crab Armourers, and junior scribes. |
| Prince Ao Mo, `dragon_heir` | The sea steadied to spare Pearl Village and the outer reefs first | Heir to the throne. Represents Ruler 2. |
| General Yin, `sea_general` | The currents locked tight around the palace and surface folk kept out | Commander who hates Wukong and secretly doubled the pearl tax. In a fight his cleave runs straight into a slam or a charge (task 9). Represents Ruler 3, or fights the player in the courtyard. |
| Collector Xie, `court_xie` / `disgraced_xie` | Depends on *The Pearl Tax* | Present in the Royal Court as an ally after the talk outcome; waiting angrily in the Night Market after the trick outcome. |
| Private Bao, `crab_deserter` | To shed his palace crest and slip away through the Trench | Hiding by the barracks alley. Start of *Out of Shell*. |
| Sergeant Qiao, `barracks_sergeant` | Bao back on the muster roll | Crab officer at the barracks. Other side of *Out of Shell*. |
| Master Tie, `palace_smith` | Cold iron to work with | Palace smith in the Night Market (`palace_forge`, upgrades up to +5; +4 and +5 require cold iron). Closes at `dragon` −50 or below. |
| Night Peddler Fen, `night_peddler` | Pearls, no questions asked | Night Market stall (`night_market`, fixed prices, stays open even if the palace turns hostile). Sells a forged muster pass for *Out of Shell*. |
| Court Gossip, `palace_gossip` | Stories from the reefs | Repeats whatever the player told the Old Clam, slightly wrong. |
| Tutor Ning, `palace_scholar` | For his pupil to look away from the window | The Prince's old tutor, in the north-east garden. Hid under a desk during Wukong's visit, and admits it. |
| Royal Sentry, `court_sentry` | A quiet watch | Guards the inner court archway beside `court_stele`. |
| Barracks Recruit, `barracks_recruit` | Shorter shifts | Drills beside the straw dummies and hints where Private Bao is hiding. |
| Cook Lian, `market_cook` | Broth that stays in the bowl | Runs the Night Market noodle stall; celebrates once the sea is steadied. |
| Pearl Diver, `market_diver` | Fair pearl trade | Visiting from Pearl Village; reacts to whichever outcome settled *The Pearl Tax*. |

### How people speak

Rank can be heard. The city has two voices, and the difference between them is part of the story.

| Who | Voice |
| --- | --- |
| Chancellor, ministers, scribes, honor guards, court ladies, Keeper Shi, Archivist Wen, Tutor Ning | Literary. Balanced phrases, nature images, and "this servant", "this humble brush" or "one" instead of "I". Bad news arrives wrapped in a compliment. |
| The King | Literary, with "We" and "Our". He turns plain when something truly matters (the rain), and for good if he gives up the throne. |
| Prince Ao Mo | Starts formally and keeps slipping into plain speech |
| General Yin | Plain and blunt. He despises poems, and under his rule the court's sentences grow short. |
| The Vault Warden | Capitals, as if carved |
| Everybody else in the city and the Trench | Plain and dry, like the rest of the game |

At court everybody has a story about Wukong's visit, and no two of them agree.

### The Weight of the Sea

Once both Trench pillars (`pillar_trench_north` and `pillar_trench_south`) are turned, the **Heart Pillar** in the Royal Court wakes. Speaking to any of the three claimants — or using the Heart Pillar itself — sets the ruler (`sea.ruler` = 1, 2 or 3) and steadies the sea (`sea.steadied` = 1). Both happen together, and only once the matter is settled: while General Yin's duel is being fought, `sea.duel.backing` holds whom the player spoke for. Walking away or falling leaves the choice open.

| Ruler | `sea.ruler` | How it is reached | Fight | Aftermath |
| --- | --- | --- | --- | --- |
| Dragon King Ao Guang | 1 | Back the King at the Heart Pillar | General Yin challenges in the courtyard unless `dragon` ≥ 30 or `sea.tax.outcome == 2` | `dragon` +20, `towns` +10. Calm returns evenly; palace pledges quiet aid to Flower Fruit Mountain. |
| Prince Ao Mo | 2 | Back the Prince at the Heart Pillar | General Yin refuses and fights unless `spirit` ≥ 6 or `sea.tax.outcome == 2` | `dragon` +15, `mountain` +15, `towns` +15. Outer reefs heal first; palace swears alliance with the mountain. |
| General Yin | 3 | Back the General at the Heart Pillar | Royal guards rise in the courtyard (`royal_guards`) | `demons` +10, `dragon` +10, `towns` −15. Currents lock round the palace; Yin warns the mountain is on its own. |

Every ruler gives 800 essence, 150 pearls and `cold_iron`, and points the player toward the drought on the ground and the court of Heaven withholding the rain.

### Out of Shell

Private Bao wants to desert General Yin's barracks. Three solutions (`sea.deserter.outcome` = 1, 2 or 3):

| Outcome | How | Reward |
| --- | --- | --- |
| Help escape (1) | Clear `trench_eels` in the Trench, or bring Bao a `forged_pass` from Fen or `barracks_chest` | 250 essence, carapace charm (+12 defense), and the Abyssal Sluice secret into The Treasury |
| Turn him in (2) | Report Bao to Sergeant Qiao | `dragon` +15, 100 pearls, 200 essence |
| Persuade Qiao (3) | Convince Qiao with `spirit` ≥ 5, `sea.tax.outcome == 2` or `sea.ruler == 2` | `dragon` +10, 300 essence, carapace charm, and the Abyssal Sluice secret |

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `gate_guards` | Two crab soldiers and a palace halberdier | At the barred outer gate. They fight if the player forces it, or at once if the Dragon King is angry |
| City guards: `avenue_guards`, `court_sentries`, `market_watch`, `barracks_recruit`, `vault_sentry` | Halberdiers, honor guards and crab soldiers | The same soldiers who talk to the player. All of them attack on sight while `dragon` ≤ −50 |
| `general_duel` | General Yin (`sea_general`) | Fights in the Royal Courtyard when backing the King or Prince without enough leverage |
| `royal_guards` | Two palace halberdiers and two crab soldiers | Fight in the Royal Courtyard when backing General Yin's coup |
| `xie_revenge` | Collector Xie (`crab_collector`) | Only if `sea.tax.outcome == 3` and the player refuses to pay him off or talk him down |

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| `barracks_chest` | Forged muster pass (`forged_pass`), 40 pearls | Behind the crab barracks |
| `garden_chest` | 65 pearls | North-west canal garden near `north_canal_back` |
| `palace_chest` | 2 peaches, 85 pearls | North-east garden behind the Jade Dragon Hall |
| `market_chest` | 65 pearls, 2 peaches | Hidden behind the southern Night Market huts |
| `court_xie` | 60 pearls (Xie's old pay), `dragon` +5 | Talk outcome of *The Pearl Tax* |
| *The Weight of the Sea* | 800 essence, 150 pearls, cold iron | Any ruler |

**Shops:**
- **Night Market (`night_market`):** peach 15, forged pass 40 (while Bao is still hiding), deep-sea cloak 260, sea-jade beads 180. Fixed prices, never closes.
- **Palace Forge (`palace_forge`):** upgrades weapons and armor up to **+5** (levels +4 and +5 require cold iron, not pearls; only this forge takes cold iron, as the Cloud Market takes star silver and the Furnace furnace ore), plus sells deep-sea armor and dragon-scale bracers (`faction: "dragon"`).

### How it changes

| When | What is different |
| --- | --- |
| `sea.tax.outcome == 1` or `dragon <= -50` | Outer gate starts barred; guards challenge at the threshold |
| `dragon` ≤ −50 | Every soldier in the city and on the sea roads attacks on sight, and a message says so. Officials, townspeople, Sergeant Qiao and the court still talk. In the Jade Dragon Hall no blade is drawn, so the chapter can always be finished. Above −50 the soldiers lower their weapons again. |
| `sea.tax.outcome == 2` | Xie stands in court, vouches at the gate, and undercuts General Yin |
| `sea.tax.outcome == 3` | Disgraced Xie waits in the Night Market |
| `sea.steadied == 1` | Heart Pillar glows, the chosen ruler holds court, defeated rivals step down, and the Upper Sea and Water Curtain Cave calm |

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The Jade Dragon Hall and the Heart Pillar above the courtyard |
| Three ways in: guarded, hidden, power or favor | Yes | Outer gate, kelp fissure into the Night Market, north canal staff vault (and Xie's pass) |
| Conflict with a character on each side | Yes | Dragon King, Prince Ao Mo and General Yin in the court; Bao and Qiao in the barracks |
| Open fighting space, 20 × 12 | Yes | The Royal Courtyard, 22 × 13 from (86, 18) |
| Safe spot | Yes | `market_shrine` in the Night Market and `palace_shrine` by the outer courtyard |
| Secret | Yes | Smuggler's drain in the western Night Market cliff, and `palace_chest` behind the hall |
| Lead to another place | Yes | Grand Vault Stairs to The Treasury; the sea's ruler points to Heaven and the withheld rain |

## Proposals

- **Old Whisker's summons.** If the player tricked Old Whisker in Stone Ferry, an angry note from him could be pinned to the barracks board.
- **Court feast.** After backing the King or Prince, lanterns light along the causeway all the way to the Trench.

## Open questions

- If the player steals from the Treasury (`dragon` −60) before finishing *The Weight of the Sea*, can they still pick a ruler? Yes: the hidden Night Market entrance and the Heart Pillar remain reachable, and backing General Yin or defeating the courtyard guards still completes the chapter.
