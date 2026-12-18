"""Benchmark & Comparison view inside the Pygame desktop application."""

from __future__ import annotations

from pathlib import Path
import threading
from typing import Dict, List, Optional, Tuple

import pygame

from algorithms import ALL_SOLVER_CLASSES
from interface import theme
from simulation.benchmark import BenchmarkRunner
from simulation.metrics import AlgorithmSummary, SingleGameResult
from simulation.results_manager import ResultsManager
from visualization.charts import generate_comparison_chart


class BenchmarkView:
    """Interactive experimental mode for running multi-board benchmarks and viewing charts."""

    def __init__(self, rect: pygame.Rect) -> None:
        self.rect = rect
        self.selected_algos: Dict[str, bool] = {
            cls.name: True for cls in ALL_SOLVER_CLASSES
        }
        self.difficulty: str = "Easy"
        self.num_boards: int = 10
        self.base_seed: int = 42

        self._running = False
        self._progress: Tuple[int, int, str, int] = (0, 1, "", 0)
        self._summaries: List[AlgorithmSummary] = []
        self._results: List[SingleGameResult] = []
        self._chart_surface: Optional[pygame.Surface] = None
        self._status_msg: str = "Select algorithms and click 'Run Benchmark'."

        self._algo_rects: List[Tuple[str, pygame.Rect]] = []
        self._diff_rects: List[Tuple[str, pygame.Rect]] = []
        self._count_rects: List[Tuple[int, pygame.Rect]] = []
        self._run_btn_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)
        self._seed_btn_rect: pygame.Rect = pygame.Rect(0, 0, 0, 0)

    def update_rect(self, rect: pygame.Rect) -> None:
        self.rect = rect

    def handle_click(self, pos: Tuple[int, int]) -> None:
        if self._running:
            return
        for name, r in self._algo_rects:
            if r.collidepoint(pos):
                self.selected_algos[name] = not self.selected_algos[name]
                return
        for diff, r in self._diff_rects:
            if r.collidepoint(pos):
                self.difficulty = diff
                return
        for cnt, r in self._count_rects:
            if r.collidepoint(pos):
                self.num_boards = cnt
                return
        if self._seed_btn_rect.collidepoint(pos):
            self.base_seed += 100
            return
        if self._run_btn_rect.collidepoint(pos):
            self._start_benchmark()

    def _start_benchmark(self) -> None:
        chosen = [name for name, on in self.selected_algos.items() if on]
        if not chosen:
            self._status_msg = "Please select at least one algorithm."
            return

        self._running = True
        self._progress = (0, len(chosen) * self.num_boards, chosen[0], 0)
        self._status_msg = "Running fair seeded simulations..."

        def worker() -> None:
            try:
                runner = BenchmarkRunner()
                results, summaries = runner.run(
                    solver_names=chosen,
                    difficulty=self.difficulty,
                    num_boards=self.num_boards,
                    base_seed=self.base_seed,
                    progress_callback=lambda c, t, s, b: setattr(
                        self, "_progress", (c, t, s, b)
                    ),
                )
                mgr = ResultsManager()
                csv_p, json_p = mgr.save_results(
                    results, summaries, prefix=f"benchmark_{self.difficulty.lower()}"
                )
                chart_p: Path = generate_comparison_chart(summaries)
                loaded = pygame.image.load(str(chart_p))
                self._results = results
                self._summaries = summaries
                self._chart_surface = loaded
                self._status_msg = f"Saved: {csv_p.name} & {json_p.name}"
            except Exception as exc:  # pragma: no cover - defensive UI guard
                self._status_msg = f"Benchmark error: {exc}"
            finally:
                self._running = False

        threading.Thread(target=worker, daemon=True).start()

    def draw(
        self,
        surface: pygame.Surface,
        font_header: pygame.font.Font,
        font_title: pygame.font.Font,
        font_small: pygame.font.Font,
    ) -> None:
        # Left config column
        left_w = 320
        left_rect = pygame.Rect(self.rect.x, self.rect.y, left_w, self.rect.height)
        right_rect = pygame.Rect(
            self.rect.x + left_w + 14,
            self.rect.y,
            self.rect.width - left_w - 14,
            self.rect.height,
        )
        theme.draw_rounded_rect(surface, left_rect, theme.BG_PANEL, theme.BORDER, radius=10)
        theme.draw_rounded_rect(surface, right_rect, theme.BG_PANEL, theme.BORDER, radius=10)

        x = left_rect.x + 16
        y = left_rect.y + 14
        surface.blit(
            font_header.render("Experiment Setup", True, theme.TEXT_PRIMARY), (x, y)
        )
        y += 32

        surface.blit(font_small.render("ALGORITHMS", True, theme.TEXT_MUTED), (x, y))
        y += 20
        self._algo_rects.clear()
        for cls in ALL_SOLVER_CLASSES:
            r = pygame.Rect(x, y, left_w - 32, 30)
            on = self.selected_algos.get(cls.name, False)
            theme.draw_rounded_rect(
                surface,
                r,
                (28, 44, 68) if on else theme.BG_CARD,
                theme.ACCENT_BLUE if on else theme.BORDER,
                radius=6,
            )
            box = pygame.Rect(r.x + 8, r.y + 7, 16, 16)
            pygame.draw.rect(
                surface,
                theme.ACCENT_BLUE if on else theme.TEXT_MUTED,
                box,
                width=0 if on else 1,
                border_radius=3,
            )
            lbl = font_small.render(cls.name, True, theme.TEXT_PRIMARY)
            surface.blit(lbl, (r.x + 32, r.y + 7))
            self._algo_rects.append((cls.name, r))
            y += 35

        y += 8
        surface.blit(font_small.render("DIFFICULTY", True, theme.TEXT_MUTED), (x, y))
        y += 20
        self._diff_rects.clear()
        btn_w = (left_w - 44) // 3
        for idx, diff in enumerate(("Easy", "Medium", "Hard")):
            r = pygame.Rect(x + idx * (btn_w + 6), y, btn_w, 30)
            active = self.difficulty == diff
            theme.draw_rounded_rect(
                surface,
                r,
                (28, 44, 68) if active else theme.BG_CARD,
                theme.ACCENT_BLUE if active else theme.BORDER,
                radius=6,
            )
            t = font_small.render(diff, True, theme.TEXT_PRIMARY)
            surface.blit(t, t.get_rect(center=r.center))
            self._diff_rects.append((diff, r))
        y += 42

        surface.blit(font_small.render("TEST BOARDS", True, theme.TEXT_MUTED), (x, y))
        y += 20
        self._count_rects.clear()
        cnt_w = (left_w - 50) // 4
        for idx, cnt in enumerate((5, 10, 20, 30)):
            r = pygame.Rect(x + idx * (cnt_w + 6), y, cnt_w, 30)
            active = self.num_boards == cnt
            theme.draw_rounded_rect(
                surface,
                r,
                (28, 44, 68) if active else theme.BG_CARD,
                theme.ACCENT_BLUE if active else theme.BORDER,
                radius=6,
            )
            t = font_small.render(str(cnt), True, theme.TEXT_PRIMARY)
            surface.blit(t, t.get_rect(center=r.center))
            self._count_rects.append((cnt, r))
        y += 42

        self._seed_btn_rect = pygame.Rect(x, y, left_w - 32, 30)
        theme.draw_rounded_rect(
            surface, self._seed_btn_rect, theme.BG_CARD, theme.BORDER, radius=6
        )
        seed_t = font_small.render(
            f"Base Seed: {self.base_seed} (Click to rotate)", True, theme.TEXT_SECONDARY
        )
        surface.blit(seed_t, seed_t.get_rect(center=self._seed_btn_rect.center))
        y += 44

        self._run_btn_rect = pygame.Rect(x, y, left_w - 32, 38)
        btn_fill = theme.TEXT_MUTED if self._running else theme.ACCENT_BLUE
        theme.draw_rounded_rect(surface, self._run_btn_rect, btn_fill, None, radius=8)
        run_lbl = "Running..." if self._running else "Run Benchmark"
        run_t = font_title.render(run_lbl, True, (10, 15, 24))
        surface.blit(run_t, run_t.get_rect(center=self._run_btn_rect.center))
        y += 50

        if self._running:
            comp, tot, sname, bidx = self._progress
            ratio = comp / max(1, tot)
            bar_bg = pygame.Rect(x, y, left_w - 32, 12)
            theme.draw_rounded_rect(surface, bar_bg, theme.BG_CARD, theme.BORDER, radius=6)
            bar_fg = pygame.Rect(x, y, int((left_w - 32) * ratio), 12)
            theme.draw_rounded_rect(surface, bar_fg, theme.ACCENT_GREEN, None, radius=6)
            y += 20
            prog_t = font_small.render(
                f"{sname} — board {bidx} ({comp}/{tot})", True, theme.TEXT_SECONDARY
            )
            surface.blit(prog_t, (x, y))
            y += 20

        for line in theme.wrap_text(self._status_msg, font_small, left_w - 32)[:3]:
            surface.blit(font_small.render(line, True, theme.ACCENT_GREEN), (x, y))
            y += 16

        # Right results area: table + Matplotlib chart
        rx = right_rect.x + 16
        ry = right_rect.y + 14
        surface.blit(
            font_header.render("Benchmark Comparison Results", True, theme.TEXT_PRIMARY),
            (rx, ry),
        )
        ry += 32

        if not self._summaries:
            empty_t = font_title.render(
                "No simulation results yet. Configure and run a benchmark on the left.",
                True,
                theme.TEXT_MUTED,
            )
            surface.blit(empty_t, (rx, ry + 40))
            return

        # Comparison Table
        headers = [
            ("Algorithm", 185),
            ("Win %", 75),
            ("Time (ms)", 90),
            ("Moves", 75),
            ("States", 95),
            ("Deduct.", 80),
            ("Guesses", 80),
        ]
        hx = rx
        for h_name, col_w in headers:
            surface.blit(font_small.render(h_name, True, theme.TEXT_MUTED), (hx, ry))
            hx += col_w
        ry += 22

        for s in self._summaries:
            row_rect = pygame.Rect(rx - 4, ry - 2, right_rect.width - 32, 22)
            theme.draw_rounded_rect(surface, row_rect, theme.BG_CARD, None, radius=4)
            vals = [
                (s.algorithm, 185, theme.TEXT_PRIMARY),
                (f"{s.win_rate_pct:.1f}%", 75, theme.ACCENT_GREEN),
                (f"{s.avg_time_ms:.1f}", 90, theme.ACCENT_BLUE),
                (f"{s.avg_moves:.1f}", 75, theme.TEXT_SECONDARY),
                (f"{s.avg_states_explored:.0f}", 95, theme.ACCENT_INDIGO),
                (f"{s.avg_deductions:.1f}", 80, theme.ACCENT_GREEN),
                (f"{s.avg_guesses:.1f}", 80, theme.ACCENT_AMBER),
            ]
            vx = rx
            for val, col_w, col in vals:
                surface.blit(font_small.render(val, True, col), (vx, ry + 2))
                vx += col_w
            ry += 25

        ry += 10
        if self._chart_surface is not None:
            avail_w = right_rect.width - 32
            avail_h = right_rect.bottom - ry - 14
            if avail_w > 100 and avail_h > 100:
                cw, ch = self._chart_surface.get_size()
                scale = min(avail_w / cw, avail_h / ch)
                scaled = pygame.transform.smoothscale(
                    self._chart_surface, (int(cw * scale), int(ch * scale))
                )
                surface.blit(scaled, (rx, ry))
