"""Interior walking & boarding session supporting own ship, docking bridge, and enemy ship."""

import math
import pygame
from settings import TILE_SIZE, INTERNAL_WIDTH, INTERNAL_HEIGHT
from src.camera import Camera
from src.entities.player_boarder import PlayerBoarder
from src.entities.enemy_soldier import EnemySoldier
from src.interior.map import InteriorMap, VOID, BREACH, BRIDGE, SOLID_TILES
from src.systems.combat import CombatSystem


def _make_light_disc(radius: int, color: tuple[int, int, int]) -> pygame.Surface:
    """Pre-render a soft radial light disc (pre-multiplied RGB for additive lightmap)."""
    low_r = max(12, radius // 2)
    small = pygame.Surface((low_r * 2, low_r * 2), pygame.SRCALPHA)
    rc, gc, bc = color
    for y in range(low_r * 2):
        dy = (y - low_r) / low_r
        for x in range(low_r * 2):
            dx = (x - low_r) / low_r
            d2 = dx * dx + dy * dy
            if d2 < 1.0:
                falloff = (1.0 - d2) ** 1.8
                small.set_at((x, y), (int(rc * falloff), int(gc * falloff), int(bc * falloff), 255))
    return pygame.transform.smoothscale(small, (radius * 2, radius * 2))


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

    def damage_crate_at(self, wx: float, wy: float, dmg: int) -> bool:
        col = int(math.floor(wx / TILE_SIZE))
        row = int(math.floor(wy / TILE_SIZE))
        pc = col - self.player_offset[0]
        pr = row - self.player_offset[1]
        if self.player_map.damage_crate(pc, pr, dmg):
            return True
        if self.enemy_map is not None:
            ec = col - self.enemy_offset[0]
            er = row - self.enemy_offset[1]
            return self.enemy_map.damage_crate(ec, er, dmg)
        return False

    def has_line_of_sight(self, x1: float, y1: float, x2: float, y2: float) -> bool:
        dist = math.hypot(x2 - x1, y2 - y1)
        if dist < 4.0:
            return True
        steps = max(2, int(dist / 6.0))
        for i in range(1, steps):
            t = i / steps
            px = x1 + (x2 - x1) * t
            py = y1 + (y2 - y1) * t
            if self.tile_at(int(math.floor(px / TILE_SIZE)), int(math.floor(py / TILE_SIZE))) in SOLID_TILES:
                return False
        return True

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
                    variant = getattr(target_ship, "variant", "scout")
                    soldiers = []
                    for idx, (sx, sy) in enumerate(target_ship.interior_map.enemy_spawns):
                        if idx == 1 and variant in ("corvette", "frigate"):
                            role = "shield"
                        elif idx == 2 and variant == "frigate":
                            role = "medic"
                        else:
                            role = "rifleman"
                        soldiers.append(
                            EnemySoldier(sx, sy, seed=target_ship.interior_seed + idx * 19, role=role)
                        )
                    target_ship.interior_soldiers = soldiers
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
        self.light_time = 0.0
        self.lightmap = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self._player_glow = _make_light_disc(44, (150, 175, 200))
        self._warm_lamp = _make_light_disc(46, (165, 135, 95))
        self._cyan_lamp = _make_light_disc(42, (95, 165, 200))
        self._red_alarm = _make_light_disc(56, (190, 50, 45))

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
        self.light_time += dt
        self.boarder.update(
            dt,
            keys,
            self.deck,
            aim_world,
            fire_pressed,
            self.combat,
            soldiers=self.soldiers,
        )
        for s in self.soldiers:
            s.update(dt, self.deck, self.boarder, self.combat, squad=self.soldiers)

        self.combat.update(dt, self.deck, self.boarder, self.soldiers)
        self.camera.follow(self.boarder.x, self.boarder.y, dt, smooth=10.0)

        if not self.boarder.alive:
            return "dead"
        if self.target_ship is not None and not self.is_friendly_bridge and self.remaining_enemies() == 0:
            return "cleared"
        return None

    def _draw_lighting(self, surface: pygame.Surface) -> None:
        # Ambient darkness (hostile ships have dimmer reddish emergency mood)
        if self.target_ship is not None and not self.is_friendly_bridge:
            self.lightmap.fill((82, 70, 78))
        else:
            self.lightmap.fill((110, 120, 140))

        # Warm/cyan bulkhead & helm lamps
        if isinstance(self.deck, CompositeDeck):
            hx, hy = self.deck.helm_console_px
            hsx, hsy = self.camera.world_to_screen(hx, hy)
            self.lightmap.blit(self._cyan_lamp, self._cyan_lamp.get_rect(center=(hsx, hsy)), special_flags=pygame.BLEND_RGB_ADD)

            for bc, br in self.deck.bridge_tiles:
                bsx, bsy = self.camera.world_to_screen(bc * TILE_SIZE + 8, br * TILE_SIZE + 8)
                self.lightmap.blit(self._warm_lamp, self._warm_lamp.get_rect(center=(bsx, bsy)), special_flags=pygame.BLEND_RGB_ADD)

            if self.deck.enemy_map is not None:
                ex, ey = self.deck.enemy_helm_console_px
                esx, esy = self.camera.world_to_screen(ex, ey)
                if self.is_friendly_bridge:
                    self.lightmap.blit(self._cyan_lamp, self._cyan_lamp.get_rect(center=(esx, esy)), special_flags=pygame.BLEND_RGB_ADD)
                else:
                    # Pulsing red emergency lights inside hostile ship
                    pulse = 0.55 + 0.45 * math.sin(self.light_time * 4.2)
                    if pulse > 0.35:
                        ew = self.deck.enemy_map.width_px
                        eh = self.deck.enemy_map.height_px
                        for lx, ly in ((ew * 0.3, eh * 0.5), (ew * 0.72, eh * 0.5)):
                            lsx, lsy = self.camera.world_to_screen(lx, ly)
                            self.lightmap.blit(self._red_alarm, self._red_alarm.get_rect(center=(lsx, lsy)), special_flags=pygame.BLEND_RGB_ADD)

        # Player personal glow + directional torch cone
        psx, psy = self.camera.world_to_screen(self.boarder.x, self.boarder.y)
        self.lightmap.blit(self._player_glow, self._player_glow.get_rect(center=(psx, psy)), special_flags=pygame.BLEND_RGB_ADD)

        cone_surf = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        ang = self.boarder.aim_angle
        for spread, length, col in ((0.44, 130, (95, 105, 115)), (0.24, 155, (120, 130, 135))):
            p1 = (psx + int(math.cos(ang - spread) * length), psy + int(math.sin(ang - spread) * length))
            p2 = (psx + int(math.cos(ang + spread) * length), psy + int(math.sin(ang + spread) * length))
            pygame.draw.polygon(cone_surf, col, [(psx, psy), p1, p2])
        self.lightmap.blit(cone_surf, (0, 0), special_flags=pygame.BLEND_RGB_ADD)

        surface.blit(self.lightmap, (0, 0), special_flags=pygame.BLEND_MULT)

    def draw(self, surface: pygame.Surface) -> None:
        self.deck.draw(surface, self.camera)
        for s in self.soldiers:
            s.draw(surface, self.camera)
        self.boarder.draw(surface, self.camera)
        self.combat.draw(surface, self.camera)
        self._draw_lighting(surface)
