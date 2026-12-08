"""2D pixel-snapped camera with optional screen shake."""

import random
import pygame
from settings import INTERNAL_WIDTH, INTERNAL_HEIGHT


class Camera:
    def __init__(self, width: int = INTERNAL_WIDTH, height: int = INTERNAL_HEIGHT) -> None:
        self.width = width
        self.height = height
        self.x = 0.0
        self.y = 0.0
        self.shake_timer = 0.0
        self.shake_strength = 0.0
        self._shake_offset = (0, 0)

    def trigger_shake(self, strength: float = 3.0, duration: float = 0.15) -> None:
        self.shake_strength = max(self.shake_strength, strength)
        self.shake_timer = max(self.shake_timer, duration)

    def follow(
        self,
        target_x: float,
        target_y: float,
        dt: float,
        world_width: int | None = None,
        world_height: int | None = None,
        smooth: float = 10.0,
    ) -> None:
        desired_x = target_x - self.width / 2
        desired_y = target_y - self.height / 2

        if world_width is not None:
            desired_x = max(0.0, min(desired_x, max(0.0, world_width - self.width)))
        if world_height is not None:
            desired_y = max(0.0, min(desired_y, max(0.0, world_height - self.height)))

        alpha = min(1.0, smooth * dt)
        self.x += (desired_x - self.x) * alpha
        self.y += (desired_y - self.y) * alpha

        if self.shake_timer > 0.0:
            self.shake_timer = max(0.0, self.shake_timer - dt)
            s = int(round(self.shake_strength))
            self._shake_offset = (random.randint(-s, s), random.randint(-s, s))
            if self.shake_timer == 0.0:
                self.shake_strength = 0.0
                self._shake_offset = (0, 0)
        else:
            self._shake_offset = (0, 0)

    def snap(
        self,
        target_x: float,
        target_y: float,
        world_width: int | None = None,
        world_height: int | None = None,
    ) -> None:
        self.x = target_x - self.width / 2
        self.y = target_y - self.height / 2
        if world_width is not None:
            self.x = max(0.0, min(self.x, max(0.0, world_width - self.width)))
        if world_height is not None:
            self.y = max(0.0, min(self.y, max(0.0, world_height - self.height)))

    def world_to_screen(self, wx: float, wy: float) -> tuple[int, int]:
        sx = int(round(wx - self.x)) + self._shake_offset[0]
        sy = int(round(wy - self.y)) + self._shake_offset[1]
        return sx, sy

    def screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        return sx + self.x, sy + self.y
