"""Game: the Connect-6 turn state machine (owner: Malak).

Rules enforced here:
  * The opening turn is exactly 1 stone, every later turn is 2 stones.
  * The win/draw check runs after EVERY stone.
  * Once a stone wins, the turn does not switch and no second stone is placed,
    so ``current_player`` is the winner when ``game_status == "won"``.
"""
try:  # repo layout: src/game/board.py
    from src.game.board import Board
except ImportError:  # flat layout: src/board.py
    from src.board import Board


class Game:
    def __init__(self, players, board_size=19):
        if players is None or len(players) != 2:
            raise ValueError("Game requires exactly 2 players")
        self.players = list(players)  # aggregation: players outlive the game
        self.board_size = board_size
        self.board = None
        self.current_player = None
        self.stones_remaining = 0
        self.game_status = "playing"
        self.start_game()

    # ------------------------------------------------------------------ setup
    def start_game(self):
        self.board = Board(self.board_size)  # composition: Game owns the board
        self.current_player = self.players[0]
        self.stones_remaining = 1  # opening turn = 1 stone
        self.game_status = "playing"

    def restart_game(self):
        """Fresh board, same player objects."""
        self.start_game()

    # ------------------------------------------------------------------ moves
    def _current_player_id(self):
        return self.players.index(self.current_player) + 1  # 1 or 2

    def play_move(self, row=None, col=None):
        """Place one stone. Single move path for Human and AI.

        With no coordinates, the current player is asked via get_move().
        Returns True if a stone was placed, False otherwise.
        """
        if self.game_status != "playing":
            return False

        player_id = self._current_player_id()

        if row is None or col is None:
            move = self.current_player.get_move(
                board=self.board,
                player_id=player_id,
                stones_remaining=self.stones_remaining,
            )
            if move is None:
                return False
            row, col = move

        if not self.board.is_valid_move(row, col):
            return False
        if not self.board.place_stone(row, col, player_id):
            return False

        self.check_game_over()
        if self.game_status != "playing":
            # Game finished: no decrement, no switch, no second stone.
            return True

        self.stones_remaining -= 1
        if self.stones_remaining == 0:
            self.switch_turn()
        return True

    def switch_turn(self):
        self.current_player = (
            self.players[1] if self.current_player is self.players[0] else self.players[0]
        )
        self.stones_remaining = 2

    def check_game_over(self):
        if self.board.check_winner():
            self.game_status = "won"
        elif self.board.is_full():
            self.game_status = "draw"
        else:
            self.game_status = "playing"
