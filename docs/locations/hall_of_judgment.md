# The Hall of Judgment

**Kind:** lair, boss · **Region:** sky, Inner Heaven · **Map files:** `hall_of_judgment`, 40 × 24, entered from the Isle of Judgment in `inner_heaven` · **Music:** heaven · **Status:** in the game

![Labelled map](maps/hall_of_judgment.png)

Censor Wen's court: a throne, two rows of pillars, Taibai speaking for the prosecution, Heaven's Champion waiting with his dog, and behind a locked door, the evidence vault.

## Purpose

- **Teaching:** everything the player did in the sky counts. The trial adds up charges and defences.
- **Story:** the trial of *The Withheld Rain*, and the Expose ending.
- **Mood:** formal, echoing and unfair, until it is not.

## In the game

### Ways in and out

| Way | Kind | Leads to |
| --- | --- | --- |
| `from_inner` / `to_inner` | Open | The Isle of Judgment |
| `vault_door` | Locked: force the latch at `vault_lock` (a major crime) | The evidence vault |

### The trial

Speaking to Censor Wen starts it. The court counts (`sky.trial.net`, through the `trial_tally` signal):

| Charge | Count |
| --- | --- |
| Disturbing the order of the seas | +1, always |
| Each stolen regalia piece worn | +1 |
| A warrant of 2 or more | +1 |
| Peaches missing from the Garden | +1 |

| Defence | Count |
| --- | --- |
| The Decree of Petitioned Rain, presented | −2 |
| The herding orders, carried | −1 |
| Old Star Ling's testimony | −1 |
| Groom Ma's testimony | −1 |
| Came quietly | −1 |
| The Phoenix-Feather Cap given in trust, worn | −1 |

At 0 or less the monkey is cleared: the regalia comes back with its upgrades and the warrant is struck. Presenting the decree then exposes the queue: Lord Shu is reassigned, Taibai is disgraced, and it rains (`sky.rain.outcome` 1). Above 0, Heaven's Champion is the sentence. A player who won the Trial of Arms in the sea fights him as a formal duel, with one rematch if they lose; anybody else is ambushed. Beating him clears the player; losing means a lost trial and the warrant at 3. The player may also ask for a recess and come back with a stronger case.

### People

| Who | Wants | Role |
| --- | --- | --- |
| Censor Wen | The law, followed exactly | Holds the trial |
| Taibai Jinxing | A quiet verdict | Speaks for the prosecution |
| Erlang Shen | A fair fight, if possible | Heaven's Champion. If the retired star testified, the star stands beside the monkey in the fight (240 health, a 16-damage blow every 100 ticks): fair, the star says, because the court brought a champion. If the rain decree was found (*The Misfiled Village*), Erlang has read it and fights without his cutting blow, and 30% softer |

### Enemies

Erlang Shen, boss, 1100 health, two phases: double cuts, a lunging thrust and the third eye's beam (both stun), then rains of swords on the player and his hound's charge.

### Rewards

`evidence_chest`: the confiscated regalia, for a player who takes it. `judgment_shrine`.

### How it changes

Taibai leaves when disgraced. The Champion does not fight twice once beaten.

## Plan checklist

| Requirement | Met? | How |
| --- | --- | --- |
| Landmark | Yes | The throne of judgment |
| Three ways in | No | One door; the vault has its own |
| Conflict with a character on each side | Yes | Taibai prosecutes; the player's witnesses defend |
| Open fighting space, 20 × 12 | Yes | The hall floor |
| Safe spot | Yes | `judgment_shrine` |
| Secret | Yes | The evidence vault |
| Lead to another place | Yes | The verdict settles the rain |

## Proposals

- **Witnesses on the floor.** showing the witnesses standing in the hall as they are counted.

## Open questions

- Should the trial list each charge and defence aloud instead of only the total?
