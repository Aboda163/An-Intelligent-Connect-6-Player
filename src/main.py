from src.Players.human import Human
from src.Players.Ai import AI
from src.game.game import Game
from src.ui.game_ui import GameUI


def main():
    # Create the human player
    human = Human(
        name="Human",
        color="black"
    )

    # Create the AI player
    ai = AI(
        name="Computer",
        color="white",
        max_depth=4
    )

    # Create the game with both players
    game = Game(
        players=[human, ai],
        board_size=19
    )

    # Create and run the graphical interface
    game_ui = GameUI(game)
    game_ui.run()


if __name__ == "__main__":
    main()