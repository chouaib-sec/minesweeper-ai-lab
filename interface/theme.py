"""Dark-themed visual design tokens and drawing helpers for Minesweeper AI Lab."""

from __future__ import annotations

from typing import Tuple

import pygame

Color = Tuple[int, int, int]

# Core dark laboratory palette
BG_MAIN: Color = (15, 20, 29)        # #0F141D
BG_PANEL: Color = (22, 29, 41)       # #161D29
BG_CARD: Color = (30, 39, 54)        # #1E2736
BG_CARD_HOVER: Color = (39, 50, 69)  # #273245
BORDER: Color = (49, 61, 82)         # #313D52

TEXT_PRIMARY: Color = (241, 245, 249)   # #F1F5F9
TEXT_SECONDARY: Color = (148, 163, 184) # #94A3B8
TEXT_MUTED: Color = (100, 116, 139)     # #64748B

ACCENT_BLUE: Color = (56, 189, 248)     # #38BDF8
ACCENT_INDIGO: Color = (129, 140, 248)  # #818CF8
ACCENT_GREEN: Color = (52, 211, 153)    # #34D399
ACCENT_AMBER: Color = (251, 191, 36)    # #FBBF24
ACCENT_RED: Color = (248, 113, 113)     # #F87171

# Minesweeper board colors
CELL_HIDDEN_BG: Color = (43, 54, 74)
CELL_HIDDEN_BORDER: Color = (62, 77, 104)
CELL_REVEALED_BG: Color = (20, 26, 36)
CELL_REVEALED_BORDER: Color = (36, 46, 63)
CELL_HIGHLIGHT: Color = (56, 189, 248)
CELL_FLAG_BG: Color = (55, 48, 35)
CELL_MINE_BG: Color = (127, 29, 29)

NUMBER_COLORS = {
    1: (56, 189, 248),
    2: (52, 211, 153),
    3: (248, 113, 113),
    4: (129, 140, 248),
    5: (251, 146, 60),
    6: (45, 212, 191),
    7: (232, 121, 249),
    8: (203, 213, 225),
}


def draw_rounded_rect(
    surface: pygame.Surface,
    rect: pygame.Rect,
    fill: Color,
    border: Color | None = None,
    radius: int = 8,
    border_width: int = 1,
) -> None:
    """Draw a clean rounded rectangle with optional border."""
    pygame.draw.rect(surface, fill, rect, border_radius=radius)
    if border is not None and border_width > 0:
        pygame.draw.rect(surface, border, rect, width=border_width, border_radius=radius)


def wrap_text(text: str, font: pygame.font.Font, max_width: int) -> list[str]:
    """Word-wrap text to fit within `max_width` pixels."""
    words = text.split()
    if not words:
        return [""]
    lines: list[str] = []
    current = words[0]
    for word in words[1:]:
        candidate = f"{current} {word}"
        if font.size(candidate)[0] <= max_width:
            current = candidate
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines
