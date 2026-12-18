"""Simulated Annealing (Recuit simulé) solver for Minesweeper AI Lab.

Course concept:
    - State `s`: binary mine/safe assignment to frontier cells.
    - Objective / Energy function `E(s)`: total constraint violation across all
      visible numerical clues: sum(|assigned_mines(clue) - target(clue)|).
      `E(s) = 0` means all visible clues are satisfied.
    - Neighbor generation: flip the assignment of one random frontier cell.
    - Acceptance rule (Metropolis): accept if delta_E <= 0, otherwise accept
      with probability exp(-delta_E / T).
    - Cooling schedule: T <- alpha * T.
    - Clearly distinguishes estimated solutions from guaranteed deductions:
      Simulated Annealing is stochastic and never marks a move as certain.
"""

from __future__ import annotations

import math
import random
from typing import Dict, List, Optional, Tuple

from algorithms.base_solver import BaseSolver, Constraint, Coord, SolverAction
from game.board import VisibleBoardState


class SimulatedAnnealingSolver(BaseSolver):
    """Simulated Annealing (Recuit simulé) solver over frontier configurations."""

    name = "Simulated Annealing"
    category = "Course Algorithm"
    short_description = (
        "Stochastic optimization minimizing clue violations via Metropolis cooling."
    )

    def __init__(
        self,
        initial_temp: float = 2.5,
        cooling_rate: float = 0.96,
        min_temp: float = 0.05,
        steps_per_temp: int = 8,
        restarts: int = 4,
        seed: Optional[int] = None,
    ) -> None:
        self.initial_temp = initial_temp
        self.cooling_rate = cooling_rate
        self.min_temp = min_temp
        self.steps_per_temp = steps_per_temp
        self.restarts = restarts
        self._seed = seed
        self._rng = random.Random(seed)

    def reset(self) -> None:
        self._rng = random.Random(self._seed)

    @staticmethod
    def _energy(assignment: Dict[Coord, int], constraints: List[Constraint]) -> int:
        """Objective function E(s): sum of absolute clue violations."""
        total_violation = 0
        for _, target, nbrs in constraints:
            mines = sum(assignment[v] for v in nbrs)
            total_violation += abs(mines - target)
        return total_violation

    def _anneal_component(
        self,
        comp_vars: List[Coord],
        comp_cons: List[Constraint],
    ) -> Tuple[Dict[Coord, float], int, int]:
        """Run Simulated Annealing on one component and return mine frequencies."""
        mine_hits: Dict[Coord, int] = {v: 0 for v in comp_vars}
        best_energy_overall = float("inf")
        best_configs: List[Dict[Coord, int]] = []
        states_explored = 0

        for _ in range(self.restarts):
            current = {v: self._rng.choice((0, 1)) for v in comp_vars}
            current_e = self._energy(current, comp_cons)
            states_explored += 1

            best_local_e = current_e
            best_local = dict(current)

            temp = self.initial_temp
            while temp > self.min_temp:
                for _ in range(self.steps_per_temp):
                    var = self._rng.choice(comp_vars)
                    candidate = dict(current)
                    candidate[var] = 1 - candidate[var]
                    cand_e = self._energy(candidate, comp_cons)
                    states_explored += 1

                    delta_e = cand_e - current_e
                    if delta_e <= 0 or self._rng.random() < math.exp(-delta_e / temp):
                        current = candidate
                        current_e = cand_e
                        if current_e < best_local_e:
                            best_local_e = current_e
                            best_local = dict(current)
                            if best_local_e == 0:
                                break
                if best_local_e == 0:
                    break
                temp *= self.cooling_rate

            if best_local_e < best_energy_overall:
                best_energy_overall = best_local_e
                best_configs = [best_local]
            elif best_local_e == best_energy_overall:
                best_configs.append(best_local)

        for cfg in best_configs:
            for v, val in cfg.items():
                mine_hits[v] += val

        n_cfg = max(1, len(best_configs))
        mine_rates = {v: mine_hits[v] / n_cfg for v in comp_vars}
        return mine_rates, int(best_energy_overall), states_explored

    def _choose_action(self, state: VisibleBoardState) -> SolverAction:
        if self.is_ready(state):
            cell = self.opening_move(state)
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=f"Simulated Annealing: Opening move at center {cell}.",
                is_certain=False,
                is_guess=True,
                states_explored=1,
            )

        frontier_vars, constraints = state.get_frontier_constraints()
        if not frontier_vars:
            candidates = state.get_unrevealed_cells(include_flagged=False)
            cell = self._rng.choice(candidates)
            return SolverAction(
                action_type="REVEAL",
                cell=cell,
                reason=f"Simulated Annealing: No frontier clues; guessing {cell}.",
                is_certain=False,
                is_guess=True,
                states_explored=1,
            )

        components = self.decompose_components(frontier_vars, constraints)
        total_states = 0
        best_cell: Optional[Coord] = None
        best_rate = float("inf")
        best_energy = 0

        for comp_vars, comp_cons in components:
            rates, energy, explored = self._anneal_component(comp_vars, comp_cons)
            total_states += explored
            for v, rate in rates.items():
                if rate < best_rate:
                    best_rate = rate
                    best_cell = v
                    best_energy = energy

        assert best_cell is not None
        return SolverAction(
            action_type="REVEAL",
            cell=best_cell,
            reason=(
                f"Simulated Annealing: Estimated safest cell {best_cell} "
                f"(mine rate {best_rate:.1%}, best energy E={best_energy})."
            ),
            is_certain=False,
            is_guess=True,
            states_explored=total_states,
        )
