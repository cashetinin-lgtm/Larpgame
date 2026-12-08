"""Sector spawner for enemy ships."""

import math
import random
from settings import WORLD_WIDTH, WORLD_HEIGHT, ENEMY_SHIP_COUNT
from src.entities.enemy_ship import EnemyShip


def spawn_sector_enemies(
    player_x: float,
    player_y: float,
    count: int | None = None,
    sector: int = 1,
) -> list[EnemyShip]:
    rng = random.Random(101 + (sector - 1) * 97)
    if count is None:
        count = ENEMY_SHIP_COUNT + min(3, max(0, sector - 1))
    variants = (
        ["scout", "corvette", "corvette", "frigate", "scout"]
        if sector == 1
        else ["corvette", "frigate", "corvette", "scout", "frigate"]
    )
    names = ["RAIDER-1", "CORSAIR-2", "VIPER-3", "BASTION-4", "WRAITH-5", "JACKAL-6", "TITAN-7", "REAPER-8"]
    enemies: list[EnemyShip] = []

    for i in range(count):
        for _ in range(30):
            x = rng.uniform(220, WORLD_WIDTH - 220)
            y = rng.uniform(220, WORLD_HEIGHT - 220)
            if math.hypot(x - player_x, y - player_y) > 240:
                break
        variant = variants[i % len(variants)]
        base_name = names[i % len(names)]
        name = base_name if sector == 1 else f"S{sector}-{base_name}"
        enemies.append(
            EnemyShip(name=name, x=x, y=y, variant=variant, seed=1000 + sector * 131 + i * 37)
        )
    return enemies
