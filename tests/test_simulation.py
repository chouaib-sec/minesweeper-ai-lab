"""Unit tests for fair benchmarking, metrics aggregation, and chart export."""

from pathlib import Path

from simulation.benchmark import BenchmarkRunner
from simulation.results_manager import ResultsManager
from visualization.charts import generate_comparison_chart


def test_benchmark_fair_comparison_and_export(tmp_path: Path):
    runner = BenchmarkRunner()
    results, summaries = runner.run(
        solver_names=["Random", "Greedy Best-First", "CSP (Backtracking)"],
        difficulty="Easy",
        num_boards=3,
        base_seed=100,
    )

    assert len(results) == 9
    assert len(summaries) == 3
    for s in summaries:
        assert s.games_played == 3
        assert 0.0 <= s.win_rate_pct <= 100.0

    mgr = ResultsManager(output_dir=tmp_path)
    csv_path, json_path = mgr.save_results(results, summaries, prefix="test_bench")
    assert csv_path.exists()
    assert json_path.exists()

    chart_path = generate_comparison_chart(summaries, output_path=tmp_path / "chart.png")
    assert chart_path.exists()
    assert chart_path.stat().st_size > 1000
