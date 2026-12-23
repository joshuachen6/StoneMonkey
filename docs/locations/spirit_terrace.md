# Spirit Terrace

**Kind:** wilds and ruin · **Region:** ground, its own region after the river · **Map file:** `spirit_terrace`, 72 × 56 · **Music:** mountain · **Status:** built

(Labelled map: drawn once the map is built.)

The ruined school on the Mountain of Mind and Heart, where Wukong learned his arts, and was sent away for showing them off. His old schoolmates still live among the ruins. Each keeps one thing the Patriarch taught, and none of them has forgiven the monkey for the school's closing.

## Purpose

- **Story:** the player is a second stone monkey, and here everyone takes them for the first. The place asks what the player owes for someone else's pride.
- **Side content for act 1:** the river has no side quests of its own. Spirit Terrace gives the first world three, before the Cracked Plain.
- **Teaching:** the growing staff as a tool. The terrace is built across gorges and over high bells, and the staff reaches what feet cannot.
- **Ties:** the hermit (he was the school's gatekeeper and still has its coin), the cloud somersault (taught here, and a reason to come back in act 3), and the hair clones (see Open questions).

## In the game

Opens in act 1, once the player has the growing staff (from the Catfish Demon). Level on arrival is about 4.

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| The Three Hundred Steps, `to_scroll` | Guarded: bandits loot the lower terraces and mountain tigers prowl the steps | Scroll map |
| The back gate in the pine grove | Hidden: knock three times at night (the old riddle of the three knocks) | The Patriarch's rooms, behind the lecture hall |
| The broken bridge over the gorge | Power: the growing staff vaults it | The bell tower and the east terraces |
| The gorge, `bridge_out` | Power: the growing staff vaults the gorge where the bridge fell | The bell tower |

It appears on the scroll map when a rumour names it (see Leads) or when the player's marker passes the foot of the mountain, north-west of the hermit's clearing.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Brother Ming, `brother_ming` | The school to stay closed, so that no one is taught what Wukong was taught | The eldest pupil. Guards the lecture hall. The optional elite |
| Sister Lan, `sister_lan` | To reopen the school and take pupils again | The youngest pupil. Gives *The Lecture Hall* |
| The old sweeper, `sweeper` | The steps clear, as they were when there was a school | Gives *Sweeping the Steps* |
| The bell-keeper, `bell_keeper` | Someone to ring the third-watch bell, which he can no longer reach | Gives *The Three Knocks* |
| The hermit, by letter | To be left out of it | His coin opens one door; see How it changes |

### Side quests

**The Lecture Hall** (conflict: Ming against Lan). Ming will not let anyone into the hall where the Patriarch taught. Lan wants it open.

| Way | What the player does | Outcome |
| --- | --- | --- |
| Fight | Challenge Ming in the courtyard and beat him | Ming yields and leaves the terrace; Lan reopens the hall |
| Talk | Show Ming the hermit's coin (the school's gate token), which proves the Patriarch let a pupil go in peace once | Ming opens the hall himself and stays to teach |
| Trick | Ring the third-watch bell from the tower (after *The Three Knocks*) so that Ming believes the Patriarch has come back | Ming waits at the gate all night; Lan slips the player inside. Ming is shamed and stays bitter |

Reward: in the hall, the lesson of the staff that grows further. **Power, stronger:** the growing staff reaches 50% further, in fights and in the world.

**Sweeping the Steps.** Clear the tigers from the Three Hundred Steps and the bandits from the lower terraces. Reward: 300 essence and the sweeper's straw bracelet. **Unique charm:** each enemy defeated gives back 15 stamina, an effect no shop item has.

**The Three Knocks.** The bell-keeper repeats the riddle the Patriarch set Wukong: three knocks on the head, hands behind the back, the back gate. The player must knock three times on the back gate in the third watch of the night. Behind it are the Patriarch's empty rooms. Reward: 250 essence; the schoolmates, whoever is still on the terrace, come to the last stand. **Ally:** +2 allies, or +1 if Ming left.

Together: a power, a unique charm and an ally, three of the five kinds.

### Enemies

| Group | Who | Notes |
| --- | --- | --- |
| `steps_low`, `steps_high` | `tiger` groups | On the steps; never return once *Sweeping the Steps* is done. Tigers, not grave wisps: the wisp is a Reckoning enemy, and a weaker copy would be a second new type |
| `terrace_looters` | `bandit` ×2, `bandit_archer` ×2 | The lower terraces |
| `brother_ming` | Brother Ming, elite | The one new enemy type. Fights as the school taught: the same light and heavy blows as the player, and he steps aside from a swing he sees coming. 260 health. Sprite: `old_monkey` |

Ming is optional and counts toward no boss total. He fights only in the Fight way of *The Lecture Hall*.

### Rewards

| Where | What | How to get it |
| --- | --- | --- |
| *The Lecture Hall* | The growing staff reaches 50% further | Any way |
| *Sweeping the Steps* | 300 essence, the sweeper's straw bracelet | Clear the steps and the terraces |
| *The Three Knocks* | 250 essence, schoolmates at the last stand | Knock at night |
| Beating Ming | 350 essence, 40 pearls | The Fight way |
| `bell_chest` | 40 pearls, 2 peaches | The bell tower, across the broken bridge |

The terrace's side essence comes to 550, or 900 with Ming, against the river's 1,200 main-quest essence.

### How it changes

- **The Lecture Hall, talk:** Ming teaches in the hall; pupils (village children) appear on later visits.
- **Fight:** Ming is gone; Lan teaches alone and is overworked.
- **Trick:** Ming stays at the gate and will not speak to the player again.
- **Act 3, with the cloud:** the ridge stele in the Patriarch's rooms can be read once the player has the cloud. It names the somersault. Reading it is lore only.
- **The Reckoning:** if the schoolmates are allies, they count toward the last stand. The terrace itself does not change at the finale.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The lecture hall on its terrace, with the bell tower across the gorge |
| Three ways in: guarded, hidden, power or favor | Yes | The steps, the back gate, the staff across the gorge |
| Conflict with a character on each side | Yes | Brother Ming against Sister Lan |
| Open fighting space, 20 × 12 | Yes | The courtyard before the hall |
| Safe spot | Yes | `terrace_shrine`, beside the sweeper's hut at the top of the steps |
| Secret | Yes | The Patriarch's rooms behind the back gate, and the ridge stele |
| Lead to another place | Yes | Lan names the Cracked Plain's drought; the bell-keeper names the hermit |

**Found without a guide:** the hermit says "I kept a gate once, on a mountain that thought too much of itself", and Old Ape remembers that the first monkey crossed the sea to a school on the Mountain of Mind and Heart. Either rumour puts it on the scroll map.

## Proposals

Not built. What would close the gaps above.

- **Hair clones here.** The plan's hair clones come from a teacher. The Patriarch's rooms are the obvious place to learn them. This needs a new power (a clone that draws minions' attention for a few seconds, and a diversion in the world), which is more than this task's quests need.

## Open questions

- **Should the hair clones be learned here?** If yes, *The Three Knocks* would teach them instead of bringing allies, and the power would need building (task 8 adds at most one enemy type, but it says nothing about powers). If no, the growing staff's longer reach is the terrace's power.
- **Is the hermit the Patriarch?** This draft keeps him the old gatekeeper, which leaves the Patriarch gone. The novel has the Patriarch send Wukong away and forbid him to say who taught him.
