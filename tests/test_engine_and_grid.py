"""Milestone 1 & 2 tests: 60Hz/10Hz engine, 32x32 chunks, GridEntity torque & BFS Grid-Split."""

import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import pygame
from src.data.blocks import BLOCKS, ORES
from src.world.chunks import ChunkManager
from src.physics.grid_entity import GridEntity, make_block
from src.game import Game


class TestMineEngineerMilestones1And2(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        pygame.init()

    @classmethod
    def tearDownClass(cls) -> None:
        pygame.quit()

    def test_ten_ores_and_block_catalog(self) -> None:
        self.assertEqual(len(ORES), 10)
        self.assertIn("uranium_ore", ORES)
        self.assertIn("alien_crystal", ORES)
        self.assertIn("cockpit", BLOCKS)
        self.assertIn("ion_thruster", BLOCKS)

    def test_grid_mass_com_and_offcenter_thruster_torque(self) -> None:
        grid = GridEntity("TEST", 0.0, 0.0, dampeners=False)
        grid.add_block(make_block("light_armor", 0, 0))
        # Off-center thruster at gy=2 should induce torque around CoM
        grid.add_block(make_block("ion_thruster", 0, 2, rotation=0))
        self.assertEqual(grid.total_mass, 50.0)
        self.assertGreater(grid.moment_of_inertia, 0.0)

        grid.apply_controls(1.0, 0.0, 0.0, 1.0 / 60.0)
        self.assertNotEqual(grid.omega, 0.0)
        self.assertGreater(grid.vx, 0.0)

    def test_bfs_grid_split_on_block_destruction(self) -> None:
        grid = GridEntity("SPLIT", 100.0, 100.0, dampeners=False)
        grid.omega = 20.0
        # Two wings connected by a single bridge block at (1, 0)
        grid.add_block(make_block("light_armor", 0, 0))
        grid.add_block(make_block("light_armor", 1, 0))
        grid.add_block(make_block("light_armor", 2, 0))
        grid.add_block(make_block("light_armor", 3, 0))

        # Destroy bridge block (1, 0) -> leaves {0,0} and {(2,0), (3,0)}
        spawned = grid.damage_block(1, 0, 999)
        self.assertEqual(len(spawned), 1)
        self.assertEqual(len(grid.cells), 2)       # largest stays
        self.assertEqual(len(spawned[0].cells), 1)  # disconnected island spawned

    def test_chunk_manager_and_autotile_mask(self) -> None:
        cm = ChunkManager(seed=123)
        c = cm.get_chunk(1, 0)
        self.assertGreater(len(c.tiles), 0)
        any_tile = next(iter(c.tiles))
        mask = c.tile_mask(*any_tile)
        self.assertGreaterEqual(mask, 0)
        self.assertLessEqual(mask, 15)

    def test_game_fixed_timesteps_and_render(self) -> None:
        g = Game()
        g._step_physics(1.0 / 60.0)
        g._step_logistics(1.0 / 10.0)
        g._draw()
        self.assertGreaterEqual(len(g.grids), 3)

    def test_world_to_grid_round_trip_at_rotation(self) -> None:
        grid = GridEntity("ROT", 250.0, -140.0, angle=47.0)
        grid.add_block(make_block("light_armor", 0, 0))
        grid.add_block(make_block("uranium_reactor", 2, -1))
        for gx, gy in ((0, 0), (2, -1), (1, 0)):
            wx, wy = grid.local_to_world(gx, gy)
            rx, ry = grid.world_to_grid(wx, wy)
            self.assertEqual((rx, ry), (gx, gy))


if __name__ == "__main__":
    unittest.main()
