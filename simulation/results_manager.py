"""CSV and JSON persistence for simulation results."""

from __future__ import annotations

import csv
from datetime import datetime
import json
from pathlib import Path
from typing import List, Tuple

from simulation.metrics import AlgorithmSummary, SingleGameResult


class ResultsManager:
    """Saves and loads benchmark results to CSV and JSON files."""

    def __init__(self, output_dir: Optional[Path] = None) -> None:
        self.output_dir = output_dir or (Path(__file__).resolve().parent.parent / "results")
        self.output_dir.mkdir(parents=True, exist_ok=True)

    def save_results(
        self,
        results: List[SingleGameResult],
        summaries: List[AlgorithmSummary],
        prefix: str = "benchmark",
    ) -> Tuple[Path, Path]:
        """Save per-game results to CSV and full report (games + summary) to JSON."""
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_path = self.output_dir / f"{prefix}_{timestamp}.csv"
        json_path = self.output_dir / f"{prefix}_{timestamp}.json"

        if results:
            fieldnames = list(results[0].to_dict().keys())
            with csv_path.open("w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fieldnames)
                writer.writeheader()
                for item in results:
                    writer.writerow(item.to_dict())

        payload = {
            "generated_at": datetime.now().isoformat(),
            "summaries": [s.to_dict() for s in summaries],
            "games": [r.to_dict() for r in results],
        }
        with json_path.open("w", encoding="utf-8") as f:
            json.dump(payload, f, indent=2)

        return csv_path, json_path
