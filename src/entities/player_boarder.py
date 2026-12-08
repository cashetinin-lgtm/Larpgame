"""Player boarder entity for interior top-down combat."""

import math
import pygame
from settings import (
    BOARDER_SPEED,
    BOARDER_MAX_HP,
    BOARDER_SHOOT_COOLDOWN,
    BULLET_SPEED,
    BULLET_DAMAGE,
    CYAN,
    BLUE,
    WHITE,
)
from src.interior.map import InteriorMap


class PlayerBoarder:
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y
        self.size = 10
        self.hp = BOARDER_MAX_HP
        self.max_hp = BOARDER_MAX_HP
        self.aim_angle = 0.0
        self.shoot_cd = 0.0
        self.hit_flash = 0.0
        self.muzzle_flash = 0.0

    @property
    def alive(self) -> bool:
        return self.hp > 0

    @property
    def rect(self) -> pygame.Rect:
        half = self.size // 2
        return pygame.Rect(int(round(self.x)) - half, int(round(self.y)) - half, self.size, self.size)

    def take_damage(self, amount: int) -> None:
        self.hp = max(0, self.hp - amount)
        self.hit_flash = 0.14

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        interior_map: InteriorMap,
        aim_world: tuple[float, float] | None,
        fire_pressed: bool,
        combat,
    ) -> None:
        if not self.alive:
            return

        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.muzzle_flash > 0:
            self.muzzle_flash = max(0.0, self.muzzle_flash - dt)

        mx = 0.0
        my = 0.0
        if keys[pygame.K_w] or keys[pygame.K_UP]:
            my -= 1.0
        if keys[pygame.K_s] or keys[pygame.K_DOWN]:
            my += 1.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            mx -= 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            mx += 1.0

        if mx != 0.0 or my != 0.0:
            norm = math.hypot(mx, my)
            mx /= norm
            my /= norm
            if aim_world is None:
                self.aim_angle = math.atan2(my, mx)

        if aim_world is not None:
            self.aim_angle = math.atan2(aim_world[1] - self.y, aim_world[0] - self.x)

        # Axis-separated movement against tile walls
        dx = mx * BOARDER_SPEED * dt
        self.x += dx
        if interior_map.collides_rect(self.rect):
            self.x -= dx

        dy = my * BOARDER_SPEED * dt
        self.y += dy
        if interior_map.collides_rect(self.rect):
            self.y -= dy

        if fire_pressed and self.shoot_cd <= 0.0:
            self.shoot_cd = BOARDER_SHOOT_COOLDOWN
            self.muzzle_flash = 0.05
            muzzle_x = self.x + math.cos(self.aim_angle) * 7
            muzzle_y = self.y + math.sin(self.aim_angle) * 7
            combat.spawn_bullet(
                muzzle_x,
                muzzle_y,
                self.aim_angle,
                BULLET_SPEED,
                BULLET_DAMAGE,
                owner="player",
            )

    def draw(self, surface: pygame.Surface, camera) -> None:
        sx, sy = camera.world_to_screen(self.x, self.y)
        half = self.size // 2
        # Orange EVA jetpack behind suit opposite aim direction
        bx = sx - int(round(math.cos(self.aim_angle) * 4))
        by = sy - int(round(math.sin(self.aim_angle) * 4))
        pygame.draw.rect(surface, (235, 130, 45), (bx - 3, by - 3, 6, 6))

        # White EVA space-suit helmet & shoulders
        suit = (255, 120, 120) if self.hit_flash > 0 else WHITE
        pygame.draw.rect(surface, (180, 195, 215), (sx - half, sy - half + 1, self.size, self.size - 1))
        pygame.draw.circle(surface, suit, (sx, sy - 1), 4)
        # Cyan visor facing aim direction
        vx = sx + int(round(math.cos(self.aim_angle) * 2))
        vy = sy - 1 + int(round(math.sin(self.aim_angle) * 2))
        pygame.draw.rect(surface, CYAN, (vx - 2, vy - 1, 4, 2))

        # Pixel plasma rifle toward aim_angle
        gx = sx + int(round(math.cos(self.aim_angle) * 7))
        gy = sy + int(round(math.sin(self.aim_angle) * 7))
        pygame.draw.line(surface, (190, 210, 230), (sx, sy), (gx, gy), 2)
        if self.muzzle_flash > 0:
            pygame.draw.circle(surface, (255, 235, 110), (gx, gy), 3)
