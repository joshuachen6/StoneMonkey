# Story decisions

Settled points the [game plan](../Stone%20Monkey%20game%20plan.md) leaves open. Later chapters should keep to these, or change them here first.

## The iron pillar is the little sister of Wukong's staff

**Decision:** two iron pillars were made to measure the waters. The great one held the sea still, until Sun Wukong took it as his staff. The small one measured the rivers. It washed up from the Dragon King's sea, Old Whisker dammed the river with it, and it is now the player's growing staff.

**Why this answer**

- It explains why the pillar grows and shrinks like the famous staff without making it the same object.
- It fits the plan: the sea is still failing because the great one is gone.
- The player keeps the growing staff. The small pillar cannot calm a sea, so no quest should demand it back. The plan needs the power for crossing gaps and pressing switches.

**What it sets up in the sea world**

- Built: the plan has ancient pillars that redirect currents when turned. Three stand in the Upper Sea and two more in the Trench. They turn for the player because they know the little sister.
- Built: the sea is steadied without the great staff. Once the Trench pillars are turned, the Heart Pillar in Dragon Palace city shares the work, and whoever rules (Dragon King Ao Guang, Prince Ao Mo or General Yin) decides how it is set (`sea.ruler` = 1, 2 or 3, and `sea.steadied` = 1).
- Built: Dragon King Ao Guang asks for the small pillar on first audience; refusing is always possible, and the player keeps the growing staff.

**Where the player learns it**

| Place | Who | What |
| --- | --- | --- |
| Sunken Shrine | `shrine_altar` | The carving of two pillars, with the great one scratched out |
| The Black Dam | Old Whisker, talk outcome | It is the little sister of a far bigger one |
| Flower Fruit Mountain | Old Ape, end of the quest, every outcome | Wukong took the great one, the old stones will know this one, and salt water lies under the mountain |

## Who fights the player in the sea

**Decision:** the Dragon King's soldiers are nobody's enemy until he is angry. "Angry" is one line for the whole sea: `dragon` ≤ −50. Below it every soldier, in the city and outside, attacks on sight; above it none does. They also fight when the player picks the fight: the toll, Xie, the gate, the vault, the throne.

The dangers of the open sea are wild eels, the Admiral's drowned crew, and **reef raiders**, who moved in when the palace called its patrols home. Raiders wear red rags and serve no one.

**The way back:** Scout-Captain Lin's favor, Private Bao's case and steadying the sea all raise `dragon`. The Jade Dragon Hall is neutral ground.

**Rule for later chapters:** a soldier of a power that the player has not angered must not attack first.

## Who remembers the lost pillar

Grandmother Mo saw Wukong climb out of the salt pool with it. The Ghost Admiral lost his fleet the same day, and knows the player's staff at sight.

## The forged summons is remembered

**Decision:** after the trick outcome the palace knows its seal was used, but not by whom. It is asking the merchants. `dragon` −15 stands for that suspicion, and in the Dragon Palace court the player can confess (`dragon` +5), bluff (needs `spirit` ≥ 5) or stay silent (`dragon` −5).

## Legendary weapons and palace upgrades

**Decision:** the Dragon Palace offers upgrade levels 4 and 5 through Master Tie's forge, paid with `cold_iron` rather than pearls. `cold_iron` is strictly reserved for master forges (`+4`/`+5`), so ordinary shops (`+1`–`+3`) always charge pearls and never consume cold iron. The Treasury's pieces can each be gained by Trust (`dragon` ≥ 40 and clearing the Trench ruins for Scout-Captain Lin), by Trial (defeating the Vault Warden), or by Theft at any time (`dragon` −60).

**Changed by the work plan (tasks 4 and 5):** levels 4 and 5 now cost pearls as well as the act's material, and each master forge takes only its own: `cold_iron` at the Palace Forge, `star_silver` at the Cloud Market, `furnace_ore` at the Furnace. The main path gives one of each, so reaching +5 needs side content. Upgrade prices follow the item (max(25, base price × 0.3 × level), to the nearest 5 pearls), and a master forge can move an item's upgrades to another item of the same kind for a quarter of their price.

**Changed by the work plan (task 7):** side content now changes boss fights. Every main boss has one weakness found in side content: it loses an attack, or hits softer, while the player has done what the weakness asks (the table is in `data/enemies/` and the location documents). Three allies fight in one boss fight each: Fisher Gao against the Catfish, one of Elder Xu's rogues against the Thunder General, and the retired star against Erlang Shen. An ally draws some blows and deals modest damage, and cannot win alone. Old Iron and Hunter Yao join the last stand. A region's side content gives at least 40% of its main quests' essence; `tools/economy.py --audit` checks this and the five kinds of reward.

**Changed in milestone 7:** the Treasury's three weapons became the four Regalia of the Four Seas from [The Ascent](the_ascent.md). A gift taken in trust is a point of the Dragon Palace's debt.

## Lead to the Sky World

**Decision:** once the sea is steadied, the ruler of the East Sea and the `sky_chart` in The Treasury point toward Heaven's Southern Gate and the Cloud Market, setting up the Sky World's withheld-rain story.

## The drought is a bribe, not only weather

**Decision:** a clerk in Heaven's Ministry of Rain, "third desk", sells places in the queue for rain. Magistrate Fang of Millet Cross has sent him 200 sacks of grain and got nothing. The player can find the receipts under the granary (`sky.rain_receipts`).

**What it sets up:** the sky world's question is who withholds the rain. The clerk is a small part of the answer, not the whole of it. Two ground clues lead there, the receipts and the cloud stele at White Bone Hall (`sky.stele_read`). Both flags are set but not yet used.

## The bandits are farmers

**Decision:** the gang at Horseshoe Quarry are people Fang turned off their land, led by the plough horse the town voted to eat. `plain.grain.outcome` is 1 for fight, 2 for talk and 3 for trick. In the talk outcome they come home.

## The White Bone Lady had a name

**Decision:** she was Bai Lian, who froze sixty winters ago after three doors at Lantern Pass stayed shut. Wukong's three blows, from the old story, broke her disguises, and he left her unburied. The second stone's cracking woke her. `ridge.faces.outcome` is 1 for fight, 2 for talk and 3 for trick.

**What it sets up:** the seven people she took are alive in every outcome. In the trick outcome she is in the player's mirror (`bone_mirror`), which could become the first transformation artifact.

## The court speaks in a literary voice

**Decision:** officials of the Dragon Palace speak formally, in balanced phrases and with humble titles. Everybody below stairs speaks plainly, like the rest of the game. General Yin despises the court's style, and the King drops it when he means something.

**Why this answer:** the court has been talking beautifully about a problem that nobody is fixing. The player can hear that before anyone says it. The details are in [Dragon Palace city](locations/dragon_palace.md). The Celestial Court should have its own version, colder and more bureaucratic.

## Heaven arrests the monkey, and the monkey chooses how

**Decision:** Captain Lei comes to the mountain once the sea is settled. Going quietly costs the regalia (kept as evidence) and a favor to Heaven, and gives a trial summons; fighting wins Lei's cloud and a warrant; refusing leads up the new Hermit's Cliffs to the cloud somersault and a quiet arrival at the Rogue Camp. Losing to Lei counts as going quietly. Players without a cloud get one from Groom Ma or Elder Xu's camp.

**Why this answer:** each route shows off a different piece and a different part of Heaven, and none of them locks anything away.

## The rain is withheld by procedure, and helped along by the Thunder General

**Decision:** the Ministry of Rain's decree gives rain only to lands at the head of its queue, and the monkey's lands were never put in it. Lord Shu keeps the decree hidden, Taibai Jinxing knows, and the Thunder General has been herding every rain-cloud into his Granary "until the queue is cleared". The third-desk clerk from Millet Cross's receipts is Clerk Bo, who misfiled the town's petition nine years ago and has not slept since.

**The endings** (`sky.rain.outcome`): 1, **Expose**: clear yourself at the trial and present the decree; Taibai is disgraced and the queue dissolved. 2, **Bargain**: take Taibai's title and rain, four points of Heaven's debt. 3, **Rebel**: with the herding orders the Rogue Camp joins you, and you open the Granary over the Thunder General; Heaven −40 and the warrant at 3. Each sets `world.rain`.

## The trial counts what the player did

**Decision:** charges are the seas (always), each stolen piece worn, a warrant of 2 or more, and missing peaches. Defences are the decree (−2), the herding orders, Old Star Ling's and Groom Ma's testimony, having come quietly, and the Phoenix-Feather Cap given in trust (−1 each). At 0 or below the monkey is cleared; otherwise Erlang Shen is the sentence, as a formal duel with one rematch for someone who won the sea's Trial of Arms, and as an ambush for anyone else. Beating him clears the player too.

**Why this answer:** every route through the sky leaves something to bring to the trial, and a player with no case can still fight their way out.

## Heaven speaks like the Dragon Palace, but colder

**Decision:** Heaven's officials (Taibai, Lord Shu, Censor Wen, Treasurer Qian) talk in procedure and ledgers rather than poetry. The groom, the clerk, the rogues and the petitioners speak plainly.

## Patrons call in their debts at the end of each chapter

**Decision:** built as *Patrons and Their Price* describes, with the details in its "In the game" section. The chapter ends are the two main quests' completions, counted when the player next comes home. The deserter's clever answer waits for the hair clone.

## The Yellow Plains are the Cracked Plain, after the sky

**Decision:** the Reckoning's third region is not a new map. Millet Cross is the town under siege, the Dry Canal holds the refugee column, and the Ten Thousand Graves and the Gate of Shadows open off the plain's east edge. Only the Burning West is new.

**Why this answer:** the player comes home to a place they know and sees what the war did to it. The design's rule, that state changes occupants rather than maps, points the same way.

## The Underworld's list, and when it takes

**Decision:** Bailiff Hei of the Fifth Court reads the list on the mountain's south path once the rain is settled. Takings fall on night 10, at the Burning West's end and on night 60; the hundredth night takes everyone still marked. The order is the young monkey, the scout, then Grandmother Mo, each named one chapter ahead. A name can be bought back from the Underworld's ferryman at Gao's landing (the hermit's coin, a regalia piece or 1,000 pearls) or begged from a patron through Old Ape (3 debt and a garrison). Settling the Register in any way ends the list.

**Why this answer:** the design asks for a taking at each chapter end, but the Yellow Plains end at the Register, which ends the list. The sixtieth night keeps the third taking real for a player who goes west first. The hermit's coin is the charm already in his clearing, so the price is something the player has been using.

## The Iron Fan Widow comes home

**Decision:** the Widow who hunted the monkey through Heaven for the clans is the same Iron Fan Widow who holds half the palace. She remembers it, and does not hold it against anyone who keeps the west out of the war.

## The Macaque has been the monkey king's double all along

**Decision:** the burned salt caravan on the Ash Road and the emptied seed store at Millet Cross were his. The witnesses are Wagoner Ruo and Auntie Sui; the proof is the clans' hunters' report, which shows two sets of tracks, one with six toes. Shown to Grandfather Jiao at Banana Leaf Market (or on the mountain, if the market burned) with a living witness, it lowers infamy by 20. Ruo dies at the Burning West's end unless sent to the mountain; Sui dies if the siege still stands when the Register is settled. He shows himself on the palace steps once the west is decided, as a shade that fights with the player's own habits.

**Why this answer:** the rumours he spreads arrive with the list (infamy +15), so the player feels the injustice before they can prove it.

## The Burning Night: whichever place the player reaches first

**Decision:** after the shade falls, both the mountain and Stone Ferry are attacked, and the first one the player enters is the one defended. A burned ferry loses Bixi for good, and the elder the player helped less: Elder Qiao if the river was settled Widow Lan's way, otherwise Widow Lan. An overrun mountain loses its treehouses and Old Whisker, who is carried off and only comes home if the Macaque falls. The mountain holds alone with a watchtower, a garrison or four fighters.

## Judge Cui and Clerk Lu

**Decision:** the judge of the dead is Judge Cui of the Fifth Court, who still sees the seventy-two blots Wukong left in her Register. The trick needs Clerk Lu, a ghost clerk who died of his own spelling mistake and knows where the brush is kept; she erases him for it. The bargain's price is chosen from Old Ape, Grandmother Mo, Elder Qiao, Widow Lan and the hermit.

## The last stand is fought on the mountain the player knows

**Decision:** there is no separate siege map. The waves come at the waterfall, a new great hall on the mountain's west side, and the cave; the last is always the Macaque beside the stone chair. The player always survives: falling in a wave loses that place, and the Macaque waits to be fought again. A tricked Underworld gives its strength to him (the Unwritten Macaque) instead of attacking.

**Why this answer:** the plan rules out failing the game, and the design asks for losses that are earned. The keepers of the three places (the scout, Old Ape, Grandmother Mo) are the faces the player has known since the first minute.

## The ruler of the mountain at the end

**Decision:** the epilogue names the player Heaven's or the sea's vassal king at 6 or more debt, an ally at 1 to 5, and a free king with no debt to either.

## Nobody asks about what they have not heard of

**Decision:** a line that assumes the player knows something is shown only once the game has told them, through a `know.*` flag (`know.catfish`, `know.horse`, `know.vote`, `know.lock`, `know.hu`, `know.fleet`, `know.admiral`, `know.rain`, `know.queue`) or an existing one. Players who have not been told get a different line that finds it out: Scribe Wen explains why apologies are in demand before the catfish question, Auntie Sui is asked who leads the quarry, the giant clam gives one free sample, Lord Shu looks the mountain up in the queue, and Taibai Jinxing has nothing to offer until the player has heard about the rain. A choice that carries a `locked` label hides behind `shown` conditions instead, so that a secret is not printed greyed out. Quest hooks fill in the flags for saves made before them, when the player next enters the map.

**Why this answer:** the game lets the player go anywhere in any order, so dialogue cannot assume the order the story was written in.
