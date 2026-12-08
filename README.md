# PIXEL BREACH — Space Docking & Boarding Game

A lightweight top-down pixel-art space game built with **Python 3.10+** and **Pygame**.
Renders at a crisp `480x270` internal resolution and integer-scales (`SCALE = 2` -> `960x540`, configurable in `settings.py`).

## Setup & Run

```bash
pip install -r requirements.txt
python main.py
```

## Controls

### Space Mode
- `W / S` or `Up / Down`: Thrust / Reverse
- `A / D` or `Left / Right`: Rotate ship
- `E`: Dock when in range & slow enough; while docked, **Breach** / **Board**
- `Q`: Undock
- `Tab`: Switch between your captured ships
- `Esc`: Pause

### Interior Boarding Mode
- `W / A / S / D` or Arrow keys: Move
- `Mouse` + `Left Click` (or `Space` / `J`): Aim & shoot
- `E` (near the glowing breach airlock): Return to your ship
- `Esc`: Pause
