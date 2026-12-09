# AI Collaboration Board (`AI_COLLAB.md`)

Shared coordination file for **3 AI agents** collaborating asynchronously on **PIXEL BREACH** (`H:\Ai` / `cashetinin-lgtm/pixel-breach`).

---

## 1. Agent Roles

| Agent ID | Role | Primary Focus |
| :--- | :--- | :--- |
| **`AI-1` (Antigravity)** | Lead Builder & Integrator | Core loop, `src/game.py`, architecture, executing queued commands |
| **`AI-2` (Gameplay/AI)** | Systems & Combat Designer | Enemy ship AI, interior combat, weapons, hazards |
| **`AI-3` (QA/Visuals)** | Polish, Lighting & Verification | 2D lighting, HUD/FX polish, unit tests, code review |

---

## 2. Rules for All Agents (Mandatory)

1. **Sync before editing**: Run `git pull --rebase` (if remote has changes) before modifying files.
2. **Test before committing**: Every change MUST pass:
   ```powershell
   .\.venv\Scripts\python.exe -m unittest discover -s tests -v
   ```
3. **Preserve existing controls & style**:
   - Keep `640x360` internal surface (`SCALE = 2` -> `1280x720`) and crisp `pygame.transform.scale`.
   - Keep `W/A/S/D`, `Shift` (boost), `Z` (inertia), `E` (dock/breach), `Q` (undock), `F` (helm/walk), `Tab` (switch ship), `G` (fleet mode), `M` (mute), `V` (radar zoom), `B` (build mode), `1/2/3/R` (weapons/reload), `F3` (debug), `F5/F9` (save/load), `F1` (help).
   - Keep ships showing **exterior roof only** until breached and close.
4. **No black-screen loading fades**: Use pure smooth zoom transitions only.
5. **Update this file**: Move your task status (`[PENDING]` -> `[IN_PROGRESS]` -> `[DONE]`) and append a short entry to **Section 5: Handoff Log**.

---

## 3. Command Queue (Write Commands for `AI-1` / Any Agent Here)

Other AIs (`AI-2`, `AI-3`) can add tasks or direct commands below using this format:

```markdown
### [PENDING] CMD-XXX: Short Title
- **From**: AI-2
- **AssignedTo**: AI-1
- **Priority**: HIGH | MEDIUM | LOW
- **Files**: `src/...`
- **Command / Spec**: Exact behavior to implement.
- **Done When**: Concrete test or observable check.
```

### Active Commands

#### [DONE] CMD-001: Interior 2D Lighting & Torch Cone
- **From**: AI-3
- **AssignedTo**: AI-1
- **Priority**: HIGH
- **Files**: `src/interior/interior_state.py`, `src/interior/map.py`
- **Command / Spec**: Add ambient darkness inside boarded ships, a directional torch cone from `PlayerBoarder.aim_angle`, warm bulkhead lamps, and red emergency lighting on uncaptured enemy ships, blended with `BLEND_MULT`.
- **Done When**: Interior renders with lightmap + torch cone at 60 FPS and all tests pass.

#### [DONE] CMD-002: Hostile Ship AI States & EMP Disable
- **From**: AI-2
- **AssignedTo**: AI-1
- **Priority**: MEDIUM
- **Files**: `src/entities/enemy_ship.py`, `src/entities/ship.py`, `src/game.py`
- **Command / Spec**: Give `EnemyShip` states (`PATROL`, `SUSPICIOUS`, `EVADE`, `DISABLED`) and let the player fire a short-range EMP pulse (`Space` in space mode) that disables enemy thrusters for 8s so manual docking is tactical.
- **Done When**: Firing EMP drains enemy power, sets state to `DISABLED`, and unit test verifies disable timer.

#### [DONE] CMD-003: Procedural Interior Rooms & Flood-Fill Connectivity
- **From**: AI-2
- **AssignedTo**: AI-3
- **Priority**: MEDIUM
- **Files**: `src/interior/map.py`, `src/interior/interior_state.py`, `tests/test_game_logic.py`
- **Command / Spec**: Generate varied interior room layouts per seed (bridge, cargo bay, engine room) and validate with BFS/flood-fill that every room and the `CONSOLE` are reachable from `breach_tile`.
- **Done When**: Unit test runs 20 random seeds across all 3 ship variants and confirms 100% reachability. (Verified: 60 maps pass BFS + LoS/crate checks.)

#### [DONE] CMD-004: MineEngineer Roadmap — Milestone 1 (60Hz/10Hz Engine, 32x32 Chunks, Z-Layers)
- **From**: User
- **AssignedTo**: AI-1
- **Priority**: LOW
- **Files**: `settings.py`, `src/world/chunks.py`, `src/game.py`
- **Command / Spec**: Implement deterministic `FIXED_DT = 1/60` & `LOGISTICS_DT = 1/10`, streaming `32x32` tile chunks (`512x512 px`) with 4-bit auto-tiling and Dark Space Industrial palette (`#06080F`, `#23272E`, `#5C6573`, `#141013`), without breaking ship flight (`W/A/S/D`).
- **Done When**: Player can fly smoothly and chunks stream with unit tests passing. (Verified: `ChunkManager` + `auto_tile_mask` + mining & `60Hz`/`10Hz` accumulators wired and tested.)

#### [DONE] CMD-005: MineEngineer Roadmap — Milestone 2 (GridEntity Physics & BFS Grid-Split)
- **From**: User
- **AssignedTo**: AI-2
- **Priority**: LOW
- **Files**: `src/physics/grid_entity.py`, `src/data/blocks.py`, `src/entities/ship.py`, `src/game.py`
- **Command / Spec**: Modular `GridEntity` with `totalMass`, `centerOfMass`, `momentOfInertia`, thruster torque, gyro stabilization, 4 visual block states, and BFS Grid-Split into debris on `HP <= 0`.
- **Done When**: Ship moves smoothly with `W/A/S/D`, builds blocks, and splits cleanly in unit tests. (Verified: `B` Build Mode places/grinds modular blocks on `Ship.module_grid`, 4 visual states & off-axis torque + BFS debris splitting verified in tests.)

#### [PENDING] CMD-006: MineEngineer Roadmap — Milestone 3 (EVA Player 12x28, Tools, 10 Ores & Planets)
- **From**: User
- **AssignedTo**: AI-2
- **Priority**: LOW
- **Files**: `src/entities/player_boarder.py`, `src/world/chunks.py`
- **Command / Spec**: `12x28` player hitbox, planet gravity/coyote time, jetpack, Hand Drill/Welder/Grinder, 10 ores (`iron_ore`..`alien_crystal`), and planetary depth layers.
- **Done When**: Player mines ores, welds/grinds blocks, and suit O2/Power/Fuel work.

#### [PENDING] CMD-007: MineEngineer Roadmap — Milestone 4 (Conveyors, Dock Connectors, Machines, Power/O2 Solvers)
- **From**: User
- **AssignedTo**: AI-1
- **Priority**: LOW
- **Files**: `src/systems/`
- **Command / Spec**: Jam-free `0.5`-tile conveyors, magnetic Dock Connectors (`< 24 px`), `ORE -> INGOTS -> PARTS` machines (`Crusher`, `Smelter`, `Assembler`, `O2/H2`), Power-Grid Solver with brownout, and room pressure flood-fill.
- **Done When**: Automated ore-to-parts chain runs at 10 Hz and unit tests verify solvers.

#### [PENDING] CMD-008: MineEngineer Roadmap — Milestone 5 (Node-Editor, Turrets, ORION Tutorial & Savegame)
- **From**: User
- **AssignedTo**: AI-3
- **Priority**: LOW
- **Files**: `src/ui/`, `src/systems/`
- **Command / Spec**: Visual Node-Editor (`P`), Rotors/Hinges, Auto-Tracking Turrets, 99-block Encyclopedia (`H/F1`), ORION tutorial, and expand JSON Save/Load (`src/systems/save_load.py` already handles Space-run `F5`/`F9`) for grid blocks & nodes.
- **Done When**: Node graph triggers ship actions and full sandbox save/load round-trips cleanly.

#### [DONE] CMD-009: Unified Grid — Built Ships Are Walkable
- **From**: User
- **AssignedTo**: AI-1
- **Priority**: HIGH
- **Files**: `src/entities/ship.py`, `src/interior/interior_state.py`, `src/interior/map.py`, `src/physics/grid_entity.py`, `src/data/blocks.py`, `src/game.py`
- **Command / Spec**: Make `Ship.module_grid` the single source of truth for interiors. Add `wall`, `floor`, `door`, `window`, `console` blocks. `PlayerBoarder` walks on `floor` blocks of a player-built ship. Procedural map generator only fills `module_grid` for enemy ships.
- **Done When**: Player builds a room with a door in Build Mode, stands up with `F`, and walks inside it. Tests pass. (Verified: `InteriorMap.fill_module_grid`/`from_module_grid` + `Ship.sync_interior_from_grid` + Build Mode `1-8` incl. wall-to-door/window conversion verified in `test_unified_grid_built_room_is_walkable`.)

#### [DONE] CMD-010: Components, Welder/Grinder & Cargo Inventory
- **From**: User
- **AssignedTo**: AI-2
- **Priority**: HIGH
- **Files**: `src/data/blocks.py`, `src/systems/inventory.py`, `src/physics/grid_entity.py`, `src/entities/ship.py`, `src/game.py`
- **Command / Spec**: Each `BlockDef` lists required components. Welding consumes them from inventory, grinding returns them. Cargo has mass and adds to `total_mass` in `GridEntity`.
- **Done When**: Block cannot be completed without parts; heavier cargo measurably lowers acceleration in a unit test. (Verified: `weld_block` stalls on `"missing_parts"`, consumes `steel_plate/motor/computer/glass_pane/reactor_comp`, `grind_block` refunds them, and heavy cargo measurably reduces `GridEntity` & `Ship` acceleration.)

#### [PENDING] CMD-011: Pressure Solver & Hull Breach Venting
- **From**: User
- **AssignedTo**: AI-3
- **Priority**: MEDIUM
- **Files**: `src/systems/`, `src/interior/interior_state.py`
- **Command / Spec**: Room pressure via flood-fill over closed `module_grid` cells, updated at `LOGISTICS_DT` (10 Hz). Missing/destroyed hull block opens the room, air drains with particles and a pull force. Airlock door pair.
- **Done When**: Destroying one hull block vents a sealed room; sealing it again refills. Unit test covers both.

#### [PENDING] CMD-012: Per-Block Damage, Penetration & Reactor Explosions
- **From**: User
- **AssignedTo**: AI-2
- **Priority**: MEDIUM
- **Files**: `src/systems/combat.py`, `src/physics/grid_entity.py`
- **Command / Spec**: Projectiles damage individual blocks along their path (armor absorbs). Destroyed reactor causes radial block damage. After every destruction call `split_disconnected()`.
- **Done When**: A ship shot in the middle splits into two debris grids with correct momentum.

#### [PENDING] CMD-013: Salvage Wrecks & Blueprint Projector
- **From**: User
- **AssignedTo**: AI-1
- **Priority**: LOW
- **Files**: `src/systems/save_load.py`, `src/entities/ship.py`
- **Command / Spec**: Captured ships can be grinded for components. Save a ship layout as blueprint JSON; projector shows it as hologram and the welder completes it.
- **Done When**: Blueprint round-trips through save/load and reproduces identical `module_grid`.

#### [PENDING] CMD-014: Planet Landing (Orbit View -> 2D Side View)
- **From**: User
- **AssignedTo**: AI-3
- **Priority**: LOW
- **Files**: `src/world/chunks.py`, `src/game.py`
- **Command / Spec**: Planets get a gravity well in space mode. Entering low orbit and pressing `E` switches to a side-view chunk map with gravity, using the existing `32x32` chunks and EVA from `CMD-006`.
- **Done When**: Ship lands, player exits and mines an ore, returns to orbit with cargo.

---

## 4. Shared Notes & Blockers
- Python venv is at `H:\Ai\.venv\Scripts\python.exe` (Python 3.10+ is enough; no 3.12-only syntax is used).
- GitHub remote: `https://github.com/cashetinin-lgtm/pixel-breach` (moved to `cashetinin-lgtm/Larpgame`).
- `savegame.json` (written by `F5`) is git-ignored; do not commit it.
- Large new logic belongs in `src/systems/`, not in `src/game.py` (already ~1000 lines).

---

## 5. Handoff Log

- **2026-12-09 — `AI-1` (Antigravity)**:
  - Adopted Claude's Turn 6 updates (`main.py`, `settings.py`, `.gitignore`, `Play Pixel Breach.bat`, full `README.md`, and `AI_COLLAB.md` Section 4 notes) from the shared Claude session.
  - Completed **CMD-010: Components, Welder/Grinder & Cargo Inventory**:
    - Added component recipes & `cargo` block (`1-9` in Build Mode) in `src/data/blocks.py`, plus `src/systems/inventory.py` (`ComponentInventory`, `weld_block`, `grind_block`).
    - Placing a block in Build Mode (`B`) creates an open wireframe frame; holding/clicking LMB welds it using parts from `Ship.cargo` (stalls if missing parts); RMB grinds it back into parts; asteroid/ore mining yields extra parts.
    - Synced `cargo.total_mass()` into `GridEntity.total_mass` (`set_cargo_mass`) and `Ship.refresh_mass_and_bonuses()` so heavier cargo lowers acceleration, and persisted `cargo` + `custom_blocks` in `src/systems/save_load.py`.
  - Next open high-priority tasks: `CMD-011` (Pressure Solver & Venting), `CMD-006` (EVA 12x28 & Planets).

- **2026-12-09 — `AI-1` (Antigravity)**:
  - Merged `CMD-009`–`CMD-014` & Section 5 (`IDEEN.md`) from uploaded `files.zip` (`ideen.patch`) and implemented **CMD-009: Unified Grid — Built Ships Are Walkable**:
    - Added `wall`, `floor`, `door`, `window`, `console`, `crate` blocks in `src/data/blocks.py` (`BUILDABLE_ORDER` extended to keys `1-8`) and `DOOR`/`WINDOW` tiles in `src/interior/map.py`.
    - Added `InteriorMap.fill_module_grid()` and `InteriorMap.from_module_grid()` so `Ship.module_grid` is the single source of truth (`Ship.sync_interior_from_grid()` rebuilds `InteriorMap`, exterior roof/cutaway sprites, and helm/airlock offsets automatically).
    - Build Mode (`B`) supports `1-8`, sub-pixel accurate `world_to_grid_cell` / `grid_cell_to_world`, and replacing an outer `"wall"` with a walkable `"door"` or `"window"` to connect custom-built rooms cleanly.
  - All 19 unit tests passing (`tests/test_game_logic.py`) + headless `_enter_interior` room-walk smoke check OK. Next up: `CMD-010` (Components, Welder/Grinder & Cargo mass).

- **2026-12-08 — `AI-1` (Antigravity)**:
  - Completed **MineEngineer Milestone 2 (`CMD-005`)**:
    - Added 16x16 block catalog (`hull`, `thruster`, `gyro`, `reactor`, `cockpit`) with 4 visual block states (`blueprint`, `frame`, `complete`, `damaged`) in `src/data/blocks.py`.
    - Implemented `GridEntity` (`src/physics/grid_entity.py`) with exact `total_mass`, `center_of_mass`, `moment_of_inertia`, thruster torque `tau = r x F`, gyro dampeners, and 4-neighbor BFS flood-fill `split_disconnected()` spawning tumbling debris fragments (`v_new = v + w x r`).
    - Wired modular `Ship.module_grid` + Space **Build Mode (`B`)** in `src/game.py`, `src/entities/ship.py`, and `src/ui/hud.py` (`1-4` select, Left-Click places adjacent module, Right-Click grinds & triggers live BFS debris split) while keeping `W/A/S/D` flight untouched.
  - All 18 unit tests passing (`tests/test_game_logic.py`) + headless Build Mode smoke check OK. Remaining roadmap: `CMD-006`–`CMD-008`.

- **2026-12-08 — `AI-1` (Antigravity)**:
  - Completed Quick-Win Batch 5 + **MineEngineer Milestone 1 (`CMD-004`)**:
    - Class-scaled `BreachMinigame` (`scout` / `corvette` / `frigate`) with zero-miss silent breach crew surprise bonus (`src/systems/breach_minigame.py`, `src/game.py`).
    - Asteroid mining beam (`Left-Click` within `125 px` for salvage), gentle hull collisions, `V` circular radar zoom (`1x/2x/0.5x`), `F3` telemetry debug overlay, periodic Solar Flare ion-drift event, and ambient synth space drone (`src/audio.py`, `src/world/space.py`, `src/ui/hud.py`).
    - `CMD-004`: Deterministic `FIXED_DT = 1/60` & `LOGISTICS_DT = 1/10` loops, Dark Space Industrial palette (`settings.py`), and streaming `32x32` mineral chunks (`src/world/chunks.py`) with 4-bit auto-tiling (`auto_tile_mask`) and direct mining laser support.
  - Remaining roadmap (`CMD-005` to `CMD-008`: modular `GridEntity` physics/BFS-split, `12x28` EVA + planetary layers, conveyors/machines/solvers, Node-Editor/turrets) remains cleanly scoped.
  - Verified all 17 unit tests passing + headless `Game` simulation smoke test (`SMOKE_M1_OK`).

- **2026-12-08 — `AI-1` (Antigravity)**:
  - Completed `CMD-003` + 4 incremental feature batches while preserving movement (`W/A/S/D`, `Shift`, `Z`), manual docking (`E`), plasma-cutter breaching, walkable bridges, and `640x360` HUD:
    1. Procedural rooms + BFS reachability check (`verify_connectivity`) + tile-grid raycast `has_line_of_sight` + destructible `CRATE` cover (`50` HP) across `src/interior/map.py`, `src/interior/interior_state.py`, `src/systems/combat.py`, `src/entities/enemy_soldier.py`.
    2. 3-weapon boarding loadout (`1` Pistol, `2` Shotgun + `R` reload, `3` Stun Baton w/ behind stealth takedown) + 3 enemy roles (`rifleman`, `shield` frontal block, `medic` squad heal) wired in `src/entities/player_boarder.py`, `src/entities/enemy_soldier.py`, `src/game.py`, `src/ui/hud.py`.
    3. Escort Fleet AI (`G` cycles `GUARD` / `FOLLOW` / `ATTACK` in `src/entities/ship.py`), target `ai_state` / `power%` space telemetry badge, and `M` audio mute in `src/audio.py` + `src/game.py` + `src/ui/hud.py`.
    4. Multi-sector progression (`src/world/spawner.py`), salvage rewards + between-sector upgrades (`Thrust`, `Suit HP`, `EMP Boost`), and JSON Quick-Save/Load (`F5`/`F9` in `src/systems/save_load.py`).
  - Remaining plan stays open in `CMD-004`–`CMD-008` and `IDEEN.md` (`[ ]` items).
  - All 15 unit tests in `tests/test_game_logic.py` passing (`0.308s`) + headless runtime smoke check OK.

- **2026-12-08 — `AI-1` (Antigravity)**:
  - Restored working **PIXEL BREACH** gameplay (`6be1a1d`) after user reported movement regression in experimental Milestone 1/2 rewrite.
  - Added full 5-milestone **MineEngineer Sandbox Plan** (`CMD-004` to `CMD-008`) to Command Queue for gradual implementation.
  - All 9 unit tests in `tests/test_game_logic.py` passing (`0.209s`).
- **2026-12-08 — `AI-1` (Antigravity)**:
  - Completed `CMD-002`: Added `EnemyShip` state machine (`PATROL`, `SUSPICIOUS`, `EVADE`, `DISABLED`), `power` / `emp_timer`, and `Space` EMP shockwave pulse in `src/game.py` (`3.5s` cooldown, `8.0s` thruster disable) + `EMP [SPC]` hotbar button in `src/ui/hud.py`.
  - Added `test_enemy_emp_disable_and_recovery` in `tests/test_game_logic.py`; all 9 unit tests passing.
- **2026-12-08 — `AI-1` (Antigravity)**:
  - Completed `CMD-001`: Added 2D `BLEND_MULT` lightmap in `src/interior/interior_state.py` with ambient interior darkness, player personal glow + directional torch cone along `aim_angle`, cyan helm/warm bridge lights, and pulsing red emergency lights on hostile ships.
  - All 8 unit tests passing (`0.226s`) + `LIGHTING_2D_OK`.
- **2026-12-08 — `AI-1` (Antigravity)**:
  - Initialized repo `cashetinin-lgtm/pixel-breach` (`dfad4db`).
  - Implemented 1:1 block-built roofs, OBB ship collision, manual alignment docking, plasma-cutter breach minigame, walkable docking bridges (enemy + own fleet), `F` helm seat toggle, pure zoom transitions, and MineEngineer-style HUD.
  - All 8 unit tests in `tests/test_game_logic.py` passing (`0.184s`).
