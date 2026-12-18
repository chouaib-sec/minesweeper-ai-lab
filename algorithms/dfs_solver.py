"""Depth-First Search (DFS) solver for Minesweeper AI Lab.

Course concept:
    Explores the search tree of partial mine/safe assignments for frontier
    cells using Depth-First Search (LIFO stack / backtracking). Each branch
    assigns a frontier variable to Safe (0) or Mine (1), checks consistency
    against visible numerical clues, and prunes inconsistent branches early.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Tuple

from algorithms.base_solver import BaseSolver, Coord, SolverAction
from game.board import VisibleBoardState


class DFSSolver(BaseSolver):
    """Depth-First Search solver over frontier mine/safe assignments."""

    name = "DFS"
    category = "Course Algorithm"
    short_description = (
        "Depth-First Search exploring partial frontier assignments with branch pruning."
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
                reason=f"DFS: Opening move at center {cell}.",
                is_certain=True,
                is_guess=False,
                states_explored=1,
            )

        frontier_vars, constraints = state.get_frontier_constraints()
        if not frontier_vars:
            return self._fallback_guess(state, states_explored=1, best_guess=None)

        components = self.decompose_components(frontier_vars, constraints)
        total_states = 0
        best_guess: Optional[Tuple[Coord, float]] = None  # (cell, empirical_mine_rate)

        for comp_vars, comp_cons in components:
            n_vars = len(comp_vars)
            # Explicit LIFO stack storing (var_index, partial_assignment)
            stack: List[Tuple[int, Dict[Coord, int]]] = [(0, {})]
            solutions: List[Dict[Coord, int]] = []
            explored = 0
            truncated = False

            while stack:
                idx, assignment = stack.pop()
                explored += 1
                if explored > self.max_states_per_component:
                    truncated = True
                    break

                if idx == n_vars:
                    if self.is_partial_consistent(assignment, comp_cons):
                        solutions.append(assignment)
                    continue

                var = comp_vars[idx]
                # Push Mine (1) then Safe (0) so Safe (0) is explored first (LIFO)
                for val in (1, 0):
                    next_assign = dict(assignment)
                    next_assign[var] = val
                    if self.is_partial_consistent(next_assign, comp_cons):
                        stack.append((idx + 1, next_assign))

            total_states += explored

            if solutions and not truncated:
                # Check for forced assignments across ALL valid configurations
                for v in comp_vars:
                    mine_count = sum(sol[v] for sol in solutions)
                    if mine_count == 0:
                        return SolverAction(
                            action_type="REVEAL",
                            cell=v,
                            reason=(
                                f"DFS: Exhaustive search ({len(solutions)} valid assignments) "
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
                                f"DFS: Exhaustive search ({len(solutions)} valid assignments) "
                                f"proves {v} is a mine."
                            ),
                            is_certain=True,
                            is_guess=False,
                            states_explored=total_states,
                        )

            # Track lowest-risk cell from explored solutions for fallback guess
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
                    f"DFS: No guaranteed move; guessing {cell} "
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
            reason=f"DFS: No frontier deduction available; guessing {cell}.",
            is_certain=False,
            is_guess=True,
            states_explored=states_explored,
        )
