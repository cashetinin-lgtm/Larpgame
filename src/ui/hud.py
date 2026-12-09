"""MineEngineer-inspired crisp cyan sci-fi HUD, bottom hotbar, circular radar, and overlays."""

import math
import pygame
from settings import (
    INTERNAL_WIDTH,
    INTERNAL_HEIGHT,
    WORLD_WIDTH,
    WORLD_HEIGHT,
    WHITE,
    GRAY,
    CYAN,
    GREEN,
    RED,
    YELLOW,
    ORANGE,
)

PANEL_BG = (8, 18, 30, 215)
PANEL_DARK = (6, 12, 22, 230)
BORDER_CYAN = (60, 195, 230)
BORDER_DIM = (32, 95, 125)


class HUD:
    def __init__(self) -> None:
        self.font_xs = pygame.font.Font(None, 13)
        self.font_sm = pygame.font.Font(None, 15)
        self.font_md = pygame.font.Font(None, 20)
        self.font_lg = pygame.font.Font(None, 32)
        self.show_help = False
        self.show_debug = False
        self.radar_zoom = 1.0

    def _draw_text(
        self,
        surface: pygame.Surface,
        text: str,
        pos: tuple[int, int],
        color: tuple[int, int, int] = WHITE,
        center: bool = False,
        font: pygame.font.Font | None = None,
    ) -> None:
        f = font or self.font_sm
        img = f.render(text, False, color)
        rect = img.get_rect(center=pos) if center else img.get_rect(topleft=pos)
        surface.blit(img, rect)

    def _panel(
        self,
        surface: pygame.Surface,
        rect: pygame.Rect,
        border: tuple[int, int, int] = BORDER_CYAN,
        bg: tuple[int, int, int, int] = PANEL_BG,
    ) -> None:
        box = pygame.Surface((rect.w, rect.h), pygame.SRCALPHA)
        box.fill(bg)
        surface.blit(box, rect.topleft)
        pygame.draw.rect(surface, border, rect, 1)

    def _draw_icon_button(
        self,
        surface: pygame.Surface,
        x: int,
        y: int,
        w: int,
        h: int,
        label: str,
        key_hint: str,
        active: bool = False,
        accent: tuple[int, int, int] = BORDER_CYAN,
    ) -> None:
        border = accent if active else BORDER_DIM
        self._panel(surface, pygame.Rect(x, y, w, h), border=border, bg=PANEL_DARK)
        if active:
            pygame.draw.rect(surface, accent, (x + 2, y + 2, w - 4, 2))
        self._draw_text(surface, key_hint, (x + w // 2, y + 8), WHITE if active else GRAY, center=True, font=self.font_xs)
        self._draw_text(surface, label, (x + w // 2, y + h - 6), accent if active else GRAY, center=True, font=self.font_xs)

    def draw_space_hud(
        self,
        surface: pygame.Surface,
        active_ship,
        owned_ships: list,
        enemy_ships: list,
        docking,
        toast_text: str | None = None,
        elapsed: float = 0.0,
        interior_session=None,
        fleet_mode: str = "GUARD",
        muted: bool = False,
        sector: int = 1,
        salvage: int = 0,
        fps: float = 60.0,
        zoom: float = 1.0,
        solar_flare_warn: float = 0.0,
        solar_flare_active: float = 0.0,
        build_label: str | None = None,
        build_mode: bool = False,
        cargo_summary: str | None = None,
    ) -> None:
        hostiles = sum(1 for e in enemy_ships if not e.captured)
        speed = int(round(math.hypot(active_ship.vx, active_ship.vy)))
        heading = int(round(active_ship.angle)) % 360

        # 1. Top-center compact sector status pill (like MineEngineer's top-center widget)
        mins = int(elapsed) // 60
        secs = int(elapsed) % 60
        pill_w, pill_h = 166, 18
        pill_x = (INTERNAL_WIDTH - pill_w) // 2
        self._panel(surface, pygame.Rect(pill_x, 5, pill_w, pill_h), border=BORDER_DIM)
        self._draw_text(
            surface,
            f"S{sector} {mins:02d}:{secs:02d} | HST:{hostiles} | SLV:{salvage}",
            (INTERNAL_WIDTH // 2, 14),
            CYAN if hostiles > 0 else GREEN,
            center=True,
            font=self.font_xs,
        )

        # Top-right compact Fleet AI & Audio Mute strip
        sfx_txt = "M:MUTE" if muted else "M:SFX"
        flt_txt = f"G:{fleet_mode[:3]}"
        top_r_w = 96
        self._panel(surface, pygame.Rect(INTERNAL_WIDTH - top_r_w - 6, 5, top_r_w, 16), border=BORDER_DIM)
        self._draw_text(
            surface,
            f"{flt_txt} | {sfx_txt}",
            (INTERNAL_WIDTH - top_r_w // 2 - 6, 13),
            ORANGE if muted else CYAN,
            center=True,
            font=self.font_xs,
        )

        # Top-left target ship telemetry (AI state & Power) when scanning/docked in space
        scan_target = None
        if interior_session is None:
            if docking.is_docked():
                scan_target = docking.docked_target
            elif docking.candidate_target is not None:
                scan_target = docking.candidate_target
        if scan_target is not None and not scan_target.captured:
            ai_st = getattr(scan_target, "ai_state", "PATROL")
            pwr = int(getattr(scan_target, "power", 100.0))
            st_col = CYAN if ai_st == "DISABLED" else (YELLOW if ai_st == "SUSPICIOUS" else RED)
            self._panel(surface, pygame.Rect(6, 5, 162, 16), border=st_col)
            self._draw_text(
                surface,
                f"TRG {scan_target.name[:7]} {ai_st[:6]} PWR:{pwr}%",
                (87, 13),
                st_col,
                center=True,
                font=self.font_xs,
            )

        # 2. Bottom-center MineEngineer-style docked hotbar
        bar_y = INTERNAL_HEIGHT - 28
        btn_w, btn_h = (34, 22) if interior_session is not None else (31, 22)
        gap = 3
        inertia_on = getattr(active_ship, "inertial_dampeners", True)
        boosting = getattr(active_ship, "boosting", False)
        docked = docking.is_docked()

        if interior_session is not None:
            wpn = interior_session.boarder.weapon
            reloading = interior_session.boarder.reload_timer > 0.0
            buttons = [
                ("PISTL", "1", wpn == "pistol", CYAN),
                ("SHOTG", "2", wpn == "shotgun", YELLOW),
                ("BATON", "3", wpn == "baton", GREEN),
                ("RLD", "R", reloading, ORANGE),
                ("SEAT", "F", True, CYAN),
                ("HELM", "TAB", len(owned_ships) > 1, GREEN),
                ("HELP", "F1", self.show_help, CYAN),
            ]
        else:
            buttons = [
                ("BUILD", "B", build_mode, GREEN),
                ("INERT", "Z", inertia_on, CYAN),
                ("BOOST", "SHF", boosting, YELLOW),
                ("EMP", "SPC", not docked, CYAN),
                ("SEAT", "F", False, CYAN),
                ("HELM", "TAB", len(owned_ships) > 1, GREEN),
                ("DOCK", "E", docked or docking.candidate_ready, ORANGE if docked else GREEN),
                ("UNDK", "Q", docked, ORANGE),
                ("HELP", "F1", self.show_help, CYAN),
            ]
        total_w = len(buttons) * btn_w + (len(buttons) - 1) * gap
        start_x = (INTERNAL_WIDTH - 154 - total_w) // 2 + 6
        # Thin MineEngineer-style meter strip above hotbar (speed + EVA HP)
        meter_w = (total_w - 6) // 2
        spd_ratio = min(1.0, speed / 200.0)
        pygame.draw.rect(surface, (10, 20, 32), (start_x, bar_y - 6, meter_w, 4))
        pygame.draw.rect(surface, YELLOW if boosting else CYAN, (start_x + 1, bar_y - 5, int((meter_w - 2) * spd_ratio), 2))
        pygame.draw.rect(surface, BORDER_DIM, (start_x, bar_y - 6, meter_w, 4), 1)

        hp_val = interior_session.boarder.hp / interior_session.boarder.max_hp if interior_session else 1.0
        hp_x = start_x + meter_w + 6
        pygame.draw.rect(surface, (10, 20, 32), (hp_x, bar_y - 6, meter_w, 4))
        pygame.draw.rect(surface, GREEN if hp_val > 0.4 else RED, (hp_x + 1, bar_y - 5, int((meter_w - 2) * hp_val), 2))
        pygame.draw.rect(surface, BORDER_DIM, (hp_x, bar_y - 6, meter_w, 4), 1)

        for i, (lbl, key_txt, is_on, acc) in enumerate(buttons):
            bx = start_x + i * (btn_w + gap)
            self._draw_icon_button(surface, bx, bar_y, btn_w, btn_h, lbl, key_txt, active=is_on, accent=acc)

        # 3. Bottom-right MineEngineer-style Telemetry & Circular Radar Console
        pw, ph = 152, 62
        px_box = INTERNAL_WIDTH - pw - 6
        py_box = INTERNAL_HEIGHT - ph - 6
        self._panel(surface, pygame.Rect(px_box, py_box, pw, ph), border=BORDER_CYAN)

        # Left telemetry column
        self._draw_text(surface, "DEEP SPACE", (px_box + 5, py_box + 4), BORDER_CYAN, font=self.font_xs)
        pygame.draw.line(surface, BORDER_DIM, (px_box + 4, py_box + 13), (px_box + 90, py_box + 13), 1)

        if interior_session is not None:
            ship_obj = interior_session.target_ship or active_ship
            ship_short = ship_obj.name[:10]
        else:
            ship_short = active_ship.name[:10]
        self._draw_text(surface, f"SHP {ship_short}", (px_box + 5, py_box + 16), WHITE, font=self.font_xs)
        if interior_session is not None:
            b = interior_session.boarder
            rem = interior_session.remaining_enemies()
            hp_col = GREEN if b.hp > 40 else (YELLOW if b.hp > 20 else RED)
            self._draw_text(surface, f"EVA HP:{b.hp:3d}/{b.max_hp}", (px_box + 5, py_box + 26), hp_col, font=self.font_xs)
            wpn = b.weapon
            if wpn == "shotgun":
                if b.reload_timer > 0.0:
                    wpn_txt = f"SHG {b.shotgun_ammo}/{b.shotgun_max} RLD"
                    wpn_col = ORANGE
                else:
                    wpn_txt = f"SHG {b.shotgun_ammo}/{b.shotgun_max}"
                    wpn_col = YELLOW if b.shotgun_ammo > 0 else RED
            elif wpn == "baton":
                wpn_txt = "BATON [MEL]"
                wpn_col = GREEN
            else:
                wpn_txt = "PISTOL [INF]"
                wpn_col = CYAN
            if interior_session.target_ship is not None:
                self._draw_text(surface, f"CREW LEFT: {rem}", (px_box + 5, py_box + 36), RED if rem > 0 else GREEN, font=self.font_xs)
            else:
                self._draw_text(surface, f"FLT {len(owned_ships)}  HST {hostiles}", (px_box + 5, py_box + 36), WHITE, font=self.font_xs)
            self._draw_text(surface, wpn_txt, (px_box + 5, py_box + 48), wpn_col, font=self.font_xs)
        else:
            self._draw_text(surface, f"CLS {active_ship.variant.upper()}", (px_box + 5, py_box + 26), CYAN, font=self.font_xs)
            self._draw_text(surface, f"FLT {len(owned_ships)}  HST {hostiles}", (px_box + 5, py_box + 36), GREEN if hostiles == 0 else WHITE, font=self.font_xs)
            self._draw_text(surface, f"{speed:3d}m/s  {heading:03d}d", (px_box + 5, py_box + 48), YELLOW if boosting else CYAN, font=self.font_xs)

        # Right circular radar scope
        rcx = px_box + pw - 30
        rcy = py_box + ph // 2
        rr = 24
        pygame.draw.circle(surface, (6, 14, 24), (rcx, rcy), rr)
        pygame.draw.circle(surface, BORDER_CYAN, (rcx, rcy), rr, 1)
        pygame.draw.circle(surface, BORDER_DIM, (rcx, rcy), rr // 2, 1)
        pygame.draw.line(surface, (20, 50, 70), (rcx - rr + 2, rcy), (rcx + rr - 2, rcy), 1)
        pygame.draw.line(surface, (20, 50, 70), (rcx, rcy - rr + 2), (rcx, rcy + rr - 2), 1)
        for t in range(8):
            ang = t * (math.pi / 4.0)
            tx1 = rcx + int(math.cos(ang) * (rr - 3))
            ty1 = rcy + int(math.sin(ang) * (rr - 3))
            tx2 = rcx + int(math.cos(ang) * rr)
            ty2 = rcy + int(math.sin(ang) * rr)
            pygame.draw.line(surface, BORDER_CYAN, (tx1, ty1), (tx2, ty2), 1)

        radar_range = 1350.0 / max(0.25, self.radar_zoom)
        self._draw_text(
            surface,
            f"V:{self.radar_zoom:g}x",
            (px_box + pw - 22, py_box + ph - 9),
            BORDER_DIM,
            font=self.font_xs,
        )
        for e in enemy_ships:
            if e.captured:
                continue
            dx = (e.x - active_ship.x) / radar_range
            dy = (e.y - active_ship.y) / radar_range
            dist = math.hypot(dx, dy)
            if dist > 0.92:
                dx = (dx / dist) * 0.92
                dy = (dy / dist) * 0.92
            pygame.draw.rect(surface, RED, (int(rcx + dx * rr) - 1, int(rcy + dy * rr) - 1, 2, 2))

        for s in owned_ships:
            if s is active_ship:
                continue
            dx = (s.x - active_ship.x) / radar_range
            dy = (s.y - active_ship.y) / radar_range
            dist = math.hypot(dx, dy)
            if dist > 0.92:
                dx = (dx / dist) * 0.92
                dy = (dy / dist) * 0.92
            pygame.draw.rect(surface, GREEN, (int(rcx + dx * rr) - 1, int(rcy + dy * rr) - 1, 2, 2))

        # Active ship center blip
        pygame.draw.rect(surface, CYAN, (rcx - 1, rcy - 1, 3, 3))

        # 4. Off-screen nearest-hostile edge arrow
        nearest = None
        nearest_dist = float("inf")
        for e in enemy_ships:
            if e.captured:
                continue
            d = math.hypot(e.x - active_ship.x, e.y - active_ship.y)
            if d < nearest_dist:
                nearest_dist = d
                nearest = e
        if nearest is not None and (
            abs(nearest.x - active_ship.x) > INTERNAL_WIDTH * 0.45
            or abs(nearest.y - active_ship.y) > INTERNAL_HEIGHT * 0.45
        ):
            ang = math.atan2(nearest.y - active_ship.y, nearest.x - active_ship.x)
            cx, cy = INTERNAL_WIDTH // 2, INTERNAL_HEIGHT // 2
            ix = max(14, min(INTERNAL_WIDTH - 14, int(cx + math.cos(ang) * (INTERNAL_WIDTH * 0.46))))
            iy = max(14, min(INTERNAL_HEIGHT - 14, int(cy + math.sin(ang) * (INTERNAL_HEIGHT * 0.44))))
            tip = (ix + int(math.cos(ang) * 5), iy + int(math.sin(ang) * 5))
            left = (ix + int(math.cos(ang + 2.4) * 4), iy + int(math.sin(ang + 2.4) * 4))
            right = (ix + int(math.cos(ang - 2.4) * 4), iy + int(math.sin(ang - 2.4) * 4))
            pygame.draw.polygon(surface, RED, [tip, left, right])

        # 5. Context docking / boarding prompt (clean pill just above hotbar)
        prompt = None
        prompt_col = WHITE
        if interior_session is not None:
            helm_ship = interior_session.helm_at_player()
            if helm_ship is not None:
                prompt = f"[F] PILOT {helm_ship.name}   [WASD] WALK"
                prompt_col = GREEN
            elif interior_session.is_friendly_bridge:
                prompt = "WALKING FLEET BRIDGE   [F AT EITHER HELM] PILOT"
                prompt_col = CYAN
            elif interior_session.target_ship is not None:
                prompt = "CROSS BRIDGE -> CLEAR CREW   [F AT HELM] PILOT"
                prompt_col = ORANGE
            else:
                prompt = "[WASD] WALK OWN SHIP   [F AT HELM] PILOT"
                prompt_col = CYAN
        elif docking.is_docked():
            target = docking.docked_target
            if target.captured:
                prompt = f"DOCKED: {target.name}   [E / F] WALK BRIDGE   [Q] UNDOCK"
                prompt_col = GREEN
            else:
                action = "CROSS BRIDGE" if target.breached else "BREACH"
                prompt = f"DOCKED: {target.name}   [E] {action}   [Q] UNDOCK"
                prompt_col = GREEN if target.breached else ORANGE
        elif docking.candidate_target is not None:
            if docking.candidate_ready:
                prompt = f"ALIGNED! [E] DOCK WITH {docking.candidate_target.name}"
                prompt_col = GREEN
            else:
                d_txt = "OK" if docking.candidate_in_range else f"{int(docking.candidate_dist)}m"
                s_txt = "OK" if not docking.candidate_too_fast else f"{int(docking.candidate_rel_speed)}m/s"
                a_txt = "OK" if not docking.candidate_bad_angle else f"{int(docking.candidate_angle_diff)}d"
                prompt = f"ALIGN: DST[{d_txt}] SPD[{s_txt}] ANG[{a_txt}]"
                prompt_col = YELLOW if docking.candidate_in_range else RED

        if prompt:
            pw_p = len(prompt) * 6 + 16
            px_p = start_x + total_w // 2 - pw_p // 2
            self._panel(surface, pygame.Rect(px_p, bar_y - 25, pw_p, 15), border=prompt_col)
            self._draw_text(surface, prompt, (px_p + pw_p // 2, bar_y - 17), prompt_col, center=True, font=self.font_xs)

        if toast_text:
            tw = len(toast_text) * 6 + 18
            tx = INTERNAL_WIDTH // 2 - tw // 2
            self._panel(surface, pygame.Rect(tx, 28, tw, 16), border=GREEN)
            self._draw_text(surface, toast_text, (INTERNAL_WIDTH // 2, 36), GREEN, center=True, font=self.font_xs)

        if solar_flare_active > 0.0:
            self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 96, 46, 192, 14), border=ORANGE)
            self._draw_text(
                surface,
                f"SOLAR FLARE INTERFERENCE ({solar_flare_active:.1f}s)",
                (INTERNAL_WIDTH // 2, 53),
                ORANGE,
                center=True,
                font=self.font_xs,
            )
        elif solar_flare_warn > 0.0:
            self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 84, 46, 168, 14), border=YELLOW)
            self._draw_text(
                surface,
                f"SOLAR FLARE IN {solar_flare_warn:.1f}s",
                (INTERNAL_WIDTH // 2, 53),
                YELLOW,
                center=True,
                font=self.font_xs,
            )

        if build_label is not None:
            self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 122, 62, 244, 14), border=GREEN)
            self._draw_text(
                surface,
                f"BUILD [1-9]: {build_label} | LMB WELD / RMB GRIND",
                (INTERNAL_WIDTH // 2, 69),
                GREEN,
                center=True,
                font=self.font_xs,
            )
            if cargo_summary:
                self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 122, 77, 244, 13), border=BORDER_DIM)
                self._draw_text(
                    surface,
                    cargo_summary,
                    (INTERNAL_WIDTH // 2, 83),
                    CYAN,
                    center=True,
                    font=self.font_xs,
                )

        if self.show_debug:
            dbg_y = 24
            self._panel(surface, pygame.Rect(6, dbg_y, 176, 36), border=BORDER_DIM)
            self._draw_text(
                surface,
                f"FPS:{fps:3.0f} ZOOM:{zoom:.2f} SEC:{sector}",
                (10, dbg_y + 4),
                CYAN,
                font=self.font_xs,
            )
            self._draw_text(
                surface,
                f"POS:({int(active_ship.x)},{int(active_ship.y)})",
                (10, dbg_y + 14),
                WHITE,
                font=self.font_xs,
            )
            self._draw_text(
                surface,
                f"VEL:({active_ship.vx:.0f},{active_ship.vy:.0f}) FLT:{len(owned_ships)}",
                (10, dbg_y + 24),
                GRAY,
                font=self.font_xs,
            )

        if self.show_help:
            self.draw_center_screen(
                surface,
                "FLIGHT & BOARDING CONTROLS",
                "PRESS [F1] TO CLOSE",
                [
                    "[W/A/S/D] THRUST/WALK   [SHIFT] BOOST   [Z] DAMPENERS",
                    "[E] DOCK/BREACH/BOARD   [Q] UNDOCK   [F] HELM   [TAB] SHIP",
                    "[G] FLEET   [V] RADAR ZOOM   [M] MUTE   [LMB] MINE ASTEROID",
                    "[1/2/3/R] WEAPONS/RELOAD   [F3] DEBUG   [F5/F9] SAVE/LOAD",
                ],
                title_color=CYAN,
            )

    def draw_interior_hud(self, surface: pygame.Surface, session) -> None:
        b = session.boarder
        # Top-left sci-fi HP & crew status panel
        self._panel(surface, pygame.Rect(8, 6, 138, 26), border=BORDER_CYAN)
        pygame.draw.rect(surface, (16, 24, 38), (14, 12, 76, 8))
        fill = int(74 * (b.hp / b.max_hp))
        col = GREEN if b.hp > 40 else (YELLOW if b.hp > 20 else RED)
        pygame.draw.rect(surface, col, (15, 13, fill, 6))
        pygame.draw.rect(surface, BORDER_DIM, (14, 12, 76, 8), 1)
        self._draw_text(surface, f"HP {b.hp}", (96, 11), WHITE, font=self.font_xs)
        self._draw_text(surface, f"SHIP: {session.target_ship.name}", (14, 22), CYAN, font=self.font_xs)

        rem = session.remaining_enemies()
        self._panel(surface, pygame.Rect(INTERNAL_WIDTH - 112, 6, 104, 18), border=RED if rem > 0 else GREEN)
        self._draw_text(
            surface,
            f"HOSTILE CREW: {rem}",
            (INTERNAL_WIDTH - 60, 15),
            RED if rem > 0 else GREEN,
            center=True,
            font=self.font_xs,
        )

        # Bottom-center controls / retreat bar
        if session.can_retreat():
            self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 74, INTERNAL_HEIGHT - 38, 148, 15), border=ORANGE)
            self._draw_text(surface, "[E] RETURN TO SHIP", (INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 30), ORANGE, center=True, font=self.font_xs)

        self._panel(surface, pygame.Rect(INTERNAL_WIDTH // 2 - 116, INTERNAL_HEIGHT - 20, 232, 14), border=BORDER_DIM)
        self._draw_text(surface, "[WASD] MOVE   [SPACE / LMB] SHOOT   [ESC] PAUSE", (INTERNAL_WIDTH // 2, INTERNAL_HEIGHT - 13), GRAY, center=True, font=self.font_xs)

    def draw_center_screen(
        self,
        surface: pygame.Surface,
        title: str,
        subtitle: str,
        lines: list[str],
        title_color: tuple[int, int, int] = CYAN,
    ) -> None:
        overlay = pygame.Surface((INTERNAL_WIDTH, INTERNAL_HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 8, 16, 195))
        surface.blit(overlay, (0, 0))

        box_w, box_h = 360, 146
        bx = (INTERNAL_WIDTH - box_w) // 2
        by = (INTERNAL_HEIGHT - box_h) // 2
        self._panel(surface, pygame.Rect(bx, by, box_w, box_h), border=BORDER_CYAN, bg=(8, 16, 28, 235))

        cx = INTERNAL_WIDTH // 2
        self._draw_text(surface, title, (cx, by + 24), title_color, center=True, font=self.font_lg)
        self._draw_text(surface, subtitle, (cx, by + 48), WHITE, center=True, font=self.font_md)
        pygame.draw.line(surface, BORDER_DIM, (bx + 20, by + 62), (bx + box_w - 20, by + 62), 1)
        for i, line in enumerate(lines):
            self._draw_text(surface, line, (cx, by + 76 + i * 14), GRAY if i < len(lines) - 1 else CYAN, center=True)
