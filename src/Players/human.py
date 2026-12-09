from src.Players.player import Player


class Human(Player):

    def __init__(self, name, color):
        super().__init__(name, color)

        self.selected_move = None

    def get_move(
        self,
        board=None,
        player_id=None,
        stones_remaining=None
    ):
        move = self.selected_move

        self.selected_move = None

        return move