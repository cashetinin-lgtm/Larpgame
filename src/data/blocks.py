"""MineEngineer modular block catalog, 4 visual block states, and 16x16 pixel sprites."""

from dataclasses import dataclass, field
import pygame
from settings import (
    TILE_SIZE,
    PALETTE_OUTLINE,
    PALETTE_STEEL_DARK,
    PALETTE_STEEL,
    PALETTE_STEEL_LIGHT,
    PALETTE_WARN_ORANGE,
    PALETTE_URANIUM,
    CYAN,
    GREEN,
    ORANGE,
    RED,
    YELLOW,
)

COMPONENT_MASS: dict[str, float] = {
    "steel_plate": 1.5,
    "motor": 2.5,
    "computer": 1.0,
    "glass_pane": 1.0,
    "reactor_comp": 4.0,
}


@dataclass(frozen=True)
class BlockDef:
    block_id: str
    name: str
    mass: float
    max_hp: int
    cost: int
    base_color: tuple[int, int, int]
    accent_color: tuple[int, int, int]
    thrust: float = 0.0
    gyro_torque: float = 0.0
    power_gen: float = 0.0
    power_use: float = 0.0
    components: tuple[tuple[str, int], ...] = ()


BLOCK_DEFS: dict[str, BlockDef] = {
    "cockpit": BlockDef(
        "cockpit", "Helm Core", mass=18.0, max_hp=140, cost=0,
        base_color=PALETTE_STEEL_LIGHT, accent_color=CYAN, power_use=2.0,
        components=(("steel_plate", 2), ("computer", 2)),
    ),
    "console": BlockDef(
        "console", "Helm Console", mass=18.0, max_hp=140, cost=20,
        base_color=PALETTE_STEEL_LIGHT, accent_color=CYAN, power_use=2.0,
        components=(("steel_plate", 2), ("computer", 2)),
    ),
    "hull": BlockDef(
        "hull", "Armor Hull", mass=12.0, max_hp=100, cost=8,
        base_color=PALETTE_STEEL, accent_color=PALETTE_STEEL_LIGHT,
        components=(("steel_plate", 2),),
    ),
    "wall": BlockDef(
        "wall", "Armor Wall", mass=12.0, max_hp=100, cost=8,
        base_color=PALETTE_STEEL, accent_color=PALETTE_STEEL_LIGHT,
        components=(("steel_plate", 2),),
    ),
    "floor": BlockDef(
        "floor", "Deck Floor", mass=6.0, max_hp=75, cost=4,
        base_color=(36, 44, 62), accent_color=PALETTE_STEEL_DARK,
        components=(("steel_plate", 1),),
    ),
    "door": BlockDef(
        "door", "Airlock Door", mass=10.0, max_hp=80, cost=8,
        base_color=(52, 64, 84), accent_color=PALETTE_WARN_ORANGE, power_use=1.0,
        components=(("steel_plate", 2), ("motor", 1)),
    ),
    "window": BlockDef(
        "window", "Viewport Glass", mass=8.0, max_hp=60, cost=6,
        base_color=PALETTE_STEEL_DARK, accent_color=CYAN,
        components=(("steel_plate", 1), ("glass_pane", 2)),
    ),
    "crate": BlockDef(
        "crate", "Supply Crate", mass=8.0, max_hp=50, cost=5,
        base_color=(130, 95, 60), accent_color=(175, 130, 80),
        components=(("steel_plate", 2),),
    ),
    "thruster": BlockDef(
        "thruster", "Ion Thruster", mass=10.0, max_hp=65, cost=15,
        base_color=PALETTE_STEEL_DARK, accent_color=PALETTE_WARN_ORANGE, thrust=420.0, power_use=5.0,
        components=(("steel_plate", 3), ("motor", 2), ("computer", 1)),
    ),
    "gyro": BlockDef(
        "gyro", "Gyroscope", mass=14.0, max_hp=80, cost=18,
        base_color=PALETTE_STEEL, accent_color=YELLOW, gyro_torque=1200.0, power_use=4.0,
        components=(("steel_plate", 3), ("motor", 2), ("computer", 2)),
    ),
    "reactor": BlockDef(
        "reactor", "Power Core", mass=20.0, max_hp=120, cost=25,
        base_color=PALETTE_STEEL_DARK, accent_color=PALETTE_URANIUM, power_gen=60.0,
        components=(("steel_plate", 4), ("reactor_comp", 2), ("computer", 2)),
    ),
    "cargo": BlockDef(
        "cargo", "Cargo Pod", mass=12.0, max_hp=90, cost=12,
        base_color=(72, 66, 56), accent_color=ORANGE,
        components=(("steel_plate", 4), ("motor", 1)),
    ),
}

BUILDABLE_ORDER = ("wall", "floor", "door", "window", "thruster", "gyro", "reactor", "console", "cargo")
WALKABLE_BLOCK_IDS = {"floor", "door"}


@dataclass
class BlockInstance:
    block_id: str
    gx: int
    gy: int
    hp: int = 100
    build_progress: float = 1.0  # 0.0..1.0 (< 1.0 renders as open Frame)
    inventory_mass: float = 0.0
    active: bool = True
    error: bool = False
    facing: int = 0  # 0=E, 1=S, 2=W, 3=N
    welded_parts: dict[str, int] = field(default_factory=dict)

    @property
    def definition(self) -> BlockDef:
        return BLOCK_DEFS[self.block_id]

    @property
    def total_mass(self) -> float:
        return self.definition.mass + self.inventory_mass

    @property
    def visual_state(self) -> str:
        """Return one of 'blueprint', 'frame', 'complete', 'damaged'."""
        if self.build_progress <= 0.0:
            return "blueprint"
        if self.build_progress < 1.0:
            return "frame"
        hp_ratio = self.hp / max(1, self.definition.max_hp)
        if hp_ratio < 0.75:
            return "damaged"
        return "complete"


def _clamp_tint(col: tuple[int, int, int], factor: float) -> tuple[int, int, int]:
    return (
        max(0, min(255, int(col[0] * factor))),
        max(0, min(255, int(col[1] * factor))),
        max(0, min(255, int(col[2] * factor))),
    )


def render_block_sprite(
    block: BlockInstance,
    *,
    is_blueprint: bool = False,
    blueprint_valid: bool = True,
) -> pygame.Surface:
    """Render a 16x16 pixel block following Dark Space Industrial rules & 4 visual states."""
    surf = pygame.Surface((TILE_SIZE, TILE_SIZE), pygame.SRCALPHA)
    bdef = block.definition

    if is_blueprint or block.build_progress <= 0.0:
        col = (64, 192, 87, 115) if blueprint_valid else (250, 82, 82, 115)
        edge = (120, 240, 140, 190) if blueprint_valid else (255, 110, 110, 190)
        pygame.draw.rect(surf, col, (1, 1, TILE_SIZE - 2, TILE_SIZE - 2))
        pygame.draw.rect(surf, edge, (0, 0, TILE_SIZE, TILE_SIZE), 1)
        return surf

    if block.build_progress < 1.0:
        # Frame state: open girder frame + partial fill
        pygame.draw.rect(surf, PALETTE_STEEL, (0, 0, TILE_SIZE, TILE_SIZE), 2)
        pygame.draw.line(surf, PALETTE_STEEL, (2, 2), (TILE_SIZE - 3, TILE_SIZE - 3), 1)
        pygame.draw.line(surf, PALETTE_STEEL, (TILE_SIZE - 3, 2), (2, TILE_SIZE - 3), 1)
        fill_h = int((TILE_SIZE - 4) * max(0.0, min(1.0, block.build_progress)))
        if fill_h > 0:
            pygame.draw.rect(surf, bdef.base_color, (3, TILE_SIZE - 3 - fill_h, TILE_SIZE - 6, fill_h))
        pygame.draw.rect(surf, PALETTE_OUTLINE, (0, 0, TILE_SIZE, TILE_SIZE), 1)
        return surf

    # Solid 16x16 hull block with 1px #141013 outline & 135-deg bevel
    base = bdef.base_color
    hi = _clamp_tint(base, 1.20)
    sh = _clamp_tint(base, 0.75)
    pygame.draw.rect(surf, base, (1, 1, TILE_SIZE - 2, TILE_SIZE - 2))
    pygame.draw.line(surf, hi, (1, 1), (TILE_SIZE - 2, 1), 1)
    pygame.draw.line(surf, hi, (1, 1), (1, TILE_SIZE - 2), 1)
    pygame.draw.line(surf, sh, (1, TILE_SIZE - 2), (TILE_SIZE - 2, TILE_SIZE - 2), 1)
    pygame.draw.line(surf, sh, (TILE_SIZE - 2, 1), (TILE_SIZE - 2, TILE_SIZE - 2), 1)
    pygame.draw.rect(surf, PALETTE_OUTLINE, (0, 0, TILE_SIZE, TILE_SIZE), 1)

    # Module detail
    if block.block_id in ("cockpit", "console"):
        pygame.draw.rect(surf, CYAN, (4, 4, 8, 5))
        pygame.draw.rect(surf, PALETTE_OUTLINE, (4, 4, 8, 5), 1)
    elif block.block_id == "floor":
        pygame.draw.rect(surf, (28, 34, 48), (1, 1, TILE_SIZE - 2, TILE_SIZE - 2))
        pygame.draw.rect(surf, bdef.base_color, (1, 1, TILE_SIZE - 2, TILE_SIZE - 2), 1)
    elif block.block_id == "door":
        pygame.draw.rect(surf, (28, 34, 48), (2, 2, TILE_SIZE - 4, TILE_SIZE - 4))
        pygame.draw.line(surf, bdef.accent_color, (3, 2), (3, TILE_SIZE - 3), 2)
        pygame.draw.line(surf, bdef.accent_color, (TILE_SIZE - 4, 2), (TILE_SIZE - 4, TILE_SIZE - 3), 2)
    elif block.block_id == "window":
        pygame.draw.rect(surf, (26, 70, 115), (3, 3, TILE_SIZE - 6, TILE_SIZE - 6))
        pygame.draw.line(surf, CYAN, (4, 4), (TILE_SIZE - 5, 4), 1)
    elif block.block_id == "thruster":
        pygame.draw.rect(surf, bdef.accent_color, (2, 4, 4, 8))
        pygame.draw.rect(surf, PALETTE_STEEL_LIGHT, (6, 5, 7, 6))
    elif block.block_id == "gyro":
        pygame.draw.circle(surf, bdef.accent_color, (8, 8), 4, 1)
        pygame.draw.rect(surf, bdef.accent_color, (7, 7, 2, 2))
    elif block.block_id == "reactor":
        pygame.draw.rect(surf, bdef.accent_color, (5, 5, 6, 6))
        pygame.draw.rect(surf, PALETTE_OUTLINE, (5, 5, 6, 6), 1)
    elif block.block_id == "cargo":
        pygame.draw.rect(surf, bdef.accent_color, (3, 4, 10, 2))
        pygame.draw.rect(surf, bdef.accent_color, (3, 10, 10, 2))
    else:
        pygame.draw.rect(surf, bdef.accent_color, (3, 3, 2, 2))
        pygame.draw.rect(surf, bdef.accent_color, (11, 11, 2, 2))

    # 2x2 status LED on machines/cores
    if block.block_id not in ("hull", "wall", "floor", "crate"):
        led_col = RED if block.error else (GREEN if block.active else YELLOW)
        pygame.draw.rect(surf, led_col, (TILE_SIZE - 4, 2, 2, 2))

    # 3-stage damage crack overlay (<75%, <40%, <15%)
    hp_ratio = block.hp / max(1, bdef.max_hp)
    if hp_ratio < 0.75:
        pygame.draw.line(surf, PALETTE_OUTLINE, (3, 4), (7, 8), 1)
    if hp_ratio < 0.40:
        pygame.draw.line(surf, PALETTE_OUTLINE, (7, 8), (12, 6), 1)
        pygame.draw.line(surf, PALETTE_OUTLINE, (6, 12), (9, 8), 1)
    if hp_ratio < 0.15:
        pygame.draw.line(surf, RED, (4, 11), (11, 4), 1)

    return surf
