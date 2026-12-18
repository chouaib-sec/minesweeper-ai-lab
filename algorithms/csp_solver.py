"""CSP (Constraint Satisfaction Problem) solver with Constraint Propagation and Backtracking.

External comparison algorithm:
    - Variables: hidden frontier cells with domain {0 (Safe), 1 (Mine)}.
    - Constraints: sum(neighbors) == effective_mines.
    - Phase 1 — Constraint Propagation:
        * Single-constraint unit propagation (target == 0 or target == |vars|).
        * Coupled-constraint subset propagation: if S1 subset S2, then
          S2 \\ S1 has (target2 - target1) mines.
    - Phase 2 — Backtracking with MRV (Minimum Remaining Values / most-constrained
      variable ordering) and forward-checking per connected component.
    - Identifies guaranteed safe/mine cells when all valid solutions agree;
      otherwise performs a clearly labeled minimum-probability guess.
"""

from __future__ import annotations

import random
from typing import Dict, List, Optional, Set, Tuple

from algorithms.base_solver import BaseSolver, Constraint, Coord, SolverAction
from game.board import VisibleBoardState


class CSPSolver(BaseSolver):
    """CSP solver using Constraint Propagation + MRV Backtracking."""

    name = "CSP (Backtracking)"
    category = "External Comparison"
    short_description = (
        "Constraint propagation (unit + subset rules) and MRV backtracking over domains."
    )

    def __init__(
        self,
        max_states_per_component: int = 12000,
        seed: Optional[int] = None,
    ) -> None:
        self.max_states_per_component = max_states_per_component
        self._seed = seed
        self._rng = random.Random(seed)

    def reset(self) -> None:
        self._rng = random.Random(self._seed)

    @staticmethod
    def _propagate_constraints(
        constraints: List[Constraint],
    ) -> Tuple[Set[Coord], Set[Coord], int]:
        """Iteratively apply unit and subset-difference constraint propagation.

        Returns:
            `(safe_cells, mine_cells, propagation_steps)`
        """
        safe: Set[Coord] = set()
        mines: Set[Coord] = set()
        steps = 0

        # Represent active constraints as mutable [set(vars), target]
        active: List[Tuple[Set[Coord], int]] = [
            (set(nbrs), target) for _, target, nbrs in constraints
        ]

        changed = True
        while changed:
            changed = False
            new_active: List[Tuple[Set[Coord], int]] = []

            for var_set, target in active:
                steps += 1
                # Apply known assignments
                reduced = set()
                adj_target = target
                for v in var_set:
                    if v in mines:
                        adj_target -= 1
                    elif v not in safe:
                        reduced.add(v)

                if not reduced:
                    continue
                if adj_target <= 0:
                    safe.update(reduced)
                    changed = True
                    continue
                if adj_target >= len(reduced):
                    mines.update(reduced)
                    changed = True
                    continue
                new_active.append((reduced, adj_target))

            active = new_active

            # Subset-difference propagation: if A subset B => (B \ A) has (tB - tA) mines
            n = len(active)
            for i in range(n):
                s1, t1 = active[i]
                for j in range(n):
                    if i == j:
                        continue
                    s2, t2 = active[j]
                    if s1 < s2:  # strict subset
                        diff = s2 - s1
                        dt = t2 - t1
                        steps += 1
                        if dt == 0:
                            safe.update(diff)
                            changed = True
                        elif dt == len(diff):
                            mines.update(diff)
                            changed = True

        return safe, mines, steps

    def _backtrack_component(
        self,
        comp_vars: List[Coord],
        comp_cons: List[Constraint],
    ) -> Tuple[List[Dict[Coord, int]], int, bool]:
        """Solve a connected component via MRV-ordered backtracking."""
        # Order variables by degree (most constrained first = MRV-like heuristic)
        degree: Dict[Coord, int] = {v: 0 for v in comp_vars}
        for _, _, nbrs in comp_cons:
            for v in nbrs:
                if v in degree:
                    degree[v] += 1
        ordered_vars = sorted(comp_vars, key=lambda v: degree[v], reverse=True)

        solutions: List[Dict[Coord, int]] = []
        explored = 0
        truncated = False

        def backtrack(idx: int, assignment: Dict[Coord, int]) -> None:
            nonlocal explored, truncated
            if truncated:
                return
            explored += 1
            if explored > self.max_states_per_component:
                truncated = True
                return

            if idx == len(ordered_vars):
                if self.is_partial_consistent(assignment, comp_cons):
                    solutions.append(dict(assignment))
                return

            var = ordered_vars[idx]
            for val in (0, 1):
                assignment[var] = val
                if self.is_partial_consistent(assignment, comp_cons):
                    backtrack(idx + 1, assignment)
                del assignment[var]

        backtrack(0, {})
        return solutions, explored, truncated

    def _choose_action(self, state: VisibleBoardState) -> SolverAction:
        if self.is_ready(state):
            cell = self.opening_move(state)
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=f"CSP: Opening move at center {cell}.",
                is_certain=True,
                is_guess=False,
                states_explored=1,
            )

        frontier_vars, constraints = state.get_frontier_constraints()
        if not frontier_vars:
            return self._probability_guess(state, states_explored=1, best_prob=None)

        # Phase 1: Constraint Propagation
        safe_cells, mine_cells, prop_steps = self._propagate_constraints(constraints)
        if safe_cells:
            cell = sorted(safe_cells)[0]
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=(
                    f"CSP: Constraint propagation reduced domains and proved {cell} is safe."
                ),
                is_certain=True,
                is_guess=False,
                states_explored=prop_steps,
            )
        if mine_cells:
            cell = sorted(mine_cells)[0]
            return SolverAction(
                action_type="FLAG",
                cell=cell,
                reason=(
                    f"CSP: Constraint propagation reduced domains and proved {cell} is a mine."
                ),
                is_certain=True,
                is_guess=False,
                states_explored=prop_steps,
            )

        # Phase 2: Backtracking over connected components
        components = self.decompose_components(frontier_vars, constraints)
        total_states = prop_steps
        best_prob: Optional[Tuple[Coord, float]] = None

        for comp_vars, comp_cons in components:
            solutions, explored, truncated = self._backtrack_component(comp_vars, comp_cons)
            total_states += explored

            if solutions and not truncated:
                for v in comp_vars:
                    mine_count = sum(sol[v] for sol in solutions)
                    if mine_count == 0:
                        return SolverAction(
                            action_type="REVEAL",
                            cell=v,
                            reason=(
                                f"CSP: Backtracking ({len(solutions)} consistent assignments) "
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
                                f"CSP: Backtracking ({len(solutions)} consistent assignments) "
                                f"proves {v} is a mine."
                            ),
                            is_certain=True,
                            is_guess=False,
                            states_explored=total_states,
                        )

            if solutions:
                for v in comp_vars:
                    prob = sum(sol[v] for sol in solutions) / len(solutions)
                    if best_prob is None or prob < best_prob[1]:
                        best_prob = (v, prob)

        return self._probability_guess(state, total_states, best_prob)

    def _probability_guess(
        self,
        state: VisibleBoardState,
        states_explored: int,
        best_prob: Optional[Tuple[Coord, float]],
    ) -> SolverAction:
        if best_prob is not None:
            cell, prob = best_prob
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=(
                    f"CSP: Ambiguous frontier; probability-based guess {cell} "
                    f"(P(mine) = {prob:.1%})."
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
            reason=f"CSP: No frontier constraints; guessing {cell}.",
            is_certain=False,
            is_guess=True,
            states_explored=states_explored,
        )
