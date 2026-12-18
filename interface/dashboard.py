"""Main desktop dashboard coordinating Live Solver Lab and Benchmark modes."""

from __future__ import annotations

from typing import Dict, Tuple

import pygame

from algorithms import BaseSolver, create_solver
from game.board import GameStatus
from game.game_engine import GameEngine
from interface import theme
from interface.algorithm_panel import AlgorithmPanel
from interface.benchmark_view import BenchmarkView
from interface.board_view import BoardView
from interface.statistics_panel import StatisticsPanel


class Dashboard:
    """Pygame desktop application window for Minesweeper AI Lab."""

    WINDOW_W = 1380
    WINDOW_H = 840

    def __init__(self) -> None:
        pygame.init()
        pygame.display.set_caption("Minesweeper AI Lab")
        self.screen = pygame.display.set_mode(
            (self.WINDOW_W, self.WINDOW_H), pygame.RESIZABLE
        )
        self.clock = pygame.time.Clock()

        self.font_header = pygame.font.SysFont("Segoe UI", 18, bold=True)
        self.font_title = pygame.font.SysFont("Segoe UI", 14, bold=True)
        self.font_small = pygame.font.SysFont("Segoe UI", 12)
        self.font_cell = pygame.font.SysFont("Consolas", 15, bold=True)

        self.mode: str = "LAB"  # "LAB" | "BENCHMARK"
        self.difficulty: str = "Easy"
        self.seed: int = 42
        self.selected_algo: str = "CSP (Backtracking)"
        self.solver: BaseSolver = create_solver(self.selected_algo, seed=self.seed)
        self.engine = GameEngine(difficulty=self.difficulty, seed=self.seed)

        self.auto_running: bool = False
        self.speed_ms: int = 120
        self._last_step_ticks: int = 0

        self.algo_panel = AlgorithmPanel(pygame.Rect(0, 0, 100, 100))
        self.board_view = BoardView(pygame.Rect(0, 0, 100, 100))
        self.stats_panel = StatisticsPanel(pygame.Rect(0, 0, 100, 100))
        self.benchmark_view = BenchmarkView(pygame.Rect(0, 0, 100, 100))

        self._buttons: Dict[str, pygame.Rect] = {}
        self._layout_panels()

    def _layout_panels(self) -> None:
        w, h = self.screen.get_size()
        top_h = 62
        pad = 14
        body_y = top_h + pad
        body_h = max(300, h - body_y - pad)

        left_w = 300
        right_w = 360
        center_w = max(320, w - left_w - right_w - 4 * pad)

        self.algo_panel.update_rect(pygame.Rect(pad, body_y, left_w, body_h))
        self.board_view.update_rect(
            pygame.Rect(pad * 2 + left_w, body_y, center_w, body_h)
        )
        self.stats_panel.update_rect(
            pygame.Rect(pad * 3 + left_w + center_w, body_y, right_w, body_h)
        )
        self.benchmark_view.update_rect(
            pygame.Rect(pad, body_y, w - 2 * pad, body_h)
        )

    def _new_game(self, increment_seed: bool = True) -> None:
        if increment_seed:
            self.seed += 1
        self.auto_running = False
        self.engine = GameEngine(difficulty=self.difficulty, seed=self.seed)
        self.solver = create_solver(self.selected_algo, seed=self.seed)

    def _reset_same_board(self) -> None:
        self.auto_running = False
        self.engine.reset(seed=self.seed)
        self.solver = create_solver(self.selected_algo, seed=self.seed)

    def _draw_top_bar(self) -> None:
        w, _ = self.screen.get_size()
        bar = pygame.Rect(0, 0, w, 62)
        pygame.draw.rect(self.screen, theme.BG_PANEL, bar)
        pygame.draw.line(self.screen, theme.BORDER, (0, 61), (w, 61), 1)
        self._buttons.clear()

        title_s = self.font_header.render("MINESWEEPER AI LAB", True, theme.TEXT_PRIMARY)
        self.screen.blit(title_s, (16, 10))
        sub_s = self.font_small.render(
            f"Seed #{self.seed}  |  {self.difficulty}", True, theme.TEXT_SECONDARY
        )
        self.screen.blit(sub_s, (16, 35))

        # Mode tabs
        bx = 240
        for key, label in (("mode_lab", "Live Solver Lab"), ("mode_bench", "Benchmark & Charts")):
            r = pygame.Rect(bx, 14, 152, 34)
            active = (key == "mode_lab" and self.mode == "LAB") or (
                key == "mode_bench" and self.mode == "BENCHMARK"
            )
            theme.draw_rounded_rect(
                self.screen,
                r,
                (28, 44, 68) if active else theme.BG_CARD,
                theme.ACCENT_BLUE if active else theme.BORDER,
                radius=7,
            )
            t = self.font_title.render(label, True, theme.TEXT_PRIMARY)
            self.screen.blit(t, t.get_rect(center=r.center))
            self._buttons[key] = r
            bx += 160

        if self.mode != "LAB":
            return

        # Difficulty buttons
        bx += 14
        for diff in ("Easy", "Medium", "Hard"):
            r = pygame.Rect(bx, 14, 72, 34)
            active = self.difficulty == diff
            theme.draw_rounded_rect(
                self.screen,
                r,
                (28, 44, 68) if active else theme.BG_CARD,
                theme.ACCENT_INDIGO if active else theme.BORDER,
                radius=7,
            )
            t = self.font_small.render(diff, True, theme.TEXT_PRIMARY)
            self.screen.blit(t, t.get_rect(center=r.center))
            self._buttons[f"diff_{diff}"] = r
            bx += 78

        # Action controls
        bx += 14
        controls = [
            ("new_game", "New Game", theme.BG_CARD, theme.BORDER),
            ("reset", "Reset", theme.BG_CARD, theme.BORDER),
            ("step", "Step", theme.BG_CARD, theme.ACCENT_BLUE),
            (
                "run_pause",
                "Pause" if self.auto_running else "Auto Solve",
                (22, 66, 52) if self.auto_running else (28, 44, 68),
                theme.ACCENT_GREEN if self.auto_running else theme.ACCENT_BLUE,
            ),
        ]
        for key, label, fill, border in controls:
            bw = 96 if key == "run_pause" else 82
            r = pygame.Rect(bx, 14, bw, 34)
            theme.draw_rounded_rect(self.screen, r, fill, border, radius=7)
            t = self.font_small.render(label, True, theme.TEXT_PRIMARY)
            self.screen.blit(t, t.get_rect(center=r.center))
            self._buttons[key] = r
            bx += bw + 8

        # Speed toggle
        speed_lbl = {300: "Slow", 120: "Med", 25: "Fast"}.get(self.speed_ms, "Med")
        r = pygame.Rect(bx, 14, 82, 34)
        theme.draw_rounded_rect(self.screen, r, theme.BG_CARD, theme.BORDER, radius=7)
        t = self.font_small.render(f"Spd: {speed_lbl}", True, theme.TEXT_SECONDARY)
        self.screen.blit(t, t.get_rect(center=r.center))
        self._buttons["speed"] = r

    def _handle_mouse(self, pos: Tuple[int, int], button: int) -> None:
        # Top bar buttons
        for key, rect in self._buttons.items():
            if rect.collidepoint(pos):
                if key == "mode_lab":
                    self.mode = "LAB"
                elif key == "mode_bench":
                    self.auto_running = False
                    self.mode = "BENCHMARK"
                elif key.startswith("diff_"):
                    self.difficulty = key.split("_", 1)[1]
                    self._new_game(increment_seed=False)
                elif key == "new_game":
                    self._new_game(increment_seed=True)
                elif key == "reset":
                    self._reset_same_board()
                elif key == "step":
                    self.auto_running = False
                    self.engine.step_ai(self.solver)
                elif key == "run_pause":
                    if self.engine.board.status in (GameStatus.WON, GameStatus.LOST):
                        self._reset_same_board()
                    self.auto_running = not self.auto_running
                elif key == "speed":
                    cycle = {300: 120, 120: 25, 25: 300}
                    self.speed_ms = cycle.get(self.speed_ms, 120)
                return

        if self.mode == "BENCHMARK":
            self.benchmark_view.handle_click(pos)
            return

        # Algorithm selection panel
        algo = self.algo_panel.handle_click(pos)
        if algo is not None:
            self.selected_algo = algo
            self.solver = create_solver(algo, seed=self.seed)
            return

        # Manual board click when paused
        if not self.auto_running and self.board_view.rect.collidepoint(pos):
            cell = self.board_view.cell_at_pos(
                pos, self.engine.board.rows, self.engine.board.cols
            )
            if cell is not None:
                if button == 1:
                    self.engine.apply_human_reveal(*cell)
                elif button == 3:
                    self.engine.apply_human_flag(*cell)

    def run(self) -> None:
        """Main Pygame event and render loop."""
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.VIDEORESIZE:
                    self._layout_panels()
                elif event.type == pygame.MOUSEBUTTONDOWN:
                    self._handle_mouse(event.pos, event.button)

            # Auto-solve step timer
            now = pygame.time.get_ticks()
            if (
                self.mode == "LAB"
                and self.auto_running
                and now - self._last_step_ticks >= self.speed_ms
            ):
                self._last_step_ticks = now
                if self.engine.board.status in (GameStatus.READY, GameStatus.PLAYING):
                    self.engine.step_ai(self.solver)
                else:
                    self.auto_running = False

            self.screen.fill(theme.BG_MAIN)
            self._draw_top_bar()

            if self.mode == "LAB":
                self.algo_panel.draw(
                    self.screen,
                    self.selected_algo,
                    self.font_header,
                    self.font_title,
                    self.font_small,
                )
                self.board_view.draw(
                    self.screen,
                    self.engine.board,
                    self.engine.stats.last_selected_cell,
                    self.font_title,
                    self.font_cell,
                    self.font_small,
                )
                self.stats_panel.draw(
                    self.screen,
                    self.engine.stats,
                    self.selected_algo,
                    self.font_header,
                    self.font_title,
                    self.font_small,
                )
            else:
                self.benchmark_view.draw(
                    self.screen,
                    self.font_header,
                    self.font_title,
                    self.font_small,
                )

            pygame.display.flip()
            self.clock.tick(60)

        pygame.quit()
