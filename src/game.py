"""Main Engine Loop: 60Hz Fixed Physics + 10Hz Logistics, 32x32 Chunks, Z-Layers 0-9, GridEntity."""

from dataclasses import dataclass
import math
import random
import pygame
from settings import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    SCALE,
    WINDOW_TITLE,
    FPS,
    FIXED_DT,
    LOGISTICS_DT,
    TILE_SIZE,
    SPACE_BLACK,
    O2_CYAN,
    WARN_ORANGE,
    ALARM_RED,
    GHOST_VALID,
    GHOST_INVALID,
)
from src.world.space import Starfield
from src.world.chunks import ChunkManager
from src.physics.grid_entity import GridEntity, make_block
from src.systems.particles import SpaceParticleSystem
from src.ui.pixel_ui import PixelUI, HOTBAR_BLOCKS
from src.audio import SoundBank


@dataclass
class Projectile:
    x: float
    y: float
    vx: float
    vy: float
    owner: GridEntity
    damage: int = 45
    life: float = 1.8


def _build_starter_ship(x: float, y: float) -> GridEntity:
    ship = GridEntity("PIONEER-1", x, y, angle=0.0, dampeners=True)
    # 5x3 modular industrial starter vessel
    layout = [
        ("ion_thruster", -2, -1), ("light_armor", -1, -1), ("uranium_reactor", 0, -1), ("light_armor", 1, -1),
        ("hydrogen_thruster", -2, 0), ("gyroscope", -1, 0), ("conveyor", 0, 0), ("cockpit", 1, 0), ("autocannon", 2, 0),
        ("ion_thruster", -2, 1), ("light_armor", -1, 1), ("battery", 0, 1), ("light_armor", 1, 1),
    ]
    for b_id, gx, gy in layout:
        ship.add_block(make_block(b_id, gx, gy))
    return ship


def _build_pirate_ship(name: str, x: float, y: float) -> GridEntity:
    ship = GridEntity(name, x, y, angle=180.0, dampeners=True)
    layout = [
        ("ion_thruster", -2, -1), ("heavy_armor", -1, -1), ("light_armor", 0, -1), ("light_armor", 1, -1),
        ("hydrogen_thruster", -2, 0), ("uranium_reactor", -1, 0), ("gyroscope", 0, 0), ("cockpit", 1, 0), ("autocannon", 2, 0),
        ("ion_thruster", -2, 1), ("heavy_armor", -1, 1), ("light_armor", 0, 1), ("light_armor", 1, 1),
    ]
    for b_id, gx, gy in layout:
        ship.add_block(make_block(b_id, gx, gy))
    return ship


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.scale = SCALE
        self.window_size = (INTERNAL_WIDTH * self.scale, INTERNAL_HEIGHT * self.scale)
        self.screen = pygame.display.set_mode(self.window_size)
        pygame.display.set_caption(WINDOW_TITLE)

        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True

        self.sfx = SoundBank()
        self.starfield = Starfield()
        self.chunks = ChunkManager(seed=42)
        self.particles = SpaceParticleSystem()
        self.ui = PixelUI()

        self.player_ship = _build_starter_ship(0.0, 0.0)
        self.grids: list[GridEntity] = [
            self.player_ship,
            _build_pirate_ship("RAIDER-ALPHA", 320.0, -40.0),
            _build_pirate_ship("RAIDER-BETA", -380.0, 220.0),
        ]
        self.projectiles: list[Projectile] = []
        self.suit = {"hp": 100.0, "o2": 100.0, "power": 100.0, "fuel": 100.0}
        self.build_mode = False
        self.shoot_cd = 0.0

        self.cam_x = self.player_ship.x - INTERNAL_WIDTH / 2
        self.cam_y = self.player_ship.y - INTERNAL_HEIGHT / 2

        self._phys_accum = 0.0
        self._log_accum = 0.0

    def _screen_to_grid(self, sx: float, sy: float) -> tuple[int, int]:
        return self.player_ship.world_to_grid(sx + self.cam_x, sy + self.cam_y)

    def _can_place_at(self, gx: int, gy: int) -> bool:
        if (gx, gy) in self.player_ship.cells:
            return False
        for nx, ny in ((gx + 1, gy), (gx - 1, gy), (gx, gy + 1), (gx, gy - 1)):
            if (nx, ny) in self.player_ship.cells:
                return True
        return False

    def _fire_weapons(self) -> None:
        if self.shoot_cd > 0.0:
            return
        self.shoot_cd = 0.22
        rad = math.radians(self.player_ship.angle)
        fx, fy = math.cos(rad), -math.sin(rad)
        fired = False
        for (gx, gy), b in self.player_ship.cells.items():
            if b.block_id == "autocannon" and b.build_progress >= 1.0:
                wx, wy = self.player_ship.local_to_world(gx + 0.8, gy)
                self.projectiles.append(
                    Projectile(
                        x=wx,
                        y=wy,
                        vx=self.player_ship.vx + fx * 340.0,
                        vy=self.player_ship.vy + fy * 340.0,
                        owner=self.player_ship,
                        damage=45,
                    )
                )
                fired = True
        if fired:
            self.sfx.play("shoot")

    def _step_physics(self, dt: float) -> None:
        if self.shoot_cd > 0.0:
            self.shoot_cd = max(0.0, self.shoot_cd - dt)

        keys = pygame.key.get_pressed()
        fwd = (1.0 if keys[pygame.K_w] or keys[pygame.K_UP] else 0.0) - (0.6 if keys[pygame.K_s] or keys[pygame.K_DOWN] else 0.0)
        strafe = (1.0 if keys[pygame.K_d] else 0.0) - (1.0 if keys[pygame.K_a] else 0.0)
        rot = (1.0 if keys[pygame.K_q] or keys[pygame.K_LEFT] else 0.0) - (1.0 if keys[pygame.K_e] or keys[pygame.K_RIGHT] else 0.0)

        self.player_ship.apply_controls(fwd, strafe, rot, dt)
        if fwd > 0.0 and random.random() < 0.7:
            rad = math.radians(self.player_ship.angle)
            ex, ey = self.player_ship.local_to_world(-2.4, 0.0)
            self.particles.emit(
                ex,
                ey,
                self.player_ship.vx - math.cos(rad) * 80.0,
                self.player_ship.vy + math.sin(rad) * 80.0,
                WARN_ORANGE,
                life=0.25,
                size=2,
                additive=True,
            )

        if keys[pygame.K_SPACE] or (pygame.mouse.get_pressed()[0] and not self.build_mode):
            self._fire_weapons()

        for g in self.grids:
            if g is not self.player_ship:
                g.apply_controls(0.0, 0.0, 0.0, dt)
            g.step_physics(dt)

        # Grid-to-grid collision separation & bounce
        for i in range(len(self.grids)):
            for j in range(i + 1, len(self.grids)):
                a, b = self.grids[i], self.grids[j]
                dx = b.x - a.x
                dy = b.y - a.y
                dist = math.hypot(dx, dy)
                min_dist = (a.radius + b.radius) * 0.78
                if 0.01 < dist < min_dist:
                    nx, ny = dx / dist, dy / dist
                    overlap = (min_dist - dist) * 0.5
                    a.x -= nx * overlap
                    a.y -= ny * overlap
                    b.x += nx * overlap
                    b.y += ny * overlap
                    rel_vn = (b.vx - a.vx) * nx + (b.vy - a.vy) * ny
                    if rel_vn < 0.0:
                        imp = -rel_vn * 0.65
                        a.vx -= nx * imp
                        a.vy -= ny * imp
                        b.vx += nx * imp
                        b.vy += ny * imp

        # Grid-to-asteroid chunk collision
        for g in self.grids:
            if g.is_static:
                continue
            for (gx, gy) in g.cells:
                wx, wy = g.local_to_world(gx, gy)
                if self.chunks.has_tile_at_world(wx, wy):
                    dx = g.x - wx
                    dy = g.y - wy
                    d = math.hypot(dx, dy) or 1.0
                    nx, ny = dx / d, dy / d
                    g.x += nx * 3.0
                    g.y += ny * 3.0
                    vn = g.vx * nx + g.vy * ny
                    if vn < 0.0:
                        g.vx -= nx * vn * 1.35
                        g.vy -= ny * vn * 1.35
                    break

        # Update projectiles & exact (gx, gy) block hit + BFS Grid-Split!
        alive_proj: list[Projectile] = []
        newly_split: list[GridEntity] = []
        for p in self.projectiles:
            p.life -= dt
            if p.life <= 0.0:
                continue
            p.x += p.vx * dt
            p.y += p.vy * dt

            if self.chunks.has_tile_at_world(p.x, p.y):
                self.particles.emit_burst(p.x, p.y, 5, [WARN_ORANGE], additive=True)
                continue

            hit = False
            for g in self.grids:
                if g is p.owner or not g.cells:
                    continue
                gx, gy = g.world_to_grid(p.x, p.y)
                if (gx, gy) in g.cells:
                    self.sfx.play("hit")
                    self.particles.emit_burst(p.x, p.y, 10, [WARN_ORANGE, ALARM_RED], additive=True)
                    splits = g.damage_block(gx, gy, p.damage)
                    newly_split.extend(splits)
                    hit = True
                    break
            if not hit:
                alive_proj.append(p)

        self.projectiles = alive_proj
        self.grids.extend(newly_split)
        self.grids = [g for g in self.grids if g.cells]

        self.starfield.update(dt)
        self.particles.update(dt)

        # Smooth camera follow
        tx = self.player_ship.x - INTERNAL_WIDTH / 2
        ty = self.player_ship.y - INTERNAL_HEIGHT / 2
        self.cam_x += (tx - self.cam_x) * min(1.0, 8.0 * dt)
        self.cam_y += (ty - self.cam_y) * min(1.0, 8.0 * dt)

    def _step_logistics(self, dt: float) -> None:
        # 10 Hz logistics tick (power status LEDs, suit recharge when docked/powered)
        for g in self.grids:
            supply = sum(b.definition.power_w for b in g.cells.values() if b.definition.power_w > 0)
            demand = sum(-b.definition.power_w for b in g.cells.values() if b.definition.power_w < 0)
            ok = supply >= demand
            for b in g.cells.values():
                b.status = "active" if ok else "idle"

    def _handle_event(self, event: pygame.event.Event) -> None:
        if event.type == pygame.QUIT:
            self.running = False
        elif event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.running = False
            elif event.key == pygame.K_z:
                self.player_ship.dampeners = not self.player_ship.dampeners
            elif event.key == pygame.K_b:
                self.build_mode = not self.build_mode
            elif event.key in (pygame.K_h, pygame.K_F1):
                self.ui.show_encyclopedia = not self.ui.show_encyclopedia
            elif event.key == pygame.K_o:
                self.ui.show_orion = not self.ui.show_orion
            elif pygame.K_1 <= event.key <= pygame.K_9:
                self.ui.selected_slot = event.key - pygame.K_1
            elif event.key == pygame.K_0:
                self.ui.selected_slot = 9
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3) and self.build_mode:
            mx, my = pygame.mouse.get_pos()
            gx, gy = self._screen_to_grid(mx / self.scale, my / self.scale)
            if self._can_place_at(gx, gy):
                b_id = HOTBAR_BLOCKS[self.ui.selected_slot]
                self.player_ship.add_block(make_block(b_id, gx, gy))
                self.sfx.play("dock")

    def _draw(self) -> None:
        # Z-0: Deep Space & Parallax
        self.canvas.fill(SPACE_BLACK)
        self.starfield.draw(self.canvas, self.cam_x, self.cam_y)

        # Z-3: 32x32 Asteroid / Terrain Chunks (culled to visible)
        self.chunks.draw_visible(self.canvas, self.cam_x, self.cam_y)

        # Z-5: GridEntities (pixel-snapped nearest-neighbor rotation)
        for g in self.grids:
            g.draw(self.canvas, self.cam_x, self.cam_y)

        # Build Ghost Overlay (45% opacity green/red)
        if self.build_mode and pygame.mouse.get_focused():
            mx, my = pygame.mouse.get_pos()
            gx, gy = self._screen_to_grid(mx / self.scale, my / self.scale)
            wx, wy = self.player_ship.local_to_world(gx, gy)
            sx = int(round(wx - self.cam_x))
            sy = int(round(wy - self.cam_y))
            valid = self._can_place_at(gx, gy)
            col = GHOST_VALID if valid else GHOST_INVALID
            ghost = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            ghost.fill((*col, 115))
            pygame.draw.rect(ghost, (*col, 230), (0, 0, TILE_SIZE, TILE_SIZE), 1)
            self.canvas.blit(ghost, ghost.get_rect(center=(sx, sy)))

        # Z-7/8: Projectiles & Particles
        for p in self.projectiles:
            px = int(round(p.x - self.cam_x))
            py = int(round(p.y - self.cam_y))
            pygame.draw.rect(self.canvas, O2_CYAN, (px - 1, py - 1, 3, 3))

        class _CamAdapter:
            def __init__(self, cx: float, cy: float) -> None:
                self.cx, self.cy = cx, cy

            def world_to_screen(self, wx: float, wy: float) -> tuple[int, int]:
                return int(round(wx - self.cx)), int(round(wy - self.cy))

        self.particles.draw(self.canvas, _CamAdapter(self.cam_x, self.cam_y))

        # Z-9: Sharp Pixel-UI & HUD
        self.ui.draw(
            self.canvas,
            self.player_ship,
            self.grids,
            self.build_mode,
            self.suit,
            self.clock.get_fps(),
        )

        # Nearest-neighbor integer upscale to window
        pygame.transform.scale(self.canvas, self.window_size, self.screen)
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            frame_dt = min(self.clock.tick(FPS) / 1000.0, 0.1)
            for event in pygame.event.get():
                self._handle_event(event)

            self._phys_accum += frame_dt
            while self._phys_accum >= FIXED_DT:
                self._step_physics(FIXED_DT)
                self._phys_accum -= FIXED_DT

            self._log_accum += frame_dt
            while self._log_accum >= LOGISTICS_DT:
                self._step_logistics(LOGISTICS_DT)
                self._log_accum -= LOGISTICS_DT

            self._draw()

        pygame.quit()
