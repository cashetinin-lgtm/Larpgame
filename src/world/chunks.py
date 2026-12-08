"""Streaming 32x32 tile chunks (512x512 px) with 4-bit auto-tiling and asteroid ore pockets."""

import math
import random
import pygame
from settings import TILE_SIZE, CHUNK_SIZE, INTERNAL_WIDTH, INTERNAL_HEIGHT, OUTLINE_DARK
from src.data.blocks import ORES


def _adjust_color(col: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor))),
    )


class Chunk:
    def __init__(self, cx: int, cy: int, seed: int = 42) -> None:
        self.cx = cx
        self.cy = cy
        self.px_x = cx * CHUNK_SIZE * TILE_SIZE
        self.px_y = cy * CHUNK_SIZE * TILE_SIZE
        self.tiles: dict[tuple[int, int], str] = {}
        self._surface: pygame.Surface | None = None
        self._dirty = True
        self._generate(seed)

    def _generate(self, seed: int) -> None:
        # Leave central spawn chunk (0, 0) clear for player's ship
        if self.cx == 0 and self.cy == 0:
            return
        rng = random.Random(hash((seed, self.cx, self.cy)) & 0xFFFFFFFF)
        cluster_count = rng.randint(1, 3)
        ore_keys = list(ORES.keys())

        for _ in range(cluster_count):
            ox = rng.randint(5, CHUNK_SIZE - 6)
            oy = rng.randint(5, CHUNK_SIZE - 6)
            rad = rng.uniform(2.2, 4.8)
            ore_id = rng.choice(ore_keys)
            for ty in range(max(0, int(oy - rad - 1)), min(CHUNK_SIZE, int(oy + rad + 2))):
                for tx in range(max(0, int(ox - rad - 1)), min(CHUNK_SIZE, int(ox + rad + 2))):
                    d = math.hypot(tx - ox, ty - oy)
                    if d <= rad + rng.uniform(-0.4, 0.4):
                        is_ore = d < rad * 0.55 and rng.random() < 0.45
                        self.tiles[(tx, ty)] = ore_id if is_ore else "rock"

    def tile_mask(self, tx: int, ty: int) -> int:
        """4-bit neighbor mask: 1=Top, 2=Right, 4=Bottom, 8=Left."""
        mask = 0
        if (tx, ty - 1) in self.tiles:
            mask |= 1
        if (tx + 1, ty) in self.tiles:
            mask |= 2
        if (tx, ty + 1) in self.tiles:
            mask |= 4
        if (tx - 1, ty) in self.tiles:
            mask |= 8
        return mask

    def _build_surface(self) -> None:
        size_px = CHUNK_SIZE * TILE_SIZE
        surf = pygame.Surface((size_px, size_px), pygame.SRCALPHA)
        rock_base = (58, 60, 72)

        for (tx, ty), t_id in self.tiles.items():
            sx = tx * TILE_SIZE
            sy = ty * TILE_SIZE
            mask = self.tile_mask(tx, ty)
            base = rock_base if t_id == "rock" else ORES[t_id]["color"]

            pygame.draw.rect(surf, base, (sx, sy, TILE_SIZE, TILE_SIZE))

            # 2x2 checkerboard dithering for interior rock variation
            if t_id == "rock":
                dither = _adjust_color(base, 0.88)
                for dy in range(0, TILE_SIZE, 4):
                    for dx in range(0, TILE_SIZE, 4):
                        if ((dx + dy) // 4) % 2 == 0:
                            surf.fill(dither, (sx + dx, sy + dy, 2, 2))
            else:
                # Ore veins
                vein = _adjust_color(base, 1.25)
                pygame.draw.rect(surf, vein, (sx + 3, sy + 4, 4, 3))
                pygame.draw.rect(surf, vein, (sx + 9, sy + 9, 4, 4))

            # 135-deg lighting: +20% top/left highlight, -25% bottom/right shadow
            hi = _adjust_color(base, 1.20)
            sh = _adjust_color(base, 0.75)
            if not (mask & 1):  # exposed top
                pygame.draw.line(surf, hi, (sx, sy), (sx + TILE_SIZE - 1, sy), 1)
            if not (mask & 8):  # exposed left
                pygame.draw.line(surf, hi, (sx, sy), (sx, sy + TILE_SIZE - 1), 1)
            if not (mask & 4):  # exposed bottom
                pygame.draw.line(surf, sh, (sx, sy + TILE_SIZE - 1), (sx + TILE_SIZE - 1, sy + TILE_SIZE - 1), 1)
                pygame.draw.line(surf, OUTLINE_DARK, (sx, sy + TILE_SIZE - 1), (sx + TILE_SIZE - 1, sy + TILE_SIZE - 1), 1)
            if not (mask & 2):  # exposed right
                pygame.draw.line(surf, sh, (sx + TILE_SIZE - 1, sy), (sx + TILE_SIZE - 1, sy + TILE_SIZE - 1), 1)

        self._surface = surf
        self._dirty = False

    def draw(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> None:
        if not self.tiles:
            return
        if self._dirty or self._surface is None:
            self._build_surface()
        sx = int(round(self.px_x - cam_x))
        sy = int(round(self.px_y - cam_y))
        surface.blit(self._surface, (sx, sy))


class ChunkManager:
    def __init__(self, seed: int = 42) -> None:
        self.seed = seed
        self.chunks: dict[tuple[int, int], Chunk] = {}

    def get_chunk(self, cx: int, cy: int) -> Chunk:
        key = (cx, cy)
        if key not in self.chunks:
            self.chunks[key] = Chunk(cx, cy, seed=self.seed)
        return self.chunks[key]

    def has_tile_at_world(self, wx: float, wy: float) -> bool:
        tx_world = math.floor(wx / TILE_SIZE)
        ty_world = math.floor(wy / TILE_SIZE)
        cx = math.floor(tx_world / CHUNK_SIZE)
        cy = math.floor(ty_world / CHUNK_SIZE)
        tx = tx_world - cx * CHUNK_SIZE
        ty = ty_world - cy * CHUNK_SIZE
        return (tx, ty) in self.get_chunk(cx, cy).tiles

    def draw_visible(self, surface: pygame.Surface, cam_x: float, cam_y: float) -> int:
        chunk_px = CHUNK_SIZE * TILE_SIZE
        c_left = math.floor(cam_x / chunk_px)
        c_right = math.floor((cam_x + INTERNAL_WIDTH) / chunk_px)
        c_top = math.floor(cam_y / chunk_px)
        c_bottom = math.floor((cam_y + INTERNAL_HEIGHT) / chunk_px)

        drawn = 0
        for cy in range(c_top, c_bottom + 1):
            for cx in range(c_left, c_right + 1):
                self.get_chunk(cx, cy).draw(surface, cam_x, cam_y)
                drawn += 1
        return drawn
