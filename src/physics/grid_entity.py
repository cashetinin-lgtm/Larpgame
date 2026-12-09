"""Modular GridEntity physics: center-of-mass, inertia, thruster torque, and BFS grid-split."""

from collections import deque
import math
import pygame
from settings import TILE_SIZE, WORLD_WIDTH, WORLD_HEIGHT
from src.data.blocks import BLOCK_DEFS, BlockInstance, render_block_sprite


class GridEntity:
    """Rigid-body grid of modular blocks supporting torque and structural BFS splitting."""

    def __init__(
        self,
        x: float,
        y: float,
        vx: float = 0.0,
        vy: float = 0.0,
        angle: float = 0.0,  # radians (0 = right, counter-clockwise / screen coords handled cleanly)
        omega: float = 0.0,  # rad/s
        is_static: bool = False,
    ) -> None:
        self.x = float(x)
        self.y = float(y)
        self.vx = float(vx)
        self.vy = float(vy)
        self.angle = float(angle)
        self.omega = float(omega)
        self.is_static = is_static

        self.cells: dict[tuple[int, int], BlockInstance] = {}
        self.cargo_mass: float = 0.0
        self.total_mass: float = 1.0
        self.com_gx: float = 0.0
        self.com_gy: float = 0.0
        self.moment_of_inertia: float = 100.0
        self.total_thrust: float = 0.0
        self.total_gyro: float = 0.0
        self._force_accum_x: float = 0.0
        self._force_accum_y: float = 0.0
        self._torque_accum: float = 0.0
        self._sprite_dirty: bool = True
        self._cached_surface: pygame.Surface | None = None
        self._origin_px: tuple[int, int] = (0, 0)

    def add_block(
        self,
        gx: int,
        gy: int,
        block_id: str,
        build_progress: float = 1.0,
        facing: int = 0,
    ) -> BlockInstance:
        bdef = BLOCK_DEFS[block_id]
        inst = BlockInstance(
            block_id=block_id,
            gx=gx,
            gy=gy,
            hp=bdef.max_hp,
            build_progress=build_progress,
            facing=facing,
        )
        self.cells[(gx, gy)] = inst
        self._sprite_dirty = True
        self.recompute_mass_properties()
        return inst

    def is_adjacent_to_existing(self, gx: int, gy: int) -> bool:
        if (gx, gy) in self.cells:
            return False
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            if (gx + dx, gy + dy) in self.cells:
                return True
        return False

    def set_cargo_mass(self, mass: float) -> None:
        self.cargo_mass = max(0.0, float(mass))
        self.recompute_mass_properties()

    def recompute_mass_properties(self) -> None:
        if not self.cells:
            self.total_mass = max(1.0, self.cargo_mass)
            self.com_gx = 0.0
            self.com_gy = 0.0
            self.moment_of_inertia = 100.0
            self.total_thrust = 0.0
            self.total_gyro = 0.0
            return

        mass_sum = self.cargo_mass
        wx_sum = 0.0
        wy_sum = 0.0
        thrust_sum = 0.0
        gyro_sum = 0.0

        cargo_cells = [pos for pos, blk in self.cells.items() if blk.block_id in ("cargo", "crate", "cockpit", "console")]
        per_cargo = (self.cargo_mass / len(cargo_cells)) if cargo_cells else 0.0

        for (gx, gy), b in self.cells.items():
            m = b.total_mass + (per_cargo if (gx, gy) in cargo_cells else 0.0)
            if (gx, gy) not in cargo_cells:
                mass_sum += b.total_mass
            else:
                mass_sum += b.total_mass
            wx_sum += gx * m
            wy_sum += gy * m
            if b.build_progress >= 1.0:
                bdef = b.definition
                thrust_sum += bdef.thrust
                gyro_sum += bdef.gyro_torque

        self.total_mass = max(1.0, mass_sum)
        self.com_gx = wx_sum / self.total_mass
        self.com_gy = wy_sum / self.total_mass

        moi = 0.0
        for (gx, gy), b in self.cells.items():
            dx = (gx - self.com_gx) * TILE_SIZE
            dy = (gy - self.com_gy) * TILE_SIZE
            m = b.total_mass + (per_cargo if (gx, gy) in cargo_cells else 0.0)
            # Minimum single-cell self inertia (m * r^2)
            moi += m * (dx * dx + dy * dy + (TILE_SIZE * 0.5) ** 2)

        self.moment_of_inertia = max(64.0, moi)
        self.total_thrust = thrust_sum
        self.total_gyro = gyro_sum

    def apply_thruster_force(self, fx_local: float, fy_local: float, gx: int, gy: int) -> None:
        """Apply local thruster force at cell (gx, gy), generating linear thrust + torque tau = r x F."""
        rx = (gx - self.com_gx) * TILE_SIZE
        ry = (gy - self.com_gy) * TILE_SIZE
        self._torque_accum += rx * fy_local - ry * fx_local

        ca = math.cos(self.angle)
        sa = math.sin(self.angle)
        self._force_accum_x += fx_local * ca - fy_local * sa
        self._force_accum_y += fx_local * sa + fy_local * ca

    def step_physics(
        self,
        dt: float,
        thrust_cmd: float = 0.0,
        rot_cmd: float = 0.0,
        dampeners: bool = True,
    ) -> None:
        if self.is_static or not self.cells:
            self._force_accum_x = 0.0
            self._force_accum_y = 0.0
            self._torque_accum = 0.0
            return

        if thrust_cmd != 0.0:
            for (gx, gy), b in self.cells.items():
                if b.build_progress >= 1.0 and b.definition.thrust > 0.0:
                    self.apply_thruster_force(thrust_cmd * b.definition.thrust, 0.0, gx, gy)

        # Gyro torque + inertial dampener angular braking
        if rot_cmd != 0.0:
            self._torque_accum += rot_cmd * max(350.0, self.total_gyro)
        elif dampeners and abs(self.omega) > 0.001:
            brake = max(350.0, self.total_gyro) * 1.4
            max_stop = abs(self.omega) * self.moment_of_inertia / max(dt, 1e-4)
            self._torque_accum += -math.copysign(min(brake, max_stop), self.omega)

        ax = self._force_accum_x / self.total_mass
        ay = self._force_accum_y / self.total_mass
        alpha = self._torque_accum / self.moment_of_inertia

        self.vx += ax * dt
        self.vy += ay * dt
        self.omega += alpha * dt

        if dampeners and thrust_cmd == 0.0:
            damp = 0.96 ** (dt * 60.0)
            self.vx *= damp
            self.vy *= damp

        self.x = (self.x + self.vx * dt) % WORLD_WIDTH
        self.y = (self.y + self.vy * dt) % WORLD_HEIGHT
        self.angle = (self.angle + self.omega * dt) % math.tau

        self._force_accum_x = 0.0
        self._force_accum_y = 0.0
        self._torque_accum = 0.0

    def split_disconnected(self) -> list["GridEntity"]:
        """4-neighbor BFS flood-fill: keep largest component, spawn detached fragments with v + w x r."""
        if not self.cells:
            return []

        unvisited = set(self.cells.keys())
        components: list[set[tuple[int, int]]] = []
        while unvisited:
            start = next(iter(unvisited))
            comp: set[tuple[int, int]] = set()
            q = deque([start])
            unvisited.remove(start)
            while q:
                cx, cy = q.popleft()
                comp.add((cx, cy))
                for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                    nb = (cx + dx, cy + dy)
                    if nb in unvisited:
                        unvisited.remove(nb)
                        q.append(nb)
            components.append(comp)

        if len(components) <= 1:
            return []

        # Keep largest component (or component containing cockpit if tied)
        components.sort(
            key=lambda c: (
                any(self.cells[pos].block_id == "cockpit" for pos in c),
                len(c),
            ),
            reverse=True,
        )
        main_comp = components[0]
        detached_fragments: list[GridEntity] = []

        ca = math.cos(self.angle)
        sa = math.sin(self.angle)
        old_com_gx, old_com_gy = self.com_gx, self.com_gy

        for frag_comp in components[1:]:
            frag_cells = {pos: self.cells.pop(pos) for pos in frag_comp}
            # Compute fragment CoM in parent grid coordinates for tangential release velocity
            f_mass = sum(b.total_mass for b in frag_cells.values()) or 1.0
            f_gx = sum(pos[0] * b.total_mass for pos, b in frag_cells.items()) / f_mass
            f_gy = sum(pos[1] * b.total_mass for pos, b in frag_cells.items()) / f_mass

            # Local offset from parent CoM -> rotated world offset
            lx = (f_gx - old_com_gx) * TILE_SIZE
            ly = (f_gy - old_com_gy) * TILE_SIZE
            rx = lx * ca - ly * sa
            ry = lx * sa + ly * ca

            # v_new = v + omega x r (in 2D: (-omega * ry, omega * rx))
            vx_new = self.vx + (-self.omega * ry)
            vy_new = self.vy + (self.omega * rx)

            frag = GridEntity(
                x=self.x + rx,
                y=self.y + ry,
                vx=vx_new,
                vy=vy_new,
                angle=self.angle,
                omega=self.omega,
                is_static=False,
            )
            # Re-center fragment cell coordinates around (0, 0) cleanly
            cx_off = int(round(f_gx))
            cy_off = int(round(f_gy))
            for (gx, gy), b in frag_cells.items():
                ng_x = gx - cx_off
                ng_y = gy - cy_off
                b.gx = ng_x
                b.gy = ng_y
                frag.cells[(ng_x, ng_y)] = b
            frag.recompute_mass_properties()
            frag._sprite_dirty = True
            detached_fragments.append(frag)

        self._sprite_dirty = True
        self.recompute_mass_properties()
        return detached_fragments

    def damage_cell(self, gx: int, gy: int, amount: int) -> tuple[bool, list["GridEntity"]]:
        """Apply damage to cell (gx, gy). Returns (destroyed, spawned_fragments)."""
        b = self.cells.get((gx, gy))
        if b is None:
            return False, []
        b.hp -= amount
        self._sprite_dirty = True
        if b.hp > 0:
            return False, []
        self.cells.pop((gx, gy))
        self.recompute_mass_properties()
        frags = self.split_disconnected()
        return True, frags

    def remove_cell(self, gx: int, gy: int) -> tuple[BlockInstance | None, list["GridEntity"]]:
        b = self.cells.pop((gx, gy), None)
        if b is None:
            return None, []
        self._sprite_dirty = True
        self.recompute_mass_properties()
        frags = self.split_disconnected()
        return b, frags

    def _rebuild_surface(self) -> pygame.Surface:
        if not self.cells:
            self._cached_surface = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
            self._origin_px = (TILE_SIZE // 2, TILE_SIZE // 2)
            self._sprite_dirty = False
            return self._cached_surface

        min_gx = min(gx for gx, _ in self.cells)
        max_gx = max(gx for gx, _ in self.cells)
        min_gy = min(gy for _, gy in self.cells)
        max_gy = max(gy for _, gy in self.cells)

        w_px = (max_gx - min_gx + 1) * TILE_SIZE
        h_px = (max_gy - min_gy + 1) * TILE_SIZE
        surf = pygame.Surface((w_px, h_px), pygame.SRCALPHA)
        for (gx, gy), b in self.cells.items():
            px = (gx - min_gx) * TILE_SIZE
            py = (gy - min_gy) * TILE_SIZE
            surf.blit(render_block_sprite(b), (px, py))

        self._cached_surface = surf
        self._origin_px = (
            int(round((self.com_gx - min_gx + 0.5) * TILE_SIZE)),
            int(round((self.com_gy - min_gy + 0.5) * TILE_SIZE)),
        )
        self._sprite_dirty = False
        return surf

    def draw(self, surface: pygame.Surface, camera, offset_x: float = 0.0, offset_y: float = 0.0) -> None:
        if not self.cells:
            return
        if self._sprite_dirty or self._cached_surface is None:
            self._rebuild_surface()
        base = self._cached_surface
        # Pygame rotates counter-clockwise in degrees
        rot = pygame.transform.rotate(base, math.degrees(-self.angle))
        sx, sy = camera.world_to_screen(self.x + offset_x, self.y + offset_y)
        surface.blit(rot, rot.get_rect(center=(int(round(sx)), int(round(sy)))))
