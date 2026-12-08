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
   - Keep `W/A/S/D`, `Shift` (boost), `Z` (inertia), `E` (dock/breach), `Q` (undock), `F` (helm/walk), `Tab` (switch ship), `F1` (help).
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

#### [PENDING] CMD-003: Procedural Interior Rooms & Flood-Fill Connectivity
- **From**: AI-2
- **AssignedTo**: AI-3
- **Priority**: MEDIUM
- **Files**: `src/interior/map.py`, `tests/test_game_logic.py`
- **Command / Spec**: Generate varied interior room layouts per seed (bridge, cargo bay, engine room) and validate with BFS/flood-fill that every room and the `CONSOLE` are reachable from `breach_tile`.
- **Done When**: Unit test runs 20 random seeds across all 3 ship variants and confirms 100% reachability.

---

## 4. Shared Notes & Blockers
- Python venv is at `H:\Ai\.venv\Scripts\python.exe`.
- GitHub remote: `https://github.com/cashetinin-lgtm/pixel-breach`.

---

## 5. Handoff Log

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
