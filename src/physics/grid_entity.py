"""GridEntity rigid-body physics, thruster torque, and BFS Grid-Split destruction (Section 3.1)."""

from collections import deque
from dataclasses import dataclass
import math
import pygame
from settings import (
    TILE_SIZE,
    OUTLINE_DARK,
    STEEL_MID,
    WARN_ORANGE,
    ALARM_RED,
    URANIUM_GREEN,
    GHOST_VALID,
)
from src.data.blocks import BLOCKS, BlockDef


def _shade(col: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor))),
    )


@dataclass
class BlockInstance:
    block_id: str
    gx: int
    gy: int
    rotation: int = 0          # degrees: 0=right, 90=up, 180=left, 270=down
    hp: int = 100
    max_hp: int = 100
    build_progress: float = 1.0  # 0.0=ghost, <1.0=frame, 1.0=complete
    inventory_mass: float = 0.0
    status: str = "active"     # "active", "idle", "error"

    @property
    def definition(self) -> BlockDef:
        return BLOCKS[self.block_id]

    @property
    def mass(self) -> float:
        return self.definition.mass + self.inventory_mass

    def draw_tile(self, surface: pygame.Surface, sx: int, sy: int) -> None:
        d = self.definition
        rect = pygame.Rect(sx, sy, TILE_SIZE, TILE_SIZE)

        # State 1: Blueprint / Ghost
        if self.build_progress <= 0.0:
            ghost = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            ghost.fill((*GHOST_VALID, 115))
            pygame.draw.rect(ghost, (*GHOST_VALID, 220), (0, 0, TILE_SIZE, TILE_SIZE), 1)
            surface.blit(ghost, (sx, sy))
            return

        # State 2: Metal Frame (< 100% build progress)
        if self.build_progress < 1.0:
            pygame.draw.rect(surface, OUTLINE_DARK, rect, 1)
            pygame.draw.rect(surface, STEEL_MID, (sx + 1, sy + 1, TILE_SIZE - 2, TILE_SIZE - 2), 2)
            pygame.draw.line(surface, STEEL_MID, (sx + 2, sy + 2), (sx + TILE_SIZE - 3, sy + TILE_SIZE - 3), 1)
            pygame.draw.line(surface, STEEL_MID, (sx + TILE_SIZE - 3, sy + 2), (sx + 2, sy + TILE_SIZE - 3), 1)
            return

        # State 3: Complete 16x16 block with 1px #141013 outline + 135 deg bevel
        pygame.draw.rect(surface, d.color, rect)
        hi = _shade(d.color, 1.20)
        sh = _shade(d.color, 0.75)
        pygame.draw.line(surface, hi, (sx + 1, sy + 1), (sx + TILE_SIZE - 2, sy + 1), 1)
        pygame.draw.line(surface, hi, (sx + 1, sy + 1), (sx + 1, sy + TILE_SIZE - 2), 1)
        pygame.draw.line(surface, sh, (sx + 1, sy + TILE_SIZE - 2), (sx + TILE_SIZE - 2, sy + TILE_SIZE - 2), 1)
        pygame.draw.line(surface, sh, (sx + TILE_SIZE - 2, sy + 1), (sx + TILE_SIZE - 2, sy + TILE_SIZE - 2), 1)

        # Accent detail by block type
        if d.id == "cockpit":
            pygame.draw.rect(surface, d.accent, (sx + 4, sy + 4, 8, 8))
            pygame.draw.rect(surface, (240, 244, 255), (sx + 5, sy + 5, 3, 2))
        elif d.id in ("ion_thruster", "hydrogen_thruster"):
            pygame.draw.rect(surface, d.accent, (sx + 2, sy + 4, 4, 8))
            pygame.draw.rect(surface, OUTLINE_DARK, (sx + 6, sy + 3, 7, 10), 1)
        elif d.id in ("uranium_reactor", "gyroscope", "battery"):
            pygame.draw.rect(surface, d.accent, (sx + 5, sy + 5, 6, 6))
        elif d.id == "conveyor":
            pygame.draw.line(surface, d.accent, (sx + 3, sy + 8), (sx + 12, sy + 8), 2)
        elif d.id == "autocannon":
            pygame.draw.rect(surface, d.accent, (sx + 10, sy + 6, 5, 4))

        pygame.draw.rect(surface, OUTLINE_DARK, rect, 1)

        # 2x2 px Status LED (Green=active, Yellow=idle, Red=error)
        if d.power_w != 0.0 or d.id == "cockpit":
            led = URANIUM_GREEN if self.status == "active" else (WARN_ORANGE if self.status == "idle" else ALARM_RED)
            pygame.draw.rect(surface, led, (sx + 2, sy + 2, 2, 2))

        # State 4: 3-stage damage crack overlay (<75%, <40%, <15%)
        hp_ratio = self.hp / max(1, self.max_hp)
        if hp_ratio < 0.75:
            pygame.draw.line(surface, OUTLINE_DARK, (sx + 3, sy + 3), (sx + 8, sy + 7), 1)
        if hp_ratio < 0.40:
            pygame.draw.line(surface, OUTLINE_DARK, (sx + 8, sy + 7), (sx + 12, sy + 13), 1)
            pygame.draw.line(surface, OUTLINE_DARK, (sx + 8, sy + 7), (sx + 4, sy + 12), 1)
        if hp_ratio < 0.15:
            pygame.draw.line(surface, ALARM_RED, (sx + 3, sy + 13), (sx + 13, sy + 4), 1)


def make_block(block_id: str, gx: int, gy: int, rotation: int = 0) -> BlockInstance:
    d = BLOCKS[block_id]
    return BlockInstance(
        block_id=block_id,
        gx=gx,
        gy=gy,
        rotation=rotation,
        hp=d.hp,
        max_hp=d.hp,
        build_progress=1.0,
    )


class GridEntity:
    def __init__(
        self,
        name: str,
        x: float,
        y: float,
        angle: float = 0.0,
        is_static: bool = False,
        dampeners: bool = True,
    ) -> None:
        self.name = name
        self.x = x
        self.y = y
        self.vx = 0.0
        self.vy = 0.0
        self.angle = angle          # degrees, 0=right, CCW
        self.omega = 0.0            # angular velocity deg/s
        self.is_static = is_static
        self.dampeners = dampeners
        self.cells: dict[tuple[int, int], BlockInstance] = {}

        self.total_mass = 1.0
        self.com_gx = 0.0
        self.com_gy = 0.0
        self.bbox_cx = 0.0
        self.bbox_cy = 0.0
        self.radius = TILE_SIZE
        self.moment_of_inertia = 1000.0
        self.thrusting = False

        self._cached_surface: pygame.Surface | None = None
        self._origin_gx = 0
        self._origin_gy = 0
        self._dirty = True

    def add_block(self, block: BlockInstance) -> None:
        self.cells[(block.gx, block.gy)] = block
        self._dirty = True
        self.recompute_mass_properties()

    def recompute_mass_properties(self) -> None:
        if not self.cells:
            self.total_mass = 1.0
            self.com_gx = 0.0
            self.com_gy = 0.0
            self.moment_of_inertia = 1000.0
            return

        total_m = 0.0
        sum_x = 0.0
        sum_y = 0.0
        for (gx, gy), b in self.cells.items():
            m = b.mass
            total_m += m
            sum_x += gx * m
            sum_y += gy * m

        self.total_mass = max(1.0, total_m)
        self.com_gx = sum_x / self.total_mass
        self.com_gy = sum_y / self.total_mass

        min_x = min(gx for gx, _ in self.cells)
        max_x = max(gx for gx, _ in self.cells)
        min_y = min(gy for _, gy in self.cells)
        max_y = max(gy for _, gy in self.cells)
        self.bbox_cx = (min_x + max_x) * 0.5
        self.bbox_cy = (min_y + max_y) * 0.5
        self.radius = max(TILE_SIZE, math.hypot((max_x - min_x + 1) * TILE_SIZE * 0.5, (max_y - min_y + 1) * TILE_SIZE * 0.5))

        inertia = 0.0
        for (gx, gy), b in self.cells.items():
            rx = (gx - self.com_gx) * TILE_SIZE
            ry = (gy - self.com_gy) * TILE_SIZE
            inertia += b.mass * (rx * rx + ry * ry + (TILE_SIZE * TILE_SIZE) / 6.0)
        self.moment_of_inertia = max(500.0, inertia)

    def apply_controls(self, thrust_fwd: float, thrust_strafe: float, rot_input: float, dt: float) -> None:
        if self.is_static or not self.cells:
            return

        rad = math.radians(self.angle)
        cos_a = math.cos(rad)
        sin_a = -math.sin(rad)

        total_fx = 0.0
        total_fy = 0.0
        total_torque = 0.0
        has_gyro = False
        self.thrusting = thrust_fwd > 0.0

        # Sum thruster forces & real torque tau = r x F around centerOfMass
        for (gx, gy), b in self.cells.items():
            d = b.definition
            if d.thrust_n > 0.0 and b.build_progress >= 1.0:
                t_rad = math.radians(b.rotation)
                dir_lx = math.cos(t_rad)
                dir_ly = -math.sin(t_rad)

                drive = max(0.0, thrust_fwd * dir_lx + thrust_strafe * dir_ly)
                if drive > 0.0:
                    f_local_x = dir_lx * d.thrust_n * drive * 1.65
                    f_local_y = dir_ly * d.thrust_n * drive * 1.65
                    rx = (gx - self.com_gx) * TILE_SIZE
                    ry = (gy - self.com_gy) * TILE_SIZE
                    total_torque += (rx * (-f_local_y) - ry * f_local_x) * 0.015

                    total_fx += f_local_x * cos_a - f_local_y * sin_a
                    total_fy += f_local_x * sin_a + f_local_y * cos_a

            if d.id == "cockpit" and b.build_progress >= 1.0:
                # Built-in RCS micro-thrusters for reverse & strafe maneuvering
                rcs_x = min(0.0, thrust_fwd) * self.total_mass * 150.0
                rcs_y = thrust_strafe * self.total_mass * 140.0
                total_fx += rcs_x * cos_a - rcs_y * sin_a
                total_fy += rcs_x * sin_a + rcs_y * cos_a

            if d.gyro_torque > 0.0 and b.build_progress >= 1.0:
                has_gyro = True
                total_torque += rot_input * d.gyro_torque * 5.0

        # Gyroscope auto-trims unwanted CoM torque when dampeners are active
        if self.dampeners and has_gyro and rot_input == 0.0:
            total_torque = 0.0

        # Linear acceleration a = F / m
        self.vx += (total_fx / self.total_mass) * dt
        self.vy += (total_fy / self.total_mass) * dt
        spd = math.hypot(self.vx, self.vy)
        if spd > 260.0:
            s = 260.0 / spd
            self.vx *= s
            self.vy *= s

        # Angular acceleration alpha = tau / I
        self.omega += (total_torque / self.moment_of_inertia) * 57.3 * dt

        # Inertial Dampeners counter-fire to stabilize drift
        if self.dampeners:
            if thrust_fwd == 0.0 and thrust_strafe == 0.0:
                damp = 0.94 ** (dt * 60.0)
                self.vx *= damp
                self.vy *= damp
            if rot_input == 0.0:
                ang_damp = 0.84 ** (dt * 60.0)
                self.omega *= ang_damp

        self.omega = max(-180.0, min(180.0, self.omega))

    def step_physics(self, dt: float) -> None:
        if self.is_static:
            return
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.angle = (self.angle + self.omega * dt) % 360.0

    def local_to_world(self, gx: float, gy: float) -> tuple[float, float]:
        lx = (gx - self.com_gx) * TILE_SIZE
        ly = (gy - self.com_gy) * TILE_SIZE
        rad = math.radians(self.angle)
        wx = self.x + lx * math.cos(rad) + ly * math.sin(rad)
        wy = self.y - lx * math.sin(rad) + ly * math.cos(rad)
        return wx, wy

    def world_to_grid(self, wx: float, wy: float) -> tuple[int, int]:
        dx = wx - self.x
        dy = wy - self.y
        rad = math.radians(self.angle)
        lx = dx * math.cos(rad) - dy * math.sin(rad)
        ly = dx * math.sin(rad) + dy * math.cos(rad)
        gx = int(round(lx / TILE_SIZE + self.com_gx))
        gy = int(round(ly / TILE_SIZE + self.com_gy))
        return gx, gy

    def damage_block(self, gx: int, gy: int, dmg: int) -> list["GridEntity"]:
        """Apply damage to cell (gx, gy). Returns newly split GridEntities if BFS finds islands."""
        key = (gx, gy)
        if key not in self.cells:
            return []
        b = self.cells[key]
        b.hp -= dmg
        self._dirty = True
        if b.hp > 0:
            return []

        del self.cells[key]
        if not self.cells:
            return []
        return self._split_disconnected_components()

    def _split_disconnected_components(self) -> list["GridEntity"]:
        """BFS 4-neighbor flood-fill; largest stays, disconnected islands spawn as new GridEntities."""
        visited: set[tuple[int, int]] = set()
        components: list[list[tuple[int, int]]] = []

        for start in self.cells:
            if start in visited:
                continue
            comp: list[tuple[int, int]] = []
            q = deque([start])
            visited.add(start)
            while q:
                cx, cy = q.popleft()
                comp.append((cx, cy))
                for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                    if (nx, ny) in self.cells and (nx, ny) not in visited:
                        visited.add((nx, ny))
                        q.append((nx, ny))
            components.append(comp)

        if len(components) <= 1:
            self.recompute_mass_properties()
            return []

        components.sort(key=len, reverse=True)
        main_keys = set(components[0])
        old_com_gx, old_com_gy = self.com_gx, self.com_gy
        omega_rad = math.radians(self.omega)

        spawned: list[GridEntity] = []
        for idx, comp in enumerate(components[1:], start=1):
            sub_cells = {k: self.cells.pop(k) for k in comp}
            # Compute world position and tangential velocity v_new = v + w x r
            sub = GridEntity(
                name=f"{self.name}-DEBRIS-{idx}",
                x=self.x,
                y=self.y,
                angle=self.angle,
                is_static=False,
                dampeners=False,
            )
            sub.cells = sub_cells
            sub.recompute_mass_properties()
            wx, wy = self.local_to_world(sub.com_gx, sub.com_gy)
            rx = wx - self.x
            ry = wy - self.y
            sub.x = wx
            sub.y = wy
            sub.vx = self.vx - omega_rad * ry
            sub.vy = self.vy + omega_rad * rx
            sub.omega = self.omega
            sub._dirty = True
            spawned.append(sub)

        self.cells = {k: self.cells[k] for k in main_keys}
        self.recompute_mass_properties()
        if (self.com_gx, self.com_gy) != (old_com_gx, old_com_gy):
            self._dirty = True
        return spawned

    def _rebuild_surface(self) -> None:
        if not self.cells:
            self._cached_surface = pygame.Surface((1, 1), pygame.SRCALPHA)
            self._dirty = False
            return
        min_x = min(gx for gx, _ in self.cells)
        max_x = max(gx for gx, _ in self.cells)
        min_y = min(gy for _, gy in self.cells)
        max_y = max(gy for _, gy in self.cells)
        self._origin_gx = min_x
        self._origin_gy = min_y

        w = (max_x - min_x + 1) * TILE_SIZE
        h = (max_y - min_y + 1) * TILE_SIZE
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        for (gx, gy), b in self.cells.items():
            b.draw_tile(surf, (gx - min_x) * TILE_SIZE, (gy - min_y) * TILE_SIZE)
        self._cached_surface = surf
        self._dirty = False

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        if not self.cells:
            return
        if self._dirty or self._cached_surface is None:
            self._rebuild_surface()

        # Rotate with nearest-neighbor and align bounding-box center to world(bbox_cx, bbox_cy)
        rotated = pygame.transform.rotate(self._cached_surface, self.angle)
        cx, cy = self.local_to_world(self.bbox_cx, self.bbox_cy)
        sx = int(round(cx - cam_x))
        sy = int(round(cy - cam_y))
        surface.blit(rotated, rotated.get_rect(center=(sx, sy)))
