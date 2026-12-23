# The Ascent

**Kind:** chapter design, sea to sky · **Regions:** ground (Flower Fruit Mountain), sky (Southern Gate, Rogue Camp) · **Quests:** *The Arrest*, *Regalia of the Four Seas* · **Status:** in the game (milestone 7)

How the player reaches Heaven, and why the treasures they won in the sea matter once they get there. Heaven comes for the player, and what they carry decides how they are received.

## Purpose

- **Story:** turns the end of the sea chapter into the start of the sky chapter. Steadying the sea gets the player noticed.
- **Payoff:** the Treasury's legendary pieces were hard to get. In the sky, each one answers a specific danger, and how it was gained changes how Heaven treats the player.
- **Choice:** the player decides how to go up, which sets where they arrive and who their first allies are.

## The Regalia of the Four Seas

When Wukong bullied the four dragon kings, they gave him a staff, a coat of golden mail, a cap of phoenix feathers and a pair of cloud-walking boots. Afterward the brothers had a second set forged, and sent it to the Dragon Palace for safekeeping. That set is what the Treasury holds.

The four pieces fill the four equipment slots exactly: one staff, one armor and two charms. A player can wear all of them at once.

| Piece | Slot | Sent by | Starting values |
| --- | --- | --- | --- |
| Ebb-Tide Staff | Staff | East Sea | Weapon multiplier 1.5. Heavy attacks release a wave 3 tiles long that makes targets **wet**. |
| Golden Chain Mail | Armor | South Sea | Defense 40. Lightning cannot stun the wearer, and its damage is reduced by 30%. |
| Cloud-Stepping Boots | Charm | North Sea | The wearer can stand on air for 24 ticks after leaving solid ground, instead of everyone's 8. Falls cost a third as much. |
| Phoenix-Feather Cap | Charm | West Sea | +20 spirit. Celestial guards recognize it as dragon regalia. |

For comparison, the best ground staff is the iron staff (1.2) and the best ground armor is turtle-shell armor.

### How each piece pays off in the sky

| Piece | In combat | In the world |
| --- | --- | --- |
| Ebb-Tide Staff | Wet storm spirits cannot teleport or cast for 180 ticks. The wave puts out the Thunder General's charged pillars before they strike. | Douses the spark gates in the Thunder Ministry, opening its side route |
| Golden Chain Mail | The Thunder General's lightning attacks still hurt but no longer stagger | Walk through the lightning curtain that hides the Ministry's archive |
| Cloud-Stepping Boots | Survive being knocked off the edge in fights on drifting clouds | Cross gaps up to 2 tiles wide, which reaches three hidden isles in the Drifting Isles |
| Phoenix-Feather Cap | None | Changes how guards treat the player, depending on how it was gained (below) |

### How it was gained matters

Each piece remembers how the player got it from the Treasury: by trust, by trial, or by theft.

| Gained by | Heaven's view | Effect in the sky |
| --- | --- | --- |
| Trust | A gift from the Dragon King | Wearing the cap, the player counts as a dragon envoy. Minor crimes never raise the warrant above 1. |
| Trial | Won in a fair duel | Heaven's Champion offers a formal duel at the trial instead of an ambush, and allows one rematch |
| Theft | Stolen goods | Inner Heaven guards who see a stolen piece add 1 to the warrant. Each stolen piece worn at the trial counts as a charge. |

A dragon envoy in the Celestial Court asks for stolen pieces back. Returning one gives `dragon` +10 and removes that charge, at the cost of losing the piece. That is the side quest *Regalia of the Four Seas*.

## The Arrest

### What leads up to it

| When | What the player sees |
| --- | --- |
| Sea chapter starts | Rain stops falling on the ground. Brown patches spread across the scroll map. |
| Mid sea chapter | Prices in Stone Ferry rise by 20%. Elder Qiao asks who has angered Heaven. |
| Sea steadied | That night, celestial guards land on Flower Fruit Mountain with an arrest order |

The arrest needs `sea.story.done`. It is the only way the sky chapter begins.

### The guards

Guard Captain Lei and three celestial guards wait at the path fork, in the mountain's open fighting space. Lei explains the charge: a second stone monkey is disturbing the order of the seas. He offers to take the player up peacefully.

Lei throws lightning javelins. That makes this fight the player's first test of the regalia: the chain mail prevents the stun, and the wave from the Ebb-Tide Staff knocks the javelins out of the air.

### Three ways up

| Choice | How | Arrives at | Starts with |
| --- | --- | --- | --- |
| Go quietly | Accept the arrest | Southern Gate, as a prisoner | Warrant 0, trial already scheduled |
| Fight | Defeat Lei and take his cloud | Southern Gate, by force | Warrant 2, patrols already searching |
| Slip away | Refuse, leave by the cliff path, and learn the cloud somersault from the hermit | Rogue Camp, unknown to the court | Warrant 0, own cloud from the start |

Losing the fight counts as going quietly. The player wakes at the Southern Gate as a prisoner, and the game does not end.

The result is stored in `sky.arrival` as 1, 2 or 3.

**The hermit's test** for the somersault is a climb across the cliffs above his clearing, with gaps of 1 to 3 tiles. The Cloud-Stepping Boots make it easier but are not needed: every gap can also be crossed with the growing staff.

### Confiscation

Prisoners are disarmed. A player who goes quietly loses their regalia pieces to the evidence vault in the Hall of Judgment, but keeps all ordinary equipment. There are two exceptions:

- A player wearing the Phoenix-Feather Cap gained by **trust** keeps everything, as a dragon envoy.
- Pieces gained by **theft** are always taken, cap or not.

Confiscated pieces come back at the trial if the player is cleared, or can be stolen back from the vault earlier. That is the first side quest of the sky chapter, so the regalia becomes a goal instead of a lost reward.

The player also has no cloud of their own after going quietly. Getting one is the first main goal in the sky, before they can return to the ground.

## Rules

- **No piece is ever required.** Every gate a piece opens has another way through: a power, a favor or a hidden path. Every boss can be beaten without any regalia. The pieces should make sky bosses about 20 to 30% easier, not trivial.
- **The sky must reward each arrival.** Each of the three routes should show off at least one piece: the cap for going quietly, the mail and staff for fighting, the boots for slipping away.
- **Theft stays tempting.** It gets all four pieces earliest. The cost appears in the sky, not as a lock on content.

## Changes to the plan

| Area | Change |
| --- | --- |
| Combat | Attacks get an optional `element` field (`water` or `lightning`), and characters get two statuses: `wet` and `stunned` |
| Data | Items get an `origin` set when gained, stored in `sea.treasury.<piece>` as 0 (not owned), 1 (trust), 2 (trial) or 3 (theft) |
| Flags | `sky.arrival` (1 to 3), `sky.confiscated` (true or false) |
| Flower Fruit Mountain | The arrest is the event at the end of mountain stage 3. The cliff path behind the huts must exist by then. |
| Hermit's Clearing | The hermit teaches the cloud somersault. This adds to his role as the hair-clone teacher. |
| Milestone 7 | Adds Captain Lei, the arrest, the three arrivals and the evidence vault |

Lightning attack example:

```json
{
  "id": "lei_javelin",
  "shape": { "type": "lane", "length": 160, "width": 12 },
  "element": "lightning",
  "windup": 36, "active": 10, "recovery": 48,
  "damage": 22, "stun": 30, "cooldown": 180, "weight": 3
}
```

## In the game

What was built, and where it differs from the design above.

| Part | As built |
| --- | --- |
| The pieces | `ebb_tide_staff` (×1.8, wave 48), `golden_chain_mail` (defense 56, lightning guard, 30% lightning resist), `cloud_boots` (24 ticks on air, two thirds of a fall forgiven, 15% cheaper dodges), `phoenix_cap` (spirit +20, spirit on kills). They replace the Treasury's three old weapons; old saves are converted (save version 2). |
| Origins | `sea.treasury.<piece>`: 1 trust, 2 trial, 3 theft, and two more: 4 returned to Envoy Min, 5 reclaimed by the Dragon King after the player testified against him. |
| Elements | Attacks have `element` (`water` or `lightning`) and `stun`. The ebb wave wets enemies for 180 ticks; a wet enemy cannot start or finish a lightning attack. The wave also removes lightning bolts in its lane and douses objects with a `douse` flag. |
| `lei_javelin` | A thrown bolt rather than a lane, so that the wave can wash it out of the air. Damage 34, stun 30. |
| The cloud sea | A fourth collision value, Gap. Walking stops at the edge; anyone may stand on air for 8 ticks; a fall costs 15% of maximum health during a fight, 5% while no enemy is awake, and returns the player to the last firm ground (task 13). Enemies that are not flying or bosses fall for good. Drifting clouds (`cloud` objects, at least 3 × 3 tiles) carry whoever stands on them, and the player walks on them like ground. The feet stand on a cloud while a third of their width overlaps it. A cloud shimmers for the last 45 ticks of its pause, and an outline marks the other end of its path within 6 tiles. |
| The cloud somersault | Power `cloud`: sprint and dodge to ride a cloud about twice as far, for 12 spirit. On the scroll map it is fast, safe from ambushes, and the only way to the Southern Gate. |
| The arrest | Captain Lei waits at the mountain's path fork once *The Weight of the Sea* is complete. Losing the fight counts as going quietly. |
| The hermit | Teaches on the new [Hermit's Cliffs](locations/hermit_cliffs.md) above the mountain, not in the clearing: the climb itself teaches the cloud sea. |
| Confiscation | Each piece goes to `sky.vault.<piece>`, keeping its upgrade. A trust envoy loses only stolen pieces. The trial returns them; so does forcing the evidence vault. |
| The warrant | `sky.warrant`, 0 to 3, shown on the HUD in the sky. Guards fight at 2, golden guards at 3. A minor crime adds 1, but never above 1 for a trust envoy; a major crime always adds 1. Riding the cloud down lowers it by 1. Heaven at −50 sets it to 3. |

## Open questions

- Can one player own all four pieces? Theft takes all four in one break-in. Trust and trial might give one piece each, so honest players end with two or three. Is that the right balance?
  - **Answered:** every method can take all four. Theft gets them earliest; trust costs a point of debt each; the trial costs only the fight.
- Should the Ebb-Tide Staff's wave also work against fire enemies on the ground, so the staff matters when the player returns home?
  - **Open.** The wave wets anything; nothing on the ground reacts to water yet.
- What happens to the sea's ruler when Heaven arrests the player? The general might help the guards, or the heir might send a warning first.
  - **Open.** Nothing happens in the sea yet.
- Does the drought stop entirely when the rain story ends, or only after the player returns to the ground?
  - **Answered:** it stops when the rain story ends (`world.rain`). The ground does not show it yet.
