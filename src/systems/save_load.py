"""JSON quick-save / quick-load helpers for run persistence."""

import json
from pathlib import Path
from src.entities.ship import Ship
from src.entities.enemy_ship import EnemyShip
from src.systems.inventory import ComponentInventory

DEFAULT_SAVE_PATH = Path("savegame.json")


def _serialize_ship(ship: Ship) -> dict:
    data = {
        "name": ship.name,
        "x": round(ship.x, 2),
        "y": round(ship.y, 2),
        "vx": round(ship.vx, 2),
        "vy": round(ship.vy, 2),
        "angle": round(ship.angle, 2),
        "faction": ship.faction,
        "variant": ship.variant,
        "breached": bool(ship.breached),
        "captured": bool(ship.captured),
        "interior_seed": int(ship.interior_seed),
        "fleet_mode": getattr(ship, "fleet_mode", "GUARD"),
        "inertial_dampeners": bool(ship.inertial_dampeners),
        "cargo": ship.cargo.to_dict(),
        "custom_blocks": [
            {
                "gx": gx,
                "gy": gy,
                "block_id": b.block_id,
                "hp": b.hp,
                "build_progress": round(b.build_progress, 3),
                "welded_parts": dict(b.welded_parts),
            }
            for (gx, gy), b in ship.module_grid.cells.items()
            if (gx, gy) not in ship.core_cells or b.build_progress < 1.0
        ],
    }
    if isinstance(ship, EnemyShip):
        data["is_enemy_cls"] = True
        data["ai_state"] = ship.ai_state
        data["power"] = float(ship.power)
        data["emp_timer"] = float(ship.emp_timer)
    return data


def _deserialize_ship(data: dict) -> Ship:
    if data.get("is_enemy_cls"):
        ship = EnemyShip(
            name=str(data["name"]),
            x=float(data["x"]),
            y=float(data["y"]),
            variant=str(data.get("variant", "corvette")),
            seed=int(data.get("interior_seed", 0)),
        )
        ship.ai_state = str(data.get("ai_state", "PATROL"))
        ship.power = float(data.get("power", 100.0))
        ship.emp_timer = float(data.get("emp_timer", 0.0))
    else:
        ship = Ship(
            name=str(data["name"]),
            x=float(data["x"]),
            y=float(data["y"]),
            angle=float(data.get("angle", 0.0)),
            faction=str(data.get("faction", "player")),
            variant=str(data.get("variant", "corvette")),
        )
    ship.vx = float(data.get("vx", 0.0))
    ship.vy = float(data.get("vy", 0.0))
    ship.angle = float(data.get("angle", 0.0))
    ship.fleet_mode = str(data.get("fleet_mode", "GUARD"))
    ship.inertial_dampeners = bool(data.get("inertial_dampeners", True))
    if data.get("cargo") is not None:
        ship.cargo = ComponentInventory.from_dict(data.get("cargo"))
    for cb in data.get("custom_blocks", []):
        blk = ship.module_grid.add_block(
            int(cb["gx"]),
            int(cb["gy"]),
            str(cb["block_id"]),
            build_progress=float(cb.get("build_progress", 1.0)),
        )
        blk.hp = int(cb.get("hp", blk.hp))
        blk.welded_parts = {str(k): int(v) for k, v in cb.get("welded_parts", {}).items()}
    if data.get("custom_blocks"):
        ship.sync_interior_from_grid()
    if data.get("breached"):
        ship.mark_breached()
    if data.get("captured"):
        ship.mark_captured()
    return ship


def save_run(game, path: Path | str = DEFAULT_SAVE_PATH) -> Path:
    payload = {
        "sector": int(game.sector),
        "salvage": int(game.salvage),
        "upgrades": dict(game.upgrades),
        "fleet_mode": str(game.fleet_mode),
        "elapsed": round(float(game.elapsed), 2),
        "active_ship_idx": int(game.active_ship_idx),
        "owned_ships": [_serialize_ship(s) for s in game.owned_ships],
        "enemy_ships": [
            _serialize_ship(e) for e in game.enemy_ships if e not in game.owned_ships
        ],
    }
    out = Path(path)
    out.write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return out


def load_run(game, path: Path | str = DEFAULT_SAVE_PATH) -> bool:
    src_path = Path(path)
    if not src_path.exists():
        return False
    payload = json.loads(src_path.read_text(encoding="utf-8"))

    owned = [_deserialize_ship(d) for d in payload.get("owned_ships", [])]
    if not owned:
        return False
    unowned_enemies = [
        _deserialize_ship(d) for d in payload.get("enemy_ships", [])
    ]

    game.sector = max(1, int(payload.get("sector", 1)))
    game.salvage = max(0, int(payload.get("salvage", 0)))
    raw_upg = payload.get("upgrades", {})
    game.upgrades = {
        "thrust": int(raw_upg.get("thrust", 0)),
        "armor": int(raw_upg.get("armor", 0)),
        "emp": int(raw_upg.get("emp", 0)),
    }
    game.fleet_mode = str(payload.get("fleet_mode", "GUARD"))
    game.elapsed = float(payload.get("elapsed", 0.0))

    game.owned_ships = owned
    game.active_ship_idx = min(len(owned) - 1, max(0, int(payload.get("active_ship_idx", 0))))
    captured_enemies = [s for s in owned if isinstance(s, EnemyShip)]
    game.enemy_ships = [*captured_enemies, *unowned_enemies]

    for s in game.owned_ships:
        game._apply_ship_upgrades(s)
    game.docking.reset()
    game.space_particles.clear()
    game.interior_session = None
    game.breach_minigame = None
    game.entering_interior = False
    game.entering_target = None
    return True
