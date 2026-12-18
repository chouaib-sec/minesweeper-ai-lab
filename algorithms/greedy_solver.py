"""Greedy Best-First Search solver for Minesweeper AI Lab.

Course concept:
    Maintains a priority queue (min-heap) of candidate moves ordered by a
    heuristic evaluation function `h(cell)` combining:
      1. Estimated mine risk from adjacent numerical clues (or global mine
         density for non-frontier cells).
      2. Information gain bonus (number of unrevealed neighbors that revealing
         this cell would constrain).
    Because Greedy Best-First Search relies on a heuristic rather than
    exhaustive proof, its selections are labeled as heuristic guesses.
"""

from __future__ import annotations

import heapq
import random
from typing import Dict, List, Optional, Tuple

from algorithms.base_solver import BaseSolver, Coord, SolverAction
from game.board import VisibleBoardState


class GreedyBestFirstSolver(BaseSolver):
    """Greedy Best-First Search solver using a risk + information-gain heuristic."""

    name = "Greedy Best-First"
    category = "Course Algorithm"
    short_description = (
        "Prioritizes candidate cells via a heuristic combining mine risk and information gain."
    )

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
                reason=f"Greedy: Opening move at center {cell}.",
                is_certain=False,
                is_guess=True,
                states_explored=1,
            )

        unrevealed = state.get_unrevealed_cells(include_flagged=False)
        if not unrevealed:
            unrevealed = state.get_unrevealed_cells(include_flagged=True)

        frontier_vars, constraints = state.get_frontier_constraints()
        # Estimate mine risk per frontier cell from adjacent clues
        cell_risks: Dict[Coord, List[float]] = {v: [] for v in frontier_vars}
        for _, target, nbrs in constraints:
            local_prob = max(0.0, min(1.0, target / len(nbrs)))
            for v in nbrs:
                cell_risks[v].append(local_prob)

        global_density = max(0.0, min(1.0, state.remaining_mines / max(1, len(unrevealed))))

        # Priority queue: (heuristic_score, tie_breaker, cell, est_risk, info_gain)
        heap: List[Tuple[float, float, Coord, float, int]] = []
        evaluated = 0

        for cell in unrevealed:
            evaluated += 1
            if cell in cell_risks and cell_risks[cell]:
                # Conservative risk: max local clue probability, blended slightly with mean
                risks = cell_risks[cell]
                est_risk = 0.7 * max(risks) + 0.3 * (sum(risks) / len(risks))
            else:
                est_risk = global_density

            # Information gain: hidden neighbors that would get a new clue
            info_gain = sum(
                1 for nr, nc in state.get_neighbors(*cell) if state.is_hidden(nr, nc)
            )
            # Lower h(cell) = better candidate
            h_score = est_risk - 0.015 * info_gain
            heapq.heappush(heap, (h_score, self._rng.random(), cell, est_risk, info_gain))

        best_h, _, best_cell, best_risk, best_gain = heapq.heappop(heap)
        return SolverAction(
            action_type="REVEAL",
            cell=best_cell,
            reason=(
                f"Greedy: Best heuristic h={best_h:.3f} at {best_cell} "
                f"(est. risk {best_risk:.1%}, info gain {best_gain})."
            ),
            is_certain=False,
            is_guess=True,
            states_explored=evaluated,
        )
