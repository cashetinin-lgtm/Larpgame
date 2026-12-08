"""16x16 tile-grid interior map generator and renderer for boarded ships."""

from collections import deque
import math
import random
import pygame
from settings import TILE_SIZE, DARK_GRAY, GRAY, ORANGE, CYAN, BLUE, WHITE

VOID = 0
FLOOR = 1
WALL = 2
BREACH = 3
CRATE = 4
CONSOLE = 5
BRIDGE = 6

SOLID_TILES = {VOID, WALL, CRATE, CONSOLE}
WALKABLE_TILES = {FLOOR, BREACH, BRIDGE}


class InteriorMap:
    def __init__(self, variant: str = "corvette", seed: int = 0) -> None:
        self.variant = variant
        rng = random.Random(seed)

        if variant == "scout":
            self.cols, self.rows = 13, 9
            enemy_count = 2
        elif variant == "frigate":
            self.cols, self.rows = 21, 13
            enemy_count = 5
        else:
            self.cols, self.rows = 17, 11
            enemy_count = 3

        self.width_px = self.cols * TILE_SIZE
        self.height_px = self.rows * TILE_SIZE
        self.grid: list[list[int]] = [[VOID for _ in range(self.cols)] for _ in range(self.rows)]

        # Carve ship hull: walls on perimeter, floor inside, tapered nose on the right
        for r in range(self.rows):
            for c in range(self.cols):
                nose_inset = 0
                if c >= self.cols - 3:
                    nose_inset = c - (self.cols - 3)
                if r < nose_inset or r >= self.rows - nose_inset:
                    continue
                if (
                    r == nose_inset
                    or r == self.rows - 1 - nose_inset
                    or c == 0
                    or c == self.cols - 1
                ):
                    self.grid[r][c] = WALL
                else:
                    self.grid[r][c] = FLOOR

        # Procedural internal bulkheads with doorways per seed (engine bay, cargo bay, bridge)
        mid_c = max(4, min(self.cols - 5, self.cols // 2 + rng.randint(-1, 1)))
        door_r1 = rng.choice([2, self.rows // 2, self.rows - 3])
        door_r2 = self.rows // 2
        for r in range(1, self.rows - 1):
            if self.grid[r][mid_c] == FLOOR and r not in (door_r1, door_r2):
                self.grid[r][mid_c] = WALL

        if variant in ("corvette", "frigate"):
            q1 = max(3, self.cols // 3 + rng.randint(-1, 0))
            if abs(q1 - mid_c) >= 2:
                q1_door = rng.choice([2, self.rows // 2, self.rows - 3])
                for r in range(1, self.rows - 1):
                    if self.grid[r][q1] == FLOOR and r != q1_door:
                        self.grid[r][q1] = WALL

        # Optional horizontal sub-room divider in larger ships
        if variant == "frigate" and rng.random() < 0.75:
            sub_r = rng.choice([3, self.rows - 4])
            sub_door_c = rng.randint(mid_c + 1, self.cols - 4)
            for c in range(mid_c + 1, self.cols - 3):
                if self.grid[sub_r][c] == FLOOR and c != sub_door_c:
                    self.grid[sub_r][c] = WALL

        # Bridge console / pilot seat at the nose
        nose_c = self.cols - 3
        mid_r = self.rows // 2
        if self.grid[mid_r][nose_c] == FLOOR:
            self.grid[mid_r][nose_c] = CONSOLE
        self.grid[mid_r][nose_c - 1] = FLOOR
        self.console_tile = (nose_c, mid_r)
        self.helm_stand_px = (
            (nose_c - 1) * TILE_SIZE + TILE_SIZE / 2,
            mid_r * TILE_SIZE + TILE_SIZE / 2,
        )

        # Breach airlock on bottom wall & matching top airlock
        breach_c = max(2, self.cols // 4)
        breach_r = self.rows - 1
        self.grid[breach_r][breach_c] = BREACH
        self.grid[breach_r - 1][breach_c] = FLOOR
        self.grid[1][breach_c] = FLOOR
        self.breach_tile = (breach_c, breach_r)
        self.top_airlock_tile = (breach_c, 0)
        self.spawn_px = (
            breach_c * TILE_SIZE + TILE_SIZE / 2,
            (breach_r - 1) * TILE_SIZE + TILE_SIZE / 2,
        )

        # Place destructible cover crates away from doorways & spawn
        self.crate_hp: dict[tuple[int, int], int] = {}
        floor_candidates: list[tuple[int, int]] = []
        for r in range(2, self.rows - 2):
            for c in range(2, self.cols - 4):
                if self.grid[r][c] != FLOOR:
                    continue
                if abs(c - breach_c) <= 1 and (r <= 2 or r >= breach_r - 2):
                    continue
                if c in (mid_c - 1, mid_c, mid_c + 1):
                    continue
                floor_candidates.append((c, r))

        rng.shuffle(floor_candidates)
        crate_target = 3 if variant == "scout" else (6 if variant == "frigate" else 4)
        for c, r in floor_candidates[:crate_target]:
            self.grid[r][c] = CRATE
            self.crate_hp[(c, r)] = 50

        # Ensure 100% connectivity via BFS flood-fill (open blocked partitions if needed)
        self._ensure_connectivity()

        # Enemy spawn points on reachable floor tiles away from breach
        reachable = self._bfs_reachable((breach_c, breach_r - 1))
        enemy_candidates = [
            (c, r)
            for (c, r) in floor_candidates[crate_target:]
            if (c, r) in reachable and c >= self.cols // 3 and (abs(c - breach_c) + abs(r - breach_r)) > 4
        ]
        if len(enemy_candidates) < enemy_count:
            enemy_candidates = [
                (c, r)
                for (c, r) in reachable
                if self.grid[r][c] == FLOOR and (c, r) != (breach_c, breach_r - 1) and (c, r) != (nose_c - 1, mid_r)
            ]
            rng.shuffle(enemy_candidates)
        self.enemy_spawns: list[tuple[float, float]] = [
            (c * TILE_SIZE + TILE_SIZE / 2, r * TILE_SIZE + TILE_SIZE / 2)
            for c, r in enemy_candidates[:enemy_count]
        ]

    def _bfs_reachable(self, start: tuple[int, int]) -> set[tuple[int, int]]:
        visited: set[tuple[int, int]] = set()
        if self.tile_at(*start) not in WALKABLE_TILES:
            return visited
        q = deque([start])
        visited.add(start)
        while q:
            cx, cy = q.popleft()
            for nx, ny in ((cx + 1, cy), (cx - 1, cy), (cx, cy + 1), (cx, cy - 1)):
                if (nx, ny) not in visited and self.tile_at(nx, ny) in WALKABLE_TILES:
                    visited.add((nx, ny))
                    q.append((nx, ny))
        return visited

    def _ensure_connectivity(self) -> None:
        start = (self.breach_tile[0], self.breach_tile[1] - 1)
        targets = [
            (self.top_airlock_tile[0], 1),
            (self.console_tile[0] - 1, self.console_tile[1]),
        ]
        for tx, ty in targets:
            reachable = self._bfs_reachable(start)
            if (tx, ty) in reachable:
                continue
            # Carve shortest orthogonal path through internal walls (preserving outer hull)
            cx, cy = start
            while cx != tx:
                cx += 1 if tx > cx else -1
                if 1 <= cx < self.cols - 1 and 1 <= cy < self.rows - 1 and self.grid[cy][cx] in (WALL, CRATE):
                    self.grid[cy][cx] = FLOOR
                    self.crate_hp.pop((cx, cy), None)
            while cy != ty:
                cy += 1 if ty > cy else -1
                if 1 <= cx < self.cols - 1 and 1 <= cy < self.rows - 1 and self.grid[cy][cx] in (WALL, CRATE):
                    self.grid[cy][cx] = FLOOR
                    self.crate_hp.pop((cx, cy), None)

    def verify_connectivity(self) -> bool:
        start = (self.breach_tile[0], self.breach_tile[1] - 1)
        reachable = self._bfs_reachable(start)
        if (self.top_airlock_tile[0], 1) not in reachable:
            return False
        if (self.console_tile[0] - 1, self.console_tile[1]) not in reachable:
            return False
        for sx, sy in self.enemy_spawns:
            if (int(sx // TILE_SIZE), int(sy // TILE_SIZE)) not in reachable:
                return False
        return True

    def damage_crate(self, col: int, row: int, dmg: int) -> bool:
        if self.tile_at(col, row) != CRATE:
            return False
        hp = self.crate_hp.get((col, row), 50) - dmg
        if hp <= 0:
            self.grid[row][col] = FLOOR
            self.crate_hp.pop((col, row), None)
            return True
        self.crate_hp[(col, row)] = hp
        return False

    def damage_crate_at(self, wx: float, wy: float, dmg: int) -> bool:
        return self.damage_crate(int(math.floor(wx / TILE_SIZE)), int(math.floor(wy / TILE_SIZE)), dmg)

    def has_line_of_sight(self, x1: float, y1: float, x2: float, y2: float) -> bool:
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist < 4.0:
            return True
        steps = max(2, int(dist / 6.0))
        for i in range(1, steps):
            t = i / steps
            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t
            if self.is_solid(int(math.floor(px / TILE_SIZE)), int(math.floor(py / TILE_SIZE))):
                return False
        return True

    def tile_at(self, col: int, row: int) -> int:
        if 0 <= row < self.rows and 0 <= col < self.cols:
            return self.grid[row][col]
        return VOID

    def is_solid(self, col: int, row: int) -> bool:
        return self.tile_at(col, row) in SOLID_TILES

    def collides_rect(self, rect: pygame.Rect) -> bool:
        left = rect.left // TILE_SIZE
        right = (rect.right - 1) // TILE_SIZE
        top = rect.top // TILE_SIZE
        bottom = (rect.bottom - 1) // TILE_SIZE
        for r in range(top, bottom + 1):
            for c in range(left, right + 1):
                if self.is_solid(c, r):
                    return True
        return False

    def is_near_breach(self, px: float, py: float, radius: float = 20.0) -> bool:
        bx = self.breach_tile[0] * TILE_SIZE + TILE_SIZE / 2
        by = self.breach_tile[1] * TILE_SIZE + TILE_SIZE / 2
        return ((px - bx) ** 2 + (py - by) ** 2) <= radius ** 2

    def _draw_tile(
        self,
        surface: pygame.Surface,
        tile: int,
        sx: int,
        sy: int,
        wall_trim: tuple[int, int, int] | None = None,
        breach_open: bool = True,
    ) -> None:
        rect = pygame.Rect(sx, sy, TILE_SIZE, TILE_SIZE)
        if tile == FLOOR:
            pygame.draw.rect(surface, (28, 34, 48), rect)
            pygame.draw.rect(surface, (36, 44, 62), rect, 1)
        elif tile == WALL:
            pygame.draw.rect(surface, (70, 80, 102), rect)
            pygame.draw.rect(surface, wall_trim or DARK_GRAY, rect, 1)
            pygame.draw.line(surface, GRAY, (sx + 2, sy + 2), (sx + TILE_SIZE - 3, sy + 2))
        elif tile == BREACH:
            if breach_open:
                pygame.draw.rect(surface, (18, 20, 28), rect)
                pygame.draw.rect(surface, ORANGE, rect, 2)
                pygame.draw.rect(surface, (250, 210, 90), (sx + 5, sy + 5, 6, 6))
            else:
                # Sealed hull plate until breached
                pygame.draw.rect(surface, (70, 80, 102), rect)
                pygame.draw.rect(surface, wall_trim or DARK_GRAY, rect, 1)
                pygame.draw.rect(surface, ORANGE, (sx + 5, sy + 5, 6, 6), 1)
        elif tile == CRATE:
            pygame.draw.rect(surface, (28, 34, 48), rect)
            pygame.draw.rect(surface, (130, 95, 60), (sx + 2, sy + 2, TILE_SIZE - 4, TILE_SIZE - 4))
            pygame.draw.rect(surface, (175, 130, 80), (sx + 3, sy + 3, TILE_SIZE - 6, TILE_SIZE - 6), 1)
        elif tile == CONSOLE:
            pygame.draw.rect(surface, (28, 34, 48), rect)
            pygame.draw.rect(surface, BLUE, (sx + 2, sy + 3, TILE_SIZE - 4, TILE_SIZE - 6))
            pygame.draw.rect(surface, CYAN, (sx + 4, sy + 5, TILE_SIZE - 8, 4))
            pygame.draw.rect(surface, WHITE, (sx + 5, sy + 6, 2, 2))
        elif tile == BRIDGE:
            pygame.draw.rect(surface, (36, 46, 66), rect)
            pygame.draw.line(surface, CYAN, (sx + 1, sy), (sx + 1, sy + TILE_SIZE - 1), 2)
            pygame.draw.line(surface, CYAN, (sx + TILE_SIZE - 2, sy), (sx + TILE_SIZE - 2, sy + TILE_SIZE - 1), 2)
            pygame.draw.line(surface, ORANGE, (sx + 4, sy + TILE_SIZE // 2), (sx + TILE_SIZE - 5, sy + TILE_SIZE // 2), 1)

    def render_ship_surface(
        self,
        wall_trim: tuple[int, int, int],
        breached: bool = False,
        block_size: int = 8,
        roof_only: bool = False,
    ) -> pygame.Surface:
        """Render the block-built ship pointing right (0 deg), either exterior roof or cutaway interior."""
        pad_left = 6  # room for thruster nozzles on the stern
        scaled_w = self.cols * block_size
        scaled_h = self.rows * block_size

        if roof_only:
            surf = pygame.Surface((scaled_w + pad_left, scaled_h), pygame.SRCALPHA)
            mid_r = self.rows // 2
            for r in range(self.rows):
                for c in range(self.cols):
                    tile = self.grid[r][c]
                    if tile == VOID:
                        continue
                    sx = pad_left + c * block_size
                    sy = r * block_size
                    rect = pygame.Rect(sx, sy, block_size, block_size)

                    # Beveled top-down hull shading (lighter upper side, darker lower side)
                    if r < mid_r:
                        base_col = (74, 84, 104)
                    elif r > mid_r:
                        base_col = (56, 64, 82)
                    else:
                        base_col = (86, 96, 118)
                    pygame.draw.rect(surf, base_col, rect)

                    # Subtle armor panel seam every 3 columns
                    if c % 3 == 0 and c > 0:
                        pygame.draw.line(surf, (44, 50, 66), (sx, sy), (sx, sy + block_size - 1), 1)

                    # Clean centerline yellow/orange industrial conduit + accent trim
                    if r == mid_r and 2 <= c <= self.cols - 4:
                        pygame.draw.line(
                            surf,
                            (230, 170, 60),
                            (sx, sy + block_size // 2),
                            (sx + block_size - 1, sy + block_size // 2),
                            2,
                        )
                        pygame.draw.line(
                            surf,
                            wall_trim,
                            (sx, sy + 1),
                            (sx + block_size - 1, sy + 1),
                            1,
                        )

                    # Engine bay cooling vents near stern
                    if c in (1, 2) and 1 < r < self.rows - 2 and r != mid_r:
                        pygame.draw.rect(surf, (38, 44, 56), (sx + 2, sy + 2, max(2, block_size - 4), max(2, block_size - 4)))

                    # Cockpit canopy at console tile
                    if tile == CONSOLE:
                        pygame.draw.rect(surf, (40, 120, 210), (sx + 1, sy + 1, block_size - 2, block_size - 2))
                        pygame.draw.rect(surf, CYAN, (sx + 2, sy + 2, max(2, block_size - 4), 2))

                    # Airlock hatch at breach tile
                    if tile == BREACH:
                        if breached:
                            pygame.draw.rect(surf, (16, 18, 24), (sx + 1, sy + 1, block_size - 2, block_size - 2))
                            pygame.draw.rect(surf, ORANGE, rect, 1)
                        else:
                            pygame.draw.rect(surf, (42, 46, 58), (sx + 1, sy + 1, block_size - 2, block_size - 2))
                            pygame.draw.rect(surf, ORANGE, (sx + 2, sy + 2, block_size - 4, block_size - 4), 1)

                    # Draw crisp outer hull trim ONLY on edges touching VOID
                    if self.tile_at(c, r - 1) == VOID:
                        pygame.draw.line(surf, wall_trim, (sx, sy), (sx + block_size - 1, sy), 1)
                    if self.tile_at(c, r + 1) == VOID:
                        pygame.draw.line(surf, wall_trim, (sx, sy + block_size - 1), (sx + block_size - 1, sy + block_size - 1), 1)
                    if self.tile_at(c - 1, r) == VOID:
                        pygame.draw.line(surf, wall_trim, (sx, sy), (sx, sy + block_size - 1), 1)
                    if self.tile_at(c + 1, r) == VOID:
                        pygame.draw.line(surf, wall_trim, (sx + block_size - 1, sy), (sx + block_size - 1, sy + block_size - 1), 1)
        else:
            full_surf = pygame.Surface((self.width_px, self.height_px), pygame.SRCALPHA)
            mid_r = self.rows // 2
            for r in range(self.rows):
                for c in range(self.cols):
                    tile = self.grid[r][c]
                    if tile == VOID:
                        continue
                    self._draw_tile(
                        full_surf,
                        tile,
                        c * TILE_SIZE,
                        r * TILE_SIZE,
                        wall_trim=wall_trim,
                        breach_open=breached,
                    )
                    # Industrial yellow power pipe along centerline floor
                    if tile == FLOOR and r == mid_r and 1 <= c <= self.cols - 4:
                        sx, sy = c * TILE_SIZE, r * TILE_SIZE
                        pygame.draw.line(full_surf, (215, 155, 50), (sx, sy + 8), (sx + TILE_SIZE - 1, sy + 8), 2)
                        pygame.draw.line(full_surf, (250, 205, 95), (sx, sy + 7), (sx + TILE_SIZE - 1, sy + 7), 1)
            hull_scaled = pygame.transform.scale(full_surf, (scaled_w, scaled_h))
            surf = pygame.Surface((scaled_w + pad_left, scaled_h), pygame.SRCALPHA)
            surf.blit(hull_scaled, (pad_left, 0))

        # Draw industrial thruster engine blocks along the stern (left side, c == 0)
        for r in range(1, self.rows - 1):
            if self.grid[r][0] == WALL and r % 2 == 1:
                ny = r * block_size + 1
                eh = max(4, block_size - 2)
                pygame.draw.rect(surf, (48, 54, 68), (0, ny, 6, eh))
                pygame.draw.rect(surf, wall_trim, (0, ny, 6, eh), 1)
                pygame.draw.rect(surf, ORANGE, (0, ny + 1, 2, max(2, eh - 2)))
        return surf

    def draw(self, surface: pygame.Surface, camera) -> None:
        for r in range(self.rows):
            for c in range(self.cols):
                tile = self.grid[r][c]
                if tile == VOID:
                    continue
                sx, sy = camera.world_to_screen(c * TILE_SIZE, r * TILE_SIZE)
                self._draw_tile(surface, tile, sx, sy, breach_open=True)
