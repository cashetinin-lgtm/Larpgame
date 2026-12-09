"""Streaming 32x32 terrain & asteroid chunks with 4-bit auto-tiling and Dark Space Industrial palette."""

from dataclasses import dataclass, field
import math
import random
import pygame
from settings import (
    TILE_SIZE,
    CHUNK_SIZE,
    CHUNK_PX,
    WORLD_WIDTH,
    WORLD_HEIGHT,
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    PALETTE_OUTLINE,
    PALETTE_STEEL_DARK,
    PALETTE_STEEL,
    PALETTE_STEEL_LIGHT,
    PALETTE_WARN_ORANGE,
    PALETTE_URANIUM,
    CYAN,
    YELLOW,
    PURPLE,
)

VOID = 0
STONE = 1
BASALT = 2
IRON_ORE = 3
COPPER_ORE = 4
SILICON_ORE = 5
COAL_ORE = 6
WATER_ICE = 7
TITANIUM_ORE = 8
GOLD_ORE = 9
COBALT_ORE = 10
URANIUM_ORE = 11
ALIEN_CRYSTAL = 12

ORE_NAMES = {
    IRON_ORE: "iron_ore",
    COPPER_ORE: "copper_ore",
    SILICON_ORE: "silicon_ore",
    COAL_ORE: "coal_ore",
    WATER_ICE: "water_ice",
    TITANIUM_ORE: "titanium_ore",
    GOLD_ORE: "gold_ore",
    COBALT_ORE: "cobalt_ore",
    URANIUM_ORE: "uranium_ore",
    ALIEN_CRYSTAL: "alien_crystal",
}

TILE_COLORS = {
    STONE: PALETTE_STEEL,
    BASALT: PALETTE_STEEL_DARK,
    IRON_ORE: (148, 128, 118),
    COPPER_ORE: (184, 110, 72),
    SILICON_ORE: (132, 158, 176),
    COAL_ORE: (48, 50, 56),
    WATER_ICE: (76, 201, 240),
    TITANIUM_ORE: PALETTE_STEEL_LIGHT,
    GOLD_ORE: (230, 190, 75),
    COBALT_ORE: (75, 130, 225),
    URANIUM_ORE: PALETTE_URANIUM,
    ALIEN_CRYSTAL: PURPLE,
}

TILE_HP = {
    STONE: 18.0,
    BASALT: 28.0,
    IRON_ORE: 24.0,
    COPPER_ORE: 20.0,
    SILICON_ORE: 21.0,
    COAL_ORE: 18.0,
    WATER_ICE: 16.0,
    TITANIUM_ORE: 40.0,
    GOLD_ORE: 32.0,
    COBALT_ORE: 36.0,
    URANIUM_ORE: 55.0,
    ALIEN_CRYSTAL: 65.0,
}

ORE_YIELD = {
    STONE: 4,
    BASALT: 6,
    IRON_ORE: 10,
    COPPER_ORE: 10,
    SILICON_ORE: 12,
    COAL_ORE: 8,
    WATER_ICE: 9,
    TITANIUM_ORE: 18,
    GOLD_ORE: 22,
    COBALT_ORE: 20,
    URANIUM_ORE: 30,
    ALIEN_CRYSTAL: 40,
}


def auto_tile_mask(grid: list[list[int]], tx: int, ty: int) -> int:
    """Return 4-bit solid-neighbor mask (N=1, E=2, S=4, W=8) in 0..15."""
    h = len(grid)
    w = len(grid[0]) if h else 0
    mask = 0
    if ty > 0 and grid[ty - 1][tx] != VOID:
        mask |= 1
    if tx + 1 < w and grid[ty][tx + 1] != VOID:
        mask |= 2
    if ty + 1 < h and grid[ty + 1][tx] != VOID:
        mask |= 4
    if tx > 0 and grid[ty][tx - 1] != VOID:
        mask |= 8
    return mask


def _tint(col: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor))),
    )


@dataclass
class Chunk:
    cx: int
    cy: int
    seed: int = 1337
    grid: list[list[int]] = field(default_factory=list)
    hp: dict[tuple[int, int], float] = field(default_factory=dict)
    dirty: bool = True
    surface: pygame.Surface | None = None

    def __post_init__(self) -> None:
        if not self.grid:
            self._generate()

    def _generate(self) -> None:
        self.grid = [[VOID for _ in range(CHUNK_SIZE)] for _ in range(CHUNK_SIZE)]
        rng = random.Random((self.cx * 73856093) ^ (self.cy * 19349663) ^ self.seed)

        # 2-3 compact mineral asteroid clusters per space chunk (skip only immediate 130px spawn pad)
        num_clusters = rng.randint(2, 3) if rng.random() < 0.85 else 1
        ore_pool = (
            IRON_ORE,
            COPPER_ORE,
            SILICON_ORE,
            COAL_ORE,
            WATER_ICE,
            TITANIUM_ORE,
            GOLD_ORE,
            COBALT_ORE,
            URANIUM_ORE,
            ALIEN_CRYSTAL,
        )
        for _ in range(num_clusters):
            ox = rng.randint(4, CHUNK_SIZE - 5)
            oy = rng.randint(4, CHUNK_SIZE - 5)
            rad = rng.randint(2, 4)
            core_ore = rng.choice(ore_pool[:6] if rng.random() < 0.72 else ore_pool[5:])
            for ty in range(max(1, oy - rad), min(CHUNK_SIZE - 1, oy + rad + 1)):
                for tx in range(max(1, ox - rad), min(CHUNK_SIZE - 1, ox + rad + 1)):
                    wx = self.cx * CHUNK_PX + tx * TILE_SIZE + TILE_SIZE * 0.5
                    wy = self.cy * CHUNK_PX + ty * TILE_SIZE + TILE_SIZE * 0.5
                    if math.hypot(wx - WORLD_WIDTH * 0.5, wy - WORLD_HEIGHT * 0.5) < 130.0:
                        continue
                    d = math.hypot(tx - ox, ty - oy) + rng.uniform(-0.45, 0.45)
                    if d <= rad:
                        if d < rad * 0.52 and rng.random() < 0.60:
                            tile = core_ore
                        elif d > rad * 0.75:
                            tile = STONE
                        else:
                            tile = BASALT if rng.random() < 0.5 else STONE
                        self.grid[ty][tx] = tile
                        self.hp[(tx, ty)] = TILE_HP.get(tile, 20.0)

    def render(self) -> pygame.Surface:
        if self.surface is None or self.dirty:
            surf = pygame.Surface((CHUNK_PX, CHUNK_PX), pygame.SRCALPHA)
            for ty in range(CHUNK_SIZE):
                for tx in range(CHUNK_SIZE):
                    tile = self.grid[ty][tx]
                    if tile == VOID:
                        continue
                    px = tx * TILE_SIZE
                    py = ty * TILE_SIZE
                    base = TILE_COLORS.get(tile, PALETTE_STEEL)
                    pygame.draw.rect(surf, base, (px, py, TILE_SIZE, TILE_SIZE))

                    # 135-deg top-left highlight (+20%) & bottom-right shadow (-25%) based on 4-bit mask
                    mask = auto_tile_mask(self.grid, tx, ty)
                    hi = _tint(base, 1.20)
                    sh = _tint(base, 0.75)
                    if not (mask & 1):  # exposed top
                        pygame.draw.line(surf, hi, (px, py), (px + TILE_SIZE - 1, py), 1)
                    if not (mask & 8):  # exposed left
                        pygame.draw.line(surf, hi, (px, py), (px, py + TILE_SIZE - 1), 1)
                    if not (mask & 4):  # exposed bottom
                        pygame.draw.line(surf, sh, (px, py + TILE_SIZE - 1), (px + TILE_SIZE - 1, py + TILE_SIZE - 1), 1)
                    if not (mask & 2):  # exposed right
                        pygame.draw.line(surf, sh, (px + TILE_SIZE - 1, py), (px + TILE_SIZE - 1, py + TILE_SIZE - 1), 1)

                    # Ore veins / 2x2 pixel glint
                    if tile >= IRON_ORE:
                        glint = PALETTE_WARN_ORANGE if tile in (COPPER_ORE, GOLD_ORE) else (
                            CYAN if tile in (WATER_ICE, SILICON_ORE, COBALT_ORE) else (
                                YELLOW if tile == URANIUM_ORE else _tint(base, 1.35)
                            )
                        )
                        pygame.draw.rect(surf, glint, (px + 4, py + 4, 3, 3))
                        pygame.draw.rect(surf, glint, (px + 9, py + 10, 3, 2))
                    else:
                        # Subtle dither speckle on stone/basalt
                        if (tx + ty) % 2 == 0:
                            pygame.draw.rect(surf, PALETTE_OUTLINE, (px + 5, py + 11, 2, 2))
            self.surface = surf
            self.dirty = False
        return self.surface

    def damage_tile(self, tx: int, ty: int, amount: float) -> int:
        """Damage tile at local (tx, ty); returns salvage yield if broken, else 0."""
        tile = self.grid[ty][tx]
        if tile == VOID:
            return 0
        rem = self.hp.get((tx, ty), TILE_HP.get(tile, 20.0)) - amount
        if rem <= 0.0:
            self.grid[ty][tx] = VOID
            self.hp.pop((tx, ty), None)
            self.dirty = True
            return ORE_YIELD.get(tile, 5)
        self.hp[(tx, ty)] = rem
        return 0


class ChunkManager:
    def __init__(self, seed: int = 1337) -> None:
        self.seed = seed
        self.chunks: dict[tuple[int, int], Chunk] = {}
        self.active_keys: set[tuple[int, int]] = set()

    def get_chunk(self, cx: int, cy: int) -> Chunk:
        key = (cx, cy)
        chunk = self.chunks.get(key)
        if chunk is None:
            chunk = Chunk(cx=cx, cy=cy, seed=self.seed)
            self.chunks[key] = chunk
        return chunk

    def stream_around(self, wx: float, wy: float, radius_chunks: int = 1) -> int:
        ccx = int(math.floor(wx / CHUNK_PX))
        ccy = int(math.floor(wy / CHUNK_PX))
        new_active: set[tuple[int, int]] = set()
        for dy in range(-radius_chunks, radius_chunks + 1):
            for dx in range(-radius_chunks, radius_chunks + 1):
                cx, cy = ccx + dx, ccy + dy
                if cx < 0 or cy < 0 or cx * CHUNK_PX >= WORLD_WIDTH or cy * CHUNK_PX >= WORLD_HEIGHT:
                    continue
                self.get_chunk(cx, cy)
                new_active.add((cx, cy))
        self.active_keys = new_active
        return len(self.active_keys)

    def tile_at_world(self, wx: float, wy: float) -> int:
        cx = int(math.floor(wx / CHUNK_PX))
        cy = int(math.floor(wy / CHUNK_PX))
        chunk = self.chunks.get((cx, cy))
        if chunk is None:
            return VOID
        tx = int(math.floor((wx - cx * CHUNK_PX) / TILE_SIZE))
        ty = int(math.floor((wy - cy * CHUNK_PX) / TILE_SIZE))
        if 0 <= tx < CHUNK_SIZE and 0 <= ty < CHUNK_SIZE:
            return chunk.grid[ty][tx]
        return VOID

    def mine_tile_at(self, wx: float, wy: float, amount: float) -> int:
        cx = int(math.floor(wx / CHUNK_PX))
        cy = int(math.floor(wy / CHUNK_PX))
        chunk = self.chunks.get((cx, cy))
        if chunk is None:
            return 0
        tx = int(math.floor((wx - cx * CHUNK_PX) / TILE_SIZE))
        ty = int(math.floor((wy - cy * CHUNK_PX) / TILE_SIZE))
        if 0 <= tx < CHUNK_SIZE and 0 <= ty < CHUNK_SIZE:
            return chunk.damage_tile(tx, ty, amount)
        return 0

    def draw(self, surface: pygame.Surface, camera) -> None:
        for key in self.active_keys:
            chunk = self.chunks.get(key)
            if chunk is None:
                continue
            sx, sy = camera.world_to_screen(chunk.cx * CHUNK_PX, chunk.cy * CHUNK_PX)
            if sx > INTERNAL_WIDTH or sy > INTERNAL_HEIGHT or sx + CHUNK_PX < 0 or sy + CHUNK_PX < 0:
                continue
            surface.blit(chunk.render(), (sx, sy))
