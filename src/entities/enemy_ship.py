"""Enemy ship AI state machine (PATROL, SUSPICIOUS, EVADE, DISABLED) + EMP disable."""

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
    CYAN,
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

        self.ai_state = "PATROL"
        self.power = 100.0
        self.emp_timer = 0.0

    def apply_emp(self, duration: float = 8.0) -> None:
        if self.captured:
            return
        self.power = 0.0
        self.emp_timer = max(self.emp_timer, duration)
        self.ai_state = "DISABLED"
        self.thrusting = False

    def update_ai(self, dt: float, all_ships: list[Ship], player_ship: Ship | None = None) -> None:
        if self.captured or self.docked_freeze:
            self.thrusting = False
            if self.docked_freeze:
                self.vx *= 0.85
                self.vy *= 0.85
            self.update_physics(dt)
            return

        if self.emp_timer > 0.0:
            self.emp_timer = max(0.0, self.emp_timer - dt)
            self.ai_state = "DISABLED"
            self.thrusting = False
            self.vx *= 0.985 ** (dt * 60.0)
            self.vy *= 0.985 ** (dt * 60.0)
            self.update_physics(dt)
            if self.emp_timer == 0.0:
                self.power = 100.0
                self.ai_state = "PATROL"
            return

        # State transitions based on proximity to player ship
        target_speed = ENEMY_PATROL_SPEED
        thrust_scale = 1.0
        if player_ship is not None:
            dist_player = math.hypot(player_ship.x - self.x, player_ship.y - self.y)
            detect_range = 420.0 if self.variant == "frigate" else 340.0
            evade_range = 250.0 if self.variant == "scout" else 200.0
            if dist_player <= evade_range:
                self.ai_state = "EVADE"
                target_speed = ENEMY_PATROL_SPEED * (1.5 if self.variant == "scout" else 1.2)
                thrust_scale = 1.35
            elif dist_player <= detect_range:
                self.ai_state = "SUSPICIOUS"
                target_speed = ENEMY_PATROL_SPEED * 0.75
            else:
                self.ai_state = "PATROL"
        else:
            self.ai_state = "PATROL"

        self.retarget_timer -= dt
        dist_wp = math.hypot(self.waypoint_x - self.x, self.waypoint_y - self.y)
        if dist_wp < 80.0 or self.retarget_timer <= 0.0:
            self.waypoint_x = self._rng.uniform(160, WORLD_WIDTH - 160)
            self.waypoint_y = self._rng.uniform(160, WORLD_HEIGHT - 160)
            self.retarget_timer = self._rng.uniform(4.0, 9.0)

        if self.ai_state == "EVADE" and player_ship is not None:
            dx = self.x - player_ship.x
            dy = self.y - player_ship.y
        elif self.ai_state == "SUSPICIOUS" and player_ship is not None:
            dx = player_ship.x - self.x
            dy = player_ship.y - self.y
        else:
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
        if abs(diff) < 50.0 and speed < target_speed:
            rad = math.radians(self.angle)
            self.vx += math.cos(rad) * ENEMY_THRUST * thrust_scale * dt
            self.vy -= math.sin(rad) * ENEMY_THRUST * thrust_scale * dt
            self.thrusting = True
        else:
            self.thrusting = False

        self.update_physics(dt)

    def draw(
        self,
        surface: pygame.Surface,
        camera,
        is_active: bool = False,
        show_interior: bool = False,
    ) -> None:
        super().draw(surface, camera, is_active=is_active, show_interior=show_interior)
        if not self.captured and self.ai_state == "DISABLED":
            sx, sy = camera.world_to_screen(self.x, self.y)
            pygame.draw.circle(surface, CYAN, (sx, sy), int(self.radius) + 4, 1)
