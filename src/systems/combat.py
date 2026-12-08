"""Combat system: bullets and pixel impact particles."""

from dataclasses import dataclass
import math
import random
import pygame
from settings import YELLOW, RED, ORANGE, CYAN, WHITE
from src.interior.map import InteriorMap


@dataclass
class Bullet:
    x: float
    y: float
    vx: float
    vy: float
    damage: int
    owner: str  # "player" or "enemy"
    life: float = 1.6


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    life: float
    size: int = 2


class CombatSystem:
    def __init__(self, sfx=None) -> None:
        self.sfx = sfx
        self.bullets: list[Bullet] = []
        self.particles: list[Particle] = []

    def clear(self) -> None:
        self.bullets.clear()
        self.particles.clear()

    def spawn_bullet(
        self,
        x: float,
        y: float,
        angle_rad: float,
        speed: float,
        damage: int,
        owner: str,
    ) -> None:
        self.bullets.append(
            Bullet(
                x=x,
                y=y,
                vx=math.cos(angle_rad) * speed,
                vy=math.sin(angle_rad) * speed,
                damage=damage,
                owner=owner,
            )
        )
        if self.sfx is not None:
            self.sfx.play("shoot" if owner == "player" else "enemy_shoot")

    def spawn_sparks(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int] = ORANGE,
        count: int = 6,
    ) -> None:
        for _ in range(count):
            ang = random.uniform(0, math.tau)
            spd = random.uniform(25, 95)
            self.particles.append(
                Particle(
                    x=x,
                    y=y,
                    vx=math.cos(ang) * spd,
                    vy=math.sin(ang) * spd,
                    color=color,
                    life=random.uniform(0.15, 0.35),
                    size=random.choice([1, 2]),
                )
            )

    def update(self, dt: float, interior_map: InteriorMap, boarder, soldiers: list) -> None:
        surviving_bullets: list[Bullet] = []
        for b in self.bullets:
            b.life -= dt
            if b.life <= 0:
                continue
            b.x += b.vx * dt
            b.y += b.vy * dt

            b_rect = pygame.Rect(int(b.x) - 1, int(b.y) - 1, 3, 3)
            if interior_map.collides_rect(b_rect):
                broke = hasattr(interior_map, "damage_crate_at") and interior_map.damage_crate_at(b.x, b.y, b.damage)
                self.spawn_sparks(b.x, b.y, (175, 130, 80) if broke else YELLOW, count=8 if broke else 4)
                continue

            hit = False
            if b.owner == "player":
                for s in soldiers:
                    if s.alive and s.rect.colliderect(b_rect):
                        from_angle = math.atan2(b.vy, b.vx)
                        s.take_damage(b.damage, from_angle=from_angle)
                        self.spawn_sparks(b.x, b.y, RED if s.alive else ORANGE, count=7)
                        if self.sfx is not None:
                            self.sfx.play("hit")
                        hit = True
                        break
            else:
                if boarder.alive and boarder.rect.colliderect(b_rect):
                    boarder.take_damage(b.damage)
                    self.spawn_sparks(b.x, b.y, CYAN, count=6)
                    if self.sfx is not None:
                        self.sfx.play("hit")
                    hit = True

            if not hit:
                surviving_bullets.append(b)
        self.bullets = surviving_bullets

        surviving_particles: list[Particle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.92
            p.vy *= 0.92
            surviving_particles.append(p)
        self.particles = surviving_particles

    def draw(self, surface: pygame.Surface, camera) -> None:
        for b in self.bullets:
            sx, sy = camera.world_to_screen(b.x, b.y)
            color = WHITE if b.owner == "player" else RED
            pygame.draw.rect(surface, color, (sx - 1, sy - 1, 3, 3))

        for p in self.particles:
            sx, sy = camera.world_to_screen(p.x, p.y)
            pygame.draw.rect(surface, p.color, (sx, sy, p.size, p.size))
