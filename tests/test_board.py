"""Unit tests for the Minesweeper board and game engine."""

import pytest

from game.board import CELL_FLAGGED, CELL_HIDDEN, DIFFICULTIES, GameStatus, MinesweeperBoard


def test_difficulties_presets():
    assert DIFFICULTIES["Easy"] == (9, 9, 10)
    assert DIFFICULTIES["Medium"] == (16, 16, 40)
    assert DIFFICULTIES["Hard"] == (16, 30, 99)


def test_first_move_guaranteed_safe_and_reproducible():
    b1 = MinesweeperBoard.from_difficulty("Easy", seed=123)
    b2 = MinesweeperBoard.from_difficulty("Easy", seed=123)

    b1.reveal(4, 4)
    b2.reveal(4, 4)

    assert b1.status == GameStatus.PLAYING
    assert not b1.grid[4][4].is_mine
    assert (b1.get_visible_state().grid == b2.get_visible_state().grid).all()


def test_visible_state_hides_unrevealed_mines():
    board = MinesweeperBoard(rows=6, cols=6, num_mines=6, seed=7)
    board.reveal(0, 0)
    vis = board.get_visible_state()

    for r in range(board.rows):
        for c in range(board.cols):
            if not board.grid[r][c].is_revealed:
                assert int(vis.grid[r, c]) in (CELL_HIDDEN, CELL_FLAGGED)
                assert vis.get_clue(r, c) is None


def test_flagging_updates_remaining_mines():
    board = MinesweeperBoard(rows=5, cols=5, num_mines=4, seed=1)
    board.reveal(2, 2)
    hidden = board.get_visible_state().get_unrevealed_cells()[0]
    assert board.set_flag(*hidden, True)
    assert board.get_visible_state().remaining_mines == 3
    assert board.set_flag(*hidden, False)
    assert board.get_visible_state().remaining_mines == 4


def test_win_and_loss_detection():
    board = MinesweeperBoard(rows=4, cols=4, num_mines=2, seed=10)
    board.reveal(0, 0)
    # Reveal all non-mine cells -> WON
    for r in range(4):
        for c in range(4):
            if not board.grid[r][c].is_mine and not board.grid[r][c].is_revealed:
                board.reveal(r, c)
    assert board.status == GameStatus.WON

    # Hit a mine -> LOST
    board2 = MinesweeperBoard(rows=4, cols=4, num_mines=2, seed=10)
    board2.reveal(0, 0)
    mine_cell = next(
        (r, c) for r in range(4) for c in range(4) if board2.grid[r][c].is_mine
    )
    board2.reveal(*mine_cell)
    assert board2.status == GameStatus.LOST
