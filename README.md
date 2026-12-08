# PIXEL BREACH

A lightweight 2D top-down pixel-art space docking, breaching, and boarding game built with **Python 3.12+** and **Pygame**, inspired by modular block-built space sandboxes like *MineEngineer*.

Render resolution is `640x360` (integer-scaled `2x` to `1280x720`) for crisp pixel art and effortless 60 FPS performance with zero external image or audio assets.

---

## Features
- **Modular Block-Built Ships**: `scout`, `corvette`, and `frigate` classes rendered from their actual `16x16` interior tile layouts (`8x8` in space with armored exterior roofs; `16x16` when zoomed in on deck).
- **Manual Skill-Based Docking**: Match distance, relative speed (`<= 55 m/s`), and parallel heading alignment (`<= 25°`) using the live alignment assist before clamping (`E`).
- **Plasma-Cutter Breach Minigame**: Slice 3 hull welds with timing hits (`Space` / `E` / `Left Click`) to vent the airlock and extend a **walkable docking bridge**.
- **Seamless Walk-Around & Bridge Crossing**: Press `F` at any time to stand up from your Helm console, walk around your own ship, cross the docking bridge onto enemy (or your own!) ships, clear hostile crew, and pilot captured ships directly.
- **Zero-G & Atmospheric Juice**: Toggle Inertial Dampeners (`Z`), hold `Shift` for afterburner boost, RCS rotation puffs, additive radial-gradient nebulas, twinkling stars, distant planets, drifting asteroids, and procedural 8-bit SFX.

---

## Controls

| Mode | Key | Action |
| :--- | :--- | :--- |
| **Space** | `W / S` or `Up / Down` | Thrust / Reverse |
| **Space** | `A / D` or `Left / Right` | Rotate ship (RCS puffs) |
| **Space** | `Shift` | Afterburner boost (while thrusting) |
| **Space** | `Z` | Toggle Inertial Dampeners (Zero-G drift) |
| **Space** | `E` | Dock (when aligned) / Breach / Cross Bridge |
| **Space** | `Q` | Undock |
| **Space** | `Tab` | Switch between owned fleet ships |
| **Space / Deck** | `F` | Stand up from / Sit down at Helm console |
| **Breach Minigame** | `Space` / `E` / `Left Click` | Cut hull weld (`Q` to abort) |
| **Deck / Combat** | `W / A / S / D` | Move on foot |
| **Deck / Combat** | `Mouse + Click` / `Space` / `J` | Aim & shoot |
| **Global** | `F1` / `Esc` | Controls overlay / Pause menu |

---

## Quick Start

### Windows (One-Click)
1. Install **Python 3.10+**.
2. Create a virtual environment and install `pygame`:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\python.exe -m pip install -r requirements.txt
   ```
3. Double-click **`Play Pixel Breach.bat`** (or run `.\.venv\Scripts\python.exe main.py`).

### Run Tests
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
  AI_COLLAB.md             # Multi-AI collaboration board & command queue
  src/
    game.py                # Main loop, OBB collision, zoom transitions, states
    states.py              # GameState enum
    camera.py              # 2D camera with screen shake
    audio.py               # Procedural 8-bit SFX (SoundBank)
    entities/
      ship.py              # Base Ship, exterior roof vs cutaway, class stats
      enemy_ship.py        # Enemy patrol AI & separation
      player_boarder.py    # On-foot boarder movement & shooting
      enemy_soldier.py     # Onboard enemy crew AI
    interior/
      map.py               # 16x16 interior generator, roof & tile renderer
      interior_state.py    # CompositeDeck (own ship + bridge + target ship)
    systems/
      docking.py           # Manual alignment docking system
      breach_minigame.py   # Plasma-cutter timing minigame
      combat.py            # Bullets & interior sparks
      particles.py         # Space exhaust, RCS, and venting particles
    world/
      space.py             # Radial nebulas, twinkling stars, planets, asteroids
      spawner.py           # Sector enemy spawner
    ui/
      hud.py               # MineEngineer-style cyan telemetry HUD & radar
  tests/
    test_game_logic.py     # Unit & smoke tests
```

---

## Multi-AI Collaboration
See **[AI_COLLAB.md](AI_COLLAB.md)** for the shared command queue, agent roles, and handoff log used when multiple AI agents collaborate on this repository.
