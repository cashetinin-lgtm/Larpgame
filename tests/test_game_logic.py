"""Smoke and unit tests for core game systems."""

import os
from pathlib import Path
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame

from src.entities.ship import Ship
from src.entities.enemy_ship import EnemyShip
from src.systems.docking import DockingSystem
from src.systems.breach_minigame import BreachMinigame
from src.interior.map import InteriorMap, BREACH, FLOOR, BRIDGE, CRATE, WALL, DOOR, WINDOW
from src.interior.interior_state import InteriorSession, CompositeDeck
from src.entities.player_boarder import PlayerBoarder
from src.entities.enemy_soldier import EnemySoldier
from src.systems.combat import CombatSystem
from src.audio import SoundBank
from src.world.space import Starfield
from src.world.chunks import ChunkManager, Chunk, auto_tile_mask, VOID, IRON_ORE, STONE
from src.world.spawner import spawn_sector_enemies
from src.data.blocks import BlockInstance, render_block_sprite
from src.physics.grid_entity import GridEntity
from src.systems.inventory import ComponentInventory, weld_block, grind_block
from src.systems.save_load import save_run, load_run
from src.game import _resolve_ship_collision


class TestPixelBreach(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_ship_class_stats_and_capture(self) -> None:
        scout = Ship("S1", 100, 100, faction="enemy", variant="scout")
        frigate = Ship("F1", 200, 200, faction="enemy", variant="frigate")
        self.assertGreater(scout.thrust_mult, frigate.thrust_mult)
        self.assertFalse(scout.captured)
        scout.mark_captured()
        self.assertTrue(scout.captured)

    def test_docking_and_undocking(self) -> None:
        player = Ship("P", 500, 500, faction="player")
        enemy = EnemyShip("E1", 520, 500, variant="corvette", seed=1)
        docking = DockingSystem()

        # Unaligned angle should block manual docking
        player.angle = (enemy.angle + 90.0) % 360.0
        docking.update(player, [enemy])
        self.assertIs(docking.candidate_target, enemy)
        self.assertTrue(docking.candidate_bad_angle)
        self.assertFalse(docking.try_dock(player))

        # Aligned angle and matched speed allows docking
        player.angle = enemy.angle
        docking.update(player, [enemy])
        self.assertTrue(docking.candidate_ready)
        self.assertTrue(docking.try_dock(player))
        self.assertTrue(docking.is_docked())
        self.assertTrue(enemy.docked_freeze)

        docking.undock()
        self.assertFalse(docking.is_docked())
        self.assertFalse(enemy.docked_freeze)

    def test_interior_map_variants_have_breach_and_spawns(self) -> None:
        for variant in ("scout", "corvette", "frigate"):
            imap = InteriorMap(variant=variant, seed=42)
            bc, br = imap.breach_tile
            self.assertEqual(imap.tile_at(bc, br), BREACH)
            self.assertEqual(imap.tile_at(bc, br - 1), FLOOR)
            self.assertGreater(len(imap.enemy_spawns), 0)

    def test_interior_session_clears_when_enemies_defeated(self) -> None:
        enemy = EnemyShip("E2", 600, 600, variant="scout", seed=7)
        session = InteriorSession(enemy)
        self.assertGreater(session.remaining_enemies(), 0)
        for s in session.soldiers:
            s.take_damage(999)
        self.assertEqual(session.remaining_enemies(), 0)

    def test_real_size_ship_sprite_matches_interior(self) -> None:
        ship = Ship("F1", 400, 400, faction="enemy", variant="frigate")
        self.assertGreaterEqual(ship.base_sprite.get_width(), ship.interior_map.cols * 8)
        self.assertEqual(ship.base_sprite.get_height(), ship.interior_map.rows * 8)
        ship.mark_breached()
        self.assertTrue(ship.breached)

    def test_breach_minigame_cuts_and_completes(self) -> None:
        mg = BreachMinigame("RAIDER-1", cuts_needed=2)
        mg.cursor = (mg.zone_start + mg.zone_end) / 2
        self.assertEqual(mg.attempt_cut(), "hit")
        mg.cursor = (mg.zone_start + mg.zone_end) / 2
        self.assertEqual(mg.attempt_cut(), "complete")

    def test_own_ship_walk_and_bridge_deck(self) -> None:
        player = Ship("P", 500, 500, faction="player")
        enemy = EnemyShip("E3", 600, 500, variant="corvette", seed=3)

        # Stand up inside own ship
        own_walk = InteriorSession(target_ship=None, player_ship=player)
        self.assertTrue(own_walk.can_sit_at_helm())
        self.assertEqual(own_walk.remaining_enemies(), 0)

        # Bridged deck connects own ship and enemy ship
        bridged = InteriorSession(target_ship=enemy, player_ship=player)
        self.assertIsInstance(bridged.deck, CompositeDeck)
        self.assertEqual(len(bridged.deck.bridge_tiles), 2)
        for bc, br in bridged.deck.bridge_tiles:
            self.assertEqual(bridged.deck.tile_at(bc, br), BRIDGE)

        # Friendly bridge between two owned ships lets you pilot either ship
        enemy.mark_captured()
        friendly_bridge = InteriorSession(target_ship=enemy, player_ship=player)
        self.assertTrue(friendly_bridge.is_friendly_bridge)
        self.assertEqual(friendly_bridge.remaining_enemies(), 0)
        ex, ey = friendly_bridge.deck.enemy_helm_console_px
        friendly_bridge.boarder.x, friendly_bridge.boarder.y = ex, ey
        self.assertIs(friendly_bridge.helm_at_player(), enemy)

    def test_obb_ship_collision_prevents_overlap(self) -> None:
        a = Ship("A", 500, 500, angle=30.0, faction="player")
        b = Ship("B", 510, 505, angle=15.0, faction="enemy", variant="frigate")
        a.vx = 100.0
        b.vx = -50.0
        collided = _resolve_ship_collision(a, b)
        self.assertTrue(collided)
        # After resolution, a second check should report no remaining overlap
        self.assertFalse(_resolve_ship_collision(a, b))

    def test_enemy_emp_disable_and_recovery(self) -> None:
        enemy = EnemyShip("E_EMP", 500, 500, variant="corvette", seed=5)
        self.assertEqual(enemy.ai_state, "PATROL")
        self.assertEqual(enemy.power, 100.0)

        enemy.apply_emp(8.0)
        self.assertEqual(enemy.ai_state, "DISABLED")
        self.assertEqual(enemy.power, 0.0)
        self.assertEqual(enemy.emp_timer, 8.0)

        enemy.update_ai(4.0, [enemy])
        self.assertEqual(enemy.ai_state, "DISABLED")
        self.assertAlmostEqual(enemy.emp_timer, 4.0, places=2)

        enemy.update_ai(4.5, [enemy])
        self.assertEqual(enemy.ai_state, "PATROL")
        self.assertEqual(enemy.power, 100.0)

    def test_procedural_rooms_20_seeds_bfs_connectivity(self) -> None:
        for variant in ("scout", "corvette", "frigate"):
            for seed in range(20):
                imap = InteriorMap(variant=variant, seed=seed * 31 + 7)
                self.assertTrue(imap.verify_connectivity(), f"Failed connectivity: {variant} seed={seed}")

    def test_line_of_sight_and_destructible_crate(self) -> None:
        imap = InteriorMap(variant="corvette", seed=1)
        # Force a clear corridor with a crate in between
        imap.grid[4][5] = FLOOR
        imap.grid[4][6] = CRATE
        imap.crate_hp[(6, 4)] = 50
        imap.grid[4][7] = FLOOR
        self.assertFalse(imap.has_line_of_sight(5 * 16 + 8, 4 * 16 + 8, 7 * 16 + 8, 4 * 16 + 8))
        self.assertFalse(imap.damage_crate(6, 4, 25))
        self.assertTrue(imap.damage_crate(6, 4, 25))
        self.assertEqual(imap.tile_at(6, 4), FLOOR)
        self.assertTrue(imap.has_line_of_sight(5 * 16 + 8, 4 * 16 + 8, 7 * 16 + 8, 4 * 16 + 8))

    def test_boarder_weapons_and_stealth_takedown(self) -> None:
        imap = InteriorMap(variant="corvette", seed=3)
        for r in range(3, 6):
            for c in range(3, 8):
                imap.grid[r][c] = FLOOR
        boarder = PlayerBoarder(4 * 16 + 8, 4 * 16 + 8)
        combat = CombatSystem()

        # Shotgun consumes 1 shell and spawns multiple pellets
        boarder.set_weapon("shotgun")
        before_shells = boarder.shotgun_ammo
        keys = pygame.key.get_pressed()
        boarder.update(0.016, keys, imap, (7 * 16 + 8, 4 * 16 + 8), True, combat)
        self.assertEqual(boarder.shotgun_ammo, before_shells - 1)
        self.assertGreaterEqual(len(combat.bullets), 3)

        # Reload refills shotgun shells
        boarder.start_reload()
        boarder.update(1.5, keys, imap, None, False, combat)
        self.assertEqual(boarder.shotgun_ammo, boarder.shotgun_max)

        # Baton behind enemy deals stealth instant takedown
        enemy = EnemySoldier(5 * 16 + 8, 4 * 16 + 8, seed=1, role="rifleman")
        enemy.aim_angle = 0.0  # facing right; boarder is to the left (behind)
        boarder.set_weapon("baton")
        boarder.shoot_cd = 0.0
        boarder.update(0.016, keys, imap, (enemy.x, enemy.y), True, combat, soldiers=[enemy])
        self.assertFalse(enemy.alive)

    def test_enemy_roles_shield_and_medic(self) -> None:
        shield = EnemySoldier(100, 100, seed=1, role="shield")
        shield.aim_angle = 0.0  # facing right
        start_hp = shield.hp
        # Bullet flying left (pi) hits the front of a right-facing shield
        import math
        shield.take_damage(20, from_angle=math.pi)
        frontal_dmg = start_hp - shield.hp
        shield.hp = start_hp
        # Bullet flying right (0) hits from behind
        shield.take_damage(20, from_angle=0.0)
        back_dmg = start_hp - shield.hp
        self.assertLess(frontal_dmg, back_dmg)

        imap = InteriorMap(variant="frigate", seed=2)
        for r in range(2, 7):
            for c in range(2, 8):
                imap.grid[r][c] = FLOOR
        medic = EnemySoldier(4 * 16 + 8, 4 * 16 + 8, seed=2, role="medic")
        ally = EnemySoldier(4 * 16 + 24, 4 * 16 + 8, seed=3, role="rifleman")
        ally.hp = max(1, ally.max_hp - 30)
        boarder = PlayerBoarder(20 * 16, 20 * 16)
        combat = CombatSystem()
        medic.heal_cd = 0.0
        medic.update(0.1, imap, boarder, combat, squad=[medic, ally])
        self.assertGreater(ally.hp, ally.max_hp - 30)

    def test_fleet_ai_follow_attack_and_audio_mute(self) -> None:
        sfx = SoundBank(enabled=False)
        self.assertFalse(sfx.muted)
        self.assertTrue(sfx.toggle_mute())
        self.assertFalse(sfx.toggle_mute())

        lead = Ship("LEAD", 500, 500, angle=0.0, faction="player", variant="corvette")
        escort = Ship("ESCORT", 200, 500, angle=0.0, faction="player", variant="scout")
        enemy = EnemyShip("PIRATE", 800, 500, variant="scout", seed=5)

        escort.fleet_mode = "FOLLOW"
        start_dist_lead = abs(lead.x - escort.x)
        for _ in range(30):
            escort.update_fleet_ai(1 / 60.0, lead, [enemy], slot_idx=1)
        self.assertLess(abs(lead.x - escort.x), start_dist_lead)

        escort.fleet_mode = "ATTACK"
        start_dist_enemy = abs(enemy.x - escort.x)
        for _ in range(30):
            escort.update_fleet_ai(1 / 60.0, lead, [enemy], slot_idx=1)
        self.assertLess(abs(enemy.x - escort.x), start_dist_enemy)

    def test_multi_sector_spawner_and_save_load_roundtrip(self) -> None:
        s1 = spawn_sector_enemies(1100, 900, sector=1)
        s2 = spawn_sector_enemies(1100, 900, sector=2)
        self.assertGreater(len(s2), len(s1))
        self.assertTrue(s2[0].name.startswith("S2-"))

        class DummyGame:
            def __init__(self) -> None:
                self.sector = 2
                self.salvage = 95
                self.upgrades = {"thrust": 2, "armor": 1, "emp": 1}
                self.fleet_mode = "FOLLOW"
                self.elapsed = 123.4
                self.active_ship_idx = 0
                lead = Ship("VANGUARD-0", 400, 400, angle=45.0, faction="player", variant="corvette")
                lead.fleet_mode = "FOLLOW"
                self.owned_ships = [lead]
                self.enemy_ships = [EnemyShip("S2-RAIDER-1", 800, 600, variant="frigate", seed=99)]
                self.enemy_ships[0].apply_emp(5.0)
                self.docking = DockingSystem()
                from src.systems.particles import SpaceParticleSystem
                self.space_particles = SpaceParticleSystem()
                self.interior_session = None
                self.breach_minigame = None
                self.entering_interior = False
                self.entering_target = None

            def _apply_ship_upgrades(self, ship: Ship) -> None:
                t_lvl = self.upgrades.get("thrust", 0)
                ship.thrust_mult = ship.base_thrust_mult * (1.0 + 0.08 * t_lvl)
                ship.speed_mult = ship.base_speed_mult * (1.0 + 0.05 * t_lvl)

        g1 = DummyGame()
        g2 = DummyGame()
        g2.sector = 1
        g2.salvage = 0
        g2.upgrades = {"thrust": 0, "armor": 0, "emp": 0}
        g2.fleet_mode = "GUARD"
        g2.owned_ships = [Ship("RESET", 100, 100)]
        g2.enemy_ships = []

        with tempfile.TemporaryDirectory() as tmp:
            save_path = Path(tmp) / "test_save.json"
            save_run(g1, path=save_path)
            self.assertTrue(load_run(g2, path=save_path))
            self.assertEqual(g2.sector, 2)
            self.assertEqual(g2.salvage, 95)
            self.assertEqual(g2.upgrades["thrust"], 2)
            self.assertEqual(g2.fleet_mode, "FOLLOW")
            self.assertEqual(g2.owned_ships[0].name, "VANGUARD-0")
            self.assertGreater(g2.owned_ships[0].thrust_mult, g2.owned_ships[0].base_thrust_mult)
            self.assertEqual(g2.enemy_ships[0].ai_state, "DISABLED")

    def test_class_breach_minigame_and_asteroid_mining(self) -> None:
        scout_b = BreachMinigame("SCOUT-1", variant="scout")
        frigate_b = BreachMinigame("FRIG-1", variant="frigate")
        self.assertLess(scout_b.cuts_needed, frigate_b.cuts_needed)
        self.assertGreater(scout_b.zone_width, frigate_b.zone_width)
        self.assertTrue(scout_b.perfect_bonus)
        scout_b.cursor = 0.0
        scout_b.zone_start = 0.5
        self.assertEqual(scout_b.attempt_cut(), "miss")
        self.assertFalse(scout_b.perfect_bonus)

        sf = Starfield(seed=11)
        ast = sf.asteroids[0]
        self.assertFalse(ast.take_damage(1.0))
        self.assertTrue(ast.take_damage(ast.max_hp))
        sf.respawn_asteroid(ast, 1000.0, 1000.0)
        self.assertEqual(ast.hp, ast.max_hp)

    def test_streaming_chunks_autotile_and_mining(self) -> None:
        cm = ChunkManager(seed=1337)
        active = cm.stream_around(1800.0, 1200.0, radius_chunks=1)
        self.assertGreaterEqual(active, 4)

        chunk = cm.get_chunk(0, 0)
        chunk.grid[5][5] = IRON_ORE
        chunk.grid[4][5] = STONE  # North = 1
        chunk.grid[5][6] = STONE  # East = 2
        chunk.grid[6][5] = VOID
        chunk.grid[5][4] = VOID
        self.assertEqual(auto_tile_mask(chunk.grid, 5, 5), 3)
        surf = chunk.render()
        self.assertEqual(surf.get_size(), (512, 512))

        yielded = cm.mine_tile_at(5 * 16 + 8, 5 * 16 + 8, 999.0)
        self.assertGreater(yielded, 0)
        self.assertEqual(cm.tile_at_world(5 * 16 + 8, 5 * 16 + 8), VOID)

    def test_grid_entity_torque_and_bfs_split(self) -> None:
        # 4 visual block states
        for prog, hp, expected in (
            (0.0, 100, "blueprint"),
            (0.5, 100, "frame"),
            (1.0, 100, "complete"),
            (1.0, 40, "damaged"),
        ):
            blk = BlockInstance("hull", 0, 0, hp=hp, build_progress=prog)
            self.assertEqual(blk.visual_state, expected)
            self.assertEqual(render_block_sprite(blk).get_size(), (16, 16))

        # Off-center thruster generates non-zero angular torque tau = r x F
        grid = GridEntity(500.0, 500.0, vx=20.0, vy=0.0, angle=0.0, omega=1.5)
        grid.add_block(0, 0, "cockpit")
        grid.add_block(1, 0, "hull")       # bridge cell
        grid.add_block(2, 0, "hull")       # wing root
        grid.add_block(2, 1, "thruster")   # off-axis wing thruster
        grid.step_physics(0.1, thrust_cmd=1.0, rot_cmd=0.0, dampeners=False)
        self.assertNotEqual(grid.omega, 0.0)

        # Destroy bridge (1, 0) -> triggers BFS grid-split into spinning wing fragment
        destroyed, frags = grid.damage_cell(1, 0, 999)
        self.assertTrue(destroyed)
        self.assertEqual(len(frags), 1)
        self.assertEqual(len(grid.cells), 1)
        self.assertIn((0, 0), grid.cells)
        self.assertEqual(len(frags[0].cells), 2)
        # Tangential velocity v_new = v + omega x r differs from zero-omega drift
        self.assertNotAlmostEqual(frags[0].vy, grid.vy, places=2)

        # Adding thruster module outside Ship's core hull increases thrust multiplier cleanly
        ship = Ship("BUILDER", 400, 400, variant="corvette")
        base_thrust = ship.base_thrust_mult
        ship.module_grid.add_block(-9, 0, "thruster")
        extra_t, _ = ship.get_module_bonuses()
        self.assertGreater(extra_t, 0.0)
        self.assertGreater(base_thrust * (1.0 + extra_t), base_thrust)

    def test_unified_grid_built_room_is_walkable(self) -> None:
        ship = Ship("BUILDER-ROOM", 500, 500, variant="scout")
        # Find a bottom outer hull wall adjacent to an interior floor cell
        door_pos = None
        for (gx, gy), blk in ship.module_grid.cells.items():
            if blk.block_id == "wall":
                above = ship.module_grid.cells.get((gx, gy - 1))
                below = ship.module_grid.cells.get((gx, gy + 1))
                if above is not None and above.block_id == "floor" and below is None:
                    door_pos = (gx, gy)
                    break
        self.assertIsNotNone(door_pos)
        dx, dy = door_pos

        # Convert outer wall into a doorway and attach an enclosed 1x2 walkable room with a window
        ship.module_grid.add_block(dx, dy, "door")
        ship.module_grid.add_block(dx, dy + 1, "floor")
        ship.module_grid.add_block(dx - 1, dy + 1, "wall")
        ship.module_grid.add_block(dx + 1, dy + 1, "wall")
        ship.module_grid.add_block(dx, dy + 2, "window")
        ship.sync_interior_from_grid()

        # Verify InteriorMap reflects unified GridEntity tiles (DOOR walkable, WINDOW/WALL solid)
        session = InteriorSession(target_ship=None, player_ship=ship)
        min_gx = min(gx for gx, _ in ship.module_grid.cells)
        min_gy = min(gy for _, gy in ship.module_grid.cells)
        door_col, door_row = dx - min_gx, dy - min_gy
        room_col, room_row = dx - min_gx, dy + 1 - min_gy
        win_col, win_row = dx - min_gx, dy + 2 - min_gy

        self.assertEqual(session.deck.tile_at(door_col, door_row), DOOR)
        self.assertEqual(session.deck.tile_at(room_col, room_row), FLOOR)
        self.assertEqual(session.deck.tile_at(win_col, win_row), WINDOW)

        # Place PlayerBoarder in front of the built door and confirm walking onto room floor works, window blocks
        door_rect = pygame.Rect(door_col * 16 + 3, door_row * 16 + 3, 10, 10)
        room_rect = pygame.Rect(room_col * 16 + 3, room_row * 16 + 3, 10, 10)
        win_rect = pygame.Rect(win_col * 16 + 3, win_row * 16 + 3, 10, 10)
        self.assertFalse(session.deck.collides_rect(door_rect))
        self.assertFalse(session.deck.collides_rect(room_rect))
        self.assertTrue(session.deck.collides_rect(win_rect))

    def test_components_welding_grinding_and_cargo_mass(self) -> None:
        # 1. Thruster cannot be completed without required parts
        empty_inv = ComponentInventory({"steel_plate": 1})
        frame = BlockInstance("thruster", 2, 0, hp=65, build_progress=0.05)
        status, missing = weld_block(frame, empty_inv, 2.5)
        self.assertEqual(status, "missing_parts")
        self.assertIsNotNone(missing)
        self.assertLess(frame.build_progress, 1.0)

        # 2. Full parts allow welding to 100%, consuming parts; grinding returns them
        full_inv = ComponentInventory({"steel_plate": 3, "motor": 2, "computer": 1})
        frame2 = BlockInstance("thruster", 2, 0, hp=65, build_progress=0.05)
        for _ in range(4):
            st, _ = weld_block(frame2, full_inv, 0.5)
        self.assertEqual(st, "complete")
        self.assertEqual(frame2.build_progress, 1.0)
        self.assertEqual(full_inv.count("steel_plate"), 0)
        self.assertEqual(full_inv.count("motor"), 0)
        self.assertEqual(full_inv.count("computer"), 0)

        returned = grind_block(frame2, full_inv)
        self.assertEqual(returned["steel_plate"], 3)
        self.assertEqual(full_inv.count("steel_plate"), 3)
        self.assertEqual(full_inv.count("motor"), 2)
        self.assertEqual(full_inv.count("computer"), 1)

        # 3. Heavy cargo measurably lowers linear acceleration in GridEntity and Ship
        g_light = GridEntity(500.0, 500.0)
        g_light.add_block(0, 0, "cockpit")
        g_light.add_block(-1, 0, "thruster")
        g_light.set_cargo_mass(0.0)
        g_light.step_physics(0.5, thrust_cmd=1.0, rot_cmd=0.0, dampeners=False)

        g_heavy = GridEntity(500.0, 500.0)
        g_heavy.add_block(0, 0, "cockpit")
        g_heavy.add_block(-1, 0, "thruster")
        g_heavy.set_cargo_mass(400.0)
        g_heavy.step_physics(0.5, thrust_cmd=1.0, rot_cmd=0.0, dampeners=False)

        self.assertGreater(g_heavy.total_mass, g_light.total_mass)
        self.assertLess(g_heavy.vx, g_light.vx)

        ship = Ship("CARGO-TEST", 300, 300, variant="corvette")
        ship.refresh_mass_and_bonuses()
        light_thrust = ship.thrust_mult
        ship.cargo.add("reactor_comp", 100)
        ship.refresh_mass_and_bonuses()
        self.assertLess(ship.thrust_mult, light_thrust)


if __name__ == "__main__":
    unittest.main()
