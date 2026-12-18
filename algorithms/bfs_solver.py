"""Breadth-First Search (BFS) solver for Minesweeper AI Lab.

Course concept:
    Uses the same partial-assignment search state representation as DFS, but
    explores the search tree level by level using a FIFO queue (`deque`).
    Level `d` assigns the `d`-th frontier variable, pruning inconsistent states
    against visible numerical clues at each level.
"""

from __future__ import annotations

from collections import deque
import random
from typing import Deque, Dict, List, Optional, Tuple

from algorithms.base_solver import BaseSolver, Coord, SolverAction
from game.board import VisibleBoardState


class BFSSolver(BaseSolver):
    """Breadth-First Search solver over frontier mine/safe assignments."""

    name = "BFS"
    category = "Course Algorithm"
    short_description = (
        "Breadth-First Search exploring partial frontier assignments level by level."
    )

    def __init__(
        self,
        max_states_per_component: int = 8000,
        seed: Optional[int] = None,
    ) -> None:
        self.max_states_per_component = max_states_per_component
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
                reason=f"BFS: Opening move at center {cell}.",
                is_certain=True,
                is_guess=False,
                states_explored=1,
            )

        frontier_vars, constraints = state.get_frontier_constraints()
        if not frontier_vars:
            return self._fallback_guess(state, states_explored=1, best_guess=None)

        components = self.decompose_components(frontier_vars, constraints)
        total_states = 0
        best_guess: Optional[Tuple[Coord, float]] = None

        for comp_vars, comp_cons in components:
            n_vars = len(comp_vars)
            # FIFO queue storing (depth, partial_assignment)
            queue: Deque[Tuple[int, Dict[Coord, int]]] = deque([(0, {})])
            solutions: List[Dict[Coord, int]] = []
            explored = 0
            truncated = False

            while queue:
                depth, assignment = queue.popleft()
                explored += 1
                if explored > self.max_states_per_component:
                    truncated = True
                    break

                if depth == n_vars:
                    if self.is_partial_consistent(assignment, comp_cons):
                        solutions.append(assignment)
                    continue

                var = comp_vars[depth]
                for val in (0, 1):
                    next_assign = dict(assignment)
                    next_assign[var] = val
                    if self.is_partial_consistent(next_assign, comp_cons):
                        queue.append((depth + 1, next_assign))

            total_states += explored

            if solutions and not truncated:
                for v in comp_vars:
                    mine_count = sum(sol[v] for sol in solutions)
                    if mine_count == 0:
                        return SolverAction(
                            action_type="REVEAL",
                            cell=v,
                            reason=(
                                f"BFS: Level-by-level search ({len(solutions)} valid states) "
                                f"proves {v} is safe."
                            ),
                            is_certain=True,
                            is_guess=False,
                            states_explored=total_states,
                        )
                    if mine_count == len(solutions):
                        return SolverAction(
                            action_type="FLAG",
                            cell=v,
                            reason=(
                                f"BFS: Level-by-level search ({len(solutions)} valid states) "
                                f"proves {v} is a mine."
                            ),
                            is_certain=True,
                            is_guess=False,
                            states_explored=total_states,
                        )

            if solutions:
                for v in comp_vars:
                    rate = sum(sol[v] for sol in solutions) / len(solutions)
                    if best_guess is None or rate < best_guess[1]:
                        best_guess = (v, rate)

        return self._fallback_guess(state, total_states, best_guess)

    def _fallback_guess(
        self,
        state: VisibleBoardState,
        states_explored: int,
        best_guess: Optional[Tuple[Coord, float]],
    ) -> SolverAction:
        if best_guess is not None:
            cell, rate = best_guess
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=(
                    f"BFS: No forced assignment; guessing {cell} "
                    f"(estimated mine frequency {rate:.1%})."
                ),
                is_certain=False,
                is_guess=True,
                states_explored=states_explored,
            )

        candidates = state.get_unrevealed_cells(include_flagged=False)
        cell = self._rng.choice(candidates)
        return SolverAction(
            action_type="REVEAL",
            cell=cell,
            reason=f"BFS: No frontier deduction available; guessing {cell}.",
            is_certain=False,
            is_guess=True,
            states_explored=states_explored,
        )
