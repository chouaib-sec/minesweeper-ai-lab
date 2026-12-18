"""Simulation metrics and aggregation structures for Minesweeper AI Lab."""

from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Dict, List


@dataclass
class SingleGameResult:
    """Recorded outcome for one solver on one seeded board."""

    algorithm: str
    category: str
    difficulty: str
    seed: int
    won: bool
    moves_made: int
    execution_time_s: float
    states_explored: int
    safe_deductions: int
    guesses_made: int

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


@dataclass
class AlgorithmSummary:
    """Aggregated benchmark performance for one algorithm."""

    algorithm: str
    category: str
    difficulty: str
    games_played: int
    wins: int
    win_rate_pct: float
    avg_time_ms: float
    avg_moves: float
    avg_states_explored: float
    avg_deductions: float
    avg_guesses: float
    total_deductions: int
    total_guesses: int

    def to_dict(self) -> Dict[str, object]:
        return asdict(self)


def aggregate_results(results: List[SingleGameResult]) -> List[AlgorithmSummary]:
    """Group per-game results by algorithm and compute summary metrics."""
    grouped: Dict[str, List[SingleGameResult]] = {}
    for res in results:
        grouped.setdefault(res.algorithm, []).append(res)

    summaries: List[AlgorithmSummary] = []
    for algo_name, items in grouped.items():
        n = len(items)
        wins = sum(1 for x in items if x.won)
        total_deductions = sum(x.safe_deductions for x in items)
        total_guesses = sum(x.guesses_made for x in items)
        summaries.append(
            AlgorithmSummary(
                algorithm=algo_name,
                category=items[0].category,
                difficulty=items[0].difficulty,
                games_played=n,
                wins=wins,
                win_rate_pct=(wins / n) * 100.0 if n else 0.0,
                avg_time_ms=(sum(x.execution_time_s for x in items) / n) * 1000.0 if n else 0.0,
                avg_moves=sum(x.moves_made for x in items) / n if n else 0.0,
                avg_states_explored=sum(x.states_explored for x in items) / n if n else 0.0,
                avg_deductions=total_deductions / n if n else 0.0,
                avg_guesses=total_guesses / n if n else 0.0,
                total_deductions=total_deductions,
                total_guesses=total_guesses,
            )
        )
    return summaries
