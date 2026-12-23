# Brief: sound and music

For a composer and sound designer replacing the game's audio (task 16 of `docs/work_plan.md`). Every sound and track today is synthesized by `tools/make_audio.py`. This brief lists everything the game plays, from `src/presentation/audio_events.h`, the menu clicks in `src/presentation/ui.cpp`, and the music each map asks for. Replacements keep the same file names: `assets/sounds/<name>.wav` and `assets/music/<name>.ogg`.

**How sounds play.** Most combat sounds get a random pitch between 0.94 and 1.06. Enemy sounds are quieter with distance and silent off screen. None of the sound effects loop. **How music plays.** Every track loops, and a change of track fades out over about 0.6 seconds before the next starts. Loops must join without a click.

## Sound effects

★ marks the ten that players hear most.

| Sound | Plays when | Length today (s) | Mood |
| --- | --- | --- | --- |
| ★ `swing` | The light staff strike; an enemy's ordinary blow (lower pitch) | 0.16 | Quick air whoosh |
| `swing_heavy` | The heavy strike | 0.30 | Heavier, longer whoosh |
| `staff` | The growing staff, the staff vault, gaining a power | 1.08 | The staff stretching: a rising metallic ring |
| ★ `hit` | The hero lands a light blow | 0.14 | Solid wooden thud |
| `hit_heavy` | The hero lands a heavy blow (over 18 damage) | 0.30 | Bigger thud with a crack |
| `block` | A shielded enemy blocks; an upgrade at the forge; the golden mail shrugs off lightning | 0.18 | Metal clang |
| `stagger` | An enemy staggers | 0.37 | A heavy stumble, an opening |
| ★ `warning` | An enemy begins an attack | 0.21 | Short, clear alert; must cut through a fight |
| `warning_big` | An enemy begins a marked attack; a boss changes phase; Heaven's warrant rises | 0.70 | A louder, longer alarm |
| `slam` | An enemy's ground attack lands (circles, rings, crosses); a boss phase change on land; landing after a fall | 0.60 | Low ground impact |
| `throw` | An enemy fires a projectile | 0.14 | Small whip or flick |
| `splash` | Water projectiles, something surfacing, a boss phase change at sea, travel at sea, a tide current moving, the ebb wave | 0.50 | Water |
| ★ `hurt` | The hero is hit; burned by lava | 0.22 | Short pained grunt or impact; must not tire |
| ★ `dodge` | The hero dodges; a petal projectile; an enemy sidesteps | 0.22 | Light rush of cloth and air |
| `cloud` | The cloud somersault | 0.50 | Airy lift |
| `blink` | An enemy teleports | 0.10 | Small magical pop |
| `zap` | The hero is stunned by lightning | 0.20 | Electric crack |
| `fall` | The hero falls into the cloud sea | 0.90 | Falling whistle |
| `eat` | Eating a peach | 0.35 | A bite |
| `heal` | The peach heals | 0.56 | Soft rising chime |
| ★ `enemy_die` | An enemy is defeated | 0.40 | Short release; not gory |
| `death` | The hero dies | 3.00 | Mournful, final |
| ★ `pickup` | An item is gained | 0.22 | Bright small chime |
| `coin` | Pearls gained; something bought | 0.25 | Pearl or coin clink |
| `level_up` | A level gained; a stat point spent | 2.00 | Triumphant short fanfare |
| `quest` | A quest stage changes; a place is found on the map; a signal is answered | 1.48 | A gentle "noted" phrase |
| `shrine` | Resting at a shrine | 2.50 | Calm bell or gong |
| `ambush` | An ambush; a scripted fight begins | 2.00 | A sudden drum hit and rise |
| `travel` | Opening the scroll map; travelling on land | 0.90 | Unrolling paper, a step onto the road |
| `tide` | The tide turns at sea | 1.30 | A slow surge |
| `fizzle` | A power fizzles; a fire is doused | 0.45 | Hiss going out |
| `lava` | Lava flows on the Ash Road, or coins fall in the Treasury | 1.20 | Deep rumble with bubbling |
| `denied` | Not enough stamina; a refused action; a menu choice that is not allowed; goods confiscated | 0.25 | Soft low "no" |
| ★ `select` | Choosing in a menu; opening a chest; equipping | 0.09 | Crisp click |
| ★ `move` | Moving the cursor in a menu or between tabs | 0.04 | Very short tick; heard hundreds of times |
| `cancel` | Backing out of a menu | 0.10 | Softer click, falling |
| ★ `talk` | Dialogue text appearing, every 5 frames; pitch differs by speaker | 0.03 | Tiny voice blip; must not tire |

## Music

| Track | Plays when | Length today (s) | Loops | Mood |
| --- | --- | --- | --- | --- |
| ★ `travel` | The scroll map; also maps that ask for `battle` | 20.0 | Yes | Road music, steady and hopeful |
| ★ `mountain` | Flower Fruit Mountain, and every menu, dialogue and shop screen outside exploring | 25.3 | Yes | Home: warm, playful, a little wild |
| ★ `battle` | Ordinary fights, and for 5 seconds after | 14.5 | Yes | Driving percussion, tense but short-cycle |
| `boss` | Any boss fight | 13.3 | Yes | Heavier and grander than `battle` |
| `river` | Stone Ferry and the river | 21.8 | Yes | Flowing, folk instruments |
| `cracked_plain` | The Cracked Plain and the Yellow Plains | 23.4 | Yes | Dry, sparse, drought |
| `white_bone` | White Bone Ridge | 31.0 | Yes | Eerie, cold, hollow |
| `sea` | The Upper Sea | 29.1 | Yes | Open water, swell |
| `deep_sea` | The Deep Sea | 33.1 | Yes | Dark, slow, pressure |
| `palace` | The Dragon Palace and courts | 25.9 | Yes | Formal, ceremonial |
| `heaven` | Outer and Inner Heaven | 27.4 | Yes | Bright, airy, bureaucratic grandeur |

## Sounds the code refers to without a source

| Sound or track | Where | Note |
| --- | --- | --- |
| A `taken` event mapped to `warning_big` | `audio_events.h` | The logic never sends a `taken` event, so this line does nothing. The sound itself exists. |
| None missing | | Every sound file and track the code asks for exists in `assets/`. |
