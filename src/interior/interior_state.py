"""Interior walking & boarding session supporting own ship, docking bridge, and enemy ship."""

import pygame
from settings import TILE_SIZE
from src.camera import Camera
from src.entities.player_boarder import PlayerBoarder
from src.entities.enemy_soldier import EnemySoldier
from src.interior.map import InteriorMap, VOID, BREACH, BRIDGE, SOLID_TILES
from src.systems.combat import CombatSystem


class CompositeDeck:
    """Combines player's ship, optional docking bridge, and optional enemy ship in one walkable grid."""

    def __init__(self, player_map: InteriorMap, enemy_map: InteriorMap | None = None) -> None:
        self.player_map = player_map
        self.enemy_map = enemy_map
        self.bridge_tiles: set[tuple[int, int]] = set()

        if enemy_map is None:
            self.enemy_offset = (0, 0)
            self.player_offset = (0, 0)
            self.total_cols = player_map.cols
            self.total_rows = player_map.rows
        else:
            e_bc, _ = enemy_map.breach_tile
            p_ac, _ = player_map.top_airlock_tile
            self.enemy_offset = (0, 0)
            self.player_offset = (e_bc - p_ac, enemy_map.rows + 2)
            self.bridge_tiles = {(e_bc, enemy_map.rows), (e_bc, enemy_map.rows + 1)}
            self.total_cols = max(enemy_map.cols, self.player_offset[0] + player_map.cols)
            self.total_rows = self.player_offset[1] + player_map.rows

    @property
    def width_px(self) -> int:
        return self.total_cols * TILE_SIZE

    @property
    def height_px(self) -> int:
        return self.total_rows * TILE_SIZE

    @property
    def helm_stand_px(self) -> tuple[float, float]:
        hx, hy = self.player_map.helm_stand_px
        return (
            hx + self.player_offset[0] * TILE_SIZE,
            hy + self.player_offset[1] * TILE_SIZE,
        )

    @property
    def helm_console_px(self) -> tuple[float, float]:
        cx, cy = self.player_map.console_tile
        return (
            (cx + self.player_offset[0]) * TILE_SIZE + TILE_SIZE / 2,
            (cy + self.player_offset[1]) * TILE_SIZE + TILE_SIZE / 2,
        )

    @property
    def enemy_helm_console_px(self) -> tuple[float, float] | None:
        if self.enemy_map is None:
            return None
        cx, cy = self.enemy_map.console_tile
        return (
            (cx + self.enemy_offset[0]) * TILE_SIZE + TILE_SIZE / 2,
            (cy + self.enemy_offset[1]) * TILE_SIZE + TILE_SIZE / 2,
        )

    def tile_at(self, col: int, row: int) -> int:
        if (col, row) in self.bridge_tiles:
            return BRIDGE

        pc = col - self.player_offset[0]
        pr = row - self.player_offset[1]
        if 0 <= pr < self.player_map.rows and 0 <= pc < self.player_map.cols:
            if self.enemy_map is not None and (pc, pr) == self.player_map.top_airlock_tile:
                return BREACH
            t = self.player_map.tile_at(pc, pr)
            if t != VOID:
                return t

        if self.enemy_map is not None:
            ec = col - self.enemy_offset[0]
            er = row - self.enemy_offset[1]
            if 0 <= er < self.enemy_map.rows and 0 <= ec < self.enemy_map.cols:
                t = self.enemy_map.tile_at(ec, er)
                if t != VOID:
                    return t

        return VOID

    def collides_rect(self, rect: pygame.Rect) -> bool:
        left = rect.left // TILE_SIZE
        right = (rect.right - 1) // TILE_SIZE
        top = rect.top // TILE_SIZE
        bottom = (rect.bottom - 1) // TILE_SIZE
        for r in range(top, bottom + 1):
            for c in range(left, right + 1):
                if self.tile_at(c, r) in SOLID_TILES:
                    return True
        return False

    def draw(self, surface: pygame.Surface, camera) -> None:
        # Draw bridge tiles first
        for bc, br in self.bridge_tiles:
            sx, sy = camera.world_to_screen(bc * TILE_SIZE, br * TILE_SIZE)
            self.player_map._draw_tile(surface, BRIDGE, sx, sy)

        # Draw enemy ship
        if self.enemy_map is not None:
            ox, oy = self.enemy_offset[0] * TILE_SIZE, self.enemy_offset[1] * TILE_SIZE
            for r in range(self.enemy_map.rows):
                for c in range(self.enemy_map.cols):
                    tile = self.enemy_map.grid[r][c]
                    if tile == VOID:
                        continue
                    sx, sy = camera.world_to_screen(ox + c * TILE_SIZE, oy + r * TILE_SIZE)
                    self.enemy_map._draw_tile(surface, tile, sx, sy, breach_open=True)

        # Draw player ship
        px, py = self.player_offset[0] * TILE_SIZE, self.player_offset[1] * TILE_SIZE
        for r in range(self.player_map.rows):
            for c in range(self.player_map.cols):
                tile = self.player_map.grid[r][c]
                if tile == VOID:
                    continue
                if self.enemy_map is not None and (c, r) == self.player_map.top_airlock_tile:
                    tile = BREACH
                sx, sy = camera.world_to_screen(px + c * TILE_SIZE, py + r * TILE_SIZE)
                self.player_map._draw_tile(surface, tile, sx, sy, breach_open=True)


class InteriorSession:
    def __init__(self, target_ship=None, player_ship=None, sfx=None) -> None:
        self.target_ship = target_ship
        self.player_ship = player_ship
        self.is_friendly_bridge = bool(target_ship is not None and target_ship.captured)

        enemy_map = None
        if target_ship is not None:
            if target_ship.interior_map is None:
                target_ship.interior_map = InteriorMap(
                    variant=target_ship.variant,
                    seed=target_ship.interior_seed,
                )
            if self.is_friendly_bridge:
                self.soldiers = []
            else:
                if not hasattr(target_ship, "interior_soldiers"):
                    target_ship.interior_soldiers = [
                        EnemySoldier(sx, sy, seed=target_ship.interior_seed + idx * 19)
                        for idx, (sx, sy) in enumerate(target_ship.interior_map.enemy_spawns)
                    ]
                self.soldiers: list[EnemySoldier] = target_ship.interior_soldiers
            enemy_map = target_ship.interior_map
        else:
            self.soldiers = []

        if player_ship is not None:
            p_map = player_ship.interior_map
            self.deck = CompositeDeck(p_map, enemy_map)
            spawn_x, spawn_y = self.deck.helm_stand_px
        else:
            # Fallback for standalone enemy-only session (e.g. unit tests)
            self.deck = enemy_map
            spawn_x, spawn_y = enemy_map.spawn_px

        self.interior_map = self.deck
        self.boarder = PlayerBoarder(spawn_x, spawn_y)
        self.combat = CombatSystem(sfx=sfx)
        self.camera = Camera()
        self.camera.snap(self.boarder.x, self.boarder.y)

    def remaining_enemies(self) -> int:
        return sum(1 for s in self.soldiers if s.alive)

    def helm_at_player(self):
        if self.player_ship is None or not isinstance(self.deck, CompositeDeck):
            return None
        hx, hy = self.deck.helm_console_px
        if ((self.boarder.x - hx) ** 2 + (self.boarder.y - hy) ** 2) <= (28.0 ** 2):
            return self.player_ship
        if self.is_friendly_bridge and self.deck.enemy_helm_console_px is not None:
            ex, ey = self.deck.enemy_helm_console_px
            if ((self.boarder.x - ex) ** 2 + (self.boarder.y - ey) ** 2) <= (28.0 ** 2):
                return self.target_ship
        return None

    def can_sit_at_helm(self) -> bool:
        return self.helm_at_player() is not None

    def can_retreat(self) -> bool:
        return self.can_sit_at_helm()

    def update(
        self,
        dt: float,
        keys: pygame.key.ScancodeWrapper,
        aim_world: tuple[float, float] | None,
        fire_pressed: bool,
    ) -> str | None:
        self.boarder.update(dt, keys, self.deck, aim_world, fire_pressed, self.combat)
        for s in self.soldiers:
            s.update(dt, self.deck, self.boarder, self.combat)

        self.combat.update(dt, self.deck, self.boarder, self.soldiers)
        self.camera.follow(self.boarder.x, self.boarder.y, dt, smooth=10.0)

        if not self.boarder.alive:
            return "dead"
        if self.target_ship is not None and not self.is_friendly_bridge and self.remaining_enemies() == 0:
            return "cleared"
        return None

    def draw(self, surface: pygame.Surface) -> None:
        self.deck.draw(surface, self.camera)
        for s in self.soldiers:
            s.draw(surface, self.camera)
        self.boarder.draw(surface, self.camera)
        self.combat.draw(surface, self.camera)
