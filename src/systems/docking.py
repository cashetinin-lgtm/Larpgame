"""Manual skill-based docking system requiring range, speed, and parallel alignment."""

import math
import pygame
from settings import (
    DOCK_RANGE_EXTRA,
    DOCK_MAX_REL_SPEED,
    DOCK_MAX_ANGLE_DIFF,
    CYAN,
    YELLOW,
    ORANGE,
    GREEN,
    RED,
)
from src.entities.ship import Ship
from src.entities.enemy_ship import EnemyShip


def _parallel_angle_diff(a: float, b: float) -> float:
    """Smallest angle difference (degrees) to being parallel (0 or 180 deg)."""
    d1 = abs((a - b + 180.0) % 360.0 - 180.0)
    d2 = abs((a - (b + 180.0) + 180.0) % 360.0 - 180.0)
    return min(d1, d2)


class DockingSystem:
    def __init__(self) -> None:
        self.docked_target: EnemyShip | None = None
        self.candidate_target: EnemyShip | None = None
        self.candidate_in_range: bool = False
        self.candidate_too_fast: bool = False
        self.candidate_bad_angle: bool = False
        self.candidate_rel_speed: float = 0.0
        self.candidate_angle_diff: float = 0.0
        self.candidate_dist: float = 0.0
        self.dock_offset_angle: float = 0.0
        self.dock_parallel_offset: float = 0.0

    @property
    def candidate_ready(self) -> bool:
        return (
            self.candidate_target is not None
            and self.candidate_in_range
            and not self.candidate_too_fast
            and not self.candidate_bad_angle
        )

    def reset(self) -> None:
        if self.docked_target is not None:
            self.docked_target.docked_freeze = False
        self.docked_target = None
        self.candidate_target = None
        self.candidate_in_range = False
        self.candidate_too_fast = False
        self.candidate_bad_angle = False

    def is_docked(self) -> bool:
        return self.docked_target is not None

    def update(self, active_ship: Ship, target_ships: list[Ship]) -> None:
        if self.docked_target is not None:
            # Keep player ship clamped alongside target ship without hull overlap
            rad = math.radians(self.dock_offset_angle)
            snap_dist = active_ship.radius + self.docked_target.radius + 16.0
            active_ship.x = self.docked_target.x + math.cos(rad) * snap_dist
            active_ship.y = self.docked_target.y + math.sin(rad) * snap_dist
            active_ship.vx = self.docked_target.vx
            active_ship.vy = self.docked_target.vy
            active_ship.angle = (self.docked_target.angle + self.dock_parallel_offset) % 360.0
            self.candidate_target = None
            self.candidate_in_range = False
            self.candidate_too_fast = False
            self.candidate_bad_angle = False
            return

        best: EnemyShip | None = None
        best_dist = float("inf")
        best_max_range = 0.0

        for candidate in target_ships:
            if candidate is active_ship:
                continue
            max_range = active_ship.radius + candidate.radius + DOCK_RANGE_EXTRA
            d = math.hypot(candidate.x - active_ship.x, candidate.y - active_ship.y)
            # Show docking assist slightly before dock range so player can line up
            if d <= max_range + 60.0 and d < best_dist:
                best = candidate
                best_dist = d
                best_max_range = max_range

        self.candidate_target = best
        if best is not None:
            rel_vx = active_ship.vx - best.vx
            rel_vy = active_ship.vy - best.vy
            self.candidate_rel_speed = math.hypot(rel_vx, rel_vy)
            self.candidate_angle_diff = _parallel_angle_diff(active_ship.angle, best.angle)
            self.candidate_dist = max(0.0, best_dist - (active_ship.radius + best.radius))
            self.candidate_in_range = best_dist <= best_max_range
            self.candidate_too_fast = self.candidate_rel_speed > DOCK_MAX_REL_SPEED
            self.candidate_bad_angle = self.candidate_angle_diff > DOCK_MAX_ANGLE_DIFF
        else:
            self.candidate_in_range = False
            self.candidate_too_fast = False
            self.candidate_bad_angle = False

    def try_dock(self, active_ship: Ship) -> bool:
        if self.docked_target is not None or not self.candidate_ready:
            return False
        target = self.candidate_target
        self.docked_target = target
        if hasattr(target, "docked_freeze"):
            target.docked_freeze = True
        dx = active_ship.x - target.x
        dy = active_ship.y - target.y
        self.dock_offset_angle = math.degrees(math.atan2(dy, dx))
        d_same = abs((active_ship.angle - target.angle + 180.0) % 360.0 - 180.0)
        self.dock_parallel_offset = 0.0 if d_same <= 90.0 else 180.0
        return True

    def undock(self) -> None:
        if self.docked_target is not None:
            if hasattr(self.docked_target, "docked_freeze"):
                self.docked_target.docked_freeze = False
            self.docked_target = None

    def draw(self, surface: pygame.Surface, active_ship: Ship, camera, time_s: float) -> None:
        if self.docked_target is not None:
            p1 = camera.world_to_screen(active_ship.x, active_ship.y)
            p2 = camera.world_to_screen(self.docked_target.x, self.docked_target.y)
            color = GREEN if self.docked_target.breached else ORANGE
            pygame.draw.line(surface, color, p1, p2, 2)
            mid = ((p1[0] + p2[0]) // 2, (p1[1] + p2[1]) // 2)
            pulse = 2 + int((math.sin(time_s * 8.0) + 1.0) * 1.5)
            pygame.draw.circle(surface, YELLOW, mid, pulse, 1)
            return

        if self.candidate_target is not None:
            sx, sy = camera.world_to_screen(self.candidate_target.x, self.candidate_target.y)
            if self.candidate_ready:
                color = GREEN
            elif self.candidate_in_range:
                color = YELLOW
            else:
                color = RED
            pygame.draw.circle(surface, color, (sx, sy), int(self.candidate_target.radius) + 12, 1)
