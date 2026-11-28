"""Tests for GameUI (owner: Sara). Display-free: uses local fakes and a fake canvas."""
import copy
import os
import sys
from types import SimpleNamespace

import pytest

try:  # repo layout: src/ui/game_ui.py
    from src.ui.game_ui import GameUI, cell_to_pixel, pixel_to_cell, CELL_SIZE, MARGIN
except ImportError:  # flat layout: src/game_ui.py
    from src.game_ui import GameUI, cell_to_pixel, pixel_to_cell, CELL_SIZE, MARGIN


# ------------------------------------------------------------------ fakes
class FakeHuman:
    def __init__(self, name="Human", color="black"):
        self.name, self.color, self.selected_move = name, color, None


class FakeAI:  # no selected_move -> treated as AI
    def __init__(self, name="AI", color="white"):
        self.name, self.color = name, color


class FakeCanvas:
    def __init__(self):
        self.items = []

    def delete(self, *_):
        self.items.clear()

    def create_line(self, *a, **k):
        self.items.append(("line", a))

    def create_oval(self, *a, **k):
        self.items.append(("oval", a, k))

    def create_rectangle(self, *a, **k):
        self.items.append(("rect", a, k))


class FakeRoot:
    def __init__(self):
        self.pending = []
        self.destroyed = False

    def after(self, ms, fn):
        self.pending.append(fn)

    def destroy(self):
        self.destroyed = True


def make_game(current=None, size=10, status="playing", play_result=True):
    human, ai = FakeHuman(), FakeAI()
    board = SimpleNamespace(size=size, grid=[[0] * size for _ in range(size)], last_move=None)
    game = SimpleNamespace(
        board=board, players=[human, ai], current_player=current or human,
        stones_remaining=1, game_status=status,
        play_calls=[], restart_calls=0,
    )

    def play_move(*args):
        game.play_calls.append(args)
        return play_result

    def restart_game():
        game.restart_calls += 1

    game.play_move, game.restart_game = play_move, restart_game
    return game


def px(row, col):
    return cell_to_pixel(row, col, CELL_SIZE, MARGIN)


# ------------------------------------------------------ pure pixel functions
@pytest.mark.parametrize("size", [9, 15, 19])
def test_round_trip_all_cells(size):
    for r in range(size):
        for c in range(size):
            x, y = cell_to_pixel(r, c, CELL_SIZE, MARGIN)
            assert pixel_to_cell(x, y, CELL_SIZE, MARGIN, size) == (r, c)


def test_margin_is_respected():
    assert cell_to_pixel(0, 0, 20, 15) == (15, 15)
    assert pixel_to_cell(15, 15, 20, 15, 19) == (0, 0)


def test_click_snaps_to_nearest_intersection():
    x, y = px(3, 4)
    assert pixel_to_cell(x + 5, y - 5, CELL_SIZE, MARGIN, 19) == (3, 4)


def test_out_of_bounds_returns_none():
    assert pixel_to_cell(-100, 50, CELL_SIZE, MARGIN, 19) is None
    assert pixel_to_cell(50, -100, CELL_SIZE, MARGIN, 19) is None
    x, y = px(19, 19)
    assert pixel_to_cell(x, y, CELL_SIZE, MARGIN, 19) is None


# ----------------------------------------------------------------- clicks
def test_click_sets_selected_move_and_calls_play_move():
    game = make_game()
    ui = GameUI(game)
    assert ui.on_click(*px(4, 6)) is True
    assert game.current_player.selected_move == (4, 6)
    assert game.play_calls == [()]


def test_click_outside_board_is_ignored():
    game = make_game()
    ui = GameUI(game)
    assert ui.on_click(-500, -500) is False
    assert game.play_calls == []


@pytest.mark.parametrize("status", ["won", "draw"])
def test_clicks_ignored_after_game_over(status):
    game = make_game(status=status)
    ui = GameUI(game)
    assert ui.on_click(*px(2, 2)) is False
    assert game.play_calls == []


def test_click_ignored_during_ai_turn():
    game = make_game(current=FakeAI())
    ui = GameUI(game)
    assert ui.on_click(*px(2, 2)) is False
    assert game.play_calls == []


def test_clicks_ignored_after_close():
    game = make_game()
    ui = GameUI(game)
    ui.on_close()
    assert ui.on_click(*px(2, 2)) is False


def test_rejected_move_shows_invalid_message():
    game = make_game(play_result=False)
    ui = GameUI(game)
    assert ui.on_click(*px(1, 1)) is False
    assert ui.status_text == "Invalid move"
    assert game.current_player.selected_move is None  # stale click cleared


def test_show_input_default_shows_player_and_stones():
    game = make_game()
    game.stones_remaining = 2
    ui = GameUI(game)
    ui.show_input()
    assert "Human" in ui.status_text and "2" in ui.status_text


# ------------------------------------------------------------ show_result
def test_show_result_won():
    game = make_game(status="won")
    ui = GameUI(game)
    ui.show_result()
    assert "Human wins!" in ui.status_text


def test_show_result_draw():
    game = make_game(status="draw")
    ui = GameUI(game)
    ui.show_result()
    assert "Draw" in ui.status_text


def test_game_ending_click_shows_result():
    game = make_game()
    ui = GameUI(game)
    game.play_move = lambda *a: (setattr(game, "game_status", "won"), True)[1]
    ui.on_click(*px(0, 0))
    assert "wins!" in ui.status_text


# -------------------------------------------------------- restart / close
def test_restart_calls_restart_game():
    game = make_game()
    ui = GameUI(game)
    ui.on_restart()
    assert game.restart_calls == 1


def test_close_sets_running_false_and_destroys_root():
    game = make_game()
    ui = GameUI(game)
    ui.root = FakeRoot()
    assert ui.running is True
    ui.on_close()
    assert ui.running is False
    assert ui.root.destroyed is True


# ------------------------------------------------------------- draw_board
def test_draw_board_does_not_mutate_game():
    game = make_game()
    game.board.grid[3][3] = 1
    game.board.grid[4][4] = 2
    game.board.last_move = (4, 4)
    ui = GameUI(game)
    ui.canvas = FakeCanvas()
    before = copy.deepcopy((game.board.grid, game.board.last_move,
                            game.stones_remaining, game.game_status))
    ui.draw_board()
    after = (game.board.grid, game.board.last_move,
             game.stones_remaining, game.game_status)
    assert before == after


def test_draw_board_draws_stones_and_highlight():
    game = make_game()
    game.board.grid[3][3] = 1
    game.board.grid[4][4] = 2
    game.board.last_move = (4, 4)
    ui = GameUI(game)
    ui.canvas = FakeCanvas()
    ui.draw_board()
    ovals = [i for i in ui.canvas.items if i[0] == "oval"]
    rects = [i for i in ui.canvas.items if i[0] == "rect"]
    assert len(ovals) == 2 and len(rects) == 1
    assert {o[2]["fill"] for o in ovals} == {"black", "white"}


def test_draw_board_without_canvas_is_noop():
    GameUI(make_game()).draw_board()  # must not raise


# ---------------------------------------------------------- AI scheduling
def test_ai_turn_issues_two_no_arg_play_move_calls():
    ai = FakeAI()
    game = make_game(current=ai)
    game.stones_remaining = 2

    def play_move(*args):
        game.play_calls.append(args)
        game.stones_remaining -= 1
        if game.stones_remaining == 0:  # turn passes back to the human
            game.current_player = game.players[0]
            game.stones_remaining = 2
        return True

    game.play_move = play_move
    ui = GameUI(game)
    ui.root = FakeRoot()
    ui.schedule_ai_turn()
    while ui.root.pending:
        ui.root.pending.pop(0)()
    assert game.play_calls == [(), ()]


def test_no_ai_scheduling_on_human_turn():
    game = make_game()
    ui = GameUI(game)
    ui.root = FakeRoot()
    ui.schedule_ai_turn()
    assert ui.root.pending == []


def test_ai_loop_stops_when_play_move_fails():
    game = make_game(current=FakeAI(), play_result=False)
    ui = GameUI(game)
    ui.root = FakeRoot()
    ui.schedule_ai_turn()
    ui.root.pending.pop()()
    assert ui.root.pending == []  # no infinite retry


def test_ai_loop_stops_after_game_over():
    game = make_game(current=FakeAI())
    game.play_move = lambda *a: (setattr(game, "game_status", "won"), True)[1]
    ui = GameUI(game)
    ui.root = FakeRoot()
    ui.schedule_ai_turn()
    ui.root.pending.pop()()
    assert ui.root.pending == []
    assert "wins!" in ui.status_text


# ------------------------------------------------- real tkinter (needs display)
HAS_DISPLAY = sys.platform in ("win32", "darwin") or bool(os.environ.get("DISPLAY"))


@pytest.mark.skipif(not HAS_DISPLAY, reason="no display available")
def test_real_canvas_draws_without_error():
    game = make_game()
    game.board.grid[1][1] = 1
    game.board.last_move = (1, 1)
    ui = GameUI(game)
    ui.handle_input()
    try:
        ui.draw_board()
        assert len(ui.canvas.find_all()) > 0
    finally:
        ui.on_close()
