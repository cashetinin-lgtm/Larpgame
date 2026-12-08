"""Space background: radial-gradient additive nebulas, twinkling stars, distant planets, and asteroids."""

import math
import random
import pygame
from settings import WORLD_WIDTH, WORLD_HEIGHT, STAR_COUNT, INTERNAL_WIDTH, INTERNAL_HEIGHT


def _make_radial_nebula(radius: int, color: tuple[int, int, int], peak_alpha: int) -> pygame.Surface:
    """Pre-render a soft radial-gradient nebula blob (pre-multiplied RGB for additive blend)."""
    low_r = max(16, radius // 3)
    small = pygame.Surface((low_r * 2, low_r * 2), pygame.SRCALPHA)
    strength = peak_alpha / 255.0
    r_col, g_col, b_col = color
    for y in range(low_r * 2):
        dy = (y - low_r) / low_r
        for x in range(low_r * 2):
            dx = (x - low_r) / low_r
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                falloff = ((1.0 - d2) ** 2.2) * strength
                r = int(r_col * falloff)
                g = int(g_col * falloff)
                b = int(b_col * falloff)
                if r or g or b:
                    small.set_at((x, y), (r, g, b, 255))
    return pygame.transform.smoothscale(small, (radius * 2, radius * 2))


def _make_planet(radius: int, base_col: tuple[int, int, int], ring: bool = False) -> pygame.Surface:
    """Pre-render a distant pixel-art planet with subtle shading and optional rings."""
    pad = radius + 12 if ring else radius + 2
    surf = pygame.Surface((pad * 2, pad * 2), pygame.SRCALPHA)
    cx = cy = pad
    for y in range(-radius, radius + 1):
        for x in range(-radius, radius + 1):
            if x * x + y * y <= radius * radius:
                # Top-left rim lighting
                shade = 0.45 + 0.55 * max(0.0, (-x * 0.6 - y * 0.6) / radius + 0.35)
                shade = min(1.0, shade)
                col = (
                    int(base_col[0] * shade),
                    int(base_col[1] * shade),
                    int(base_col[2] * shade),
                    220,
                )
                surf.set_at((cx + x, cy + y), col)
    if ring:
        ring_rect = pygame.Rect(cx - radius - 10, cy - 4, (radius + 10) * 2, 8)
        pygame.draw.ellipse(surf, (180, 170, 210, 130), ring_rect, 2)
    return surf


class Asteroid:
    def __init__(self, x: float, y: float, radius: int, seed: int) -> None:
        self.x = x
        self.y = y
        self.radius = radius
        rng = random.Random(seed)
        self._rng = rng
        self.max_hp = float(radius * 3)
        self.hp = self.max_hp
        self.ore_yield = max(8, radius)
        self.mine_flash = 0.0
        self.vx = rng.uniform(-8.0, 8.0)
        self.vy = rng.uniform(-8.0, 8.0)
        self.angle = rng.uniform(0, 360)
        self.rot_speed = rng.uniform(-18.0, 18.0)

        size = radius * 2 + 4
        surf = pygame.Surface((size, size), pygame.SRCALPHA)
        cx = cy = size // 2
        pts = []
        steps = 9
        for i in range(steps):
            ang = (i / steps) * math.tau
            r = radius * rng.uniform(0.75, 1.05)
            pts.append((cx + math.cos(ang) * r, cy + math.sin(ang) * r))
        pygame.draw.polygon(surf, (62, 60, 72), pts)
        pygame.draw.polygon(surf, (95, 92, 108), pts, 1)
        for _ in range(3):
            ox = int(cx + rng.uniform(-radius * 0.4, radius * 0.4))
            oy = int(cy + rng.uniform(-radius * 0.4, radius * 0.4))
            col = rng.choice([(44, 42, 52), (140, 115, 75), (90, 130, 165)])
            pygame.draw.rect(surf, col, (ox, oy, 2, 2))
        self.base_sprite = surf

    def take_damage(self, amount: float) -> bool:
        self.hp = max(0.0, self.hp - amount)
        self.mine_flash = 0.12
        return self.hp <= 0.0

    def update(self, dt: float) -> None:
        if self.mine_flash > 0.0:
            self.mine_flash = max(0.0, self.mine_flash - dt)
        self.x = (self.x + self.vx * dt) % WORLD_WIDTH
        self.y = (self.y + self.vy * dt) % WORLD_HEIGHT
        self.angle = (self.angle + self.rot_speed * dt) % 360.0

    def draw(self, surface: pygame.Surface, camera) -> None:
        sx, sy = camera.world_to_screen(self.x, self.y)
        if -40 <= sx <= INTERNAL_WIDTH + 40 and -40 <= sy <= INTERNAL_HEIGHT + 40:
            rot = pygame.transform.rotate(self.base_sprite, self.angle)
            surface.blit(rot, rot.get_rect(center=(sx, sy)))
            if self.mine_flash > 0.0:
                pygame.draw.circle(surface, (120, 235, 255), (sx, sy), self.radius + 1, 1)


class Starfield:
    def __init__(self, seed: int = 42) -> None:
        rng = random.Random(seed)
        self.time = 0.0

        # 3 parallax layers of soft radial-gradient nebulas (additive blend)
        self.nebulas: list[tuple[float, float, float, pygame.Surface, float]] = []
        nebula_palette = [
            (95, 45, 145),   # deep violet
            (40, 75, 160),   # cosmic indigo/blue
            (140, 75, 45),   # warm amber dust
        ]
        layers = [0.08, 0.16, 0.26]
        for i in range(15):
            rad = rng.randint(58, 115)
            col = nebula_palette[i % len(nebula_palette)]
            blob = _make_radial_nebula(rad, col, peak_alpha=rng.randint(36, 58))
            self.nebulas.append(
                (
                    rng.uniform(0, WORLD_WIDTH),
                    rng.uniform(0, WORLD_HEIGHT),
                    layers[i % len(layers)],
                    blob,
                    rng.uniform(0, math.tau),
                )
            )

        # Rare distant planets on deep parallax
        self.planets: list[tuple[float, float, float, pygame.Surface]] = [
            (520.0, 320.0, 0.06, _make_planet(18, (110, 95, 155), ring=True)),
            (1850.0, 1100.0, 0.05, _make_planet(13, (165, 110, 85), ring=False)),
        ]

        # Stars with optional twinkling
        self.stars: list[tuple[float, float, float, tuple[int, int, int], int, float, float]] = []
        palette = [
            (180, 190, 220),
            (235, 240, 255),
            (130, 175, 240),
            (245, 210, 155),
        ]
        for _ in range(STAR_COUNT):
            x = rng.uniform(0, WORLD_WIDTH)
            y = rng.uniform(0, WORLD_HEIGHT)
            parallax = rng.choice([0.25, 0.45, 0.75, 1.0])
            color = rng.choice(palette)
            size = 2 if parallax == 1.0 and rng.random() < 0.2 else 1
            twinkle_spd = rng.uniform(1.8, 4.2) if rng.random() < 0.28 else 0.0
            twinkle_phase = rng.uniform(0, math.tau)
            self.stars.append((x, y, parallax, color, size, twinkle_spd, twinkle_phase))

        self.asteroids: list[Asteroid] = [
            Asteroid(
                rng.uniform(80, WORLD_WIDTH - 80),
                rng.uniform(80, WORLD_HEIGHT - 80),
                rng.randint(7, 15),
                seed + 500 + i,
            )
            for i in range(28)
        ]

    def update(self, dt: float) -> None:
        self.time += dt
        for a in self.asteroids:
            a.update(dt)

    def respawn_asteroid(self, ast: Asteroid, avoid_x: float, avoid_y: float) -> None:
        rng = ast._rng
        for _ in range(25):
            nx = rng.uniform(80, WORLD_WIDTH - 80)
            ny = rng.uniform(80, WORLD_HEIGHT - 80)
            if math.hypot(nx - avoid_x, ny - avoid_y) > 240.0:
                ast.x, ast.y = nx, ny
                break
        ast.hp = ast.max_hp
        ast.mine_flash = 0.0

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        for wx, wy, parallax, blob, phase in self.nebulas:
            sx = int(round((wx - cam_x * parallax) % (INTERNAL_WIDTH + 240))) - 120
            sy = int(round((wy - cam_y * parallax) % (INTERNAL_HEIGHT + 240))) - 120
            surface.blit(blob, blob.get_rect(center=(sx, sy)), special_flags=pygame.BLEND_RGBA_ADD)

        for wx, wy, parallax, planet in self.planets:
            sx = int(round((wx - cam_x * parallax) % (INTERNAL_WIDTH + 120))) - 60
            sy = int(round((wy - cam_y * parallax) % (INTERNAL_HEIGHT + 120))) - 60
            surface.blit(planet, planet.get_rect(center=(sx, sy)))

        for wx, wy, parallax, color, size, tw_spd, tw_ph in self.stars:
            sx = int(round((wx - cam_x * parallax) % INTERNAL_WIDTH))
            sy = int(round((wy - cam_y * parallax) % INTERNAL_HEIGHT))
            col = color
            if tw_spd > 0.0:
                factor = 0.55 + 0.45 * math.sin(self.time * tw_spd + tw_ph)
                col = (int(color[0] * factor), int(color[1] * factor), int(color[2] * factor))
            if size == 1:
                surface.set_at((sx, sy), col)
            else:
                pygame.draw.rect(surface, col, (sx, sy, 2, 2))
