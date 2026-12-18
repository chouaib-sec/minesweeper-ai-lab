"""Unit tests for all seven AI solvers and fairness invariants."""

import pytest

from algorithms import ALL_SOLVER_CLASSES, create_solver
from algorithms.greedy_solver import GreedyBestFirstSolver
from algorithms.random_solver import RandomSolver
from algorithms.simulated_annealing_solver import SimulatedAnnealingSolver
from game.board import GameStatus, MinesweeperBoard
from game.game_engine import GameEngine


@pytest.mark.parametrize("solver_cls", ALL_SOLVER_CLASSES)
def test_solver_runs_using_only_visible_state(solver_cls):
    solver = create_solver(solver_cls.name, seed=42)
    engine = GameEngine(difficulty="Easy", seed=42)
    stats = engine.run_to_completion(solver)

    assert stats.moves_made >= 1
    assert stats.result in (GameStatus.WON, GameStatus.LOST)
    assert len(stats.history) == stats.moves_made


@pytest.mark.parametrize(
    "solver_cls",
    [RandomSolver, GreedyBestFirstSolver, SimulatedAnnealingSolver],
)
def test_non_exact_solvers_never_claim_certainty(solver_cls):
    solver = create_solver(solver_cls.name, seed=17)
    engine = GameEngine(difficulty="Easy", seed=17)
    stats = engine.run_to_completion(solver)
    assert all(not rec.is_certain for rec in stats.history)
    assert all(rec.is_guess for rec in stats.history)


def test_exact_solvers_identify_forced_safe_cell():
    """Construct a deterministic 3x3 board with mines at (2,0) and (2,2).

    Revealing (0,0)=0 flood-fills rows 0..1, leaving (2,0), (2,1), (2,2) hidden.
    Clues (1,0)=1, (1,1)=2, (1,2)=1 uniquely force:
      (2,0)=MINE, (2,1)=SAFE, (2,2)=MINE.
    """
    board = MinesweeperBoard(rows=3, cols=3, num_mines=2, seed=99)
    mines = {(2, 0), (2, 2)}
    for r in range(3):
        for c in range(3):
            board.grid[r][c].is_mine = (r, c) in mines
    for r in range(3):
        for c in range(3):
            if not board.grid[r][c].is_mine:
                board.grid[r][c].adjacent_mines = sum(
                    1 for nr, nc in board.get_neighbors(r, c) if board.grid[nr][nc].is_mine
                )
    board.mines_placed = True
    board.status = GameStatus.PLAYING
    board.reveal(0, 0)
    vis = board.get_visible_state()
    assert vis.status == GameStatus.PLAYING

    for name in ("DFS", "BFS", "Resolution (Refutation)", "CSP (Backtracking)"):
        solver = create_solver(name, seed=1)
        action = solver.select_action(vis)
        assert action.is_certain, f"{name} should find a certain move"
        assert not action.is_guess
        if action.action_type == "REVEAL":
            assert action.cell == (2, 1)
        else:
            assert action.action_type == "FLAG"
            assert action.cell in mines
