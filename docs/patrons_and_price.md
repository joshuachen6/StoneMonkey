# Patrons and Their Price

**Kind:** system design, factions · **Regions:** all three worlds · **Factions:** `heaven`, `dragon` · **Status:** partly in the game (milestone 7)

Heaven and the Dragon Palace are powerful friends, and every gift they give comes with a condition. Siding with them makes the player stronger and the mountain safer in the short term, but it costs the mountain its independence, and the costs fall on people the player has already met.

## Purpose

- **Story:** this is the trap Wukong fell into. Heaven gave him a grand title, Protector of the Horses, to keep him quiet, and the Dragon King paid him off to get rid of him. The new monkey king faces the same offers, with the same strings attached.
- **Choice:** allying with a patron should be a real decision with lasting costs, not the obviously safe path.
- **Difficulty:** serving a patron makes the world more dangerous. The demons see the player as Heaven's dog or the Dragon King's errand boy, and they hunt accordingly.
- **Ending:** the more the player relies on patrons, the less the mountain's fate is the player's own.

## Principles

1. **Every gift creates a debt.** The patron will call it in later.
2. **The cost lands on someone the player knows.** Never an abstract penalty. Old Whisker, Diver Zhu, the hermit or the tribe pays.
3. **Costs are never fully undone.** Making amends is possible, but something stays changed.
4. **Refusing also costs something.** Saying no to a patron is a choice, not an escape.
5. **The mountain shows it.** Every patron's influence is visible at home.
6. **The world fights back.** Patron debt raises **infamy** among the demons, which makes fights harder, roads more dangerous and safe places less safe.

## Debt

Each patron has a hidden debt counter, `heaven.debt` and `dragon.debt`, starting at 0. Accepting a gift adds to it. At the end of each chapter, the patron makes one **demand** for every 2 points of debt, up to 3 demands.

| Gift | Patron | Debt |
| --- | --- | --- |
| A regalia piece gained by trust | Dragon | 1 each |
| Pearl Village tax settled by the talk outcome | Dragon | 1 |
| Dragon help in the mountain's stage 3 raid | Dragon | 2 |
| Going quietly at the arrest | Heaven | 1 |
| Accepting a celestial title at the trial | Heaven | 2 |
| Heaven returns the rain because the player asked | Heaven | 2 |
| Blessings bought at the Celestial Court | Heaven | 1 each |

Debt goes down only by meeting a demand, or by paying 300 pearls per point to the patron's treasurer. A patron with debt of 6 or more stops asking and starts ordering.

## What each patron offers, and what it demands

### The Dragon Palace

| Offers | Demands |
| --- | --- |
| Regalia, upgrade levels 4 and 5, a guard post on the mountain | **Return the deserter.** Hand the crab soldier who fled to the woods back to the palace for punishment. |
| Calm currents and safe sea travel | **Collect the tax.** Escort Collector Xie back to Pearl Village, and stand beside him while he takes what is owed. |
| Help defending the mountain | **Tribute.** 20% of the mountain's pearl income goes to the palace for the rest of the game. |

### Heaven

| Offers | Demands |
| --- | --- |
| A celestial title, a pardon, envoy status | **Bring in the hermit.** He is a fugitive. Heaven wants him delivered. |
| Rain for the ground, lower prices | **Name the rebels.** Lead guards to the Rogue Camp. |
| Blessings that raise stats | **An overseer.** A celestial official moves into the mountain's great hall and must approve every new building. |

### Refusing a demand

| Refused | Immediate | Lasting |
| --- | --- | --- |
| Any Dragon demand | `dragon` −20, the guard post leaves | Patrol crabs in the sea turn hostile until debt is paid off |
| Any Heaven demand | `heaven` −20, warrant +1 | Blessings already bought stop working until debt is paid off |
| Three demands from one patron | That patron treats the player as an enemy | It joins the opposing side in the finale |

### The third way

Like every main quest, each demand can be met cleverly, but cleverness has a price too.

| Demand | Clever answer | Its cost |
| --- | --- | --- |
| Return the deserter | Hand over a disguised hair clone | When it dissolves, the palace sends him to the mountain instead, and it adds 1 debt |
| Collect the tax | Pay it yourself, 500 pearls | The village knows the palace made you its bag carrier, and Diver Zhu leaves for the Rogue Camp |
| Bring in the hermit | Warn him first, then report the empty clearing | He survives, but leaves for good. The clearing's rest spot and coin bonus are gone. |
| Name the rebels | Lead the guards to an old camp | The rebels move. Heaven finds out at the next chapter end and adds 2 debt. |

## Infamy: the demons fight back

Wukong was a demon king before he was anything else, and the demon clans remember him as one of theirs. In the book, the Bull Demon King was his sworn brother. A new stone monkey who kneels to Heaven or runs errands for the Dragon King is a traitor to that memory, and the clans treat him as one.

### What raises it

Infamy is a number from 0 to 100, stored as `demons.infamy`. It is separate from `demons` reputation: reputation is what the clans think of the player, infamy is how hard they hunt.

| Action | Infamy |
| --- | --- |
| Each point of patron debt, either patron | +5 |
| Meeting a demand that hurts a demon or a fugitive (deserter, hermit, rebels) | +15 |
| Defeating a demon boss in a fight outcome | +10 |
| Wearing regalia gained by trust, or a celestial title, in a demon area | +5 once per area |
| Sparing a demon boss, or a talk outcome with one | −10 |
| Refusing a patron demand | −10 |

Infamy never drops below 20 once the player has met any demand. The clans do not forget.

### What it does

| Infamy | Name | Effects |
| --- | --- | --- |
| 0–19 | Unknown | Normal play |
| 20–39 | Watched | Road ambushes rise from 5–7% to 8–10% per second of travel. Demon groups gain one extra minion. |
| 40–59 | Marked | A named hunter starts tracking the player (below). Demon merchants raise prices by 50%. Old Whisker leaves the mountain. |
| 60–79 | Hunted | Every demon group includes an elite. Shrines in the wilds can be ambushed while resting (20% chance). Demon bosses refuse talk outcomes. |
| 80–100 | Sworn enemy | The Bull Demon King declares war. The mountain's chapter-end raids double in size, and the finale adds a demon army against the player. |

Refusing talk is the hardest consequence on purpose. The game's best quest outcomes need the clans to listen, and an infamous player loses them.

### The hunters

At Marked, the clans send hunters one at a time. Each stalks the player across several encounters, gets stronger if not dealt with, and has been prepared for the player's patron.

| Hunter | Arrives at | Prepared for | Counter |
| --- | --- | --- | --- |
| Iron Fan Widow | Marked, Heaven debt highest | Her fan blows away celestial blessings for 600 ticks | Fight her in still air, where the fan has no wind |
| Red Lantern Twins | Marked, Dragon debt highest | Fire that dries wet enemies instantly, which cancels the Ebb-Tide Staff | Split them up. Each alone has half the fire. |
| The Grave Ox | Hunted | Armor that ignores the first 30% of every hit | His back plate cracks after 5 heavy attacks |
| Bull Demon King | Sworn enemy | Commands every demon on the map he is on | Defeat or bargain with him in the finale only |

A hunter left alive comes back at the next infamy step with one new attack. Hunters can also be bargained with, but only at Marked, and only by paying a cost to someone the player knows.

### How the patrons make it worse

Patrons do not protect the player from what their errands cause.

| Situation | What happens |
| --- | --- |
| Hunted, Heaven debt 4+ | Heaven calls it the player's own mess and sends no help |
| Hunted, Dragon debt 4+ | Demons poison the sea route. Pearl Village's shop sells half its stock. |
| Sworn enemy, either patron | The patron sends help to the finale only, and adds 2 debt for it |

### The other side

Refusing patrons is not safe either. A player with no debt is hunted by the patrons instead.

| Situation | What happens |
| --- | --- |
| `heaven` −30 or lower | Celestial patrols appear in ground encounters, and lightning strikes mark the player's position for 3 seconds during fights |
| `dragon` −30 or lower | Currents in the sea turn against the player. Crab patrols guard the Treasury day and night. |
| Both hostile | Every chapter-end raid includes either celestial guards or crab soldiers alongside the demons |

The difference is who hunts the player, and how many allies they have to call on. No path is a cakewalk.

## When the patrons collide

Heaven and the Dragon Palace are rivals. Heaven considers the sea's disorder the Dragon King's failure. At 4 or more debt with both, they force a choice during the sky chapter.

**The Summons:** the Dragon King asks the player to speak for him at the Celestial Court, where Heaven means to punish him for losing control of the sea. Heaven expects the player to testify against him.

| Choice | Result |
| --- | --- |
| Defend the Dragon King | `heaven` −30, all Heaven debt becomes due at once. The Dragon Palace forgives half its debt. |
| Testify against him | `dragon` −40, the sea's ruler is replaced by whoever the player crowned, or by the general if no one was crowned. Regalia gained by trust is reclaimed. |
| Refuse to speak | Both patrons add 2 debt, and both start to distrust the player |

## The mountain

Patron influence shows on the base map, so the player can't miss it.

| Influence | What appears |
| --- | --- |
| Dragon debt 2+ | A crab guard post at the waterfall. Raids are smaller. |
| Dragon tribute | A tribute boat at the salt pool, loading the tribe's pearls |
| Heaven debt 2+ | Celestial banners above the huts. Some monkeys start bowing to visitors instead of greeting them. |
| Heaven overseer | An official in the great hall. Two of the mountain's building choices are made by him. |
| Debt 6+ with either | Monkeys who refused to bow leave for the wilds. The tribe shrinks by a quarter. |
| No debt to either | Smaller defenses, larger raids, and a tribe that grows fastest |

## Endings

The finale is the defense of Flower Fruit Mountain. Who fights beside the player depends on these debts.

| Situation at the finale | Who helps | Ending |
| --- | --- | --- |
| Debt 6+ with a patron | That patron's army wins the battle, against the largest demon army | **The Vassal King.** The mountain is safe, and the patron rules it through the player. |
| Debt 1–5 with a patron | Patron forces and the tribe fight together | **The Ally.** The mountain survives as a partner, with obligations that outlast the game. |
| No debt to either | Only the tribe and the allies made along the way | **The Free King.** The hardest battle. The mountain answers to no one. |

The Free King needs the most from the player: more allies recruited on the ground, a well-built base, and both patrons refused or never used. It should be the hardest ending to reach, and the most rewarding.

## Rules

- **Patrons are never the wrong choice.** They make the middle of the game easier and the end harder. Players should be able to choose them knowingly.
- **No demand comes without warning.** A patron hints at a demand one quest before making it, so players can prepare or pay off debt.
- **Every demand is shown before it is accepted.** Dialogue states what the player will owe when accepting a gift.
- **Main quests stay finishable** whatever the player owes or refuses.

## Changes to the plan

| Area | Change |
| --- | --- |
| Infamy | New value `demons.infamy` (0 to 100), read by encounter rolls, enemy group sizes, shrines and dialogue conditions |
| Enemies | 4 named hunters, and an optional `elite_slot` in every demon group |
| Shrines | A `can_be_ambushed` property, true for shrines in the wilds and false for town and mountain shrines |
| Flags | `heaven.debt`, `dragon.debt` (0 to 10), `patron.summons` (0 to 3), and one flag per demand: 0 not made, 1 met, 2 met cleverly, 3 refused |
| Endings | The three endings in section 1 become Vassal King, Ally and Free King |
| Flower Fruit Mountain | Building plots need an `approved_by` condition for the overseer, and the tribe needs a size value |
| The Ascent | Going quietly and accepting a title now add Heaven debt. The Cap's envoy status becomes 1 Dragon debt. |
| Quest count | The six demands and the Summons are part of existing chapter quests, not 7 new ones |

## In the game

| Part | As built |
| --- | --- |
| Debt | `heaven.debt` and `dragon.debt`, 0 to 10, from every gift in the table above except the stage 3 raid help, which does not exist yet. Each point gained as a gift also adds 5 infamy. |
| Demands | At the end of a chapter (entering the mountain after *The Weight of the Sea*, then after *The Withheld Rain*), each patron makes one demand per 2 points of debt. A herald waits at the mountain: a crab for the palace, a celestial for Heaven. Meeting a demand removes 2 debt. |
| Dragon demands | The deserter Bao, Collector Xie's tax (clever answer: pay the 500 pearls yourself, so Xie has no reason to come), and tribute (20% of every pearl, shown by a sampan at the mountain). |
| Heaven demands | The hermit (clever answer: warn him, and he leaves his clearing), the rebels (clever answer: an empty camp, and Heaven adds 2 debt at the next chapter's end), and an overseer who lives on the mountain. |
| Refusing | Dragon −20 and a refusal counted; Heaven −20, the warrant +1 and blessings suspended. Three refusals make that patron an enemy (`dragon.enemy`, `heaven.enemy`). Each refusal lowers infamy by 10, but never below 20 once any demand has been met. |
| Treasurers | Treasurer Qian in the Cloud Market and Keeper Shi in the Treasury take 300 pearls per point. Paying Heaven's last point lifts the suspension. |
| Infamy | `demons.infamy`, 0 to 100. At 20, road ambushes are 3% likelier. At 40, Old Whisker leaves the mountain and the hunters come. |
| Hunters | The Iron Fan Widow (Heaven debt 2 or more) and the Red Lantern Twins (Dragon debt 2 or more), once each, on the scroll map. See [The Clans' Hunters](locations/clan_hunters.md). |
| The Summons | Envoy Min, when both debts are 4 or more: defend the Dragon King (Heaven −30, Heaven's demands come due, Dragon debt −2), testify (Dragon −40, trust pieces taken back), or refuse (both debts +2). |

Not built yet: the overseer's approval of building plots and the tribe's size, the Grave Ox and the Bull Demon King, shrine ambushes, elite slots and extra minions in demon groups, the endings and finale help, merchants' rising prices, hostile sea patrols after a refusal, hunters returning stronger, the Widow blowing away blessings and the Twins drying wet enemies, drought and prices on the ground, and the deserter's clever answer (it needs the hair clone).

## Open questions

- Should the player see the debt numbers, or only feel them through dialogue and the mountain? Hidden numbers feel more natural, but players may feel tricked.
  - **Answered for now:** hidden. Every gift says in its dialogue that it will be remembered, and the treasurers explain the price. Only the warrant is on the HUD.
- Can the Underworld become a third patron, with the darkest bargain of all, such as paying the monkeys' death debt with something worse?
- Is 300 pearls per point the right price to buy off debt? It must hurt, but not be out of reach.
  - **Kept** at 300 until it can be tried in play.
- If both patrons turn against the player, is the Free King ending still winnable for a player who has recruited few allies?
- Losing talk outcomes at Hunted removes some of the game's best content. Should one demon boss always be willing to listen, so the player sees what infamy cost them?
- Shrine ambushes break the plan's promise of safe spots. Is 20% fair, or should a shrine ambush only happen once per shrine?
