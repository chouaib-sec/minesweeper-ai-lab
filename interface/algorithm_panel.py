"""Algorithm Selection Panel displaying all seven solvers by category."""

from __future__ import annotations

from typing import Dict, List, Optional, Tuple

import pygame

from algorithms import ALL_SOLVER_CLASSES
from interface import theme


class AlgorithmPanel:
    """Sidebar panel for selecting any of the seven AI solvers."""

    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect
        self._card_rects: List[Tuple[str, pygame.Rect]] = []

    def update_rect(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def handle_click(self, pos: Tuple[int, int]) -> Optional[str]:
        """Return the clicked algorithm name, or None."""
        for name, r in self._card_rects:
            if r.collidepoint(pos):
                return name
        return None

    def draw(
        self,
        surface: pygame.Surface,
        selected_algo: str,
        font_header: pygame.font.Font,
        font_title: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        theme.draw_rounded_rect(surface, self.rect, theme.BG_PANEL, theme.BORDER, radius=10)
        self._card_rects.clear()

        title = font_header.render("AI Algorithms", True, theme.TEXT_PRIMARY)
        surface.blit(title, (self.rect.x + 16, self.rect.y + 14))

        groups: Dict[str, list] = {
            "Baseline": [],
            "Course Algorithm": [],
            "External Comparison": [],
        }
        for cls in ALL_SOLVER_CLASSES:
            groups.setdefault(cls.category, []).append(cls)

        y = self.rect.y + 46
        cat_labels = {
            "Baseline": "BASELINE",
            "Course Algorithm": "COURSE ALGORITHMS",
            "External Comparison": "EXTERNAL COMPARISON",
        }
        cat_colors = {
            "Baseline": theme.TEXT_SECONDARY,
            "Course Algorithm": theme.ACCENT_BLUE,
            "External Comparison": theme.ACCENT_GREEN,
        }

        for cat_key in ("Baseline", "Course Algorithm", "External Comparison"):
            solvers = groups.get(cat_key, [])
            if not solvers:
                continue

            cat_surf = font_small.render(cat_labels[cat_key], True, cat_colors[cat_key])
            surface.blit(cat_surf, (self.rect.x + 16, y))
            y += 20

            for cls in solvers:
                card_h = 66
                card_rect = pygame.Rect(
                    self.rect.x + 12, y, self.rect.width - 24, card_h
                )
                is_selected = cls.name == selected_algo
                fill = (28, 44, 68) if is_selected else theme.BG_CARD
                border = theme.ACCENT_BLUE if is_selected else theme.BORDER
                theme.draw_rounded_rect(
                    surface, card_rect, fill, border, radius=8, border_width=2 if is_selected else 1
                )

                name_surf = font_title.render(cls.name, True, theme.TEXT_PRIMARY)
                surface.blit(name_surf, (card_rect.x + 10, card_rect.y + 7))

                # Select badge
                badge_txt = "ACTIVE" if is_selected else "Select"
                badge_col = theme.ACCENT_BLUE if is_selected else theme.TEXT_MUTED
                badge_surf = font_small.render(badge_txt, True, badge_col)
                surface.blit(
                    badge_surf,
                    (card_rect.right - badge_surf.get_width() - 10, card_rect.y + 9),
                )

                # Short wrapped description
                lines = theme.wrap_text(
                    cls.short_description, font_small, card_rect.width - 20
                )
                for idx, line in enumerate(lines[:2]):
                    desc_surf = font_small.render(line, True, theme.TEXT_SECONDARY)
                    surface.blit(desc_surf, (card_rect.x + 10, card_rect.y + 29 + idx * 15))

                self._card_rects.append((cls.name, card_rect))
                y += card_h + 7
            y += 6
