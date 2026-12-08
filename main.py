"""Entry point for Pixel Space Docking."""

from src.game import Game


def main() -> None:
    game = Game()
    game.run()


if __name__ == "__main__":
    main()
