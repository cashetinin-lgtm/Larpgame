"""Game states."""

from enum import Enum, auto


class GameState(Enum):
    TITLE = auto()
    SPACE = auto()
    BREACHING = auto()
    INTERIOR = auto()
    PAUSED = auto()
    GAME_OVER = auto()
    VICTORY = auto()
