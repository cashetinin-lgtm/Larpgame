"""Main Game class: fixed-timestep loop, integer pixel scaling, and state machine."""

import math
import random
import pygame
from settings import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    SCALE,
    WINDOW_TITLE,
    FPS,
    BG_COLOR,
    WORLD_WIDTH,
    WORLD_HEIGHT,
    FIXED_DT,
    LOGISTICS_DT,
    CYAN,
    GREEN,
    RED,
    ORANGE,
    YELLOW,
)
from src.states import GameState
from src.camera import Camera
from src.world.space import Starfield
from src.world.chunks import ChunkManager, VOID
from src.world.spawner import spawn_sector_enemies
from src.data.blocks import BLOCK_DEFS, BUILDABLE_ORDER, BlockInstance, render_block_sprite
from src.physics.grid_entity import GridEntity
from src.systems.inventory import weld_block, grind_block, missing_components
from src.entities.ship import Ship
from src.entities.enemy_ship import EnemyShip
from src.systems.docking import DockingSystem
from src.systems.breach_minigame import BreachMinigame
from src.systems.particles import SpaceParticleSystem
from src.interior.interior_state import InteriorSession
from src.systems.save_load import save_run, load_run
from src.ui.hud import HUD
from src.audio import SoundBank


def _obb_axes(ship: Ship) -> tuple[float, float, float, float, float, float]:
    rad = math.radians(ship.angle)
    ux, uy = math.cos(rad), -math.sin(rad)
    vx, vy = math.sin(rad), math.cos(rad)
    hw = ship.base_sprite.get_width() * 0.48
    hh = ship.base_sprite.get_height() * 0.48
    return ux, uy, vx, vy, hw, hh


def _resolve_ship_collision(a: Ship, b: Ship) -> bool:
    """Exact 2D OBB (SAT) collision resolution so ship hulls never clip into each other."""
    aux, auy, avx, avy, ahw, ahh = _obb_axes(a)
    bux, buy, bvx, bvy, bhw, bhh = _obb_axes(b)
    dx = b.x - a.x
    dy = b.y - a.y

    min_pen = float("inf")
    best_nx, best_ny = 0.0, 0.0

    for ax, ay in ((aux, auy), (avx, avy), (bux, buy), (bvx, bvy)):
        dist = abs(dx * ax + dy * ay)
        ra = ahw * abs(aux * ax + auy * ay) + ahh * abs(avx * ax + avy * ay)
        rb = bhw * abs(bux * ax + buy * ay) + bhh * abs(bvx * ax + bvy * ay)
        pen = (ra + rb + 2.0) - dist
        if pen <= 0.0:
            return False
        if pen < min_pen:
            min_pen = pen
            if dx * ax + dy * ay >= 0.0:
                best_nx, best_ny = ax, ay
            else:
                best_nx, best_ny = -ax, -ay

    push = min_pen * 0.5
    a.x -= best_nx * push
    a.y -= best_ny * push
    b.x += best_nx * push
    b.y += best_ny * push

    # Cancel inward relative velocity + gentle bounce
    rel_vn = (b.vx - a.vx) * best_nx + (b.vy - a.vy) * best_ny
    if rel_vn < 0.0:
        impulse = -rel_vn * 0.68
        a.vx -= best_nx * impulse
        a.vy -= best_ny * impulse
        b.vx += best_nx * impulse
        b.vy += best_ny * impulse
    return True


class Game:
    def __init__(self) -> None:
        pygame.init()
        self.scale = SCALE
        self.window_size = (INTERNAL_WIDTH * self.scale, INTERNAL_HEIGHT * self.scale)
        self.screen = pygame.display.set_mode(self.window_size)
        pygame.display.set_caption(WINDOW_TITLE)

        # Low-res internal surface for crisp pixel art
        self.canvas = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT))
        self.clock = pygame.time.Clock()
        self.running = True
        self.elapsed = 0.0

        self.hud = HUD()
        self.sfx = SoundBank()
        self.starfield = Starfield()
        self.chunk_manager = ChunkManager(seed=1337)
        self.space_camera = Camera()
        self.docking = DockingSystem()
        self.space_particles = SpaceParticleSystem()
        self._phys_acc = 0.0
        self._logi_acc = 0.0
        self.logistics_ticks = 0

        self.state = GameState.TITLE
        self.paused_from: GameState | None = None

        self.owned_ships: list[Ship] = []
        self.active_ship_idx = 0
        self.enemy_ships: list[EnemyShip] = []
        self.fleet_mode = "GUARD"
        self.sector = 1
        self.salvage = 80
        self.upgrades = {"thrust": 0, "armor": 0, "emp": 0}

        self.breach_minigame: BreachMinigame | None = None
        self.interior_session: InteriorSession | None = None
        self.space_zoom = 1.0
        self.entering_interior = False
        self.entering_target: Ship | None = None
        self.emp_cooldown = 0.0
        self.emp_wave_timer = 0.0
        self.emp_wave_origin = (0.0, 0.0)
        self.flare_cooldown = 48.0
        self.flare_warn_timer = 0.0
        self.flare_active_timer = 0.0
        self.mining_beam_target: tuple[float, float] | None = None
        self.build_mode = False
        self.build_selected_idx = 0
        self.debris_grids: list[GridEntity] = []
        self.last_fps = 60.0
        self.toast_text: str | None = None
        self.toast_timer = 0.0

        self._reset_run()
        self.sfx.start_drone()

    def _apply_ship_upgrades(self, ship: Ship) -> None:
        ship.refresh_mass_and_bonuses(self.upgrades.get("thrust", 0))

    def _reset_run(self) -> None:
        start_x = WORLD_WIDTH / 2
        start_y = WORLD_HEIGHT / 2
        starter = Ship("VANGUARD-0", start_x, start_y, angle=0.0, faction="player", variant="corvette")
        self.sector = 1
        self.salvage = 80
        self.upgrades = {"thrust": 0, "armor": 0, "emp": 0}
        self.owned_ships = [starter]
        self.active_ship_idx = 0
        self.fleet_mode = "GUARD"
        self.enemy_ships = spawn_sector_enemies(start_x, start_y, sector=self.sector)
        self.docking.reset()
        self.space_particles.clear()
        self.interior_session = None
        self.breach_minigame = None
        self.space_zoom = 1.0
        self.entering_interior = False
        self.entering_target = None
        self.emp_cooldown = 0.0
        self.emp_wave_timer = 0.0
        self.flare_cooldown = 48.0
        self.flare_warn_timer = 0.0
        self.flare_active_timer = 0.0
        self.mining_beam_target = None
        self.build_mode = False
        self.debris_grids = []
        self.toast_text = None
        self.toast_timer = 0.0
        self.space_camera.snap(start_x, start_y, WORLD_WIDTH, WORLD_HEIGHT)
        self.chunk_manager.stream_around(start_x, start_y, radius_chunks=1)
        self._phys_acc = 0.0
        self._logi_acc = 0.0

    def _advance_sector(self) -> None:
        self.sector += 1
        cx = WORLD_WIDTH / 2
        cy = WORLD_HEIGHT / 2
        for idx, s in enumerate(self.owned_ships):
            s.x = cx + idx * 64.0
            s.y = cy
            s.vx = 0.0
            s.vy = 0.0
            self._apply_ship_upgrades(s)
        self.enemy_ships = spawn_sector_enemies(cx, cy, sector=self.sector)
        self.docking.reset()
        self.space_particles.clear()
        self.interior_session = None
        self.breach_minigame = None
        self.space_zoom = 1.0
        self.state = GameState.SPACE
        self.space_camera.snap(self.active_ship.x, self.active_ship.y, WORLD_WIDTH, WORLD_HEIGHT)
        self._show_toast(f"WARPED TO SECTOR {self.sector}", 2.4)

    @property
    def active_ship(self) -> Ship:
        return self.owned_ships[self.active_ship_idx]

    def _show_toast(self, text: str, duration: float = 2.6) -> None:
        self.toast_text = text
        self.toast_timer = duration

    def _cycle_owned_ship(self) -> None:
        if len(self.owned_ships) <= 1 or self.docking.is_docked():
            return
        self.active_ship_idx = (self.active_ship_idx + 1) % len(self.owned_ships)
        self._show_toast(f"PILOTING {self.active_ship.name}", 1.6)

    def _cursor_ship_cell(self) -> tuple[int, int]:
        mx, my = pygame.mouse.get_pos()
        wx, wy = self.space_camera.screen_to_world(mx / self.scale, my / self.scale)
        return self.active_ship.world_to_grid_cell(wx, wy)

    def _handle_build_click(self, button: int) -> None:
        ship = self.active_ship
        gx, gy = self._cursor_ship_cell()
        grid = ship.module_grid
        wx, wy = ship.grid_cell_to_world(gx, gy)

        if button == 1:
            block_id = BUILDABLE_ORDER[self.build_selected_idx]
            existing = grid.cells.get((gx, gy))
            if existing is not None and existing.build_progress < 1.0:
                status, missing = weld_block(existing, ship.cargo, 0.25)
                if status == "missing_parts" and missing:
                    self._show_toast(f"NEED {missing.upper()}!", 1.3)
                elif status == "complete":
                    ship.sync_interior_from_grid()
                    self._apply_ship_upgrades(ship)
                    self.sfx.play("capture")
                    self._show_toast(f"WELDED {existing.definition.name.upper()}!", 1.2)
                else:
                    self.space_particles.emit_burst(wx, wy, 5, [YELLOW, ORANGE], speed_range=(15, 55), additive=True)
                return

            can_replace_wall = (
                existing is not None
                and existing.block_id == "wall"
                and block_id in ("door", "window")
            )
            if not can_replace_wall and not grid.is_adjacent_to_existing(gx, gy):
                self._show_toast("PLACE ADJACENT TO HULL!", 1.2)
                return
            frame = grid.add_block(gx, gy, block_id, build_progress=0.05)
            status, missing = weld_block(frame, ship.cargo, 0.25)
            ship.sync_interior_from_grid()
            self._apply_ship_upgrades(ship)
            self.sfx.play("dock")
            self.space_particles.emit_burst(wx, wy, 10, [YELLOW, CYAN, ORANGE], speed_range=(25, 75), additive=True)
            if status == "missing_parts" and missing:
                self._show_toast(f"FRAME PLACED - NEED {missing.upper()}", 1.5)
        elif button == 3:
            if (gx, gy) in ship.core_cells:
                self._show_toast("CANNOT GRIND CORE BLOCK!", 1.2)
                return
            existing = grid.cells.get((gx, gy))
            if existing is None:
                return
            grind_block(existing, ship.cargo)
            removed, frags = grid.remove_cell(gx, gy)
            if removed is not None:
                ship.sync_interior_from_grid()
                self._apply_ship_upgrades(ship)
                self.sfx.play("undock")
                self.space_particles.emit_burst(wx, wy, 8, [ORANGE, RED], speed_range=(20, 65), additive=True)
                if frags:
                    for f in frags:
                        f.omega += 0.9
                    self.debris_grids.extend(frags)
                    self._show_toast(f"GRID SPLIT! +{len(frags)} DEBRIS", 1.8)

    def _begin_enter_interior(self, target_ship: Ship | None = None) -> None:
        self.entering_interior = True
        self.entering_target = target_ship

    def _enter_interior(self, target_ship: Ship | None = None) -> None:
        self.entering_interior = False
        self.entering_target = None
        self.active_ship.sync_interior_from_grid()
        if target_ship is not None:
            target_ship.sync_interior_from_grid()
        self.interior_session = InteriorSession(
            target_ship=target_ship,
            player_ship=self.active_ship,
            sfx=self.sfx,
        )
        armor_bonus = self.upgrades.get("armor", 0) * 15
        if armor_bonus > 0:
            self.interior_session.boarder.max_hp += armor_bonus
            self.interior_session.boarder.hp = self.interior_session.boarder.max_hp
        self.state = GameState.INTERIOR

    def _handle_keydown(self, key: int) -> None:
        if self.state == GameState.TITLE:
            if key in (pygame.K_RETURN, pygame.K_SPACE):
                self._reset_run()
                self.state = GameState.SPACE
                self._show_toast("[B] BUILD SHIP BLOCKS | [LMB] MINE ORE | [E] DOCK | [F] WALK", 4.5)
            return

        if self.state == GameState.GAME_OVER:
            if key in (pygame.K_r, pygame.K_RETURN, pygame.K_SPACE):
                self._reset_run()
                self.state = GameState.SPACE
            elif key == pygame.K_ESCAPE:
                self.running = False
            return

        if self.state == GameState.VICTORY:
            upg_cost = 30
            if key == pygame.K_1 and self.salvage >= upg_cost:
                self.salvage -= upg_cost
                self.upgrades["thrust"] += 1
                for s in self.owned_ships:
                    self._apply_ship_upgrades(s)
                self.sfx.play("capture")
            elif key == pygame.K_2 and self.salvage >= upg_cost:
                self.salvage -= upg_cost
                self.upgrades["armor"] += 1
                self.sfx.play("capture")
            elif key == pygame.K_3 and self.salvage >= upg_cost:
                self.salvage -= upg_cost
                self.upgrades["emp"] += 1
                self.sfx.play("capture")
            elif key in (pygame.K_n, pygame.K_RETURN, pygame.K_SPACE):
                self._advance_sector()
            elif key == pygame.K_r:
                self._reset_run()
                self.state = GameState.SPACE
            elif key == pygame.K_ESCAPE:
                self.running = False
            return

        if key == pygame.K_ESCAPE:
            if self.state == GameState.PAUSED and self.paused_from is not None:
                self.state = self.paused_from
                self.paused_from = None
            elif self.state in (GameState.SPACE, GameState.INTERIOR):
                self.paused_from = self.state
                self.state = GameState.PAUSED
            return

        if self.state == GameState.PAUSED:
            if key == pygame.K_r:
                self._reset_run()
                self.paused_from = None
                self.state = GameState.SPACE
            elif key == pygame.K_q:
                self.running = False
            return

        if self.state == GameState.SPACE and not self.entering_interior:
            if key == pygame.K_F1:
                self.hud.show_help = not self.hud.show_help
            elif key == pygame.K_F3:
                self.hud.show_debug = not self.hud.show_debug
            elif key == pygame.K_v:
                zooms = (1.0, 2.0, 0.5)
                nz = zooms[(zooms.index(self.hud.radar_zoom) + 1) % len(zooms)] if self.hud.radar_zoom in zooms else 1.0
                self.hud.radar_zoom = nz
                self._show_toast(f"RADAR ZOOM: {nz:g}x", 1.3)
            elif key == pygame.K_b:
                self.build_mode = not self.build_mode
                self._show_toast("BUILD MODE: ON [1-9/HOLD LMB WELD/RMB GRIND]" if self.build_mode else "BUILD MODE: OFF", 2.0)
            elif self.build_mode and pygame.K_1 <= key <= pygame.K_9:
                self.build_selected_idx = (key - pygame.K_1) % len(BUILDABLE_ORDER)
                bdef = BLOCK_DEFS[BUILDABLE_ORDER[self.build_selected_idx]]
                parts_txt = " ".join(f"{q}{k[:3].upper()}" for k, q in bdef.components)
                self._show_toast(f"BLOCK: {bdef.name.upper()} [{parts_txt}]", 1.5)
            elif key == pygame.K_f:
                target = (
                    self.docking.docked_target
                    if (
                        self.docking.is_docked()
                        and (self.docking.docked_target.breached or self.docking.docked_target.captured)
                    )
                    else None
                )
                self._begin_enter_interior(target)
            elif key == pygame.K_TAB:
                self._cycle_owned_ship()
            elif key == pygame.K_g:
                modes = ("GUARD", "FOLLOW", "ATTACK")
                nxt = modes[(modes.index(self.fleet_mode) + 1) % len(modes)]
                self.fleet_mode = nxt
                for s in self.owned_ships:
                    s.fleet_mode = nxt
                self._show_toast(f"FLEET MODE: {nxt}", 1.6)
            elif key == pygame.K_m:
                muted = self.sfx.toggle_mute()
                self._show_toast("AUDIO: MUTED" if muted else "AUDIO: ON", 1.4)
            elif key == pygame.K_F5:
                save_run(self)
                self._show_toast(f"SECTOR {self.sector} SAVED [F5]", 1.6)
            elif key == pygame.K_F9:
                if load_run(self):
                    self.space_camera.snap(self.active_ship.x, self.active_ship.y, WORLD_WIDTH, WORLD_HEIGHT)
                    self._show_toast(f"LOADED SECTOR {self.sector} [F9]", 1.8)
                else:
                    self._show_toast("NO SAVE FILE FOUND", 1.6)
            elif key == pygame.K_z:
                self.active_ship.inertial_dampeners = not self.active_ship.inertial_dampeners
                state_txt = "ON" if self.active_ship.inertial_dampeners else "OFF (DRIFT)"
                self._show_toast(f"INERTIAL DAMPENERS: {state_txt}", 1.6)
            elif key == pygame.K_SPACE and not self.docking.is_docked():
                self._fire_emp()
            elif key == pygame.K_q and self.docking.is_docked():
                self.docking.undock()
                self.sfx.play("undock")
            elif key == pygame.K_e:
                if self.docking.is_docked():
                    target = self.docking.docked_target
                    if target.breached or target.captured:
                        self._begin_enter_interior(target)
                    else:
                        self.breach_minigame = BreachMinigame(target.name, variant=target.variant)
                        self.state = GameState.BREACHING
                else:
                    if self.docking.try_dock(self.active_ship):
                        self.sfx.play("dock")
                        self.space_camera.trigger_shake(2.2, 0.12)
                        mx = (self.active_ship.x + self.docking.docked_target.x) * 0.5
                        my = (self.active_ship.y + self.docking.docked_target.y) * 0.5
                        self.space_particles.emit_burst(
                            mx, my, 14, [CYAN, YELLOW, ORANGE], speed_range=(25, 85), additive=True
                        )
            return

        if self.state == GameState.BREACHING and self.breach_minigame is not None:
            if key in (pygame.K_SPACE, pygame.K_e):
                self._trigger_breach_cut()
            elif key == pygame.K_q:
                self.breach_minigame = None
                self.state = GameState.SPACE
            return

        if self.state == GameState.INTERIOR and self.interior_session is not None:
            if key == pygame.K_F1:
                self.hud.show_help = not self.hud.show_help
            elif key == pygame.K_F3:
                self.hud.show_debug = not self.hud.show_debug
            elif key == pygame.K_v:
                zooms = (1.0, 2.0, 0.5)
                nz = zooms[(zooms.index(self.hud.radar_zoom) + 1) % len(zooms)] if self.hud.radar_zoom in zooms else 1.0
                self.hud.radar_zoom = nz
                self._show_toast(f"RADAR ZOOM: {nz:g}x", 1.3)
            elif key == pygame.K_b:
                self.build_mode = not self.build_mode
                self._show_toast("BUILD MODE: ON [1-9/HOLD LMB WELD/RMB GRIND]" if self.build_mode else "BUILD MODE: OFF", 2.0)
            elif self.build_mode and pygame.K_1 <= key <= pygame.K_9:
                self.build_selected_idx = (key - pygame.K_1) % len(BUILDABLE_ORDER)
                bdef = BLOCK_DEFS[BUILDABLE_ORDER[self.build_selected_idx]]
                parts_txt = " ".join(f"{q}{k[:3].upper()}" for k, q in bdef.components)
                self._show_toast(f"BLOCK: {bdef.name.upper()} [{parts_txt}]", 1.5)
            elif key == pygame.K_m:
                muted = self.sfx.toggle_mute()
                self._show_toast("AUDIO: MUTED" if muted else "AUDIO: ON", 1.4)
            elif key == pygame.K_F5:
                save_run(self)
                self._show_toast(f"SECTOR {self.sector} SAVED [F5]", 1.6)
            elif key == pygame.K_F9:
                if load_run(self):
                    self.state = GameState.SPACE
                    self.space_camera.snap(self.active_ship.x, self.active_ship.y, WORLD_WIDTH, WORLD_HEIGHT)
                    self._show_toast(f"LOADED SECTOR {self.sector} [F9]", 1.8)
                else:
                    self._show_toast("NO SAVE FILE FOUND", 1.6)
            elif key == pygame.K_1:
                self.interior_session.boarder.set_weapon("pistol")
            elif key == pygame.K_2:
                self.interior_session.boarder.set_weapon("shotgun")
            elif key == pygame.K_3:
                self.interior_session.boarder.set_weapon("baton")
            elif key == pygame.K_r:
                self.interior_session.boarder.start_reload()
            elif key == pygame.K_f:
                helm_ship = self.interior_session.helm_at_player()
                if helm_ship is not None:
                    if helm_ship is not self.active_ship and helm_ship in self.owned_ships:
                        prev_ship = self.active_ship
                        self.active_ship_idx = self.owned_ships.index(helm_ship)
                        if self.docking.is_docked():
                            self.docking.docked_target = prev_ship
                        self._show_toast(f"PILOTING {self.active_ship.name}", 1.6)
                    self.interior_session = None
                    self.space_zoom = 2.0
                    self.state = GameState.SPACE

    def _fire_emp(self) -> None:
        if self.emp_cooldown > 0.0:
            return
        emp_lvl = self.upgrades.get("emp", 0)
        self.emp_cooldown = max(1.5, 3.5 - 0.5 * emp_lvl)
        emp_dur = 8.0 + 1.5 * emp_lvl
        self.emp_wave_timer = 0.35
        self.emp_wave_origin = (self.active_ship.x, self.active_ship.y)
        self.sfx.play("breach")
        self.space_camera.trigger_shake(2.0, 0.12)
        self.space_particles.emit_burst(
            self.active_ship.x,
            self.active_ship.y,
            20,
            [CYAN, (180, 240, 255)],
            speed_range=(60, 150),
            life_range=(0.2, 0.4),
            additive=True,
        )
        hits = 0
        for e in self.enemy_ships:
            if e.captured:
                continue
            d = math.hypot(e.x - self.active_ship.x, e.y - self.active_ship.y)
            if d <= self.active_ship.radius + e.radius + 140.0:
                e.apply_emp(emp_dur)
                hits += 1
        if hits > 0:
            self._show_toast(f"EMP HIT! {hits} SHIP(S) DISABLED ({emp_dur:.0f}s)", 2.0)

    def _update_logistics(self, dt: float) -> None:
        """Deterministic 10 Hz logistics & chunk-streaming tick (MineEngineer spec)."""
        self.logistics_ticks += 1
        self.chunk_manager.stream_around(self.active_ship.x, self.active_ship.y, radius_chunks=1)

    def _trigger_breach_cut(self) -> None:
        if self.breach_minigame is None:
            return
        target = self.docking.docked_target
        result = self.breach_minigame.attempt_cut()
        if result in ("hit", "complete"):
            self.sfx.play("breach")
            self.space_camera.trigger_shake(2.5, 0.14)
            if target is not None:
                self.space_particles.emit_burst(
                    target.x, target.y, 16, [ORANGE, YELLOW, (255, 255, 255)], speed_range=(35, 115), additive=True
                )
            if result == "complete" and target is not None:
                # Airlock decompression venting burst
                self.space_particles.emit_burst(
                    target.x, target.y, 24, [(230, 245, 255), CYAN], speed_range=(20, 75), life_range=(0.25, 0.55), size=2, additive=True
                )
                perfect = self.breach_minigame.perfect_bonus
                target.mark_breached()
                self.breach_minigame = None
                self.space_camera.trigger_shake(4.0, 0.22)
                self.state = GameState.SPACE
                self._begin_enter_interior(target)
                if perfect and hasattr(target, "interior_soldiers"):
                    for s in target.interior_soldiers:
                        s.shoot_cd = max(s.shoot_cd, 1.8)
                    self._show_toast("SILENT BREACH! CREW CAUGHT OFF-GUARD", 2.0)
        elif result == "miss":
            self.sfx.play("hit")
            self.space_camera.trigger_shake(2.0, 0.1)
            if target is not None:
                self.space_particles.emit_burst(
                    target.x, target.y, 8, [RED, ORANGE], speed_range=(25, 70), additive=True
                )

    def _update(self, dt: float) -> None:
        self.elapsed += dt
        self._logi_acc += dt
        while self._logi_acc + 1e-9 >= LOGISTICS_DT:
            self._logi_acc = max(0.0, self._logi_acc - LOGISTICS_DT)
            self._update_logistics(LOGISTICS_DT)
        if self.emp_cooldown > 0.0:
            self.emp_cooldown = max(0.0, self.emp_cooldown - dt)
        if self.emp_wave_timer > 0.0:
            self.emp_wave_timer = max(0.0, self.emp_wave_timer - dt)
        if self.toast_timer > 0:
            self.toast_timer = max(0.0, self.toast_timer - dt)
            if self.toast_timer == 0:
                self.toast_text = None

        keys = pygame.key.get_pressed()

        if self.state == GameState.SPACE:
            all_ships: list[Ship] = []
            seen_ids: set[int] = set()
            for s in [*self.owned_ships, *self.enemy_ships]:
                if id(s) not in seen_ids:
                    seen_ids.add(id(s))
                    all_ships.append(s)

            if not self.docking.is_docked():
                self.active_ship.handle_player_input(keys, dt)
                self.active_ship.emit_effects(self.space_particles)
            else:
                self.active_ship.thrusting = False
                self.active_ship.reversing = False
                self.active_ship.boosting = False
                self.active_ship.turning = 0.0

            for idx, s in enumerate(self.owned_ships):
                if s is not self.active_ship:
                    is_docked_target = self.docking.is_docked() and self.docking.docked_target is s
                    if not is_docked_target:
                        s.fleet_mode = self.fleet_mode
                        s.update_fleet_ai(dt, self.active_ship, self.enemy_ships, slot_idx=idx)
                    else:
                        s.thrusting = False
                        s.update_physics(dt)
                else:
                    s.update_physics(dt)

            for e in self.enemy_ships:
                if e not in self.owned_ships:
                    e.update_ai(dt, all_ships, player_ship=self.active_ship)

            # Exact OBB hull collision so ships never clip into each other
            docked_pair = (
                {id(self.active_ship), id(self.docking.docked_target)}
                if self.docking.is_docked()
                else set()
            )
            for _ in range(2):
                for i in range(len(all_ships)):
                    for j in range(i + 1, len(all_ships)):
                        a, b = all_ships[i], all_ships[j]
                        if id(a) in docked_pair and id(b) in docked_pair:
                            continue
                        _resolve_ship_collision(a, b)

            self.starfield.update(dt)
            self.space_particles.update(dt)
            for frag in self.debris_grids:
                frag.step_physics(dt, dampeners=False)
            self.mining_beam_target = None

            # Asteroid mining laser (Left Mouse Button) + soft hull collisions
            if not self.entering_interior and not self.docking.is_docked():
                for ast in self.starfield.asteroids:
                    dx_a = self.active_ship.x - ast.x
                    dy_a = self.active_ship.y - ast.y
                    d_a = math.hypot(dx_a, dy_a)
                    min_d = self.active_ship.radius + ast.radius
                    if 0.01 < d_a < min_d:
                        nx, ny = dx_a / d_a, dy_a / d_a
                        self.active_ship.x += nx * (min_d - d_a)
                        self.active_ship.y += ny * (min_d - d_a)
                        spd_a = math.hypot(self.active_ship.vx, self.active_ship.vy)
                        self.active_ship.vx = self.active_ship.vx * 0.55 + nx * 28.0
                        self.active_ship.vy = self.active_ship.vy * 0.55 + ny * 28.0
                        if spd_a > 95.0:
                            self.space_camera.trigger_shake(1.8, 0.10)
                            self.space_particles.emit_burst(ast.x, ast.y, 6, [YELLOW, ORANGE], speed_range=(20, 60))

                if self.build_mode and pygame.mouse.get_pressed()[0] and pygame.mouse.get_focused():
                    gx, gy = self._cursor_ship_cell()
                    blk = self.active_ship.module_grid.cells.get((gx, gy))
                    if blk is not None and (blk.build_progress < 1.0 or blk.hp < blk.definition.max_hp):
                        status, missing = weld_block(blk, self.active_ship.cargo, dt)
                        wx, wy = self.active_ship.grid_cell_to_world(gx, gy)
                        if random.random() < 0.35:
                            self.space_particles.emit(
                                wx, wy,
                                random.uniform(-35, 35), random.uniform(-35, 35),
                                random.choice([YELLOW, ORANGE, CYAN]), life=0.18, size=1, additive=True,
                            )
                        if status == "complete":
                            self.active_ship.sync_interior_from_grid()
                            self._apply_ship_upgrades(self.active_ship)
                            self.sfx.play("capture")
                        elif status == "missing_parts" and missing and random.random() < 0.08:
                            self._show_toast(f"NEED {missing.upper()}!", 1.2)

                if not self.build_mode and pygame.mouse.get_pressed()[0] and pygame.mouse.get_focused():
                    mx, my = pygame.mouse.get_pos()
                    wx, wy = self.space_camera.screen_to_world(mx / self.scale, my / self.scale)
                    target_ast = None
                    best_d = 42.0
                    for ast in self.starfield.asteroids:
                        d_cur = math.hypot(ast.x - wx, ast.y - wy)
                        d_shp = math.hypot(ast.x - self.active_ship.x, ast.y - self.active_ship.y)
                        if d_cur <= ast.radius + best_d and d_shp <= 125.0:
                            best_d = d_cur
                            target_ast = ast
                    if target_ast is not None:
                        self.mining_beam_target = (target_ast.x, target_ast.y)
                        if random.random() < 0.35:
                            self.space_particles.emit(
                                target_ast.x,
                                target_ast.y,
                                random.uniform(-45, 45),
                                random.uniform(-45, 45),
                                random.choice([CYAN, YELLOW, (255, 210, 110)]),
                                life=0.22,
                                size=1,
                                additive=True,
                            )
                        if target_ast.take_damage(42.0 * dt):
                            self.salvage += target_ast.ore_yield
                            self.active_ship.cargo.add("steel_plate", 2)
                            self.active_ship.cargo.add(random.choice(("motor", "glass_pane", "computer")), 1)
                            self._apply_ship_upgrades(self.active_ship)
                            self.sfx.play("capture")
                            self.space_particles.emit_burst(
                                target_ast.x,
                                target_ast.y,
                                14,
                                [YELLOW, ORANGE, CYAN],
                                speed_range=(30, 85),
                                additive=True,
                            )
                            self._show_toast(f"MINED +{target_ast.ore_yield} SLV & PARTS", 1.8)
                            self.starfield.respawn_asteroid(target_ast, self.active_ship.x, self.active_ship.y)
                    elif self.chunk_manager.tile_at_world(wx, wy) != VOID:
                        d_tile = math.hypot(wx - self.active_ship.x, wy - self.active_ship.y)
                        if d_tile <= 125.0:
                            self.mining_beam_target = (wx, wy)
                            slv = self.chunk_manager.mine_tile_at(wx, wy, 42.0 * dt)
                            if slv > 0:
                                self.salvage += slv
                                self.active_ship.cargo.add("steel_plate", 1)
                                self._apply_ship_upgrades(self.active_ship)
                                self.sfx.play("capture")
                                self.space_particles.emit_burst(
                                    wx, wy, 10, [YELLOW, CYAN, ORANGE], speed_range=(25, 75), additive=True
                                )
                                self._show_toast(f"ORE MINED +{slv} SLV +1 PLATE", 1.5)

                # Solar flare periodic event (subtle zero-G ion interference)
                if self.flare_active_timer > 0.0:
                    self.flare_active_timer = max(0.0, self.flare_active_timer - dt)
                    self.active_ship.vx += math.sin(self.elapsed * 2.3) * 14.0 * dt
                    self.active_ship.vy += math.cos(self.elapsed * 1.9) * 14.0 * dt
                elif self.flare_warn_timer > 0.0:
                    self.flare_warn_timer = max(0.0, self.flare_warn_timer - dt)
                    if self.flare_warn_timer == 0.0:
                        self.flare_active_timer = 5.0
                        self.flare_cooldown = 58.0
                else:
                    self.flare_cooldown -= dt
                    if self.flare_cooldown <= 0.0:
                        self.flare_warn_timer = 3.0

            self.docking.update(self.active_ship, all_ships)
            if self.entering_interior:
                self.space_zoom += (2.08 - self.space_zoom) * min(1.0, 8.5 * dt)
                # Smoothly rotate active ship toward horizontal deck alignment (0 deg)
                ang_err = (0.0 - self.active_ship.angle + 180.0) % 360.0 - 180.0
                self.active_ship.angle = (self.active_ship.angle + ang_err * min(1.0, 10.0 * dt)) % 360.0
                cam_tx = (
                    (self.active_ship.x + self.entering_target.x) * 0.5
                    if self.entering_target is not None
                    else self.active_ship.x
                )
                cam_ty = (
                    (self.active_ship.y + self.entering_target.y) * 0.5
                    if self.entering_target is not None
                    else self.active_ship.y
                )
                self.space_camera.follow(cam_tx, cam_ty, dt, WORLD_WIDTH, WORLD_HEIGHT)
                if self.space_zoom >= 1.94:
                    self._enter_interior(self.entering_target)
            else:
                if self.docking.is_docked():
                    target = self.docking.docked_target
                    cam_tx = (self.active_ship.x + target.x) * 0.5
                    cam_ty = (self.active_ship.y + target.y) * 0.5
                    target_zoom = 1.45
                else:
                    cam_tx, cam_ty = self.active_ship.x, self.active_ship.y
                    target_zoom = 1.0
                self.space_zoom += (target_zoom - self.space_zoom) * min(1.0, 6.0 * dt)
                self.space_camera.follow(cam_tx, cam_ty, dt, WORLD_WIDTH, WORLD_HEIGHT)

        elif self.state == GameState.BREACHING:
            if self.breach_minigame is not None:
                self.breach_minigame.update(dt)
            self.space_particles.update(dt)
            self.space_zoom += (1.55 - self.space_zoom) * min(1.0, 6.0 * dt)
            target = self.docking.docked_target
            cam_tx = (self.active_ship.x + target.x) * 0.5 if target else self.active_ship.x
            cam_ty = (self.active_ship.y + target.y) * 0.5 if target else self.active_ship.y
            self.space_camera.follow(cam_tx, cam_ty, dt, WORLD_WIDTH, WORLD_HEIGHT)

        elif self.state == GameState.INTERIOR and self.interior_session is not None:
            mouse_buttons = pygame.mouse.get_pressed()
            aim_world = None
            if pygame.mouse.get_focused():
                mx, my = pygame.mouse.get_pos()
                ix = mx / self.scale
                iy = my / self.scale
                aim_world = self.interior_session.camera.screen_to_world(ix, iy)

            fire_pressed = bool(mouse_buttons[0] or keys[pygame.K_SPACE] or keys[pygame.K_j])
            outcome = self.interior_session.update(dt, keys, aim_world, fire_pressed)
            if outcome == "dead":
                self.interior_session = None
                self.state = GameState.GAME_OVER
            elif outcome == "cleared":
                captured_ship = self.interior_session.target_ship
                captured_ship.mark_captured()
                self._apply_ship_upgrades(captured_ship)
                reward = {"scout": 25, "corvette": 40, "frigate": 60}.get(captured_ship.variant, 35)
                self.salvage += reward
                self.sfx.play("capture")
                self.docking.undock()
                if captured_ship not in self.owned_ships:
                    self.owned_ships.append(captured_ship)
                self.active_ship_idx = self.owned_ships.index(captured_ship)
                self.interior_session = None
                self.space_camera.snap(captured_ship.x, captured_ship.y, WORLD_WIDTH, WORLD_HEIGHT)

                remaining = sum(1 for e in self.enemy_ships if not e.captured)
                if remaining == 0:
                    self.state = GameState.VICTORY
                else:
                    self._show_toast(f"CAPTURED {captured_ship.name}! +{reward} SLV", 3.2)
                    self.state = GameState.SPACE

    def _draw(self) -> None:
        self.canvas.fill(BG_COLOR)

        if self.state == GameState.TITLE:
            self.starfield.draw(self.canvas, self.elapsed * 18.0, self.elapsed * 8.0)
            self.hud.draw_center_screen(
                self.canvas,
                "PIXEL BREACH",
                "BUILD. MINE. BREACH. COMMAND.",
                [
                    "SPACE: [WASD] FLY | [B] BUILD (1-8) | [LMB] MINE ORE | [SPACE] EMP",
                    "BOARD: [E] DOCK/BREACH | [F] WALK & ROOMS | [1-3] WEAPONS | [G] FLEET",
                    "",
                    "PRESS ENTER OR SPACE TO LAUNCH",
                ],
                title_color=CYAN,
            )

        elif self.state in (GameState.SPACE, GameState.BREACHING) or (
            self.state == GameState.PAUSED and self.paused_from == GameState.SPACE
        ):
            self.starfield.draw(self.canvas, self.space_camera.x, self.space_camera.y)
            self.chunk_manager.draw(self.canvas, self.space_camera)
            for asteroid in self.starfield.asteroids:
                asteroid.draw(self.canvas, self.space_camera)

            for e in self.enemy_ships:
                if e not in self.owned_ships:
                    d = math.hypot(e.x - self.active_ship.x, e.y - self.active_ship.y)
                    close = d <= (self.active_ship.radius + e.radius + 140.0)
                    show_e_int = e.breached and close and (self.space_zoom >= 1.25 or self.docking.docked_target is e)
                    e.draw(self.canvas, self.space_camera, is_active=False, show_interior=show_e_int)

            for s in self.owned_ships:
                is_act = s is self.active_ship
                d = math.hypot(s.x - self.active_ship.x, s.y - self.active_ship.y)
                close = is_act or (d <= self.active_ship.radius + s.radius + 140.0)
                show_s_int = close and (self.entering_interior or self.space_zoom >= 1.32)
                s.draw(self.canvas, self.space_camera, is_active=is_act, show_interior=show_s_int)

            self.docking.draw(self.canvas, self.active_ship, self.space_camera, self.elapsed)
            for frag in self.debris_grids:
                frag.draw(self.canvas, self.space_camera)

            if self.build_mode and self.state == GameState.SPACE and pygame.mouse.get_focused():
                gx, gy = self._cursor_ship_cell()
                block_id = BUILDABLE_ORDER[self.build_selected_idx]
                bdef = BLOCK_DEFS[block_id]
                existing = self.active_ship.module_grid.cells.get((gx, gy))
                can_replace = (
                    existing is not None
                    and existing.block_id == "wall"
                    and block_id in ("door", "window")
                )
                valid = (
                    can_replace or self.active_ship.module_grid.is_adjacent_to_existing(gx, gy)
                )
                wx, wy = self.active_ship.grid_cell_to_world(gx, gy)
                gsx, gsy = self.space_camera.world_to_screen(wx, wy)
                ghost = pygame.transform.scale(
                    render_block_sprite(BlockInstance(block_id, gx, gy), is_blueprint=True, blueprint_valid=valid),
                    (8, 8),
                )
                grot = pygame.transform.rotate(ghost, self.active_ship.angle)
                self.canvas.blit(grot, grot.get_rect(center=(int(round(gsx)), int(round(gsy)))))

            if self.mining_beam_target is not None:
                sx1, sy1 = self.space_camera.world_to_screen(self.active_ship.x, self.active_ship.y)
                sx2, sy2 = self.space_camera.world_to_screen(*self.mining_beam_target)
                pygame.draw.line(self.canvas, CYAN, (sx1, sy1), (sx2, sy2), 2)
                pygame.draw.line(self.canvas, YELLOW, (sx1, sy1), (sx2, sy2), 1)
            self.space_particles.draw(self.canvas, self.space_camera)

            if self.emp_wave_timer > 0.0:
                progress = 1.0 - (self.emp_wave_timer / 0.35)
                ox, oy = self.space_camera.world_to_screen(*self.emp_wave_origin)
                rad = int(20 + progress * (self.active_ship.radius + 150.0))
                pygame.draw.circle(self.canvas, CYAN, (ox, oy), rad, 1)

            if self.space_zoom > 1.01:
                zw = max(160, int(INTERNAL_WIDTH / self.space_zoom))
                zh = max(90, int(INTERNAL_HEIGHT / self.space_zoom))
                zx = (INTERNAL_WIDTH - zw) // 2
                zy = (INTERNAL_HEIGHT - zh) // 2
                cropped = self.canvas.subsurface(pygame.Rect(zx, zy, zw, zh)).copy()
                pygame.transform.scale(cropped, (INTERNAL_WIDTH, INTERNAL_HEIGHT), self.canvas)

            if self.state == GameState.BREACHING and self.breach_minigame is not None:
                self.breach_minigame.draw(self.canvas, self.hud.font_sm, self.hud.font_md)
            else:
                self.hud.draw_space_hud(
                    self.canvas,
                    self.active_ship,
                    self.owned_ships,
                    self.enemy_ships,
                    self.docking,
                    self.toast_text,
                    elapsed=self.elapsed,
                    fleet_mode=self.fleet_mode,
                    muted=self.sfx.muted,
                    sector=self.sector,
                    salvage=self.salvage,
                    fps=self.last_fps,
                    zoom=self.space_zoom,
                    solar_flare_warn=self.flare_warn_timer,
                    solar_flare_active=self.flare_active_timer,
                    build_label=(
                        f"{BLOCK_DEFS[BUILDABLE_ORDER[self.build_selected_idx]].name.upper()}"
                        if self.build_mode
                        else None
                    ),
                    build_mode=self.build_mode,
                    cargo_summary=(
                        f"PLT:{self.active_ship.cargo.count('steel_plate')} "
                        f"MOT:{self.active_ship.cargo.count('motor')} "
                        f"CMP:{self.active_ship.cargo.count('computer')} "
                        f"GLS:{self.active_ship.cargo.count('glass_pane')} "
                        f"| {int(self.active_ship.module_grid.total_mass)}kg"
                        if self.build_mode
                        else None
                    ),
                )

        elif self.state == GameState.INTERIOR or (
            self.state == GameState.PAUSED and self.paused_from == GameState.INTERIOR
        ):
            if self.interior_session is not None:
                self.starfield.draw(self.canvas, self.interior_session.camera.x, self.interior_session.camera.y)
                self.interior_session.draw(self.canvas)
                self.hud.draw_space_hud(
                    self.canvas,
                    self.active_ship,
                    self.owned_ships,
                    self.enemy_ships,
                    self.docking,
                    self.toast_text,
                    elapsed=self.elapsed,
                    interior_session=self.interior_session,
                    fleet_mode=self.fleet_mode,
                    muted=self.sfx.muted,
                    sector=self.sector,
                    salvage=self.salvage,
                    fps=self.last_fps,
                    zoom=self.space_zoom,
                )

        if self.state == GameState.PAUSED:
            self.hud.draw_center_screen(
                self.canvas,
                "PAUSED",
                "MISSION ON HOLD",
                ["[ESC] RESUME", "[R] RESTART SECTOR", "[Q] QUIT"],
                title_color=ORANGE,
            )
        elif self.state == GameState.GAME_OVER:
            self.starfield.draw(self.canvas, self.space_camera.x, self.space_camera.y)
            self.chunk_manager.draw(self.canvas, self.space_camera)
            for asteroid in self.starfield.asteroids:
                asteroid.draw(self.canvas, self.space_camera)
            self.hud.draw_center_screen(
                self.canvas,
                "BOARDING FAILED",
                "YOUR BOARDER WAS ELIMINATED",
                [f"SHIPS CAPTURED: {len(self.owned_ships) - 1}", "", "PRESS [R] OR [ENTER] TO RETRY"],
                title_color=RED,
            )
        elif self.state == GameState.VICTORY:
            self.starfield.draw(self.canvas, self.space_camera.x, self.space_camera.y)
            self.chunk_manager.draw(self.canvas, self.space_camera)
            for asteroid in self.starfield.asteroids:
                asteroid.draw(self.canvas, self.space_camera)
            t_lvl = self.upgrades["thrust"]
            a_lvl = self.upgrades["armor"]
            e_lvl = self.upgrades["emp"]
            self.hud.draw_center_screen(
                self.canvas,
                f"SECTOR {self.sector} CLEARED!",
                f"FLEET: {len(self.owned_ships)} SHIPS   |   SALVAGE: {self.salvage}",
                [
                    f"[1] THRUST +8% (30 SLV)  LV.{t_lvl}",
                    f"[2] SUIT HP +15 (30 SLV) LV.{a_lvl}",
                    f"[3] EMP BOOST (30 SLV)   LV.{e_lvl}",
                    f"[N / ENTER] WARP TO SECTOR {self.sector + 1}   [R] NEW RUN",
                ],
                title_color=GREEN,
            )

        # Crisp nearest-neighbor integer upscale
        pygame.transform.scale(self.canvas, self.window_size, self.screen)
        pygame.display.flip()

    def run(self) -> None:
        while self.running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.05)
            self.last_fps = self.clock.get_fps() or 60.0
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    self.running = False
                elif event.type == pygame.KEYDOWN:
                    self._handle_keydown(event.key)
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button in (1, 3):
                    if self.state == GameState.BREACHING and event.button == 1:
                        self._trigger_breach_cut()
                    elif self.state == GameState.SPACE and self.build_mode:
                        self._handle_build_click(event.button)
            if self.state != GameState.PAUSED:
                self._phys_acc = min(self._phys_acc + dt, FIXED_DT * 4.0)
                while self._phys_acc + 1e-9 >= FIXED_DT:
                    self._phys_acc = max(0.0, self._phys_acc - FIXED_DT)
                    self._update(FIXED_DT)
            self._draw()

        pygame.quit()
