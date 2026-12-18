"""Baseline Random solver for Minesweeper AI Lab."""

from __future__ import annotations

import random
from typing import Optional

from algorithms.base_solver import BaseSolver, SolverAction
from game.board import VisibleBoardState


class RandomSolver(BaseSolver):
    """Baseline solver that selects a random unrevealed, unflagged cell."""

    name = "Random"
    category = "Baseline"
    short_description = "Selects a random unrevealed, unflagged cell without reasoning."

    def __init__(self, seed: Optional[int] = None) -> None:
        self._seed = seed
        self._rng = random.Random(seed)

    def reset(self) -> None:
        self._rng = random.Random(self._seed)

    def _choose_action(self, state: VisibleBoardState) -> SolverAction:
        if self.is_ready(state):
            cell = self.opening_move(state)
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=f"Random: Opening move at center {cell}.",
                is_certain=False,
                is_guess=True,
                states_explored=1,
            )

        candidates = state.get_unrevealed_cells(include_flagged=False)
        if not candidates:
            # Fallback if all remaining unrevealed cells are flagged
            candidates = state.get_unrevealed_cells(include_flagged=True)
        cell = self._rng.choice(candidates)
        return SolverAction(
            action_type="REVEAL",
            cell=cell,
            reason=f"Random: Selecting a random unrevealed cell {cell}.",
            is_certain=False,
            is_guess=True,
            states_explored=1,
        )
