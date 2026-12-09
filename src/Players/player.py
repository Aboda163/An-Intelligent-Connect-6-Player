class Player:
    """
    Base class for all Connect6 players.

    name: player's name
    color: player's display color

    get_move returns:
        (row, col) or None
    """

    def __init__(self, name, color):
        self.name = name
        self.color = color

    def get_move(
        self,
        board=None,
        player_id=None,
        stones_remaining=None
    ):
        raise NotImplementedError(
            "Subclasses must implement get_move()"
        )