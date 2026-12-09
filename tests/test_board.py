import copy
import pytest

from src.game.board import Board
from tests.helpers import board_from_ascii


class TestBoardInitialization:
    def test_default_size_and_empty_grid(self):
        board = Board()
        assert board.size == 19
        assert board.last_move is None
        assert len(board.grid) == 19
        assert all(len(row) == 19 for row in board.grid)
        assert all(cell == 0 for row in board.grid for cell in row)

    def test_custom_size(self):
        board = Board(size=9)
        assert board.size == 9
        assert len(board.grid) == 9
        assert all(len(row) == 9 for row in board.grid)

    @pytest.mark.parametrize("invalid_size", [0, -1, -19, 3.5, "19", None, True, False])
    def test_invalid_board_size_raises(self, invalid_size):
        with pytest.raises(ValueError):
            Board(size=invalid_size)


class TestMoveValidationAndPlacement:
    def test_valid_place_stone_updates_grid_and_last_move(self):
        board = Board(size=10)
        assert board.place_stone(3, 4, 1) is True
        assert board.grid[3][4] == 1
        assert board.last_move == (3, 4)

        assert board.place_stone(5, 6, 2) is True
        assert board.grid[5][6] == 2
        assert board.last_move == (5, 6)

    def test_placing_on_occupied_cell_returns_false_and_preserves_state(self):
        board = Board(size=10)
        assert board.place_stone(2, 2, 1) is True
        assert board.place_stone(2, 2, 2) is False
        assert board.grid[2][2] == 1
        assert board.last_move == (2, 2)

    @pytest.mark.parametrize(
        "row, col",
        [
            (-1, 0),
            (0, -1),
            (-5, -5),
            (10, 0),
            (0, 10),
            (10, 10),
            (1.5, 2),
            (2, 1.5),
            ("2", 3),
            (2, "3"),
            (None, 0),
            (0, None),
            (True, 0),
            (0, False),
        ],
    )
    def test_out_of_range_and_non_int_moves_rejected(self, row, col):
        board = Board(size=10)
        board.place_stone(4, 4, 1)

        assert board.is_valid_move(row, col) is False
        assert board.place_stone(row, col, 2) is False
        assert board.last_move == (4, 4)


class TestWinnerDetection:
    def test_check_winner_on_empty_board_or_empty_last_move(self):
        board = Board(size=10)
        assert board.check_winner() == 0

        board.last_move = (0, 0)
        assert board.check_winner() == 0

    @pytest.mark.parametrize(
        "coords, last_idx",
        [
            ([(2, c) for c in range(1, 7)], 5),
            ([(2, c) for c in range(1, 7)], 2),
            ([(2, 1), (2, 2), (2, 4), (2, 5), (2, 6), (2, 3)], 5),

            ([(r, 4) for r in range(3, 9)], 5),
            ([(r, 4) for r in range(3, 9)], 3),
            ([(3, 4), (4, 4), (5, 4), (7, 4), (8, 4), (6, 4)], 5),

            ([(i, i) for i in range(1, 7)], 5),
            ([(i, i) for i in range(1, 7)], 2),
            ([(1, 1), (2, 2), (3, 3), (5, 5), (6, 6), (4, 4)], 5),

            ([(i, 8 - i) for i in range(1, 7)], 5),
            ([(i, 8 - i) for i in range(1, 7)], 3),
            ([(1, 7), (2, 6), (4, 4), (5, 3), (6, 2), (3, 5)], 5),
        ],
    )
    def test_six_in_a_row_wins_in_all_four_directions(self, coords, last_idx):
        board = Board(size=10)
        ordered = [coords[i] for i in range(len(coords)) if i != last_idx] + [coords[last_idx]]
        for r, c in ordered[:-1]:
            assert board.place_stone(r, c, 1) is True
            assert board.check_winner() == 0

        last_r, last_c = ordered[-1]
        assert board.place_stone(last_r, last_c, 1) is True
        assert board.check_winner() == 1

    def test_five_in_a_row_does_not_win(self):
        board = Board(size=10)
        for c in range(5):
            board.place_stone(0, c, 2)
        assert board.check_winner() == 0

    def test_broken_six_by_opponent_does_not_win(self):
        board = Board(size=10)
        for c in [0, 1, 2, 4, 5, 6]:
            board.place_stone(3, c, 1)
        board.place_stone(3, 3, 2)
        board.place_stone(3, 7, 1)
        assert board.check_winner() == 0

    def test_corner_wins_and_overline_seven_wins(self):
        board = Board(size=8)
        for i in range(6):
            board.place_stone(i, 5 - i, 2)
        assert board.check_winner() == 2

        overline_board = Board(size=10)
        for c in [1, 2, 3, 5, 6, 7]:
            overline_board.place_stone(5, c, 1)
        overline_board.place_stone(5, 4, 1)
        assert overline_board.check_winner() == 1


class TestBoardUtilitiesAndCopy:
    def test_is_full(self):
        board = Board(size=2)
        assert board.is_full() is False

        board.place_stone(0, 0, 1)
        board.place_stone(0, 1, 2)
        board.place_stone(1, 0, 1)
        assert board.is_full() is False

        board.place_stone(1, 1, 2)
        assert board.is_full() is True

    def test_get_empty_position_order_and_count(self):
        board = Board(size=3)
        expected_initial = [(r, c) for r in range(3) for c in range(3)]
        assert board.get_empty_position() == expected_initial

        board.place_stone(0, 1, 1)
        board.place_stone(2, 0, 2)
        empties = board.get_empty_position()
        assert len(empties) == 7
        assert (0, 1) not in empties
        assert (2, 0) not in empties
        assert empties == sorted(empties)

    def test_copy_independence_and_winner_check_on_copy(self):
        board = Board(size=8)
        for c in range(5):
            board.place_stone(1, c, 1)

        cloned = copy.copy(board)
        assert cloned is not board
        assert cloned.size == board.size
        assert cloned.last_move == board.last_move
        assert cloned.grid == board.grid

        assert cloned.place_stone(1, 5, 1) is True
        assert cloned.check_winner() == 1

        assert board.grid[1][5] == 0
        assert board.last_move == (1, 4)
        assert board.check_winner() == 0

    def test_board_from_ascii_helper(self):
        rows = [
            ". . . . . .",
            "1 1 1 1 1 1",
            ". 2 2 . . .",
            ". . . . . .",
            ". . . . . .",
            ". . . . . .",
        ]
        board = board_from_ascii(rows, last_move=(1, 5))
        assert board.size == 6
        assert board.grid[1][0] == 1
        assert board.grid[2][1] == 2
        assert board.last_move == (1, 5)
        assert board.check_winner() == 1

    def test_board_from_ascii_invalid_inputs(self):
        with pytest.raises(ValueError):
            board_from_ascii([])

        with pytest.raises(ValueError):
            board_from_ascii([". .", ". . ."])

        with pytest.raises(ValueError):
            board_from_ascii([". .", "1 X"])
