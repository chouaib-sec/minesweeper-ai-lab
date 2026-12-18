"""Propositional Logic & Resolution by Refutation solver for Minesweeper AI Lab.

Course concept (Résolution par réfutation):
    - Each hidden frontier cell (r, c) is modeled as a propositional variable X.
      +X means cell (r, c) contains a mine; -X means cell (r, c) is safe.
    - Each revealed numerical clue is translated into CNF clauses:
        * At most k mines among n neighbors => every (k+1)-subset has at least
          one safe cell: (not X_1 or ... or not X_{k+1}).
        * At least k mines among n neighbors => every (n-k+1)-subset has at
          least one mine: (X_1 or ... or X_{n-k+1}).
    - To prove a cell X is SAFE (KB |= not X), we negate the goal (+X), add it
      to KB, and apply the resolution rule to derive the empty clause (□).
    - To prove a cell X is a MINE (KB |= X), we add (-X) to KB and check if
      resolution derives the empty clause (□).
"""

from __future__ import annotations

from itertools import combinations
import random
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

from algorithms.base_solver import BaseSolver, Constraint, Coord, SolverAction
from game.board import VisibleBoardState

Literal = int  # +id for mine, -id for safe
Clause = FrozenSet[Literal]


class ResolutionSolver(BaseSolver):
    """Logical reasoning solver using CNF clauses and Resolution by Refutation."""

    name = "Resolution (Refutation)"
    category = "Course Algorithm"
    short_description = (
        "Propositional logic CNF encoding with Resolution by Refutation (□ derivation)."
    )

    def __init__(
        self,
        max_resolution_steps: int = 1500,
        seed: Optional[int] = None,
    ) -> None:
        self.max_resolution_steps = max_resolution_steps
        self._seed = seed
        self._rng = random.Random(seed)

    def reset(self) -> None:
        self._rng = random.Random(self._seed)

    @staticmethod
    def _build_cnf_kb(
        comp_vars: List[Coord],
        comp_cons: List[Constraint],
    ) -> Tuple[Dict[Coord, int], Set[Clause]]:
        """Translate Minesweeper clue constraints into a CNF knowledge base."""
        var_to_id: Dict[Coord, int] = {v: i + 1 for i, v in enumerate(comp_vars)}
        kb: Set[Clause] = set()

        for _, target, nbrs in comp_cons:
            n = len(nbrs)
            ids = [var_to_id[v] for v in nbrs]

            if target <= 0:
                # All neighbors must be safe: unit clauses (-id)
                for vid in ids:
                    kb.add(frozenset({-vid}))
                continue
            if target >= n:
                # All neighbors must be mines: unit clauses (+id)
                for vid in ids:
                    kb.add(frozenset({vid}))
                continue

            # At most `target` mines => every (target + 1) subset has >= 1 safe cell
            for subset in combinations(ids, target + 1):
                kb.add(frozenset(-vid for vid in subset))

            # At least `target` mines => every (n - target + 1) subset has >= 1 mine
            for subset in combinations(ids, n - target + 1):
                kb.add(frozenset(vid for vid in subset))

        return var_to_id, kb

    def _refute(self, kb: Set[Clause], negated_goal: Clause) -> Tuple[bool, int]:
        """Run Resolution by Refutation on (KB union {negated_goal}).

        Uses Set-of-Support + unit-preference resolution to derive the empty
        clause `frozenset()` if and only if KB logically entails the goal.
        Returns `(refuted, resolution_steps)`.
        """
        clauses: Set[Clause] = set(kb)
        clauses.add(negated_goal)
        if frozenset() in clauses:
            return True, 1

        # Set of support starts with the negated goal and any existing unit clauses
        sos: List[Clause] = [negated_goal] + [c for c in kb if len(c) == 1]
        processed: Set[Clause] = set()
        steps = 0

        # Sort support by shortest clause first (unit preference)
        while sos and steps < self.max_resolution_steps:
            sos.sort(key=len)
            c1 = sos.pop(0)
            if c1 in processed:
                continue
            processed.add(c1)

            # Resolve c1 against clauses in KB (focusing on unit/short clauses first)
            candidates = sorted(clauses, key=len)
            for c2 in candidates:
                if c1 == c2:
                    continue
                for lit in c1:
                    if -lit in c2:
                        steps += 1
                        resolvent = (c1 - {lit}) | (c2 - {-lit})
                        # Skip tautologies (containing both x and -x)
                        if any(-r in resolvent for r in resolvent):
                            continue
                        if len(resolvent) == 0:
                            return True, steps
                        if resolvent not in clauses:
                            clauses.add(resolvent)
                            sos.append(resolvent)
                        if steps >= self.max_resolution_steps:
                            return False, steps
        return False, steps

    def _choose_action(self, state: VisibleBoardState) -> SolverAction:
        if self.is_ready(state):
            cell = self.opening_move(state)
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=f"Resolution: Opening move at center {cell}.",
                is_certain=True,
                is_guess=False,
                states_explored=1,
            )

        frontier_vars, constraints = state.get_frontier_constraints()
        if not frontier_vars:
            return self._fallback_guess(state, total_steps=1)

        components = self.decompose_components(frontier_vars, constraints)
        total_steps = 0

        for comp_vars, comp_cons in components:
            var_to_id, kb = self._build_cnf_kb(comp_vars, comp_cons)

            # Test each variable for provable safety: KB |= -X  <=>  KB + {+X} |- □
            for cell in comp_vars:
                vid = var_to_id[cell]
                refuted, steps = self._refute(kb, frozenset({vid}))
                total_steps += steps
                if refuted:
                    return SolverAction(
                        action_type="REVEAL",
                        cell=cell,
                        reason=(
                            f"Resolution: Refutation derived □ from assuming mine at {cell}; "
                            f"{cell} is logically safe."
                        ),
                        is_certain=True,
                        is_guess=False,
                        states_explored=total_steps,
                    )

            # Test each variable for provable mine: KB |= +X  <=>  KB + {-X} |- □
            for cell in comp_vars:
                vid = var_to_id[cell]
                refuted, steps = self._refute(kb, frozenset({-vid}))
                total_steps += steps
                if refuted:
                    return SolverAction(
                        action_type="FLAG",
                        cell=cell,
                        reason=(
                            f"Resolution: Refutation derived □ from assuming safe at {cell}; "
                            f"{cell} must be a mine."
                        ),
                        is_certain=True,
                        is_guess=False,
                        states_explored=total_steps,
                    )

        return self._fallback_guess(state, total_steps=total_steps)

    def _fallback_guess(self, state: VisibleBoardState, total_steps: int) -> SolverAction:
        # Pick lowest local clue-ratio cell as an explicitly labeled guess
        _, constraints = state.get_frontier_constraints()
        best_cell: Optional[Coord] = None
        best_risk = float("inf")
        for _, target, nbrs in constraints:
            risk = target / len(nbrs)
            for cell in nbrs:
                if risk < best_risk:
                    best_risk = risk
                    best_cell = cell

        if best_cell is None:
            candidates = state.get_unrevealed_cells(include_flagged=False)
            best_cell = self._rng.choice(candidates)
            reason = f"Resolution: No refutation possible; guessing {best_cell}."
        else:
            reason = (
                f"Resolution: No refutation derived □; guessing lowest local risk "
                f"cell {best_cell} (~{best_risk:.1%})."
            )

        return SolverAction(
            action_type="REVEAL",
            cell=best_cell,
            reason=reason,
            is_certain=False,
            is_guess=True,
            states_explored=max(1, total_steps),
        )
