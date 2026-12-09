# PIXEL BREACH

A 2D top-down pixel-art space docking, breaching, boarding and **ship-building** game built with **Python 3.10+** and **Pygame**, inspired by modular block-built space sandboxes like *Space Engineers* ("MineEngineer" in the code and roadmap).

Render resolution is `640x360`, integer-scaled `2x` to `1280x720`, for crisp pixel art at 60 FPS. There are **no external image or audio assets**: all sprites are drawn in code and all SFX are synthesized.

---

## Features

**Flight & docking**
- Newtonian-style flight with RCS puffs, afterburner (`Shift`) and toggleable inertial dampeners (`Z`).
- Manual docking: match distance, relative speed (`<= 55 m/s`) and heading (`<= 25°`) with the live alignment assist, then clamp (`E`).
- EMP pulse (`Space`) disables enemy thrusters so docking becomes a tactical choice.

**Breaching & boarding**
- Plasma-cutter timing minigame (2–4 welds, tuned per ship class `scout` / `corvette` / `frigate`). A flawless silent cut surprises the crew.
- Walkable docking bridge: stand up from the helm (`F`), cross onto enemy ships (or your own fleet), clear hostile crew and pilot captured ships.
- Procedural interiors with doors, line-of-sight and destructible crates (cover).
- 3 weapons (pistol, shotgun with reload, stun baton with stealth takedown) against 3 enemy roles (rifleman, shield trooper, medic).
- 2D interior lighting: ambient darkness, torch cone, lamps and red emergency light on hostile ships.

**Fleet & campaign**
- Switch between owned ships (`Tab`) and give escorts orders (`G`: `GUARD` / `FOLLOW` / `ATTACK`).
- Sector campaign with growing enemy counts, salvage rewards and upgrades (`Thrust`, `Suit HP`, `EMP Boost`).
- Asteroid mining laser, solar-flare events, radar with zoom, quick-save / quick-load.

**Sandbox building (work in progress)**
- Build Mode (`B`): place, weld and grind modular blocks on your ship (`hull`, `thruster`, `gyro`, `reactor`, `wall`, `floor`, `door`, `window`, `console`, `crate`, `cargo`), each with 4 visual states (blueprint, frame, complete, damaged).
- Rooms you build are walkable after standing up (`F`).
- `GridEntity` physics: mass, center of mass, moment of inertia, thruster torque, gyro stabilization, and BFS grid-split into tumbling debris when a ship is cut in two.

See [`IDEEN.md`](IDEEN.md) for the idea backlog and [`AI_COLLAB.md`](AI_COLLAB.md) for the roadmap (`CMD-006` to `CMD-014`).

---

## Controls

### Space

| Key | Action |
| :--- | :--- |
| `W / S` or `Up / Down` | Thrust / reverse |
| `A / D` or `Left / Right` | Rotate (RCS puffs) |
| `Shift` | Afterburner (while thrusting) |
| `Z` | Toggle inertial dampeners |
| `Space` | EMP pulse |
| `Left Click` | Mining laser (near asteroids/ore chunks) |
| `E` | Dock (when aligned) / breach / cross bridge |
| `Q` | Undock |
| `Tab` | Switch owned ship |
| `G` | Cycle fleet order (`GUARD` / `FOLLOW` / `ATTACK`) |
| `V` | Radar zoom |
| `F` | Stand up from helm |

### Build Mode (`B` to toggle)

| Key | Action |
| :--- | :--- |
| `1`-`9` | Select block |
| `Left Click` (hold/click) | Place frame & weld block using parts/salvage |
| `Right Click` | Grind block back into parts (ship may split into debris) |

### On foot (deck / combat)

| Key | Action |
| :--- | :--- |
| `W / A / S / D` | Move |
| Mouse | Aim |
| `Left Click` / `Space` / `J` | Fire |
| `1` / `2` / `3` | Pistol / shotgun / stun baton |
| `R` | Reload |
| `F` | Sit down at helm |

### Breach minigame

| Key | Action |
| :--- | :--- |
| `Space` / `E` / `Left Click` | Cut hull weld |
| `Q` | Abort |

### Global & menus

| Key | Action |
| :--- | :--- |
| `F1` | Controls overlay |
| `F3` | Debug overlay |
| `F5` / `F9` | Quick-save / quick-load (`savegame.json`) |
| `M` | Mute audio |
| `Esc` | Pause (`R` restart, `Q` quit) |
| Victory screen: `1` / `2` / `3`, `N` | Buy upgrade (30 salvage) / next sector |
| Game over: `R` | Restart |

---

## Quick Start

### Windows

1. Install **Python 3.10+**.
2. Create a virtual environment and install dependencies (once):
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Double-click **`Play Pixel Breach.bat`**, or run `.\.venv\Scripts\python.exe main.py`.

### Linux / macOS

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/python main.py
```

### Run tests

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

---

## Project Structure

```text
pixel-breach/
  main.py                  # Entry point
  settings.py              # Display, physics, docking, and combat tuning
  requirements.txt         # pygame>=2.5.0
  Play Pixel Breach.bat    # Windows no-console launcher
  IDEEN.md                 # Idea backlog (German)
  AI_COLLAB.md             # Multi-AI collaboration board & command queue
  src/
    game.py                # Main loop, OBB collision, zoom transitions, states
    states.py              # GameState enum
    camera.py              # 2D camera with screen shake
    audio.py               # Procedural 8-bit SFX and ambient drone
    data/
      blocks.py            # Block catalog, parts recipes, and 4 visual states
    physics/
      grid_entity.py       # Mass, center of mass, torque, BFS grid-split
    entities/
      ship.py              # Ship, module_grid, roof vs cutaway, class stats
      enemy_ship.py        # Enemy AI states (PATROL / SUSPICIOUS / EVADE / DISABLED)
      player_boarder.py    # On-foot movement, weapons, reload
      enemy_soldier.py     # Onboard enemy crew AI (rifleman, shield, medic)
    interior/
      map.py               # Interior tile map, generator, grid <-> map sync
      interior_state.py    # CompositeDeck, lighting (own ship + bridge + target)
    systems/
      docking.py           # Manual alignment docking system
      breach_minigame.py   # Plasma-cutter timing minigame
      combat.py            # Bullets, sparks, line-of-sight
      inventory.py         # Component inventory, welder/grinder & cargo mass
      particles.py         # Space exhaust, RCS, and venting particles
      save_load.py         # JSON quick-save / quick-load
    world/
      space.py             # Nebulas, stars, planets, asteroids, solar flares
      chunks.py            # 32x32 streaming chunks with auto-tiling
      spawner.py           # Sector enemy spawner
    ui/
      hud.py               # Telemetry HUD, radar, build bar
  tests/
    test_game_logic.py     # Unit and smoke tests
```

---

## Multi-AI Collaboration

See **[AI_COLLAB.md](AI_COLLAB.md)** for agent roles, the shared command queue and the handoff log used when several AI agents work on this repository.
