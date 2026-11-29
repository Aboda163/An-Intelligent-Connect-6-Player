"""Tests for Game (owner: Malak). Uses a fake Board, so Ahmed's real Board is not needed."""
import importlib
import sys
import types
from functools import wraps
from unittest.mock import MagicMock, patch

import pytest

for _name in ("src.game.board", "src.board"):  # lets this file run before Ahmed's board.py exists
    try:
        importlib.import_module(_name)
        break
    except ImportError:
        continue
else:
    _stub = types.ModuleType("src.board")
    _stub.Board = object
    sys.modules["src.game.board"] = _stub
    sys.modules["src.board"] = _stub

try:  # repo layout: src/game/game.py
    import src.game.game as game_module  # noqa: E402
except ImportError:  # flat layout: src/game.py
    import src.game as game_module  # noqa: E402

Game = game_module.Game


# ------------------------------------------------------------------ fakes
class FakeBoard:
    """Minimal Board. A stone placed on a cell in `winning_cells` makes check_winner
    return that stone's player id."""
    winning_cells = set()

    def __init__(self, size=19):
        self.size = size
        self.stones = {}
        self.last_move = None

    def is_valid_move(self, row, col):
        return (isinstance(row, int) and isinstance(col, int)
                and 0 <= row < self.size and 0 <= col < self.size
                and (row, col) not in self.stones)

    def place_stone(self, row, col, player):
        if not self.is_valid_move(row, col):
            return False
        self.stones[(row, col)] = player
        self.last_move = (row, col)
        return True

    def check_winner(self):
        if self.last_move in FakeBoard.winning_cells:
            return self.stones[self.last_move]
        return 0

    def is_full(self):
        return len(self.stones) == self.size * self.size


class ScriptedPlayer:
    def __init__(self, name, moves=()):
        self.name = name
        self.color = "x"
        self.moves = list(moves)
        self.calls = []

    def get_move(self, board=None, player_id=None, stones_remaining=None):
        self.calls.append((board, player_id, stones_remaining))
        return self.moves.pop(0) if self.moves else None


def with_fake_board(test):
    """Make src.game use FakeBoard for the duration of one test."""
    @wraps(test)
    def wrapper(*args, **kwargs):
        FakeBoard.winning_cells = set()
        with patch.object(game_module, "Board", FakeBoard):
            return test(*args, **kwargs)
    return wrapper


def new_game(size=19, moves_a=(), moves_b=()):
    a, b = ScriptedPlayer("A", moves_a), ScriptedPlayer("B", moves_b)
    return Game([a, b], board_size=size), a, b


# ------------------------------------------------------------- turn order
@with_fake_board
def test_initial_state():
    g, a, b = new_game()
    assert g.current_player is a
    assert g.stones_remaining == 1
    assert g.game_status == "playing"


@with_fake_board
def test_opening_turn_is_one_stone_then_two_per_turn():
    g, a, b = new_game()
    assert g.play_move(0, 0)
    assert g.current_player is b and g.stones_remaining == 2
    g.play_move(1, 0)
    assert g.current_player is b and g.stones_remaining == 1
    g.play_move(1, 1)
    assert g.current_player is a and g.stones_remaining == 2
    g.play_move(2, 0)
    assert g.current_player is a and g.stones_remaining == 1
    g.play_move(2, 1)
    assert g.current_player is b and g.stones_remaining == 2


@with_fake_board
def test_player_ids_are_one_and_two():
    g, a, b = new_game()
    g.play_move(0, 0)
    g.play_move(1, 1)
    assert g.board.stones[(0, 0)] == 1
    assert g.board.stones[(1, 1)] == 2


# --------------------------------------------------------- invalid moves
@with_fake_board
def test_occupied_cell_is_rejected_and_state_unchanged():
    g, a, b = new_game()
    g.play_move(0, 0)
    state = (g.current_player, g.stones_remaining, g.game_status, dict(g.board.stones))
    assert g.play_move(0, 0) is False
    assert state == (g.current_player, g.stones_remaining, g.game_status, dict(g.board.stones))


@pytest.mark.parametrize("move", [(-1, 0), (0, -1), (19, 0), (0, 19)])
@with_fake_board
def test_out_of_range_is_rejected_and_state_unchanged(move):
    g, a, b = new_game()
    assert g.play_move(*move) is False
    assert g.current_player is a and g.stones_remaining == 1
    assert g.board.stones == {}


# ------------------------------------------------------------------- wins
@with_fake_board
def test_win_on_first_stone_of_a_turn():
    g, a, b = new_game()
    g.play_move(0, 0)               # A opening stone
    FakeBoard.winning_cells = {(5, 5)}
    assert g.play_move(5, 5) is True  # B's first stone wins
    assert g.game_status == "won"
    assert g.current_player is b      # winner is current_player, no switch
    assert g.play_move(6, 6) is False  # never a second stone
    assert (6, 6) not in g.board.stones


@with_fake_board
def test_win_on_second_stone_of_a_turn():
    g, a, b = new_game()
    g.play_move(0, 0)
    g.play_move(1, 1)
    FakeBoard.winning_cells = {(2, 2)}
    assert g.play_move(2, 2) is True
    assert g.game_status == "won"
    assert g.current_player is b
    assert g.play_move(3, 3) is False


@with_fake_board
def test_win_on_opening_stone():
    FakeBoard.winning_cells = {(0, 0)}
    g, a, b = new_game()
    FakeBoard.winning_cells = {(0, 0)}
    g.play_move(0, 0)
    assert g.game_status == "won" and g.current_player is a


@with_fake_board
def test_win_does_not_change_stone_count():
    g, a, b = new_game()
    g.play_move(0, 0)
    FakeBoard.winning_cells = {(1, 1)}
    g.play_move(1, 1)
    assert g.stones_remaining == 2  # not decremented after the winning stone


# ------------------------------------------------------------------- draw
@with_fake_board
def test_draw_on_full_board():
    g, a, b = new_game(size=2)
    for cell in [(0, 0), (0, 1), (1, 0), (1, 1)]:
        g.play_move(*cell)
    assert g.game_status == "draw"
    assert g.play_move(0, 0) is False


@with_fake_board
def test_draw_when_board_fills_after_first_stone_of_a_turn():
    g, a, b = new_game(size=2)
    g.play_move(0, 0)   # A opening
    g.play_move(0, 1)   # B 1st
    g.play_move(1, 0)   # B 2nd -> A's turn, 2 stones
    assert g.current_player is a and g.stones_remaining == 2
    g.play_move(1, 1)   # A 1st stone fills the board
    assert g.game_status == "draw"
    assert g.current_player is a and g.stones_remaining == 2  # no second stone expected


# ---------------------------------------------------- no-argument play_move
@with_fake_board
def test_no_args_asks_current_player():
    g, a, b = new_game(moves_a=[(3, 3)])
    assert g.play_move() is True
    board, pid, remaining = a.calls[0]
    assert board is g.board and pid == 1 and remaining == 1
    assert g.board.stones[(3, 3)] == 1


@with_fake_board
def test_no_args_passes_player_id_and_stones_for_second_player():
    g, a, b = new_game(moves_a=[(0, 0)], moves_b=[(1, 1), (2, 2)])
    g.play_move()
    g.play_move()
    g.play_move()
    assert [c[1:] for c in b.calls] == [(2, 2), (2, 1)]


@with_fake_board
def test_none_move_returns_false_and_changes_nothing():
    g, a, b = new_game(moves_a=[])
    assert g.play_move() is False
    assert g.current_player is a and g.stones_remaining == 1
    assert g.board.stones == {}


# ------------------------------------------------------------ call order
def test_board_call_order_and_player_id():
    mock_board = MagicMock()
    mock_board.is_valid_move.return_value = True
    mock_board.place_stone.return_value = True
    mock_board.check_winner.return_value = 0
    mock_board.is_full.return_value = False
    with patch.object(game_module, "Board", return_value=mock_board):
        g, a, b = new_game()
        g.play_move(4, 4)
    names = [c[0] for c in mock_board.method_calls]
    assert names == ["is_valid_move", "place_stone", "check_winner", "is_full"]
    assert mock_board.place_stone.call_args[0] == (4, 4, 1)


# ---------------------------------------------------------------- restart
@with_fake_board
def test_restart_resets_everything():
    g, a, b = new_game()
    old_board = g.board
    g.play_move(0, 0)
    FakeBoard.winning_cells = {(1, 1)}
    g.play_move(1, 1)
    assert g.game_status == "won"
    g.restart_game()
    assert g.game_status == "playing"
    assert g.stones_remaining == 1
    assert g.current_player is a
    assert g.board is not old_board and g.board.stones == {}
    assert g.players == [a, b]


# ----------------------------------------------------------- constructor
@pytest.mark.parametrize("count", [0, 1, 3])
@with_fake_board
def test_rejects_wrong_number_of_players(count):
    players = [ScriptedPlayer(str(i)) for i in range(count)]
    with pytest.raises(ValueError):
        Game(players)
