"""Game engine coordinating board state, AI solver execution, and move logging."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, List, Optional, Tuple

from game.board import GameStatus, MinesweeperBoard, VisibleBoardState

if TYPE_CHECKING:
    from algorithms.base_solver import BaseSolver, SolverAction


@dataclass
class MoveRecord:
    """Detailed audit record for a single AI or human move."""

    move_number: int
    action_type: str  # "REVEAL" or "FLAG"
    cell: Tuple[int, int]
    reason: str
    is_certain: bool
    is_guess: bool
    states_explored: int
    execution_time: float
    resulting_status: GameStatus


@dataclass
class GameStats:
    """Aggregated statistics for a single game run."""

    moves_made: int = 0
    total_time: float = 0.0
    total_states_explored: int = 0
    safe_deductions: int = 0
    guesses_made: int = 0
    flags_placed: int = 0
    result: GameStatus = GameStatus.READY
    last_reason: str = "Ready to start."
    last_selected_cell: Optional[Tuple[int, int]] = None
    history: List[MoveRecord] = field(default_factory=list)


class GameEngine:
    """Orchestrates a Minesweeper game and delegates decisions to a BaseSolver."""

    def __init__(
        self,
        difficulty: str = "Easy",
        seed: Optional[int] = None,
        rows: Optional[int] = None,
        cols: Optional[int] = None,
        num_mines: Optional[int] = None,
    ) -> None:
        self.difficulty = difficulty
        self.seed = seed
        if rows is not None and cols is not None and num_mines is not None:
            self.board = MinesweeperBoard(rows=rows, cols=cols, num_mines=num_mines, seed=seed)
        else:
            self.board = MinesweeperBoard.from_difficulty(difficulty=difficulty, seed=seed)

        self.stats = GameStats(result=self.board.status)
        self.paused = False

    def reset(self, seed: Optional[int] = None) -> None:
        """Reset the board with the same difficulty and an optional new seed."""
        if seed is not None:
            self.seed = seed
        self.board = MinesweeperBoard(
            rows=self.board.rows,
            cols=self.board.cols,
            num_mines=self.board.num_mines,
            seed=self.seed,
        )
        self.stats = GameStats(result=self.board.status)
        self.paused = False

    def get_visible_state(self) -> VisibleBoardState:
        """Expose only the sanitized board state."""
        return self.board.get_visible_state()

    def apply_human_reveal(self, row: int, col: int) -> None:
        """Apply a manual reveal from the UI."""
        if self.board.status in (GameStatus.WON, GameStatus.LOST):
            return
        newly = self.board.reveal(row, col)
        if newly:
            self.stats.moves_made += 1
            self.stats.last_selected_cell = (row, col)
            self.stats.last_reason = f"Human: Revealed ({row}, {col})."
            self.stats.result = self.board.status

    def apply_human_flag(self, row: int, col: int) -> None:
        """Apply a manual flag toggle from the UI."""
        if self.board.status in (GameStatus.WON, GameStatus.LOST):
            return
        flagged = self.board.toggle_flag(row, col)
        self.stats.last_selected_cell = (row, col)
        self.stats.last_reason = (
            f"Human: Flagged ({row}, {col})." if flagged else f"Human: Unflagged ({row}, {col})."
        )

    def step_ai(self, solver: "BaseSolver") -> Optional[MoveRecord]:
        """Execute a single AI decision step and update board + statistics."""
        if self.board.status in (GameStatus.WON, GameStatus.LOST):
            return None

        visible_state = self.get_visible_state()
        action: "SolverAction" = solver.select_action(visible_state)
        row, col = action.cell

        if action.action_type == "FLAG":
            self.board.set_flag(row, col, True)
            self.stats.flags_placed += 1
        else:
            self.board.reveal(row, col)

        self.stats.moves_made += 1
        self.stats.total_time += action.execution_time
        self.stats.total_states_explored += action.states_explored
        if action.is_certain and action.action_type == "REVEAL":
            self.stats.safe_deductions += 1
        elif action.is_certain and action.action_type == "FLAG":
            self.stats.safe_deductions += 1
        elif action.is_guess:
            self.stats.guesses_made += 1

        self.stats.last_selected_cell = action.cell
        self.stats.last_reason = action.reason
        self.stats.result = self.board.status

        record = MoveRecord(
            move_number=self.stats.moves_made,
            action_type=action.action_type,
            cell=action.cell,
            reason=action.reason,
            is_certain=action.is_certain,
            is_guess=action.is_guess,
            states_explored=action.states_explored,
            execution_time=action.execution_time,
            resulting_status=self.board.status,
        )
        self.stats.history.append(record)
        return record

    def run_to_completion(
        self, solver: "BaseSolver", max_moves: Optional[int] = None
    ) -> GameStats:
        """Run an AI solver until the game is won, lost, or reaches max_moves."""
        solver.reset()
        limit = max_moves or (self.board.rows * self.board.cols * 3)
        while self.board.status in (GameStatus.READY, GameStatus.PLAYING):
            if self.stats.moves_made >= limit:
                break
            self.step_ai(solver)
        return self.stats
