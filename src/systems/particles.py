"""Lightweight space particle system: thruster exhaust, RCS puffs, sparks, and venting."""

from dataclasses import dataclass
import math
import random
import pygame


@dataclass
class SpaceParticle:
    x: float
    y: float
    vx: float
    vy: float
    color: tuple[int, int, int]
    life: float
    max_life: float
    size: int = 2
    additive: bool = False


class SpaceParticleSystem:
    def __init__(self, max_particles: int = 280) -> None:
        self.particles: list[SpaceParticle] = []
        self.max_particles = max_particles
        self._rng = random.Random()

    def clear(self) -> None:
        self.particles.clear()

    def emit(
        self,
        x: float,
        y: float,
        vx: float,
        vy: float,
        color: tuple[int, int, int],
        life: float = 0.3,
        size: int = 2,
        additive: bool = False,
    ) -> None:
        if len(self.particles) >= self.max_particles:
            self.particles.pop(0)
        self.particles.append(SpaceParticle(x, y, vx, vy, color, life, life, size, additive))

    def emit_burst(
        self,
        x: float,
        y: float,
        count: int,
        colors: list[tuple[int, int, int]],
        speed_range: tuple[float, float] = (30.0, 100.0),
        life_range: tuple[float, float] = (0.18, 0.42),
        size: int = 2,
        additive: bool = False,
    ) -> None:
        for _ in range(count):
            ang = self._rng.uniform(0, math.tau)
            spd = self._rng.uniform(*speed_range)
            life = self._rng.uniform(*life_range)
            self.emit(
                x,
                y,
                math.cos(ang) * spd,
                math.sin(ang) * spd,
                self._rng.choice(colors),
                life=life,
                size=size,
                additive=additive,
            )

    def update(self, dt: float) -> None:
        alive: list[SpaceParticle] = []
        for p in self.particles:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt
            p.vx *= 0.96
            p.vy *= 0.96
            alive.append(p)
        self.particles = alive

    def draw(self, surface: pygame.Surface, camera) -> None:
        for p in self.particles:
            sx, sy = camera.world_to_screen(p.x, p.y)
            t = max(0.0, p.life / p.max_life)
            col = (int(p.color[0] * t), int(p.color[1] * t), int(p.color[2] * t))
            if p.additive:
                s = pygame.Surface((p.size + 2, p.size + 2), pygame.SRCALPHA)
                pygame.draw.rect(s, (*col, int(200 * t)), (1, 1, p.size, p.size))
                surface.blit(s, (sx - 1, sy - 1), special_flags=pygame.BLEND_RGBA_ADD)
            else:
                pygame.draw.rect(surface, col, (sx, sy, p.size, p.size))
