from unittest.mock import MagicMock

import pytest

from src.Players.player import Player
from src.Players.human import Human
from src.Players.Ai import AI
from src.ai.search_engine import SearchEngine


def test_player_get_move_raises():
    player = Player("Test", "black")

    with pytest.raises(NotImplementedError):
        player.get_move()


def test_human_is_player():
    human = Human("Human", "black")

    assert isinstance(human, Player)


def test_ai_is_player():
    ai = AI("Computer", "white")

    assert isinstance(ai, Player)


def test_human_returns_selected_move():
    human = Human("Human", "black")

    human.selected_move = (3, 4)

    assert human.get_move() == (3, 4)


def test_human_clears_selected_move():
    human = Human("Human", "black")

    human.selected_move = (3, 4)

    human.get_move()

    assert human.selected_move is None


def test_human_returns_none_when_no_move():
    human = Human("Human", "black")

    assert human.get_move() is None


def test_ai_requires_board():
    ai = AI("Computer", "white")

    with pytest.raises(ValueError):
        ai.get_move()


def test_ai_delegates_to_search_engine():
    engine = MagicMock(spec=SearchEngine)

    engine.choose_move.return_value = (5, 6)

    ai = AI(
        "Computer",
        "white",
        search_engine=engine
    )

    board = object()

    result = ai.get_move(
        board=board,
        player_id=2,
        stones_remaining=1
    )

    assert result == (5, 6)

    engine.choose_move.assert_called_once_with(
        board,
        2,
        1
    )


from src.game.board import Board
def test_ai_creates_its_own_search_engine():
    ai = AI(
        "Computer",
        "white",
        max_depth=3
    )

    assert isinstance(ai.search_engine, SearchEngine)
    assert ai.search_engine.max_depth == 3


def test_ai_with_real_board_and_search_engine():
    board = Board(size=19)

    ai = AI(
        name="Computer",
        color="white",
        max_depth=1
    )

    move = ai.get_move(
        board=board,
        player_id=2,
        stones_remaining=1
    )

    assert isinstance(move, tuple)
    assert len(move) == 2

    row, col = move

    assert 0 <= row < board.size
    assert 0 <= col < board.size

    assert board.is_valid_move(row, col)

    assert all(
        cell == 0
        for line in board.grid
        for cell in line
    )