"""GameUI: tkinter rendering, input and AI-turn scheduling (owner: Sara).

Contains NO rule logic. Pixel/cell math lives in module-level pure functions so
tests can run without a display.
"""
try:  # tkinter may be missing / no display in CI; pure functions still work
    import tkinter as tk
except Exception:  # pragma: no cover
    tk = None

from src.game.board import Board
from src.ai.Heuristic import Heuristic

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

        self.selected_size = game.board.size
        self.selected_heuristic = 1       
        self.use_alpha_beta = True        
        self.stats_label = None          
        self.size_entry = None
        self.heur_var = None
        self.algo_var = None
    # ---------------------------------------------------------- setup / run
    def handle_input(self):
        """Create the window and bind click, restart and close."""
        size = self.game.board.size
        span = MARGIN * 2 + CELL_SIZE * (size - 1)

        self.root = tk.Tk()
        self.root.title("Intelligent Connect-6")

        control_frame = tk.Frame(self.root, pady=5)
        control_frame.pack(fill="x")

        tk.Label(control_frame, text="Board Size (6-25):", font=("Arial", 10, "bold")).pack(side="left", padx=(8, 2))
        self.size_entry = tk.Entry(control_frame, width=4, font=("Arial", 10), justify="center")
        self.size_entry.insert(0, str(self.selected_size))  
        self.size_entry.pack(side="left", padx=2)

        tk.Label(control_frame, text="Heuristic:", font=("Arial", 10, "bold")).pack(side="left", padx=(10, 2))
        self.heur_var = tk.IntVar(value=self.selected_heuristic)
        tk.OptionMenu(control_frame, self.heur_var, 1, 2).pack(side="left", padx=2)

        tk.Label(control_frame, text="Algorithm:", font=("Arial", 10, "bold")).pack(side="left", padx=(10, 2))
        self.algo_var = tk.StringVar(value="Alpha-Beta")
        tk.OptionMenu(control_frame, self.algo_var, "Alpha-Beta", "Minimax").pack(side="left", padx=2)

        tk.Button(
            control_frame, text="Apply & New Game", bg="#2563eb", fg="white",
            font=("Arial", 9, "bold"), command=self.on_apply_settings
        ).pack(side="left", padx=10)

        self.canvas = tk.Canvas(self.root, width=span, height=span, bg=BOARD_COLOR)
        self.canvas.pack()
        self.status_label = tk.Label(self.root, text="", font=("Arial", 12))
        self.status_label.pack(fill="x")

        self.stats_label = tk.Label(self.root, text="AI Stats: waiting for AI move...", font=("Arial", 10), fg="#475569")
        self.stats_label.pack(fill="x")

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

    def _update_ai_stats(self):
        if self.stats_label is None:
            return
        for p in self.game.players:
            if hasattr(p, "search_engine"):
                se = p.search_engine
                h_type = getattr(se.heuristic, "heuristic_type", 1)
                algo = "Alpha-Beta" if getattr(se, "use_alpha_beta", True) else "Minimax"
                self.stats_label.config(
                    text=f"AI [{algo} | H{h_type}] -> Visited: {se.nodes_visited:,} nodes | Time: {se.last_search_time:.3f}s"
                )
                break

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
        
        self._update_ai_stats()
        
        self.draw_board()
        if self.game.game_status != "playing":
            self.show_result()
        else:
            self.show_input()
            self.schedule_ai_turn()

    def on_apply_settings(self):
        raw_val = self.size_entry.get().strip()
        if not raw_val.isdigit():
            self.show_input("Invalid size! Enter an integer (6 - 25).")
            return

        new_size = int(raw_val)
        if not (6 <= new_size <= 25):
            self.show_input("Board size must be between 6 and 25!")
            return

        new_heur = self.heur_var.get()
        new_ab = (self.algo_var.get() == "Alpha-Beta")

        self.selected_size = new_size
        self.selected_heuristic = new_heur
        self.use_alpha_beta = new_ab

        for p in self.game.players:
            if hasattr(p, "search_engine"):
                p.search_engine.heuristic = Heuristic(heuristic_type=new_heur)
                p.search_engine.use_alpha_beta = new_ab

        if hasattr(self.game, "board_size"):
            self.game.board_size = new_size

        self.on_restart()

        if self.game.board.size != new_size:
            self.game.board = Board(size=new_size)

        span = MARGIN * 2 + CELL_SIZE * (new_size - 1)
        if self.canvas is not None:
            self.canvas.config(width=span, height=span)
            self.draw_board()

    # ---------------------------------------------------- restart / close
    def on_restart(self):
        self.game.restart_game()
        if self.stats_label is not None:
            self.stats_label.config(text="AI Stats: waiting for AI move...")
        self.draw_board()
        self.show_input()
        self.schedule_ai_turn()

    def on_close(self):
        self.running = False
        if self.root is not None:
            self.root.destroy()
