"""AI Explanation Panel and Live Statistics Panel."""

from __future__ import annotations

import pygame

from game.game_engine import GameStats
from interface import theme


class StatisticsPanel:
    """Renders the AI Explanation Panel and Live Game Statistics."""

    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def update_rect(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def draw(
        self,
        surface: pygame.Surface,
        stats: GameStats,
        algo_name: str,
        font_header: pygame.font.Font,
        font_title: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        theme.draw_rounded_rect(surface, self.rect, theme.BG_PANEL, theme.BORDER, radius=10)

        # --- Section 1: AI Explanation Panel ---
        x = self.rect.x + 16
        y = self.rect.y + 14
        exp_title = font_header.render("AI Explanation", True, theme.TEXT_PRIMARY)
        surface.blit(exp_title, (x, y))
        y += 30

        exp_box = pygame.Rect(x, y, self.rect.width - 32, 118)
        theme.draw_rounded_rect(surface, exp_box, theme.BG_CARD, theme.BORDER, radius=8)

        algo_lbl = font_title.render(f"Solver: {algo_name}", True, theme.ACCENT_BLUE)
        surface.blit(algo_lbl, (exp_box.x + 12, exp_box.y + 10))

        # Certainty badge from last move
        if stats.history:
            last = stats.history[-1]
            if last.is_certain:
                badge_text, badge_col = "CERTAIN DEDUCTION", theme.ACCENT_GREEN
            else:
                badge_text, badge_col = "GUESS / HEURISTIC", theme.ACCENT_AMBER
        else:
            badge_text, badge_col = "READY", theme.TEXT_MUTED

        badge_surf = font_small.render(badge_text, True, badge_col)
        surface.blit(
            badge_surf, (exp_box.right - badge_surf.get_width() - 12, exp_box.y + 12)
        )

        lines = theme.wrap_text(stats.last_reason, font_small, exp_box.width - 24)
        for idx, line in enumerate(lines[:4]):
            line_surf = font_small.render(line, True, theme.TEXT_PRIMARY)
            surface.blit(line_surf, (exp_box.x + 12, exp_box.y + 38 + idx * 18))

        y += 132

        # --- Section 2: Live Statistics ---
        stat_title = font_header.render("Live Statistics", True, theme.TEXT_PRIMARY)
        surface.blit(stat_title, (x, y))
        y += 30

        rows = [
            ("Moves Made", str(stats.moves_made), theme.TEXT_PRIMARY),
            ("Execution Time", f"{stats.total_time * 1000:.2f} ms", theme.ACCENT_BLUE),
            ("States Explored", str(stats.total_states_explored), theme.ACCENT_INDIGO),
            ("Safe Deductions", str(stats.safe_deductions), theme.ACCENT_GREEN),
            ("Guesses Made", str(stats.guesses_made), theme.ACCENT_AMBER),
            ("Game Result", stats.result.value, theme.TEXT_PRIMARY),
        ]

        card_w = (self.rect.width - 42) // 2
        card_h = 54
        for idx, (label, val, val_col) in enumerate(rows):
            col_i = idx % 2
            row_i = idx // 2
            cx = x + col_i * (card_w + 10)
            cy = y + row_i * (card_h + 10)
            c_rect = pygame.Rect(cx, cy, card_w, card_h)
            theme.draw_rounded_rect(surface, c_rect, theme.BG_CARD, theme.BORDER, radius=8)

            lbl_s = font_small.render(label, True, theme.TEXT_MUTED)
            val_s = font_title.render(val, True, val_col)
            surface.blit(lbl_s, (c_rect.x + 10, c_rect.y + 8))
            surface.blit(val_s, (c_rect.x + 10, c_rect.y + 27))

        y += 3 * (card_h + 10) + 12

        # --- Section 3: Recent Move Log ---
        log_title = font_title.render("Recent Moves", True, theme.TEXT_SECONDARY)
        surface.blit(log_title, (x, y))
        y += 24

        recent = list(reversed(stats.history[-7:]))
        for rec in recent:
            if y + 18 > self.rect.bottom - 10:
                break
            tag = "[C]" if rec.is_certain else "[G]"
            tag_col = theme.ACCENT_GREEN if rec.is_certain else theme.ACCENT_AMBER
            entry = f"#{rec.move_number} {rec.action_type} {rec.cell} ({rec.states_explored} st)"
            tag_s = font_small.render(tag, True, tag_col)
            ent_s = font_small.render(entry, True, theme.TEXT_SECONDARY)
            surface.blit(tag_s, (x, y))
            surface.blit(ent_s, (x + 28, y))
            y += 20
