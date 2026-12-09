"""Base Ship entity with pixel-art sprite generation and 2D space physics."""

import math
import random
import pygame
from settings import TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT, PLAYER_THRUST, PLAYER_REVERSE_THRUST, PLAYER_ROT_SPEED, PLAYER_MAX_SPEED, SHIP_DAMPING, CYAN, BLUE, RED, ORANGE, GREEN, WHITE, DARK_GRAY, YELLOW
from src.interior.map import InteriorMap
from src.data.blocks import render_block_sprite
from src.physics.grid_entity import GridEntity
from src.systems.inventory import ComponentInventory


def make_ship_sprite(hull_color: tuple[int, int, int], accent_color: tuple[int, int, int], variant: str = "corvette") -> pygame.Surface:
    """Create a block-built modular pixel-art ship pointing right (0 degrees)."""
    surf = pygame.Surface((32, 32), pygame.SRCALPHA)
    armor = (105, 114, 130)
    seam = (34, 40, 52)
    conduit = (230, 175, 65)

    def block(x: int, y: int, w: int = 4, h: int = 4, col: tuple[int, int, int] = armor) -> None:
        pygame.draw.rect(surf, col, (x, y, w, h))
        pygame.draw.rect(surf, seam, (x, y, w, h), 1)

    if variant == "scout":
        # Compact modular scout with twin thrusters
        for bx in (8, 12, 16, 20):
            block(bx, 14, 4, 4, hull_color)
        block(10, 10, 4, 4, armor)
        block(10, 18, 4, 4, armor)
        block(14, 14, 4, 4, conduit)
        pygame.draw.rect(surf, accent_color, (21, 15, 3, 2))
        pygame.draw.rect(surf, DARK_GRAY, (5, 11, 3, 3))
        pygame.draw.rect(surf, DARK_GRAY, (5, 18, 3, 3))
    elif variant == "frigate":
        # Heavy industrial block-built frigate with visible power conduit
        for bx in range(6, 26, 4):
            for by in (8, 12, 16, 20):
                if bx >= 22 and by in (8, 20):
                    continue
                col = hull_color if by in (8, 20) else armor
                block(bx, by, 4, 4, col)
        pygame.draw.line(surf, conduit, (10, 15), (20, 15), 2)
        pygame.draw.rect(surf, accent_color, (22, 13, 4, 6))
        pygame.draw.rect(surf, WHITE, (23, 14, 2, 4))
        for ty in (9, 14, 19):
            pygame.draw.rect(surf, DARK_GRAY, (3, ty, 3, 4))
    else:
        # Balanced modular corvette
        for bx in range(7, 23, 4):
            for by in (10, 14, 18):
                if bx >= 19 and by in (10, 18):
                    continue
                col = hull_color if by in (10, 18) else armor
                block(bx, by, 4, 4, col)
        pygame.draw.line(surf, conduit, (9, 15), (17, 15), 2)
        pygame.draw.rect(surf, accent_color, (19, 14, 4, 4))
        pygame.draw.rect(surf, WHITE, (20, 15, 2, 2))
        pygame.draw.rect(surf, DARK_GRAY, (4, 11, 3, 3))
        pygame.draw.rect(surf, DARK_GRAY, (4, 18, 3, 3))
    return surf


class Ship:
    def __init__(
        self,
        name: str,
        x: float,
        y: float,
        angle: float = 0.0,
        faction: str = "player",
        variant: str = "corvette",
    ) -> None:
        self.name = name
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.angle = angle  # degrees, 0 = right, counter-clockwise in pygame
        self.faction = faction  # "player" or "enemy"
        self.variant = variant
        self.radius = 12.0 if variant != "frigate" else 14.0

        # Per-class handling multipliers so captured ships feel distinct
        stats = {
            "scout": (1.28, 1.32, 1.22),
            "corvette": (1.0, 1.0, 1.0),
            "frigate": (0.82, 0.72, 0.90),
        }.get(variant, (1.0, 1.0, 1.0))
        self.base_thrust_mult, self.base_rot_mult, self.base_speed_mult = stats
        self.thrust_mult, self.rot_mult, self.speed_mult = stats

        self.thrusting = False
        self.reversing = False
        self.boosting = False
        self.turning = 0.0
        self.inertial_dampeners = True
        self.fleet_mode = "GUARD"
        self.breached = False
        self.captured = faction == "player"
        self.interior_seed = hash((name, int(x), int(y))) & 0xFFFF
        base_map = InteriorMap(variant=variant, seed=self.interior_seed)
        self.module_grid = GridEntity(x, y, angle=-math.radians(angle))
        ox, oy = base_map.fill_module_grid(self.module_grid)
        self._console_rel = (base_map.console_tile[0] - ox, base_map.console_tile[1] - oy)
        self._breach_rel = (base_map.breach_tile[0] - ox, base_map.breach_tile[1] - oy)
        self._top_airlock_rel = (base_map.top_airlock_tile[0] - ox, base_map.top_airlock_tile[1] - oy)
        self._enemy_spawns_rel = [
            (int(sx // TILE_SIZE) - ox, int(sy // TILE_SIZE) - oy)
            for sx, sy in base_map.enemy_spawns
        ]
        self.core_cells = set(self.module_grid.cells.keys())
        self.cargo = ComponentInventory.starter() if faction == "player" else ComponentInventory()
        self.module_grid.set_cargo_mass(self.cargo.total_mass())
        self.interior_map = base_map
        self._rebuild_sprite()
        self.radius = max(self.base_sprite.get_width(), self.base_sprite.get_height()) * 0.42

    def refresh_mass_and_bonuses(self, thrust_upgrade: int = 0) -> None:
        """Sync cargo inventory mass into GridEntity and recalculate thrust/rot agility."""
        self.module_grid.set_cargo_mass(self.cargo.total_mass())
        mod_t, mod_r = self.get_module_bonuses()
        cargo_penalty = 1.0 / (1.0 + self.cargo.total_mass() / 350.0)
        self.thrust_mult = self.base_thrust_mult * (1.0 + 0.08 * thrust_upgrade + mod_t) * cargo_penalty
        self.rot_mult = self.base_rot_mult * (1.0 + mod_r) * (0.6 + 0.4 * cargo_penalty)
        self.speed_mult = self.base_speed_mult * (1.0 + 0.05 * thrust_upgrade) * (0.7 + 0.3 * cargo_penalty)

    def sync_interior_from_grid(self) -> InteriorMap:
        """Rebuild InteriorMap & exterior sprites directly from module_grid (single source of truth)."""
        self.interior_map = InteriorMap.from_module_grid(
            self.module_grid,
            variant=self.variant,
            top_airlock_rel=self._top_airlock_rel,
            breach_rel=self._breach_rel,
            console_rel=self._console_rel,
            enemy_spawns_rel=self._enemy_spawns_rel,
        )
        self._rebuild_sprite()
        self.radius = max(self.base_sprite.get_width(), self.base_sprite.get_height()) * 0.42
        return self.interior_map

    def _grid_bounds(self) -> tuple[int, int, int, int]:
        if not self.module_grid.cells:
            return (0, 0, 1, 1)
        min_gx = min(gx for gx, _ in self.module_grid.cells)
        max_gx = max(gx for gx, _ in self.module_grid.cells)
        min_gy = min(gy for _, gy in self.module_grid.cells)
        max_gy = max(gy for _, gy in self.module_grid.cells)
        return min_gx, min_gy, max_gx - min_gx + 1, max_gy - min_gy + 1

    def grid_cell_to_world(self, gx: int, gy: int) -> tuple[float, float]:
        min_gx, min_gy, cols, rows = self._grid_bounds()
        lx = (gx - min_gx + 0.5 - cols * 0.5) * 8.0 + 3.0
        ly = (gy - min_gy + 0.5 - rows * 0.5) * 8.0
        rad = math.radians(self.angle)
        return (
            self.x + lx * math.cos(rad) + ly * math.sin(rad),
            self.y - lx * math.sin(rad) + ly * math.cos(rad),
        )

    def world_to_grid_cell(self, wx: float, wy: float) -> tuple[int, int]:
        min_gx, min_gy, cols, rows = self._grid_bounds()
        dx = wx - self.x
        dy = wy - self.y
        rad = math.radians(self.angle)
        lx = dx * math.cos(rad) - dy * math.sin(rad)
        ly = dx * math.sin(rad) + dy * math.cos(rad)
        gx = int(round((lx - 3.0) / 8.0 + cols * 0.5 - 0.5 + min_gx))
        gy = int(round(ly / 8.0 + rows * 0.5 - 0.5 + min_gy))
        return gx, gy

    def get_module_bonuses(self) -> tuple[float, float]:
        """Return (extra_thrust_ratio, extra_rot_ratio) from player-built ship modules."""
        extra_thrust = 0.0
        extra_rot = 0.0
        for pos, b in self.module_grid.cells.items():
            if pos in self.core_cells or b.build_progress < 1.0:
                continue
            if b.block_id == "thruster":
                extra_thrust += 0.06
            elif b.block_id == "gyro":
                extra_rot += 0.08
        return extra_thrust, extra_rot

    def _rebuild_sprite(self) -> None:
        if self.captured:
            trim = GREEN if self.faction == "enemy" else CYAN
        else:
            trim = RED if self.variant != "frigate" else (215, 70, 90)
        self.roof_sprite = self.interior_map.render_ship_surface(
            wall_trim=trim,
            breached=self.breached,
            block_size=8,
            roof_only=True,
        )
        self.interior_sprite = self.interior_map.render_ship_surface(
            wall_trim=trim,
            breached=self.breached,
            block_size=8,
            roof_only=False,
        )
        self.base_sprite = self.roof_sprite

    def mark_breached(self) -> None:
        self.breached = True
        self._rebuild_sprite()

    def mark_captured(self) -> None:
        self.captured = True
        self._rebuild_sprite()

    def handle_player_input(self, keys: pygame.key.ScancodeWrapper, dt: float) -> None:
        rot = 0.0
        if keys[pygame.K_a] or keys[pygame.K_LEFT]:
            rot += 1.0
        if keys[pygame.K_d] or keys[pygame.K_RIGHT]:
            rot -= 1.0
        self.turning = rot
        self.angle = (self.angle + rot * PLAYER_ROT_SPEED * self.rot_mult * dt) % 360.0

        rad = math.radians(self.angle)
        fx = math.cos(rad)
        fy = -math.sin(rad)

        self.thrusting = bool(keys[pygame.K_w] or keys[pygame.K_UP])
        self.reversing = bool(keys[pygame.K_s] or keys[pygame.K_DOWN])
        self.boosting = self.thrusting and bool(keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])

        thrust_scale = 1.45 if self.boosting else 1.0
        if self.thrusting:
            self.vx += fx * PLAYER_THRUST * self.thrust_mult * thrust_scale * dt
            self.vy += fy * PLAYER_THRUST * self.thrust_mult * thrust_scale * dt
        elif self.reversing:
            self.vx -= fx * PLAYER_REVERSE_THRUST * self.thrust_mult * dt
            self.vy -= fy * PLAYER_REVERSE_THRUST * self.thrust_mult * dt

    def emit_effects(self, particles) -> None:
        rad = math.radians(self.angle)
        fx = math.cos(rad)
        fy = -math.sin(rad)
        stern_dist = self.base_sprite.get_width() * 0.5 + 2
        px_perp = -math.sin(rad)
        py_perp = -math.cos(rad)

        # Main thruster exhaust
        if self.thrusting:
            cols = [CYAN, WHITE, BLUE] if self.boosting else [ORANGE, YELLOW, RED]
            spd = 95.0 if self.boosting else 60.0
            for offset in (-12, 0, 12):
                if random.random() < (0.85 if self.boosting else 0.55):
                    ex = self.x - fx * stern_dist + px_perp * offset
                    ey = self.y - fy * stern_dist + py_perp * offset
                    jitter = random.uniform(-0.22, 0.22)
                    particles.emit(
                        ex,
                        ey,
                        self.vx - math.cos(rad + jitter) * spd,
                        self.vy + math.sin(rad + jitter) * spd,
                        random.choice(cols),
                        life=random.uniform(0.18, 0.34),
                        size=2 if self.boosting else random.choice([1, 2]),
                        additive=True,
                    )

        # RCS puffs when rotating
        if self.turning != 0.0 and random.random() < 0.55:
            side = self.turning
            rx = self.x + fx * (self.base_sprite.get_width() * 0.35) + px_perp * (side * 14)
            ry = self.y + fy * (self.base_sprite.get_width() * 0.35) + py_perp * (side * 14)
            particles.emit(
                rx,
                ry,
                self.vx + px_perp * side * 38,
                self.vy + py_perp * side * 38,
                (190, 225, 255),
                life=0.18,
                size=1,
                additive=True,
            )

        # Zero-G velocity trail when inertial dampeners are off
        if not self.inertial_dampeners and math.hypot(self.vx, self.vy) > 35.0 and random.random() < 0.45:
            particles.emit(
                self.x - fx * stern_dist,
                self.y - fy * stern_dist,
                -self.vx * 0.12 + random.uniform(-6, 6),
                -self.vy * 0.12 + random.uniform(-6, 6),
                (90, 185, 235),
                life=0.42,
                size=1,
                additive=True,
            )

    def update_physics(self, dt: float) -> None:
        speed = math.hypot(self.vx, self.vy)
        max_spd = PLAYER_MAX_SPEED * self.speed_mult * (1.35 if self.boosting else 1.0)
        if speed > max_spd:
            scale = max_spd / speed
            self.vx *= scale
            self.vy *= scale

        if self.inertial_dampeners:
            damping = SHIP_DAMPING ** (dt * 60.0)
            self.vx *= damping
            self.vy *= damping

        self.x += self.vx * dt
        self.y += self.vy * dt

        # Soft bounce at world edges
        margin = 24.0
        if self.x < margin:
            self.x = margin
            self.vx = abs(self.vx) * 0.4
        elif self.x > WORLD_WIDTH - margin:
            self.x = WORLD_WIDTH - margin
            self.vx = -abs(self.vx) * 0.4

        if self.y < margin:
            self.y = margin
            self.vy = abs(self.vy) * 0.4
        elif self.y > WORLD_HEIGHT - margin:
            self.y = WORLD_HEIGHT - margin
            self.vy = -abs(self.vy) * 0.4

        self.module_grid.x = self.x
        self.module_grid.y = self.y
        self.module_grid.vx = self.vx
        self.module_grid.vy = self.vy
        self.module_grid.angle = -math.radians(self.angle)

    def update_fleet_ai(
        self,
        dt: float,
        active_ship: "Ship",
        enemy_ships: list["Ship"],
        slot_idx: int = 0,
    ) -> None:
        """Autonomous escort autopilot for captured/owned non-active ships."""
        if not self.captured or self is active_ship or getattr(self, "docked_freeze", False):
            self.thrusting = False
            self.update_physics(dt)
            return

        tx: float | None = None
        ty: float | None = None
        stop_dist = 80.0

        if self.fleet_mode == "FOLLOW":
            ang_off = math.radians(active_ship.angle + 140.0 + slot_idx * 55.0)
            tx = active_ship.x + math.cos(ang_off) * 95.0
            ty = active_ship.y - math.sin(ang_off) * 95.0
            stop_dist = 36.0
        elif self.fleet_mode == "ATTACK":
            nearest = None
            nearest_d = float("inf")
            for e in enemy_ships:
                if e.captured:
                    continue
                d = math.hypot(e.x - self.x, e.y - self.y)
                if d < nearest_d:
                    nearest_d = d
                    nearest = e
            if nearest is not None:
                tx, ty = nearest.x, nearest.y
                stop_dist = max(65.0, self.radius + nearest.radius + 38.0)

        if tx is None or ty is None:
            self.thrusting = False
            self.turning = 0.0
            self.update_physics(dt)
            return

        dx = tx - self.x
        dy = ty - self.y
        dist = math.hypot(dx, dy)
        desired_angle = math.degrees(math.atan2(-dy, dx)) % 360.0
        diff = (desired_angle - self.angle + 180.0) % 360.0 - 180.0
        max_turn = PLAYER_ROT_SPEED * self.rot_mult * 0.8 * dt
        if abs(diff) > 2.0:
            step = max(-max_turn, min(max_turn, diff))
            self.angle = (self.angle + step) % 360.0
            self.turning = 1.0 if step > 0 else -1.0
        else:
            self.turning = 0.0

        if dist > stop_dist and abs(diff) < 55.0:
            rad = math.radians(self.angle)
            self.vx += math.cos(rad) * PLAYER_THRUST * self.thrust_mult * 0.6 * dt
            self.vy += -math.sin(rad) * PLAYER_THRUST * self.thrust_mult * 0.6 * dt
            self.thrusting = True
        else:
            self.thrusting = False
            self.vx *= 0.94 ** (dt * 60.0)
            self.vy *= 0.94 ** (dt * 60.0)

        self.update_physics(dt)

    def draw(
        self,
        surface: pygame.Surface,
        camera,
        is_active: bool = False,
        show_interior: bool = False,
    ) -> None:
        sx, sy = camera.world_to_screen(self.x, self.y)
        sprite = self.interior_sprite if show_interior else self.roof_sprite
        rot = pygame.transform.rotate(sprite, self.angle)
        rect = rot.get_rect(center=(sx, sy)) if False else None
        rotated = rot
        rect = rotated.get_rect(center=(sx, sy))
        surface.blit(rotated, rect)

        # Render unfinished construction frames & added equipment badges beyond the core hull
        for (gx, gy), b in self.module_grid.cells.items():
            is_frame = b.build_progress < 1.0
            is_badge = (gx, gy) not in self.core_cells and b.block_id in ("thruster", "gyro", "reactor", "cargo")
            if not is_frame and not is_badge:
                continue
            bx, by = self.grid_cell_to_world(gx, gy)
            bsx, bsy = camera.world_to_screen(bx, by)
            blk8 = pygame.transform.scale(render_block_sprite(b), (8, 8))
            brot = pygame.transform.rotate(blk8, self.angle)
            surface.blit(brot, brot.get_rect(center=(int(round(bsx)), int(round(bsy)))))

        # Thruster flames at the stern
        if self.thrusting:
            rad = math.radians(self.angle)
            stern_dist = self.base_sprite.get_width() * 0.5 + 3
            px_perp = -math.sin(rad)
            py_perp = -math.cos(rad)
            outer_col = CYAN if self.boosting else ORANGE
            inner_col = WHITE if self.boosting else YELLOW
            outer_r = 4 if self.boosting else 3
            for offset in (-12, 0, 12):
                bx = sx - math.cos(rad) * stern_dist + px_perp * offset
                by = sy + math.sin(rad) * stern_dist + py_perp * offset
                pygame.draw.circle(surface, outer_col, (int(bx), int(by)), outer_r)
                pygame.draw.circle(surface, inner_col, (int(bx), int(by)), 1)

        # Subtle corner bracket indicator on active ship
        if is_active:
            r = int(self.radius) + 6
            for dx in (-r, r):
                for dy in (-r, r):
                    cx, cy = sx + dx, sy + dy
                    sx_dir = -1 if dx > 0 else 1
                    sy_dir = -1 if dy > 0 else 1
                    pygame.draw.line(surface, CYAN, (cx, cy), (cx + sx_dir * 8, cy), 1)
                    pygame.draw.line(surface, CYAN, (cx, cy), (cx, cy + sy_dir * 8), 1)
