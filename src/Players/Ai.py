from src.Players.player import Player
from src.ai.search_engine import SearchEngine


class AI(Player):

    def __init__(
        self,
        name,
        color,
        search_engine=None,
        max_depth=4
    ):
        super().__init__(name, color)

        if search_engine is None:
            search_engine = SearchEngine(
                max_depth=max_depth
            )

        self.search_engine = search_engine

    def get_move(
        self,
        board=None,
        player_id=None,
        stones_remaining=None
    ):
        if board is None:
            raise ValueError("Board cannot be None")

        return self.search_engine.choose_move(
            board,
            player_id,
            stones_remaining
        )