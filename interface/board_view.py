"""Interactive Minesweeper grid renderer with AI selection highlight."""

from __future__ import annotations

from typing import Optional, Tuple

import pygame

from game.board import GameStatus, MinesweeperBoard
from interface import theme


class BoardView:
    """Renders the Minesweeper grid and handles mouse interactions."""

    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect
        self._cell_size = 32
        self._origin_x = rect.x
        self._origin_y = rect.y

    def update_rect(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def _compute_layout(self, rows: int, cols: int) -> Tuple[int, int, int]:
        pad = 20
        avail_w = max(100, self.rect.width - 2 * pad)
        avail_h = max(100, self.rect.height - 64)
        cell_size = max(14, min(42, avail_w // cols, avail_h // rows))
        grid_w = cell_size * cols
        grid_h = cell_size * rows
        ox = self.rect.x + (self.rect.width - grid_w) // 2
        oy = self.rect.y + 48 + (self.rect.height - 48 - grid_h) // 2
        self._cell_size = cell_size
        self._origin_x = ox
        self._origin_y = oy
        return cell_size, ox, oy

    def cell_at_pos(
        self, pos: Tuple[int, int], rows: int, cols: int
    ) -> Optional[Tuple[int, int]]:
        """Map screen (x, y) coordinates to board (row, col), or None."""
        self._compute_layout(rows, cols)
        mx, my = pos
        col = (mx - self._origin_x) // self._cell_size
        row = (my - self._origin_y) // self._cell_size
        if 0 <= row < rows and 0 <= col < cols:
            return (row, col)
        return None

    def draw(
        self,
        surface: pygame.Surface,
        board: MinesweeperBoard,
        selected_cell: Optional[Tuple[int, int]],
        font_title: pygame.font.Font,
        font_cell: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        theme.draw_rounded_rect(surface, self.rect, theme.BG_PANEL, theme.BORDER, radius=10)

        # Header strip above grid
        header_y = self.rect.y + 14
        info_text = (
            f"Grid: {board.rows}x{board.cols}   |   "
            f"Mines Left: {board.num_mines - board.flags_count}   |   "
            f"Revealed: {board.revealed_count}/{board.rows * board.cols - board.num_mines}"
        )
        info_surf = font_small.render(info_text, True, theme.TEXT_SECONDARY)
        surface.blit(info_surf, (self.rect.x + 18, header_y))

        status_colors = {
            GameStatus.READY: theme.ACCENT_BLUE,
            GameStatus.PLAYING: theme.ACCENT_INDIGO,
            GameStatus.WON: theme.ACCENT_GREEN,
            GameStatus.LOST: theme.ACCENT_RED,
        }
        st_color = status_colors.get(board.status, theme.TEXT_PRIMARY)
        st_surf = font_title.render(board.status.value, True, st_color)
        surface.blit(st_surf, (self.rect.right - st_surf.get_width() - 18, header_y - 2))

        cell_size, ox, oy = self._compute_layout(board.rows, board.cols)
        reveal_all_mines = board.status == GameStatus.LOST

        for r in range(board.rows):
            for c in range(board.cols):
                cell = board.grid[r][c]
                crect = pygame.Rect(
                    ox + c * cell_size + 1,
                    oy + r * cell_size + 1,
                    cell_size - 2,
                    cell_size - 2,
                )

                if cell.is_revealed:
                    if cell.is_mine:
                        bg = theme.CELL_MINE_BG
                        border = theme.ACCENT_RED
                    else:
                        bg = theme.CELL_REVEALED_BG
                        border = theme.CELL_REVEALED_BORDER
                    theme.draw_rounded_rect(surface, crect, bg, border, radius=4)

                    if cell.is_mine:
                        pygame.draw.circle(
                            surface, theme.ACCENT_RED, crect.center, max(4, cell_size // 4)
                        )
                    elif cell.adjacent_mines > 0:
                        num_color = theme.NUMBER_COLORS.get(
                            cell.adjacent_mines, theme.TEXT_PRIMARY
                        )
                        txt = font_cell.render(str(cell.adjacent_mines), True, num_color)
                        surface.blit(txt, txt.get_rect(center=crect.center))
                else:
                    if reveal_all_mines and cell.is_mine:
                        theme.draw_rounded_rect(
                            surface, crect, (70, 32, 38), theme.ACCENT_RED, radius=4
                        )
                        pygame.draw.circle(
                            surface, theme.ACCENT_RED, crect.center, max(3, cell_size // 5)
                        )
                    elif cell.is_flagged:
                        theme.draw_rounded_rect(
                            surface, crect, theme.CELL_FLAG_BG, theme.ACCENT_AMBER, radius=4
                        )
                        flag_txt = font_cell.render("F", True, theme.ACCENT_AMBER)
                        surface.blit(flag_txt, flag_txt.get_rect(center=crect.center))
                    else:
                        theme.draw_rounded_rect(
                            surface, crect, theme.CELL_HIDDEN_BG, theme.CELL_HIDDEN_BORDER, radius=4
                        )

                if selected_cell == (r, c):
                    pygame.draw.rect(
                        surface,
                        theme.CELL_HIGHLIGHT,
                        crect.inflate(2, 2),
                        width=2,
                        border_radius=5,
                    )
