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

## Who remembers the lost pillar

Grandmother Mo saw Wukong climb out of the salt pool with it. The Ghost Admiral lost his fleet the same day, and knows the player's staff at sight.

## The forged summons is remembered

**Decision:** after the trick outcome the palace knows its seal was used, but not by whom. It is asking the merchants. `dragon` −15 stands for that suspicion, and in the Dragon Palace court the player can confess (`dragon` +5), bluff (needs `spirit` ≥ 5) or stay silent (`dragon` −5).

## Legendary weapons and palace upgrades

**Decision:** the Dragon Palace offers upgrade levels 4 and 5 through Master Tie's forge, paid with `cold_iron` rather than pearls. The three legendary weapons in The Treasury can each be gained by Trust (`dragon` ≥ 40 and clearing the Trench ruins for Scout-Captain Lin), by Trial (defeating the Vault Warden), or by Theft at any time (`dragon` −60).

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
