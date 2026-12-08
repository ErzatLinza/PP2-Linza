"""Load and save Racer settings and leaderboard data."""

import json
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent
SETTINGS_FILE = BASE_DIR / "settings.json"
LEADERBOARD_FILE = BASE_DIR / "leaderboard.json"

DEFAULT_SETTINGS = {
    "sound": True,
    "car_color": "Red",
    "difficulty": "Normal",
}


def _read_json(path, default):
    """Return JSON data, or a safe default if the file is missing/broken."""
    try:
        with path.open("r", encoding="utf-8") as file:
            return json.load(file)
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return default.copy() if isinstance(default, dict) else list(default)


def _write_json(path, data):
    """Write indented JSON so the saved file is easy to read."""
    try:
        with path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=4)
        return True
    except OSError:
        return False


def load_settings():
    """Load settings and fill any missing values with defaults."""
    saved = _read_json(SETTINGS_FILE, DEFAULT_SETTINGS)
    settings = DEFAULT_SETTINGS.copy()
    if isinstance(saved, dict):
        settings.update(saved)

    if settings["car_color"] not in ("Red", "Blue", "Green", "Yellow"):
        settings["car_color"] = "Red"
    if settings["difficulty"] not in ("Easy", "Normal", "Hard"):
        settings["difficulty"] = "Normal"
    settings["sound"] = bool(settings["sound"])
    return settings


def save_settings(settings):
    """Save settings immediately when the player changes an option."""
    return _write_json(SETTINGS_FILE, settings)


def load_leaderboard():
    """Return leaderboard rows ordered from highest to lowest score."""
    rows = _read_json(LEADERBOARD_FILE, [])
    if not isinstance(rows, list):
        return []

    valid_rows = []
    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            valid_rows.append({
                "name": str(row.get("name", "Player"))[:12],
                "score": int(row.get("score", 0)),
                "distance": int(row.get("distance", 0)),
            })
        except (TypeError, ValueError):
            continue
    return sorted(valid_rows, key=lambda item: item["score"], reverse=True)[:10]


def add_score(name, score, distance):
    """Add one result and keep only the best ten scores."""
    rows = load_leaderboard()
    rows.append({
        "name": (name.strip() or "Player")[:12],
        "score": int(score),
        "distance": int(distance),
    })
    rows.sort(key=lambda item: (item["score"], item["distance"]), reverse=True)
    rows = rows[:10]
    _write_json(LEADERBOARD_FILE, rows)
    return rows
