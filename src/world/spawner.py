"""Sector spawner for enemy ships."""

import math
import random
from settings import WORLD_WIDTH, WORLD_HEIGHT, ENEMY_SHIP_COUNT
from src.entities.enemy_ship import EnemyShip


def spawn_sector_enemies(player_x: float, player_y: float, count: int = ENEMY_SHIP_COUNT) -> list[EnemyShip]:
    rng = random.Random(101)
    variants = ["scout", "corvette", "corvette", "frigate", "scout"]
    names = ["RAIDER-1", "CORSAIR-2", "VIPER-3", "BASTION-4", "WRAITH-5", "JACKAL-6"]
    enemies: list[EnemyShip] = []

    for i in range(count):
        for _ in range(30):
            x = rng.uniform(220, WORLD_WIDTH - 220)
            y = rng.uniform(220, WORLD_HEIGHT - 220)
            if math.hypot(x - player_x, y - player_y) > 240:
                break
        variant = variants[i % len(variants)]
        name = names[i % len(names)]
        enemies.append(EnemyShip(name=name, x=x, y=y, variant=variant, seed=1000 + i * 37))
    return enemies
