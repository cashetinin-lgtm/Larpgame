"""Player boarder entity with 3-weapon loadout: Pistol (1), Shotgun (2), Stun Baton (3)."""

import math
import pygame
from settings import (
    BOARDER_SPEED,
    BOARDER_MAX_HP,
    BOARDER_SHOOT_COOLDOWN,
    BULLET_SPEED,
    BULLET_DAMAGE,
    CYAN,
    WHITE,
    YELLOW,
    ORANGE,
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
        self.melee_flash = 0.0

        self.weapon = "pistol"  # "pistol", "shotgun", "baton"
        self.shotgun_ammo = 6
        self.shotgun_max = 6
        self.reload_timer = 0.0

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

    def set_weapon(self, weapon: str) -> None:
        if weapon in ("pistol", "shotgun", "baton"):
            self.weapon = weapon

    def start_reload(self) -> None:
        if self.weapon == "shotgun" and self.shotgun_ammo < self.shotgun_max and self.reload_timer <= 0.0:
            self.reload_timer = 1.05

    def _fire_weapon(self, combat, soldiers: list) -> None:
        muzzle_x = self.x + math.cos(self.aim_angle) * 7
        muzzle_y = self.y + math.sin(self.aim_angle) * 7

        if self.weapon == "pistol":
            self.shoot_cd = BOARDER_SHOOT_COOLDOWN
            self.muzzle_flash = 0.05
            combat.spawn_bullet(muzzle_x, muzzle_y, self.aim_angle, BULLET_SPEED, BULLET_DAMAGE, owner="player")

        elif self.weapon == "shotgun":
            if self.reload_timer > 0.0:
                return
            if self.shotgun_ammo <= 0:
                self.start_reload()
                return
            self.shotgun_ammo -= 1
            self.shoot_cd = 0.60
            self.muzzle_flash = 0.08
            for offset in (-0.20, -0.10, 0.0, 0.10, 0.20):
                combat.spawn_bullet(
                    muzzle_x,
                    muzzle_y,
                    self.aim_angle + offset,
                    BULLET_SPEED * 0.92,
                    14,
                    owner="player",
                )
            if self.shotgun_ammo == 0:
                self.start_reload()

        elif self.weapon == "baton":
            self.shoot_cd = 0.36
            self.melee_flash = 0.12
            fx, fy = math.cos(self.aim_angle), math.sin(self.aim_angle)
            for s in soldiers:
                if not s.alive:
                    continue
                dx = s.x - self.x
                dy = s.y - self.y
                dist = math.hypot(dx, dy)
                if dist <= 24.0 and (dx * fx + dy * fy) / (dist or 1.0) > 0.35:
                    # Check if behind soldier for silent stealth takedown
                    ex, ey = math.cos(s.aim_angle), math.sin(s.aim_angle)
                    from_behind = ((self.x - s.x) * ex + (self.y - s.y) * ey) / (dist or 1.0) < -0.25
                    dmg = 999 if from_behind else 40
                    s.take_damage(dmg, from_angle=self.aim_angle, ignore_shield=True)
                    combat.spawn_sparks(s.x, s.y, CYAN if from_behind else YELLOW, count=9)
                    if combat.sfx is not None:
                        combat.sfx.play("hit")

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        interior_map: InteriorMap,
        aim_world: tuple[float, float] | None,
        fire_pressed: bool,
        combat,
        soldiers: list | None = None,
    ) -> None:
        if not self.alive:
            return

        if self.shoot_cd > 0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)
        if self.hit_flash > 0:
            self.hit_flash = max(0.0, self.hit_flash - dt)
        if self.muzzle_flash > 0:
            self.muzzle_flash = max(0.0, self.muzzle_flash - dt)
        if self.melee_flash > 0:
            self.melee_flash = max(0.0, self.melee_flash - dt)
        if self.reload_timer > 0:
            self.reload_timer = max(0.0, self.reload_timer - dt)
            if self.reload_timer == 0.0:
                self.shotgun_ammo = self.shotgun_max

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

        dx = mx * BOARDER_SPEED * dt
        self.x += dx
        if interior_map.collides_rect(self.rect):
            self.x -= dx

        dy = my * BOARDER_SPEED * dt
        self.y += dy
        if interior_map.collides_rect(self.rect):
            self.y -= dy

        if fire_pressed and self.shoot_cd <= 0.0:
            self._fire_weapon(combat, soldiers or [])

    def draw(self, surface: pygame.Surface, camera) -> None:
        sx, sy = camera.world_to_screen(self.x, self.y)
        half = self.size // 2
        bx = sx - int(round(math.cos(self.aim_angle) * 4))
        by = sy - int(round(math.sin(self.aim_angle) * 4))
        pygame.draw.rect(surface, (235, 130, 45), (bx - 3, by - 3, 6, 6))

        suit = (255, 120, 120) if self.hit_flash > 0 else WHITE
        pygame.draw.rect(surface, (180, 195, 215), (sx - half, sy - half + 1, self.size, self.size - 1))
        pygame.draw.circle(surface, suit, (sx, sy - 1), 4)
        vx = sx + int(round(math.cos(self.aim_angle) * 2))
        vy = sy - 1 + int(round(math.sin(self.aim_angle) * 2))
        pygame.draw.rect(surface, CYAN, (vx - 2, vy - 1, 4, 2))

        gx = sx + int(round(math.cos(self.aim_angle) * 7))
        gy = sy + int(round(math.sin(self.aim_angle) * 7))
        weapon_col = CYAN if self.weapon == "baton" else (ORANGE if self.weapon == "shotgun" else (190, 210, 230))
        pygame.draw.line(surface, weapon_col, (sx, sy), (gx, gy), 2)
        if self.muzzle_flash > 0:
            pygame.draw.circle(surface, (255, 235, 110), (gx, gy), 3)
        if self.melee_flash > 0:
            pygame.draw.circle(surface, CYAN, (gx, gy), 6, 1)
