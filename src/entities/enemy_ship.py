"""Enemy ship AI controller (patrol + gentle separation)."""

import math
import random
import pygame
from settings import (
    WORLD_WIDTH,
    WORLD_HEIGHT,
    ENEMY_PATROL_SPEED,
    ENEMY_THRUST,
    ENEMY_ROT_SPEED,
    ENEMY_SEPARATION_RADIUS,
)
from src.entities.ship import Ship


def _angle_diff(target: float, current: float) -> float:
    return (target - current + 180.0) % 360.0 - 180.0


class EnemyShip(Ship):
    def __init__(self, name: str, x: float, y: float, variant: str = "corvette", seed: int = 0) -> None:
        rng = random.Random(seed)
        super().__init__(
            name=name,
            x=x,
            y=y,
            angle=rng.uniform(0, 360),
            faction="enemy",
            variant=variant,
        )
        self._rng = rng
        self.waypoint_x = rng.uniform(160, WORLD_WIDTH - 160)
        self.waypoint_y = rng.uniform(160, WORLD_HEIGHT - 160)
        self.retarget_timer = rng.uniform(2.0, 6.0)
        self.docked_freeze = False

    def update_ai(self, dt: float, all_ships: list[Ship]) -> None:
        if self.captured or self.docked_freeze:
            self.thrusting = False
            if self.docked_freeze:
                self.vx *= 0.85
                self.vy *= 0.85
            self.update_physics(dt)
            return

        self.retarget_timer -= dt
        dist_wp = math.hypot(self.waypoint_x - self.x, self.waypoint_y - self.y)
        if dist_wp < 80.0 or self.retarget_timer <= 0.0:
            self.waypoint_x = self._rng.uniform(160, WORLD_WIDTH - 160)
            self.waypoint_y = self._rng.uniform(160, WORLD_HEIGHT - 160)
            self.retarget_timer = self._rng.uniform(4.0, 9.0)

        # Desired steering vector toward waypoint + separation from nearby ships
        dx = self.waypoint_x - self.x
        dy = self.waypoint_y - self.y
        norm = math.hypot(dx, dy) or 1.0
        steer_x = dx / norm
        steer_y = dy / norm

        for other in all_ships:
            if other is self:
                continue
            ox = self.x - other.x
            oy = self.y - other.y
            d = math.hypot(ox, oy)
            if 0.01 < d < ENEMY_SEPARATION_RADIUS:
                push = (ENEMY_SEPARATION_RADIUS - d) / ENEMY_SEPARATION_RADIUS
                steer_x += (ox / d) * push * 1.6
                steer_y += (oy / d) * push * 1.6

        desired_angle = math.degrees(math.atan2(-steer_y, steer_x)) % 360.0
        diff = _angle_diff(desired_angle, self.angle)
        max_rot = ENEMY_ROT_SPEED * dt
        if abs(diff) <= max_rot:
            self.angle = desired_angle
        else:
            self.angle = (self.angle + math.copysign(max_rot, diff)) % 360.0

        speed = math.hypot(self.vx, self.vy)
        if abs(diff) < 50.0 and speed < ENEMY_PATROL_SPEED:
            rad = math.radians(self.angle)
            self.vx += math.cos(rad) * ENEMY_THRUST * dt
            self.vy -= math.sin(rad) * ENEMY_THRUST * dt
            self.thrusting = True
        else:
            self.thrusting = False

        self.update_physics(dt)
