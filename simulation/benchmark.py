"""Fair multi-board benchmark runner for Minesweeper AI Lab."""

from __future__ import annotations

from typing import Callable, List, Optional, Tuple

from algorithms import create_solver
from game.board import GameStatus
from game.game_engine import GameEngine
from simulation.metrics import AlgorithmSummary, SingleGameResult, aggregate_results

ProgressCallback = Callable[[int, int, str, int], None]


class BenchmarkRunner:
    """Runs multiple solvers across identical seeded Minesweeper boards."""

    def run(
        self,
        solver_names: List[str],
        difficulty: str = "Easy",
        num_boards: int = 10,
        base_seed: int = 42,
        progress_callback: Optional[ProgressCallback] = None,
    ) -> Tuple[List[SingleGameResult], List[AlgorithmSummary]]:
        """Execute fair simulations across `num_boards` identical seeds."""
        if num_boards <= 0:
            raise ValueError("num_boards must be positive.")
        if not solver_names:
            raise ValueError("At least one solver must be selected.")

        seeds = [base_seed + i for i in range(num_boards)]
        total_runs = len(solver_names) * num_boards
        completed = 0
        results: List[SingleGameResult] = []

        for name in solver_names:
            for board_idx, seed in enumerate(seeds):
                solver = create_solver(name, seed=seed)
                engine = GameEngine(difficulty=difficulty, seed=seed)
                stats = engine.run_to_completion(solver)

                results.append(
                    SingleGameResult(
                        algorithm=solver.name,
                        category=solver.category,
                        difficulty=difficulty,
                        seed=seed,
                        won=(stats.result == GameStatus.WON),
                        moves_made=stats.moves_made,
                        execution_time_s=stats.total_time,
                        states_explored=stats.total_states_explored,
                        safe_deductions=stats.safe_deductions,
                        guesses_made=stats.guesses_made,
                    )
                )
                completed += 1
                if progress_callback is not None:
                    progress_callback(completed, total_runs, solver.name, board_idx + 1)

        summaries = aggregate_results(results)
        return results, summaries
