"""AI solver registry for Minesweeper AI Lab."""

from typing import Dict, List, Type

from algorithms.base_solver import BaseSolver
from algorithms.bfs_solver import BFSSolver
from algorithms.csp_solver import CSPSolver
from algorithms.dfs_solver import DFSSolver
from algorithms.greedy_solver import GreedyBestFirstSolver
from algorithms.random_solver import RandomSolver
from algorithms.resolution_solver import ResolutionSolver
from algorithms.simulated_annealing_solver import SimulatedAnnealingSolver

ALL_SOLVER_CLASSES: List[Type[BaseSolver]] = [
    RandomSolver,
    DFSSolver,
    BFSSolver,
    ResolutionSolver,
    GreedyBestFirstSolver,
    SimulatedAnnealingSolver,
    CSPSolver,
]

SOLVER_REGISTRY: Dict[str, Type[BaseSolver]] = {
    cls.name: cls for cls in ALL_SOLVER_CLASSES
}


def create_solver(name: str, seed: int | None = None) -> BaseSolver:
    """Instantiate a solver by display name."""
    cls = SOLVER_REGISTRY[name]
    try:
        return cls(seed=seed)  # type: ignore[call-arg]
    except TypeError:
        return cls()


__all__ = [
    "BaseSolver",
    "RandomSolver",
    "DFSSolver",
    "BFSSolver",
    "ResolutionSolver",
    "GreedyBestFirstSolver",
    "SimulatedAnnealingSolver",
    "CSPSolver",
    "ALL_SOLVER_CLASSES",
    "SOLVER_REGISTRY",
    "create_solver",
]
