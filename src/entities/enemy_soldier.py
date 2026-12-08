"""Enemy crew entities inside boarded ships: rifleman, shield, and medic roles."""

import math
import random
import pygame
from settings import (
    SOLDIER_SPEED,
    SOLDIER_MAX_HP,
    SOLDIER_SHOOT_COOLDOWN,
    SOLDIER_BULLET_SPEED,
    SOLDIER_DAMAGE,
    SOLDIER_AGGRO_RANGE,
    RED,
    ORANGE,
    WHITE,
    CYAN,
    GREEN,
)
from src.interior.map import InteriorMap


class EnemySoldier:
    def __init__(self, x: float, y: float, seed: int = 0, role: str = "rifleman") -> None:
        self.x = x
        self.y = y
        self.size = 10
        self.role = role
        base_hp = 75 if role == "shield" else (45 if role == "medic" else SOLDIER_MAX_HP)
        self.hp = base_hp
        self.max_hp = base_hp
        self._rng = random.Random(seed)
        self.shoot_cd = self._rng.uniform(0.4, SOLDIER_SHOOT_COOLDOWN)
        self.heal_cd = 2.0
        self.hit_flash = 0.0
        self.aim_angle = math.pi
        self._strafe_dir = self._rng.choice([-1.0, 1.0])
        self._strafe_timer = self._rng.uniform(1.0, 2.5)

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def rect(self) -> pygame.Rect:
        half = self.size // 2
        return pygame.Rect(int(round(self.x)) - half, int(round(self.y)) - half, self.size, self.size)

    def take_damage(self, amount: int, from_angle: float | None = None, ignore_shield: bool = False) -> None:
        if self.role == "shield" and not ignore_shield and from_angle is not None:
            # Frontal shield blocks half of incoming ballistic damage
            bullet_dir_x, bullet_dir_y = math.cos(from_angle), math.sin(from_angle)
            face_x, face_y = math.cos(self.aim_angle), math.sin(self.aim_angle)
            if bullet_dir_x * face_x + bullet_dir_y * face_y < -0.3:
                amount = max(4, amount // 2)
        self.hp = max(0, self.hp - amount)
        self.hit_flash = 0.12

    def update(self, dt: float, interior_map: InteriorMap, boarder, combat, squad: list | None = None) -> None:
        if not self.alive or not boarder.alive:
            return

        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)

        # Medic heals nearby injured crew
        if self.role == "medic" and squad:
            self.heal_cd -= dt
            if self.heal_cd <= 0.0:
                self.heal_cd = 2.5
                for ally in squad:
                    if ally is not self and ally.alive and ally.hp < ally.max_hp:
                        if math.hypot(ally.x - self.x, ally.y - self.y) <= 75.0:
                            ally.hp = min(ally.max_hp, ally.hp + 10)
                            combat.spawn_sparks(ally.x, ally.y, GREEN, count=4)
                            break

        dx = boarder.x - self.x
        dy = boarder.y - self.y
        dist = math.hypot(dx, dy)
        if dist > SOLDIER_AGGRO_RANGE:
            return

        has_los = not hasattr(interior_map, "has_line_of_sight") or interior_map.has_line_of_sight(
            self.x, self.y, boarder.x, boarder.y
        )
        if not has_los:
            return

        self.aim_angle = math.atan2(dy, dx)

        self._strafe_timer -= dt
        if self._strafe_timer <= 0:
            self._strafe_dir *= -1.0
            self._strafe_timer = self._rng.uniform(1.0, 2.2)

        spd = SOLDIER_SPEED * (0.78 if self.role == "shield" else 1.0)
        if dist > 64.0:
            mx = dx / (dist or 1.0)
            my = dy / (dist or 1.0)
        else:
            mx = (-dy / (dist or 1.0)) * self._strafe_dir * 0.65
            my = (dx / (dist or 1.0)) * self._strafe_dir * 0.65

        step_x = mx * spd * dt
        self.x += step_x
        if interior_map.collides_rect(self.rect):
            self.x -= step_x

        step_y = my * spd * dt
        self.y += step_y
        if interior_map.collides_rect(self.rect):
            self.y -= step_y

        if self.shoot_cd <= 0.0:
            self.shoot_cd = SOLDIER_SHOOT_COOLDOWN + self._rng.uniform(-0.15, 0.25)
            spread = self._rng.uniform(-0.08, 0.08)
            ang = self.aim_angle + spread
            combat.spawn_bullet(
                self.x + math.cos(ang) * 7,
                self.y + math.sin(ang) * 7,
                ang,
                SOLDIER_BULLET_SPEED,
                SOLDIER_DAMAGE,
                owner="enemy",
            )

    def draw(self, surface: pygame.Surface, camera) -> None:
        if not self.alive:
            return
        sx, sy = camera.world_to_screen(self.x, self.y)
        half = self.size // 2
        if self.hit_flash > 0:
            suit = WHITE
        elif self.role == "medic":
            suit = (75, 195, 115)
        elif self.role == "shield":
            suit = (150, 110, 75)
        else:
            suit = (185, 55, 65)

        pygame.draw.rect(surface, (70, 50, 62), (sx - half, sy - half + 1, self.size, self.size - 1))
        pygame.draw.circle(surface, suit, (sx, sy - 1), 4)
        vx = sx + int(round(math.cos(self.aim_angle) * 2))
        vy = sy - 1 + int(round(math.sin(self.aim_angle) * 2))
        pygame.draw.rect(surface, ORANGE, (vx - 2, vy - 1, 4, 2))

        if self.role == "shield":
            # Frontal riot shield arc
            fx, fy = math.cos(self.aim_angle), math.sin(self.aim_angle)
            px, py = -fy, fx
            p1 = (sx + int(fx * 6 + px * 5), sy + int(fy * 6 + py * 5))
            p2 = (sx + int(fx * 6 - px * 5), sy + int(fy * 6 - py * 5))
            pygame.draw.line(surface, CYAN, p1, p2, 2)
        else:
            gx = sx + int(round(math.cos(self.aim_angle) * 6))
            gy = sy + int(round(math.sin(self.aim_angle) * 6))
            pygame.draw.line(surface, (160, 140, 150), (sx, sy), (gx, gy), 2)

        if self.hp < self.max_hp:
            bar_w = 10
            fill = int(bar_w * (self.hp / self.max_hp))
            pygame.draw.rect(surface, (30, 30, 40), (sx - 5, sy - half - 4, bar_w, 2))
            pygame.draw.rect(surface, RED, (sx - 5, sy - half - 4, fill, 2))
