"""Base solver interface and shared constraint/component utilities.

All seven Minesweeper AI solvers inherit from `BaseSolver` and interact
exclusively with `VisibleBoardState` (never hidden mine locations).
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import deque
from dataclasses import dataclass
import time
from typing import Dict, List, Optional, Set, Tuple

from game.board import GameStatus, VisibleBoardState

Coord = Tuple[int, int]
Constraint = Tuple[Coord, int, List[Coord]]  # (clue_cell, effective_mines, hidden_neighbors)


@dataclass(frozen=True)
class SolverAction:
    """Standardized action and telemetry returned by every solver."""

    action_type: str  # "REVEAL" or "FLAG"
    cell: Coord
    reason: str
    is_certain: bool
    is_guess: bool
    states_explored: int = 0
    execution_time: float = 0.0


class BaseSolver(ABC):
    """Abstract base class for all Minesweeper AI Lab solvers."""

    name: str = "Base Solver"
    category: str = "Baseline"  # "Baseline" | "Course Algorithm" | "External Comparison"
    short_description: str = ""

    def reset(self) -> None:
        """Reset any internal solver state between games."""

    def select_action(self, state: VisibleBoardState) -> SolverAction:
        """Select the next action from the visible board state and time it."""
        start = time.perf_counter()
        action = self._choose_action(state)
        elapsed = time.perf_counter() - start
        return SolverAction(
            action_type=action.action_type,
            cell=action.cell,
            reason=action.reason,
            is_certain=action.is_certain,
            is_guess=action.is_guess,
            states_explored=action.states_explored,
            execution_time=elapsed,
        )

    @abstractmethod
    def _choose_action(self, state: VisibleBoardState) -> SolverAction:
        """Algorithm-specific decision logic using only `VisibleBoardState`."""

    @staticmethod
    def opening_move(state: VisibleBoardState) -> Coord:
        """Deterministic center opening move for fair cross-algorithm comparison."""
        return (state.rows // 2, state.cols // 2)

    @staticmethod
    def decompose_components(
        frontier_vars: List[Coord],
        constraints: List[Constraint],
    ) -> List[Tuple[List[Coord], List[Constraint]]]:
        """Split frontier variables and constraints into independent connected components.

        Two variables are connected if they appear together in at least one
        numerical clue constraint. Solving each component independently yields
        the exact same logical conclusions with exponentially fewer states.
        """
        if not frontier_vars or not constraints:
            return []

        var_to_constraints: Dict[Coord, List[int]] = {v: [] for v in frontier_vars}
        for idx, (_, _, nbrs) in enumerate(constraints):
            for v in nbrs:
                if v in var_to_constraints:
                    var_to_constraints[v].append(idx)

        visited_vars: Set[Coord] = set()
        visited_cons: Set[int] = set()
        components: List[Tuple[List[Coord], List[Constraint]]] = []

        for start_var in frontier_vars:
            if start_var in visited_vars:
                continue
            comp_vars: List[Coord] = []
            comp_cons_idx: List[int] = []
            queue: deque[Coord] = deque([start_var])
            visited_vars.add(start_var)

            while queue:
                v = queue.popleft()
                comp_vars.append(v)
                for c_idx in var_to_constraints.get(v, []):
                    if c_idx not in visited_cons:
                        visited_cons.add(c_idx)
                        comp_cons_idx.append(c_idx)
                        for nbr in constraints[c_idx][2]:
                            if nbr not in visited_vars:
                                visited_vars.add(nbr)
                                queue.append(nbr)

            comp_vars.sort()
            comp_cons = [constraints[i] for i in comp_cons_idx]
            components.append((comp_vars, comp_cons))

        # Solve smaller components first for faster deterministic deductions
        components.sort(key=lambda item: len(item[0]))
        return components

    @staticmethod
    def is_partial_consistent(
        assignment: Dict[Coord, int],
        constraints: List[Constraint],
    ) -> bool:
        """Check whether a partial {cell: 0|1} assignment can still satisfy all clues.

        For each clue constraint `(cell, target, nbrs)`:
        - `assigned_mines <= target` (cannot exceed required mines)
        - `assigned_mines + unassigned >= target` (enough unassigned cells remain)
        """
        for _, target, nbrs in constraints:
            if target < 0 or target > len(nbrs):
                return False
            mines = 0
            unassigned = 0
            for v in nbrs:
                val = assignment.get(v)
                if val is None:
                    unassigned += 1
                elif val == 1:
                    mines += 1
            if mines > target or mines + unassigned < target:
                return False
        return True

    @staticmethod
    def is_ready(state: VisibleBoardState) -> bool:
        return state.status == GameStatus.READY
