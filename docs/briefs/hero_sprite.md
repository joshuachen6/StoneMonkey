# Brief: the hero's sprite

For an artist replacing the Stone Monkey's sprite (task 16 of `docs/work_plan.md`). Today the hero is the Jianghu pack's warrior monk with a monkey head stamped on and a tail drawn behind him (`tools/make_sprites.py`, `monkey()`). Players notice it first. This brief lists everything the game needs from a replacement. Do not change the game to fit the art: the numbers below come from the code and data.

## What the game draws

Every sheet is a PNG in `assets/sprites/stone_monkey/`, listed in `assets/sprites/index.json` with its cell size, frame count and foot point.

- **Columns** are frames, left to right.
- **Rows** are the 8 facing directions, top to bottom: south, south-east, east, north-east, north, north-west, west, south-west (`direction8` in `src/logic/types.h`: 0 is south, then counter-clockwise on screen). West-facing rows may be mirrors of the east-facing ones.
- **Art scale:** sheets are drawn at 2 picture pixels per game unit (`ART = 2`). A logic tile is 16 units, so 32 picture pixels.
- **Foot point:** the pixel in each cell that sits on the ground. The game places this pixel at the character's position; the shadow is drawn there.

| Sheet | Cell (px) | Frames | Foot (x, y) | When it plays | Timing |
| --- | --- | --- | --- | --- | --- |
| `idle` | 40 | 4 | 20, 38 | Standing still, and eating a peach while still | One frame every 12 ticks (60 ticks a second), looping |
| `walk` | 40 | 6 | 20, 38 | Walking and sprinting; eating while moving | A step counter rises 2 a tick walking and 3 sprinting; one frame every 13 steps, looping |
| `attack` | 72 | 10 | 36, 58 | Light staff strike (`player_light`) | Spread over windup 8, active 5, recovery 14 ticks (see below) |
| `special` | 72 | 16 | 36, 58 | Heavy strike (`player_heavy`: 20 / 6 / 26) and the growing staff (`growing_staff`, `growing_staff_long`: 14 / 10 / 24) | Spread the same way |
| `qinggong` | 72 | 14 | 36, 58 | Dodge (frames 3 to 11 over 24 ticks), the cloud somersault, the staff vault (frames 3 to 11 over 34 ticks, lifted up to 34 units), and the hair-clone afterimages | Frames 0 to 2 and 12 to 13 are not shown today |
| `hurt` | 56 | 6 | 28, 48 | Flinch after a hit (16 ticks); longer stuns hold the last frame while sparks circle the head (30 units above the feet) | All 6 frames over 16 ticks |
| `death` | 56 | 8 | 28, 48 | Death | One frame every 8 ticks, holding the last |

**Attack timing** (`attackFrame` in `src/presentation/view.cpp`): frame 1 up to 40% of the frames plays during the windup; the strike frames, 40% to 60% of the sheet, play during the active ticks; the rest play during the recovery. A second cut of a multi-hit attack goes back one frame during the gap. The strike frame should be the one where the staff is fully out, so that the picture matches when the blow lands.

**Other things drawn over the hero, which need room in the cell:** a peach held above the head (38 units up while eating), the staff growing across a gap during a vault, a white cloud under the feet during the somersault, a coral tint when hurt, and blinking while invincible.

## Style

- **Palette rule:** keep to the Jianghu pack's ramps, three shades per material with a dark ink outline (`#` ink in `make_sprites.py`). The robe uses the red ramp `e07b5f c8483a 8e2f2a`; the fur uses `a5705a a8772f d8a84a`; the golden band is the pack's gold. Other monkeys reuse the sheet with swapped ramps (tribe, old, white monkeys), so robe and fur must stay separate, flat-shaded colour ramps that can be recoloured.
- **Match** the Jianghu heroes, especially the warrior monk (`heroes/monk`) and the swordsman, in proportions, outline weight and how far the staff reaches. Feet sit on the cell's foot point in every frame.
- **Silhouette:** the golden band and the tail should read at 1× zoom; the tail must not hide the feet.
- **Licences:** the result may ship inside the game, but the Jianghu and Immortal Peaks art may not be shared or resold as assets, and the Immortal Peaks art may not be used to train machine-learning models.

## Sprites the code refers to without a source

| Sprite | Where | Note |
| --- | --- | --- |
| None | | Every sheet the code asks for (`idle`, `walk`, `attack`, `special`, `qinggong`, `hurt`, `death`) exists. There is no eating, cloud-riding or vaulting sheet: those reuse `idle`, `walk` and `qinggong`. |
