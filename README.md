# Stone Monkey

A top-down action RPG after *Journey to the West*: the three ground regions, the full Sea World (Upper Sea and Deep Sea), the Sky World (Outer and Inner Heaven) of `Stone Monkey game plan.md`, and the Reckoning, the last act, from `docs/the_reckoning.md`.

- **The ground:** Flower Fruit Mountain, the Stone Ferry region, the scroll map with ambushes, and the quest *The Stolen River*.
- **The Cracked Plain:** Millet Cross, the Cracked Fields and Horseshoe Quarry, with the quest *The Empty Granary* and a side quest.
- **White Bone Ridge:** Lantern Pass, the Sword Graves and White Bone Hall, with the quest *Three Faces*, a boss with three faces and a side quest.
- **The Upper Sea:** Water Curtain Cave, Coral Shallows, Pearl Village and the Drowned Fleet, with currents, the quest *The Pearl Tax* and two side quests.
- **The Deep Sea:** The Trench, Dragon Palace city and The Treasury, with deep pillars, three possible sea rulers (*The Weight of the Sea*), the deserting crab (*Out of Shell*), the Regalia of the Four Seas gained by Trust, Trial or Theft, and the Vault Warden boss.
- **The Sky:** the arrest and three ways up (*The Arrest*), the Hermit's Cliffs, the Southern Gate, Cloud Market, Rogue Camp, Drifting Isles and Thunder Ministry in Outer Heaven, and the Celestial Court, Peach Garden, Ministry of Rain, Heavenly Stables and Hall of Judgment in Inner Heaven. The cloud sea, drifting clouds, the cloud somersault, water against lightning, Heaven's warrant, the trial, and *The Withheld Rain* with three endings. Two bosses: the Thunder General and Erlang Shen.
- **Patrons:** gifts from Heaven and the Dragon Palace are debts, called in at the end of each chapter; the demon clans' infamy and their hunters.
- **The Reckoning:** the Underworld's list of a hundred nights (*The Hundred Nights*), the Burning West (the Ash Road and its lava, Banana Leaf Market, the Palace of the Iron Fan, the Furnace) and *The Sworn Brother*, the Burning Night, the Yellow Plains (Millet Cross besieged, the refugee column, the Ten Thousand Graves, the Gate of Shadows) and *The Register of Death*, and the last stand on Flower Fruit Mountain against the Six-Eared Macaque, who copies how the player fights. An epilogue tells who lived. Bosses: the Bull Demon King or the Iron Fan Widow, Judge Cui, and the Macaque.

All main quests can be solved in multiple ways. There are fifty-one kinds of enemy and eleven main bosses (seven before the Reckoning; the Bull Demon King and the Iron Fan Widow count as two, though a player fights only one of them).

## Build and play

Needs CMake 3.20 or newer, a C++17 compiler, and an internet connection for the first build (raylib, Dear ImGui and rlImGui are downloaded at fixed versions).

    cmake -B build
    cmake --build build -j
    ./build/stone_monkey

Without the debug tools: `cmake -B build-release -DSM_DEBUG_TOOLS=OFF`. `cmake --install build-release --prefix <folder>` makes a folder that runs on its own.

## Controls (all can be changed in Settings)

| | Keyboard and mouse |
|---|---|
| Move, sprint | WASD, Left Shift |
| Light attack, heavy attack | J or left button, K or right button |
| Dodge (sprinting with the cloud somersault: ride a cloud) | Space |
| Eat a peach, growing staff | R, F |
| Interact, menu, pause | E, Tab, Esc |
| Fullscreen | F11 |

Controllers also work; the game shows their button names once one is used.

Saves and settings are in `~/.local/share/stone-monkey` (Windows: `%APPDATA%\StoneMonkey`, macOS: `~/Library/Application Support/StoneMonkey`). `STONE_MONKEY_SAVES` selects another folder.

Settings also has the difficulty: Easy, Normal or Hard. It can be changed at any time, also during a game; the numbers are in `data/difficulty.json`.

## Where things are

- `docs/locations/`: a design document for every location. `docs/story_decisions.md`: settled story points.
- `data/`: attacks, enemies, items, shops, quests, dialogue. All text is in `data/text_en.json`.
- `maps/`: Tiled maps. **Edit them in Tiled**, or with a one-off script that only appends objects to existing layers. `tools/make_maps.py` laid them out once and now only writes maps that do not exist yet, or one named with `--overwrite <map id>`, which loses that map's edits. Every build holds edited maps to the layout rules the generator checked: everything can be reached, exits can be stepped into, encounters can be walked out of, nothing stands over the cloud sea, and the promises in `data/map_rules.json` (ways in, closed routes, 20 × 12 fighting spaces).
- `src/logic/`: the whole game without graphics. `src/presentation/`: drawing, sound, input, screens. `src/debug/`: the debug panel.
- `tests/`: `ctest --test-dir build`. Every build also checks the content and stops on a missing text, item or quest stage.
- F1 opens the debug panel (teleport, spawn, flags, slow motion, single steps), F2 shows hitboxes. Saving a file in `data/` reloads it in the running game.

The art has 32 pixels to a tile and is drawn on a 1280 by 720 picture. The game itself measures in units of a sixteenth of a tile, so speeds, ranges and saves do not depend on the size of the art. Maps are measured in picture pixels, and the loader converts them.

To make the assets again (Python with Pillow and NumPy, plus ffmpeg), unpack both art packs and run, in this order:
`tools/make_sprites.py <Jianghu folder> <Immortal Peaks folder>` (which uses `tools/sea_art.py`, `tools/ground_art.py`, `tools/extra_art.py`, `tools/sky_art.py` and `tools/reck_art.py`), `tools/make_maps.py <Jianghu folder>` (which uses `tools/ground_maps.py`, `tools/sky_maps.py` and `tools/reck_maps.py`; it writes only maps that are missing, so it leaves the edited maps alone), `tools/make_audio.py`.

## A Windows download

`tools/package_windows.sh` builds `dist/StoneMonkey-Windows.zip` on Linux: the game cross-compiled with zig (installed from PyPI into `build-windows/`, nothing system-wide), with its data, art, maps, licences and a player's readme (`tools/windows_readme.txt`). Players unzip it and run `Stone Monkey.exe`; Windows 10 or 11, nothing to install. `dist/` is not committed, because the zip holds the art.

## Licences

- Art: **Jianghu** and **Jianghu: Immortal Peaks**, both by yusufkrtp, partly recoloured and combined. Their licences (`assets/JIANGHU_LICENSE.txt`, `assets/IMMORTAL_PEAKS_LICENSE.txt`) do not allow redistributing the assets, so `.gitignore` leaves out `assets/`, `docs/locations/maps/` and the zips. The second also forbids using the art to train AI models.
- A fresh clone therefore has no `assets/` folder. Copy it from another computer, or build it as described above; `assets/fonts` (Fusion Pixel, 10 and 12 pixels) has to be copied by hand.
- Font: Fusion Pixel by TakWolf, SIL Open Font License (`assets/fonts/OFL.txt`).
- Sound and music are generated by `tools/make_audio.py`.
