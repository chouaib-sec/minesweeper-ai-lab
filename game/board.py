"""Minesweeper board logic and sanitized visible state representation.

The board owns the hidden mine positions and enforces the Minesweeper rules:
- Guaranteed-safe first move (with optional 3x3 safe opening when space permits).
- Automatic flood-fill reveal for zero-clue cells.
- Flagging/unflagging unrevealed cells.
- Victory and defeat detection.
- Export of a strictly sanitized `VisibleBoardState` for AI solvers.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from enum import Enum
import random
from typing import Dict, List, Optional, Set, Tuple

import numpy as np

from game.cell import Cell, VisibleCell


# Standard difficulty presets: (rows, cols, num_mines)
DIFFICULTIES: Dict[str, Tuple[int, int, int]] = {
    "Easy": (9, 9, 10),
    "Medium": (16, 16, 40),
    "Hard": (16, 30, 99),
}

# Encodings used in VisibleBoardState.grid (NumPy int8 array)
CELL_HIDDEN = -1
CELL_FLAGGED = -2


class GameStatus(str, Enum):
    """Lifecycle states of a Minesweeper game."""

    READY = "READY"
    PLAYING = "PLAYING"
    WON = "WON"
    LOST = "LOST"


@dataclass(frozen=True)
class VisibleBoardState:
    """Read-only, fair observation of the board passed to AI solvers.

    Attributes:
        rows: Number of rows.
        cols: Number of columns.
        num_mines: Total number of mines on the board.
        flags_count: Number of currently placed flags.
        remaining_mines: `num_mines - flags_count`.
        revealed_count: Number of revealed safe cells.
        status: Current `GameStatus`.
        grid: NumPy int8 array of shape (rows, cols) where:
            -1 = unrevealed and unflagged
            -2 = flagged
            0..8 = revealed cell clue
    """

    rows: int
    cols: int
    num_mines: int
    flags_count: int
    remaining_mines: int
    revealed_count: int
    status: GameStatus
    grid: np.ndarray

    def get_neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Return valid 8-connected neighbor coordinates for (row, col)."""
        neighbors: List[Tuple[int, int]] = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    neighbors.append((nr, nc))
        return neighbors

    def is_revealed(self, row: int, col: int) -> bool:
        return int(self.grid[row, col]) >= 0

    def is_flagged(self, row: int, col: int) -> bool:
        return int(self.grid[row, col]) == CELL_FLAGGED

    def is_hidden(self, row: int, col: int) -> bool:
        return int(self.grid[row, col]) == CELL_HIDDEN

    def get_clue(self, row: int, col: int) -> Optional[int]:
        val = int(self.grid[row, col])
        return val if val >= 0 else None

    def get_unrevealed_cells(self, include_flagged: bool = False) -> List[Tuple[int, int]]:
        """Return coordinates of all unrevealed cells."""
        cells: List[Tuple[int, int]] = []
        for r in range(self.rows):
            for c in range(self.cols):
                val = int(self.grid[r, c])
                if val == CELL_HIDDEN or (include_flagged and val == CELL_FLAGGED):
                    cells.append((r, c))
        return cells

    def get_frontier_constraints(
        self,
    ) -> Tuple[List[Tuple[int, int]], List[Tuple[Tuple[int, int], int, List[Tuple[int, int]]]]]:
        """Extract the active frontier for constraint-based and search solvers.

        Returns:
            frontier_vars: Sorted list of hidden (unrevealed, unflagged) cells
                adjacent to at least one revealed clue > 0.
            constraints: List of `(clue_cell, effective_remaining_mines, hidden_neighbors)`
                for every revealed cell that still has at least one hidden neighbor.
        """
        frontier_set: Set[Tuple[int, int]] = set()
        constraints: List[Tuple[Tuple[int, int], int, List[Tuple[int, int]]]] = []

        for r in range(self.rows):
            for c in range(self.cols):
                clue = self.get_clue(r, c)
                if clue is None or clue == 0:
                    continue
                hidden_nbrs: List[Tuple[int, int]] = []
                flagged_count = 0
                for nr, nc in self.get_neighbors(r, c):
                    if self.is_flagged(nr, nc):
                        flagged_count += 1
                    elif self.is_hidden(nr, nc):
                        hidden_nbrs.append((nr, nc))
                        frontier_set.add((nr, nc))
                if hidden_nbrs:
                    effective_mines = clue - flagged_count
                    constraints.append(((r, c), effective_mines, hidden_nbrs))

        return sorted(frontier_set), constraints


class MinesweeperBoard:
    """Complete Minesweeper board with deterministic seeding and fair state export."""

    def __init__(
        self,
        rows: int = 9,
        cols: int = 9,
        num_mines: int = 10,
        seed: Optional[int] = None,
    ) -> None:
        if rows <= 0 or cols <= 0:
            raise ValueError("Board dimensions must be positive.")
        if num_mines < 1 or num_mines >= rows * cols:
            raise ValueError(
                f"Number of mines ({num_mines}) must be between 1 and {rows * cols - 1}."
            )

        self.rows = rows
        self.cols = cols
        self.num_mines = num_mines
        self.seed = seed
        self._rng = random.Random(seed)

        self.grid: List[List[Cell]] = [
            [Cell(row=r, col=c) for c in range(cols)] for r in range(rows)
        ]
        self.mines_placed = False
        self.status = GameStatus.READY
        self.revealed_count = 0
        self.flags_count = 0
        self.exploded_cell: Optional[Tuple[int, int]] = None

    @classmethod
    def from_difficulty(
        cls, difficulty: str = "Easy", seed: Optional[int] = None
    ) -> "MinesweeperBoard":
        """Create a board from a named difficulty preset."""
        if difficulty not in DIFFICULTIES:
            raise ValueError(
                f"Unknown difficulty '{difficulty}'. Choose from {list(DIFFICULTIES)}."
            )
        rows, cols, mines = DIFFICULTIES[difficulty]
        return cls(rows=rows, cols=cols, num_mines=mines, seed=seed)

    def get_neighbors(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Return valid 8-connected neighbor coordinates."""
        neighbors: List[Tuple[int, int]] = []
        for dr in (-1, 0, 1):
            for dc in (-1, 0, 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < self.rows and 0 <= nc < self.cols:
                    neighbors.append((nr, nc))
        return neighbors

    def _place_mines(self, safe_row: int, safe_col: int) -> None:
        """Place mines randomly while guaranteeing the first move is safe.

        When the board has enough cells, the entire 3x3 neighborhood around
        the first move is kept mine-free so the opening reveals a useful region.
        """
        safe_zone: Set[Tuple[int, int]] = {(safe_row, safe_col)}
        neighborhood = safe_zone | set(self.get_neighbors(safe_row, safe_col))
        if self.rows * self.cols - len(neighborhood) >= self.num_mines:
            safe_zone = neighborhood

        candidates = [
            (r, c)
            for r in range(self.rows)
            for c in range(self.cols)
            if (r, c) not in safe_zone
        ]
        mine_positions = self._rng.sample(candidates, self.num_mines)
        for mr, mc in mine_positions:
            self.grid[mr][mc].is_mine = True

        # Compute adjacent mine counts for every cell
        for r in range(self.rows):
            for c in range(self.cols):
                if self.grid[r][c].is_mine:
                    self.grid[r][c].adjacent_mines = -1
                else:
                    self.grid[r][c].adjacent_mines = sum(
                        1
                        for nr, nc in self.get_neighbors(r, c)
                        if self.grid[nr][nc].is_mine
                    )
        self.mines_placed = True

    def reveal(self, row: int, col: int) -> List[Tuple[int, int]]:
        """Reveal cell (row, col), performing flood-fill on 0-clue cells.

        Returns:
            List of newly revealed cell coordinates.
        """
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise IndexError(f"Cell ({row}, {col}) out of bounds.")
        if self.status in (GameStatus.WON, GameStatus.LOST):
            return []

        cell = self.grid[row][col]
        if cell.is_revealed or cell.is_flagged:
            return []

        if not self.mines_placed:
            self._place_mines(row, col)
            self.status = GameStatus.PLAYING

        if cell.is_mine:
            cell.is_revealed = True
            self.status = GameStatus.LOST
            self.exploded_cell = (row, col)
            return [(row, col)]

        newly_revealed: List[Tuple[int, int]] = []
        queue: deque[Tuple[int, int]] = deque([(row, col)])
        visited: Set[Tuple[int, int]] = {(row, col)}

        while queue:
            cr, cc = queue.popleft()
            curr = self.grid[cr][cc]
            if curr.is_revealed or curr.is_flagged or curr.is_mine:
                continue

            curr.is_revealed = True
            self.revealed_count += 1
            newly_revealed.append((cr, cc))

            if curr.adjacent_mines == 0:
                for nr, nc in self.get_neighbors(cr, cc):
                    if (nr, nc) not in visited:
                        nbr = self.grid[nr][nc]
                        if not nbr.is_revealed and not nbr.is_flagged and not nbr.is_mine:
                            visited.add((nr, nc))
                            queue.append((nr, nc))

        if self.revealed_count == self.rows * self.cols - self.num_mines:
            self.status = GameStatus.WON

        return newly_revealed

    def set_flag(self, row: int, col: int, flagged: bool) -> bool:
        """Explicitly flag or unflag an unrevealed cell. Returns True if changed."""
        if not (0 <= row < self.rows and 0 <= col < self.cols):
            raise IndexError(f"Cell ({row}, {col}) out of bounds.")
        if self.status in (GameStatus.WON, GameStatus.LOST):
            return False

        cell = self.grid[row][col]
        if cell.is_revealed or cell.is_flagged == flagged:
            return False

        cell.is_flagged = flagged
        self.flags_count += 1 if flagged else -1
        return True

    def toggle_flag(self, row: int, col: int) -> bool:
        """Toggle flag on an unrevealed cell. Returns new flag state."""
        cell = self.grid[row][col]
        self.set_flag(row, col, not cell.is_flagged)
        return cell.is_flagged

    def get_visible_state(self) -> VisibleBoardState:
        """Return a strictly sanitized VisibleBoardState for AI solvers."""
        arr = np.full((self.rows, self.cols), CELL_HIDDEN, dtype=np.int8)
        for r in range(self.rows):
            for c in range(self.cols):
                cell = self.grid[r][c]
                if cell.is_revealed:
                    arr[r, c] = cell.adjacent_mines if not cell.is_mine else -3
                elif cell.is_flagged:
                    arr[r, c] = CELL_FLAGGED

        return VisibleBoardState(
            rows=self.rows,
            cols=self.cols,
            num_mines=self.num_mines,
            flags_count=self.flags_count,
            remaining_mines=self.num_mines - self.flags_count,
            revealed_count=self.revealed_count,
            status=self.status,
            grid=arr,
        )

    def get_visible_cells(self) -> List[List[VisibleCell]]:
        """Return 2D list of VisibleCell objects."""
        return [[cell.to_visible() for cell in row] for row in self.grid]
