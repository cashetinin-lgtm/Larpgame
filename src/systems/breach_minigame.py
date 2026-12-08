"""Interactive plasma-cutter hull breach minigame."""

import random
import pygame
from settings import BREACH_CUTS_REQUIRED, INTERNAL_WIDTH, INTERNAL_HEIGHT, WHITE, CYAN, GREEN, ORANGE, RED, YELLOW


class BreachMinigame:
    def __init__(
        self,
        target_name: str,
        cuts_needed: int | None = None,
        variant: str = "corvette",
    ) -> None:
        self.target_name = target_name
        self.variant = variant
        presets = {
            "scout": (2, 1.05, 0.28),
            "corvette": (BREACH_CUTS_REQUIRED, 1.25, 0.22),
            "frigate": (4, 1.48, 0.17),
        }
        p_cuts, p_speed, p_zone = presets.get(variant, (BREACH_CUTS_REQUIRED, 1.25, 0.22))
        self.cuts_needed = cuts_needed if cuts_needed is not None else p_cuts
        self.cuts_done = 0
        self.misses = 0
        self.cursor = 0.1
        self.direction = 1.0
        self.speed = p_speed
        self.zone_width = p_zone
        self.zone_start = 0.38
        self.miss_timer = 0.0
        self.hit_timer = 0.0
        self._rng = random.Random()
        self._roll_zone()

    @property
    def perfect_bonus(self) -> bool:
        return self.misses == 0

    def _roll_zone(self) -> None:
        self.zone_start = self._rng.uniform(0.12, 0.88 - self.zone_width)

    @property
    def zone_end(self) -> float:
        return self.zone_start + self.zone_width

    @property
    def in_zone(self) -> bool:
        return self.zone_start <= self.cursor <= self.zone_end

    def update(self, dt: float) -> None:
        if self.miss_timer > 0.0:
            self.miss_timer = max(0.0, self.miss_timer - dt)
        if self.hit_timer > 0.0:
            self.hit_timer = max(0.0, self.hit_timer - dt)

        spd = self.speed + self.cuts_done * 0.22
        self.cursor += self.direction * spd * dt
        if self.cursor >= 1.0:
            self.cursor = 1.0
            self.direction = -1.0
        elif self.cursor <= 0.0:
            self.cursor = 0.0
            self.direction = 1.0

    def attempt_cut(self) -> str:
        """Attempt to slice the current hull weld. Returns 'hit', 'miss', or 'complete'."""
        if self.miss_timer > 0.0:
            return "cooldown"
        if self.in_zone:
            self.cuts_done += 1
            self.hit_timer = 0.2
            if self.cuts_done >= self.cuts_needed:
                return "complete"
            self._roll_zone()
            return "hit"
        self.misses += 1
        self.miss_timer = 0.28
        return "miss"

    def draw(self, surface: pygame.Surface, font_sm: pygame.font.Font, font_md: pygame.font.Font) -> None:
        pw, ph = 240, 68
        px = (INTERNAL_WIDTH - pw) // 2
        py = INTERNAL_HEIGHT // 2 - ph // 2 + 34

        # Panel
        pygame.draw.rect(surface, (10, 18, 30), (px, py, pw, ph))
        border_col = RED if self.miss_timer > 0 else (GREEN if self.hit_timer > 0 else CYAN)
        pygame.draw.rect(surface, border_col, (px, py, pw, ph), 1)

        title = font_md.render(f"BREACHING {self.target_name} ({self.variant.upper()})", False, ORANGE)
        surface.blit(title, title.get_rect(center=(INTERNAL_WIDTH // 2, py + 11)))
        stealth_txt = "SILENT CUT" if self.perfect_bonus else f"NOISY ({self.misses} MISS)"
        stealth_col = GREEN if self.perfect_bonus else YELLOW
        st_img = font_sm.render(stealth_txt, False, stealth_col)
        surface.blit(st_img, (px + pw - st_img.get_width() - 6, py + 21))

        # Weld pips (1/3, 2/3, 3/3)
        pip_total_w = self.cuts_needed * 18 - 4
        pip_x0 = INTERNAL_WIDTH // 2 - pip_total_w // 2
        for i in range(self.cuts_needed):
            col = GREEN if i < self.cuts_done else (40, 50, 70)
            pygame.draw.rect(surface, col, (pip_x0 + i * 18, py + 23, 14, 5))
            pygame.draw.rect(surface, WHITE, (pip_x0 + i * 18, py + 23, 14, 5), 1)

        # Cutter bar
        bw, bh = 200, 12
        bx = (INTERNAL_WIDTH - bw) // 2
        by = py + 34
        pygame.draw.rect(surface, (20, 26, 38), (bx, by, bw, bh))

        # Sweet-spot zone
        zx = bx + int(self.zone_start * bw)
        zw = max(4, int(self.zone_width * bw))
        zone_col = YELLOW if self.in_zone else GREEN
        pygame.draw.rect(surface, zone_col, (zx, by + 1, zw, bh - 2))

        # Sweeping cutter needle
        cx = bx + int(self.cursor * (bw - 3))
        pygame.draw.rect(surface, WHITE, (cx, by - 2, 3, bh + 4))
        pygame.draw.rect(surface, border_col, (bx, by, bw, bh), 1)

        hint = font_sm.render("[SPACE / E / CLICK] CUT WELD   [Q] ABORT", False, WHITE)
        surface.blit(hint, hint.get_rect(center=(INTERNAL_WIDTH // 2, py + 57)))
