# Quality of Life Roadmap

Concrete quality-of-life improvements tailored to **Stone Monkey**'s existing engine (`src/logic/`), presentation layer (`src/presentation/`), and data files (`data/`). Everything here builds on the current `Game` / `Ui` / `View` separation so logic stays deterministic and testable without raylib.

---

## 1. Navigation & Exploration

### 1.1 Shrine-to-Shrine Fast Travel
- **Problem:** Large 128 × 128 and 112 × 96 regions (`upper_sea`, `deep_sea`, `stone_ferry`, `cracked_plain`, `white_bone_ridge`) require repeated backtracking to shops, quest givers, and region exits once a player has already cleared an area.
- **Proposal:** Record visited incense burners in `World::flags` (`shrine.<map>.<id> = 1`) when the player rests at one. Interacting with a burner opens a two-option prompt: **Rest** or **Travel to another burner** (listing discovered burners in the current region, plus discovered hubs once the player has visited them).
- **Files touched:** `src/logic/game.cpp` (`rest()`, `interact()`), `src/presentation/ui.cpp`, `data/text_en.json`.

### 1.2 Map Tab Landmarks, Exits & Shops
- **Problem:** `Ui::mapTab` (`src/presentation/ui.cpp`) currently plots only discovered location labels, gold shrine dots, and the red player dot. Players looking for a blacksmith, exit, or unopened side passage have to memorize layouts.
- **Proposal:** Add crisp, unobtrusive icons on the Map tab for:
  - Region/interior exits (jade diamonds)
  - Discovered shops/forges (gold coin/anvil markers)
  - Active pinned-quest objective region highlight (soft pulsing gold ring)
  - Optional toggleable legend and a compact **HUD corner minimap** setting (`Settings::minimap`, off by default or toggled with `M`).

### 1.3 Scroll Map Quick-Jump & Area Labels
- **Problem:** Travelling across the scroll map between Flower Fruit Mountain, White Bone Ridge, and Cracked Plain can trigger repeated low-level ambushes late in the game.
- **Proposal:**
  - Show the current travel-area name (`area.dust_road`, `area.high_road`, `area.autumn_hills`, `area.old_road` — already defined in `data/scroll_map.json` and `data/text_en.json`!) in a subtle banner on the scroll map.
  - Allow fast-travelling directly between already-discovered settlements from the Scroll Map (or suppress random ambushes in areas whose regional main quest is complete).

---

## 2. Inventory, Equipment & Shop UX

### 2.1 Side-by-Side Equipment Comparison Deltas (done, task 14 of the work plan)
- **Done:** `Ui::itemCard` compares with what is worn in the same place (for a charm, slot 1 while both slots are full), stat by stat and trait by trait: jade for better, coral for worse. Shown in the items tab and the shop.
- **Problem:** In `Ui::shop` and `Ui::itemsTab`, comparing a candidate weapon, armor, or charm against what is currently equipped requires flipping back and forth between rows.
- **Proposal:** In `Ui::itemCard()`, compute the stat difference against the currently equipped item in the same slot (`weapon`, `armor`, or least-impactful charm) and display inline colored deltas (e.g., `Defense 54 (+14)` in jade, `Multiplier 1.50 (-0.12)` in coral).

### 2.2 Explicit Charm Slot 1 / Slot 2 Picker (done, task 14 of the work plan)
- **Done:** Worn charms are marked [1] and [2]. With both slots full, choosing another charm opens a two-row picker in `Ui::itemsTab`; `Game::equip(id, slot)` fills the slot chosen.
- **Problem:** `Game::equip(id, 0)` automatically fills Slot 1 when empty, then always overwrites Slot 0 when both charm slots are full—forcing players to unequip Slot 1 manually just to replace it.
- **Proposal:** In `Ui::itemsTab`, label equipped charms `[1]` and `[2]` and allow choosing which charm slot to replace (e.g., pressing confirm on an unequipped charm when both slots are full opens a 2-row inline picker: *Replace [Charm 1]* / *Replace [Charm 2]*).

### 2.3 Upgrade Preview & Bulk Peach Purchase
- **Problem:** The shop Upgrade tab shows a generic note (`"Each upgrade adds 0.08 to damage."`) instead of the exact next-level numbers for the selected item, and buying 9 peaches requires 9 separate clicks.
- **Proposal:**
  - Render exact `Current → Next` values on the upgrade item card (e.g., `×1.72 → ×1.80`, `Defense 48 → 51`) plus current `cold_iron` count in the shop header when at a master forge.
  - Add a **Fill peaches** (`Buy max`) option or allow `Left`/`Right` quantity selection on stackable consumables.

---

## 3. Combat Readability & Feel

### 3.1 Soft Target Lock / Facing Assist
- **Problem:** On keyboard-only setups (without mouse aiming), melee swings and `growing_staff` use the last movement vector, which can miss circling enemies by a few degrees.
- **Proposal:** Add an optional **Combat Facing Assist** toggle in Settings (and/or a dedicated **Lock-on** bind) that gently biases attack facing toward the nearest awake enemy within ~60 px when no explicit mouse aim is provided. Keep `Bot` and deterministic replay tests unaffected by gating it in presentation/input.

### 3.2 Boss Stagger Bar & Phase Feedback
- **Problem:** Stagger (`Enemy::stagger / staggerMax`) is a core combat reward for heavy attacks and `growing_staff`, but players cannot see how close a boss or shielded elite is to staggering.
- **Proposal:** Add a thin 2 px gold stagger gauge directly beneath the boss health bar in `Ui::hud()` (and a subtle glint on shielded elites when stagger > 70%), giving clear payoff feedback for heavy swings.

### 3.3 Low-Stamina & Peach-Ready HUD Cues
- **Problem:** Getting winded (`Player::winded`) or sitting below 35% HP with peaches available is easy to miss during intense multi-enemy boss fights (Ghost Admiral, Vault Warden).
- **Proposal:**
  - Pulse the stamina bar border faintly in ochre while `player.winded` is true so players immediately understand why sprint paused.
  - Gently pulse the peach icon + keybind label (`[R]`) when `hp < maxHealth() * 0.35f` and `count("peach") > 0`.

---

## 4. Journal, Dialogue & Faction Clarity

### 4.1 Pin Active Quest to HUD (done, task 14 of the work plan)
- **Done:** Confirm on an open quest in `Ui::questTab` pins it (again to unpin); the reminder shows it while it is open. `Game::pinQuest` keeps it as a `pin.<quest>` flag, so it survives saving and loading (`tests/test_qol.cpp`).
- **Problem:** The top-right HUD quest reminder automatically shows the first open main quest (`openQuests(g)[0]`). Players exploring a side quest (`Out of Shell`, `Three Cold Lanterns`, `The Bell in the Barn`) or a different region's main quest cannot pin it to the HUD.
- **Proposal:** Allow pressing Confirm (`Enter` / `A`) on any open quest in the new scrollable `Ui::questTab` to pin it as the active HUD tracker (`World::flags` or UI state persisted in save).

### 4.2 Dialogue Backlog (History)
- **Problem:** Long literary exchanges in Dragon Palace Court or clue-heavy conversations (`Scribe Wen`, `Clerk Dou`, `Abbot Jing`) can be accidentally skipped if the player double-taps Confirm.
- **Proposal:** Keep a rolling ring buffer of the last 24 spoken lines (`speaker` + `text`) in `Ui`, viewable during `Mode::Dialogue` via a single keybind (e.g., `H` / `Select`) as a clean parchment overlay.

### 4.3 Faction Threshold Markers on Reputation Bars
- **Problem:** Key gameplay thresholds (`dragon <= -50` triggers city-wide hostility, `dragon >= 40` unlocks Palace trust/Vault access, `towns >= 15/20` unlocks persuasion checks) are invisible on the Character tab's bare `-100..+100` bar.
- **Proposal:** Draw subtle tick marks at `-50` (Hostile) and `+40` (Trusted) on faction bars in `Ui::characterTab`, plus a short tooltip/standing word (`Hostile`, `Wary`, `Neutral`, `Favored`, `Honored`) next to each faction score.

---

## 5. Saves, Settings & Accessibility

### 5.1 Manual Save Confirmation & Richer Slot Summaries (done, task 14 of the work plan)
- **Done:** Saving over a used manual slot asks *Overwrite Slot N?* first; the autosave never asks. The richer slot summary (quest name and pearls) is not done.
- **Problem:** Clicking a populated save slot in `Ui::slotScreen` immediately overwrites it without confirmation.
- **Proposal:** Prompt `Overwrite Slot N?` (`Confirm` / `Cancel`) when saving over a non-empty manual slot, and include the active main quest name and pearl count in the slot summary row.

### 5.2 Quick Retry Prompt After Defeat
- **Problem:** After falling in a boss arena (`Player::Dead`, 2.5 s fade), the player automatically respawns at the last incense burner with no quick option to reload their last manual save or see which burner they're returning to.
- **Proposal:** Keep the fast shrine respawn as the default, and show a concise `Returning to <Shrine/Map>...` subtitle (plus optional `R` to respawn immediately instead of waiting out the full 150-tick timer).

### 5.3 Live Audio Previews & High-Contrast Attack Telegraphs
- **Problem:** Adjusting Sound volume in Settings gives no immediate audio feedback until you close the menu, and red ground marks on dark/reddish floors (`granary_cellar`, `red_woods`) can be subtle for color-vision-deficient players.
- **Proposal:**
  - Play a soft test chime (`select` / `hit`) whenever `settings_.sound` changes.
  - Add a **High-Contrast Telegraphs** toggle in Settings that thickens ground-mark outlines (`1.5` px cream outer rim + red inner fill) so dangerous zones read instantly on every terrain palette.

---

## Suggested Implementation Priority

| Priority | Item | Player Impact | Effort |
| --- | --- | --- | --- |
| **P0** | Equipment stat comparison deltas (§2.1) & Charm slot picker (§2.2) | High | Small |
| **P0** | Pin active quest on HUD (§4.1) & Faction threshold markers (§4.3) | High | Small |
| **P1** | Map tab exits/shops/markers (§1.2) & Scroll map area banner (§1.3) | High | Medium |
| **P1** | Boss stagger bar (§3.2) & Low-HP/winded HUD cues (§3.3) | Medium–High | Small |
| **P1** | Save overwrite confirmation (§5.1) & High-contrast telegraphs (§5.3) | Medium–High | Small |
| **P2** | Shrine-to-shrine fast travel (§1.1) | Very High | Medium |
| **P2** | Dialogue backlog (§4.2) & Soft target-lock assist (§3.1) | Medium | Medium |
