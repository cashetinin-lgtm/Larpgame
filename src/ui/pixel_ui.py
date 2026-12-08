"""Sharp 0px-corner Pixel-UI (Section 2.3 Z-9 & Section 8) for MineEngineer."""

import math
import pygame
from settings import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    UI_BG,
    UI_BORDER_INNER,
    UI_BORDER_OUTER,
    WHITE,
    STEEL_LIGHT,
    POWER_BLUE,
    O2_CYAN,
    URANIUM_GREEN,
    WARN_ORANGE,
    ALARM_RED,
)
from src.data.blocks import BLOCKS


HOTBAR_BLOCKS = [
    "light_armor",
    "heavy_armor",
    "ion_thruster",
    "hydrogen_thruster",
    "gyroscope",
    "uranium_reactor",
    "battery",
    "conveyor",
    "dock_connector",
    "autocannon",
]


class PixelUI:
    def __init__(self) -> None:
        self.font_xs = pygame.font.Font(None, 13)
        self.font_sm = pygame.font.Font(None, 15)
        self.font_md = pygame.font.Font(None, 19)
        self.show_encyclopedia = False
        self.show_orion = True
        self.selected_slot = 0

    def _box(self, surface: pygame.Surface, rect: pygame.Rect) -> None:
        """Sharp 0px-corner panel: 1px outer #141013, 1px inner #5C6573, fill #23272E."""
        pygame.draw.rect(surface, UI_BG, rect)
        pygame.draw.rect(surface, UI_BORDER_OUTER, rect, 1)
        inner = rect.inflate(-2, -2)
        if inner.w > 2 and inner.h > 2:
            pygame.draw.rect(surface, UI_BORDER_INNER, inner, 1)

    def _text(
        self,
        surface: pygame.Surface,
        text: str,
        pos: tuple[int, int],
        color: tuple[int, int, int] = WHITE,
        center: bool = False,
        font: pygame.font.Font | None = None,
    ) -> None:
        f = font or self.font_xs
        img = f.render(text, False, color)
        rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
        surface.blit(img, rect)

    def draw(
        self,
        surface: pygame.Surface,
        player_grid,
        all_grids: list,
        build_mode: bool,
        suit: dict[str, float],
        fps: float,
    ) -> None:
        # 1. Top-Left: ORION's Collapsible Tutorial Checklist
        if self.show_orion:
            self._box(surface, pygame.Rect(6, 6, 168, 60))
            self._text(surface, "ORION // ENGINEERING", (12, 10), O2_CYAN)
            self._text(surface, "[W/S] Thrust  [Q/E] Rotate", (12, 22), WHITE)
            self._text(surface, "[Z] Dampeners  [SPC] Fire", (12, 33), WHITE)
            self._text(surface, "[B] Build Mode  [H/F1] Guide", (12, 44), WARN_ORANGE)
        else:
            self._box(surface, pygame.Rect(6, 6, 86, 16))
            self._text(surface, "[O] ORION", (12, 9), O2_CYAN)

        # 2. Top-Right: Telemetry + 128x128 Pixel Minimap
        mm_size = 92  # compact 92x92 minimap + telemetry header fits 640x360 cleanly
        tel_w = 136
        rx = INTERNAL_WIDTH - tel_w - 6
        self._box(surface, pygame.Rect(rx, 6, tel_w, 52))
        spd = int(round(math.hypot(player_grid.vx, player_grid.vy)))
        self._text(surface, f"SPD: {spd:3d} px/s", (rx + 6, 11), O2_CYAN)
        self._text(surface, f"MASS:{int(player_grid.total_mass):5d} kg", (rx + 6, 22), WHITE)
        self._text(
            surface,
            f"DAMP: {'ON' if player_grid.dampeners else 'OFF'}",
            (rx + 6, 33),
            URANIUM_GREEN if player_grid.dampeners else WARN_ORANGE,
        )
        self._text(surface, f"FPS:{int(fps):2d}  GRIDS:{len(all_grids)}", (rx + 6, 44), STEEL_LIGHT)

        mx = INTERNAL_WIDTH - mm_size - 6
        my = 62
        self._box(surface, pygame.Rect(mx, my, mm_size, mm_size))
        mcx, mcy = mx + mm_size // 2, my + mm_size // 2
        pygame.draw.line(surface, (45, 52, 66), (mx + 4, mcy), (mx + mm_size - 4, mcy), 1)
        pygame.draw.line(surface, (45, 52, 66), (mcx, my + 4), (mcx, my + mm_size - 4), 1)
        scale = 1800.0
        for g in all_grids:
            dx = max(-0.9, min(0.9, (g.x - player_grid.x) / scale))
            dy = max(-0.9, min(0.9, (g.y - player_grid.y) / scale))
            bx = int(mcx + dx * (mm_size // 2 - 4))
            by = int(mcy + dy * (mm_size // 2 - 4))
            col = O2_CYAN if g is player_grid else (STEEL_LIGHT if "DEBRIS" in g.name else ALARM_RED)
            pygame.draw.rect(surface, col, (bx - 1, by - 1, 3, 3))

        # 3. Bottom-Left: Suit Bars (HP, O2, Power, Jetpack Fuel)
        self._box(surface, pygame.Rect(6, INTERNAL_HEIGHT - 54, 112, 48))
        bars = [
            ("HP", suit["hp"], URANIUM_GREEN if suit["hp"] > 40 else ALARM_RED),
            ("O2", suit["o2"], O2_CYAN),
            ("PW", suit["power"], POWER_BLUE),
            ("FL", suit["fuel"], WARN_ORANGE),
        ]
        for idx, (lbl, val, col) in enumerate(bars):
            by = INTERNAL_HEIGHT - 49 + idx * 10
            self._text(surface, lbl, (11, by), WHITE)
            pygame.draw.rect(surface, UI_BORDER_OUTER, (28, by + 1, 82, 6))
            pygame.draw.rect(surface, col, (29, by + 2, int(80 * max(0.0, min(1.0, val / 100.0))), 4))

        # 4. Bottom-Center: 10-Slot Hotbar (1-0) + Build Mode indicator
        slot_w = 24
        gap = 2
        total_w = 10 * slot_w + 9 * gap
        hx = (INTERNAL_WIDTH - total_w) // 2
        hy = INTERNAL_HEIGHT - 30
        for i in range(10):
            sx = hx + i * (slot_w + gap)
            rect = pygame.Rect(sx, hy, slot_w, 24)
            self._box(surface, rect)
            if i == self.selected_slot:
                pygame.draw.rect(surface, O2_CYAN if build_mode else WARN_ORANGE, rect, 1)
            b_id = HOTBAR_BLOCKS[i]
            b_def = BLOCKS[b_id]
            pygame.draw.rect(surface, b_def.color, (sx + 6, hy + 6, 12, 12))
            pygame.draw.rect(surface, b_def.accent, (sx + 9, hy + 9, 6, 6))
            key_lbl = "0" if i == 9 else str(i + 1)
            self._text(surface, key_lbl, (sx + 3, hy + 2), STEEL_LIGHT)

        mode_txt = f"BUILD: {BLOCKS[HOTBAR_BLOCKS[self.selected_slot]].name.upper()} [RMB PLACE]" if build_mode else "FLIGHT MODE [B BUILD]"
        self._box(surface, pygame.Rect(hx, hy - 15, total_w, 13))
        self._text(surface, mode_txt, (INTERNAL_WIDTH // 2, hy - 9), O2_CYAN if build_mode else WHITE, center=True)

        # 5. Encyclopedia Overlay (H / F1)
        if self.show_encyclopedia:
            ew, eh = 380, 220
            ex = (INTERNAL_WIDTH - ew) // 2
            ey = (INTERNAL_HEIGHT - eh) // 2
            self._box(surface, pygame.Rect(ex, ey, ew, eh))
            self._text(surface, "MINEENGINEER // BLOCK ENCYCLOPEDIA", (INTERNAL_WIDTH // 2, ey + 14), O2_CYAN, center=True, font=self.font_md)
            for idx, (bid, bdef) in enumerate(BLOCKS.items()):
                ry = ey + 32 + idx * 15
                pygame.draw.rect(surface, bdef.color, (ex + 12, ry, 10, 10))
                pygame.draw.rect(surface, bdef.accent, (ex + 14, ry + 2, 6, 6))
                self._text(surface, f"{bdef.name:<18} | {int(bdef.mass)}kg | HP:{bdef.hp} | {bdef.power_w:+.0f}W", (ex + 28, ry + 1), WHITE)
