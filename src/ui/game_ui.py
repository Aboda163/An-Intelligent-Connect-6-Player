"""GameUI: tkinter rendering, input and AI-turn scheduling (owner: Sara).

Contains NO rule logic. Pixel/cell math lives in module-level pure functions so
tests can run without a display.
"""
try:  # tkinter may be missing / no display in CI; pure functions still work
    import tkinter as tk
except Exception:  # pragma: no cover
    tk = None

CELL_SIZE = 32
MARGIN = 30
STONE_RADIUS = 13
AI_DELAY_MS = 300
BOARD_COLOR = "#e8c27a"


# ---------------------------------------------------------- pure functions
def cell_to_pixel(row, col, cell_size=CELL_SIZE, margin=MARGIN):
    """Centre pixel (x, y) of the intersection at (row, col)."""
    return margin + col * cell_size, margin + row * cell_size


def pixel_to_cell(x, y, cell_size=CELL_SIZE, margin=MARGIN, board_size=19):
    """Nearest intersection (row, col) to a click, or None if out of bounds."""
    col = round((x - margin) / cell_size)
    row = round((y - margin) / cell_size)
    if 0 <= row < board_size and 0 <= col < board_size:
        return row, col
    return None


# ------------------------------------------------------------------- GameUI
class GameUI:
    def __init__(self, game):
        self.game = game
        self.running = True
        self.root = None
        self.canvas = None
        self.status_label = None
        self.status_text = ""

    # ---------------------------------------------------------- setup / run
    def handle_input(self):
        """Create the window and bind click, restart and close."""
        size = self.game.board.size
        span = MARGIN * 2 + CELL_SIZE * (size - 1)

        self.root = tk.Tk()
        self.root.title("Intelligent Connect-6")
        self.canvas = tk.Canvas(self.root, width=span, height=span, bg=BOARD_COLOR)
        self.canvas.pack()
        self.status_label = tk.Label(self.root, text="", font=("Arial", 12))
        self.status_label.pack(fill="x")
        tk.Button(self.root, text="Restart", command=self.on_restart).pack()

        self.canvas.bind("<Button-1>", lambda e: self.on_click(e.x, e.y))
        self.root.bind("r", lambda e: self.on_restart())
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def run(self):
        self.handle_input()
        self.draw_board()
        self.show_input()
        self.schedule_ai_turn()
        self.root.mainloop()

    # ------------------------------------------------------------- drawing
    def draw_board(self):
        """Redraw grid, stones and last-move highlight. Read-only on the game."""
        if self.canvas is None:
            return
        board = self.game.board
        size = board.size
        self.canvas.delete("all")

        for i in range(size):
            x0, y0 = cell_to_pixel(0, i)
            x1, y1 = cell_to_pixel(size - 1, i)
            self.canvas.create_line(x0, y0, x1, y1)  # vertical
            x0, y0 = cell_to_pixel(i, 0)
            x1, y1 = cell_to_pixel(i, size - 1)
            self.canvas.create_line(x0, y0, x1, y1)  # horizontal

        for r in range(size):
            for c in range(size):
                pid = board.grid[r][c]
                if pid:
                    x, y = cell_to_pixel(r, c)
                    self.canvas.create_oval(
                        x - STONE_RADIUS, y - STONE_RADIUS,
                        x + STONE_RADIUS, y + STONE_RADIUS,
                        fill=self.game.players[pid - 1].color, outline="black",
                    )

        if board.last_move is not None:
            x, y = cell_to_pixel(*board.last_move)
            self.canvas.create_rectangle(
                x - 5, y - 5, x + 5, y + 5, outline="red", width=2
            )

    # -------------------------------------------------------------- status
    def _set_status(self, text):
        self.status_text = text
        if self.status_label is not None:
            self.status_label.config(text=text)

    def show_input(self, message=None):
        if message is not None:
            self._set_status(message)
            return
        p = self.game.current_player
        self._set_status(f"{p.name}'s turn - stones left: {self.game.stones_remaining}")

    def show_result(self):
        if self.game.game_status == "won":
            text = f"{self.game.current_player.name} wins!"
        else:
            text = "Draw"
        self._set_status(text + "  (press R or click Restart)")

    # --------------------------------------------------------------- input
    @staticmethod
    def _is_human(player):
        # Human exposes selected_move; AI does not (duck typing, no rule logic).
        return hasattr(player, "selected_move")

    def on_click(self, x, y):
        """Handle a board click. Returns True if a stone was placed."""
        if not self.running or self.game.game_status != "playing":
            return False
        player = self.game.current_player
        if not self._is_human(player):
            return False  # ignore clicks during the AI's turn

        cell = pixel_to_cell(x, y, CELL_SIZE, MARGIN, self.game.board.size)
        if cell is None:
            return False

        player.selected_move = cell
        if not self.game.play_move():
            player.selected_move = None
            self.show_input("Invalid move")
            return False

        self.draw_board()
        if self.game.game_status != "playing":
            self.show_result()
        else:
            self.show_input()
            self.schedule_ai_turn()
        return True

    # ----------------------------------------------------------- AI turns
    def schedule_ai_turn(self):
        """If the current player is an AI, play one stone after a short delay.
        An AI turn is two stones, so this re-schedules itself between stones."""
        if (self.root is None or not self.running
                or self.game.game_status != "playing"
                or self._is_human(self.game.current_player)):
            return
        self.root.after(AI_DELAY_MS, self._ai_step)

    def _ai_step(self):
        if not self.running or self.game.game_status != "playing":
            return
        if not self.game.play_move():  # no-arg call: Game asks the AI
            self.show_input("AI could not move")
            return
        self.draw_board()
        if self.game.game_status != "playing":
            self.show_result()
        else:
            self.show_input()
            self.schedule_ai_turn()

    # ---------------------------------------------------- restart / close
    def on_restart(self):
        self.game.restart_game()
        self.draw_board()
        self.show_input()
        self.schedule_ai_turn()

    def on_close(self):
        self.running = False
        if self.root is not None:
            self.root.destroy()
