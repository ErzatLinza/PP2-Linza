"""Shared configuration and settings helpers for the Snake game."""

import json
import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / "settings.json"

# Window and grid
WIDTH = 900
HEIGHT = 600
GRID_SIZE = 30
FPS = 60

# Playable area
PLAY_LEFT = GRID_SIZE
PLAY_RIGHT = WIDTH - GRID_SIZE
PLAY_TOP = GRID_SIZE * 2
PLAY_BOTTOM = HEIGHT - GRID_SIZE

# Gameplay rules
START_SPEED = 5
FOODS_PER_LEVEL = 3
FOOD_LIFETIME_MS = 5000

POWERUP_LIFETIME_MS = 8000
POWERUP_EFFECT_MS = 5000
POISON_LIFETIME_MS = 7000

# PostgreSQL connection
DB_CONFIG = {
    "dbname": os.getenv("SNAKE_DB_NAME", "snake_game"),
    "user": os.getenv("SNAKE_DB_USER", "postgres"),
    "password": os.getenv("SNAKE_DB_PASSWORD", "aqi21213"),
    "host": os.getenv("SNAKE_DB_HOST", "localhost"),
    "port": int(os.getenv("SNAKE_DB_PORT", "5432")),
    "connect_timeout": 3,
}

DEFAULT_SETTINGS = {
    "snake_color": [0, 120, 255],
    "grid_overlay": True,
    "sound": True,
}


def valid_color(value):
    """Check whether a value is a valid RGB color."""
    return (
        isinstance(value, list)
        and len(value) == 3
        and all(
            isinstance(number, int) and 0 <= number <= 255
            for number in value
        )
    )


def load_settings():
    """Load preferences from settings.json."""
    settings = DEFAULT_SETTINGS.copy()

    try:
        with SETTINGS_FILE.open("r", encoding="utf-8") as file:
            saved = json.load(file)

        if valid_color(saved.get("snake_color")):
            settings["snake_color"] = saved["snake_color"]

        if isinstance(saved.get("grid_overlay"), bool):
            settings["grid_overlay"] = saved["grid_overlay"]

        if isinstance(saved.get("sound"), bool):
            settings["sound"] = saved["sound"]

    except (FileNotFoundError, json.JSONDecodeError, OSError):
        # Use default settings if the file cannot be loaded.
        pass

    return settings


def save_settings(settings):
    """Save preferences to settings.json."""
    clean_settings = {
        "snake_color": list(settings["snake_color"]),
        "grid_overlay": bool(settings["grid_overlay"]),
        "sound": bool(settings["sound"]),
    }

    with SETTINGS_FILE.open("w", encoding="utf-8") as file:
        json.dump(clean_settings, file, indent=4)