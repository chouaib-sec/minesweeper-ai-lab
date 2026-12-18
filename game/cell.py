"""Cell representations for Minesweeper AI Lab.

Separates the internal ground-truth Cell (used only by the game engine)
from VisibleCell (the sanitized observation exposed to AI solvers).
"""

from dataclasses import dataclass
from typing import Optional


@dataclass
class Cell:
    """Internal board cell containing ground-truth mine information.

    AI solvers must NEVER access instances of this class directly.
    """

    row: int
    col: int
    is_mine: bool = False
    is_revealed: bool = False
    is_flagged: bool = False
    adjacent_mines: int = 0

    def to_visible(self) -> "VisibleCell":
        """Return a sanitized view of this cell with no hidden mine data."""
        return VisibleCell(
            row=self.row,
            col=self.col,
            is_revealed=self.is_revealed,
            is_flagged=self.is_flagged,
            clue=self.adjacent_mines if self.is_revealed else None,
        )


@dataclass(frozen=True)
class VisibleCell:
    """Sanitized cell view exposed to AI solvers.

    Only reveals `clue` (0..8) when `is_revealed` is True.
    """

    row: int
    col: int
    is_revealed: bool
    is_flagged: bool
    clue: Optional[int]
