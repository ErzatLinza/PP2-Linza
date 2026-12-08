"""TSIS 4 Snake Game entry point."""

import pygame

from db import DatabaseManager
from game import SnakeApplication


def main():
    # A mono mixer lets game.py create small sound effects without asset files.
    pygame.mixer.pre_init(44_100, -16, 1, 512)
    pygame.init()

    database = DatabaseManager()
    database.initialize()

    application = SnakeApplication(database)
    application.run()

    pygame.quit()


if __name__ == "__main__":
    main()

