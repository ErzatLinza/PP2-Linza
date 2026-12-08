"""PostgreSQL operations for players, saved sessions, and leaderboards."""

from contextlib import closing

from config import DB_CONFIG

try:
    import psycopg2
except ImportError:  # The game can still open and explain what is missing.
    psycopg2 = None


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS players (
    id       SERIAL PRIMARY KEY,
    username VARCHAR(50) UNIQUE NOT NULL
);

CREATE TABLE IF NOT EXISTS game_sessions (
    id            SERIAL PRIMARY KEY,
    player_id     INTEGER NOT NULL REFERENCES players(id) ON DELETE CASCADE,
    score         INTEGER NOT NULL CHECK (score >= 0),
    level_reached INTEGER NOT NULL CHECK (level_reached >= 1),
    played_at     TIMESTAMP NOT NULL DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_game_sessions_score
    ON game_sessions (score DESC);
"""


class DatabaseManager:
    """Use short connections so a dropped connection does not crash the game."""

    def __init__(self):
        self.available = False
        self.last_error = ""

    def _connect(self):
        if psycopg2 is None:
            raise RuntimeError("psycopg2 is not installed")
        return psycopg2.connect(**DB_CONFIG)

    def initialize(self):
        """Create the two required tables when the game starts."""
        try:
            with closing(self._connect()) as connection:
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute(SCHEMA_SQL)
            self.available = True
            self.last_error = ""
            return True
        except Exception as error:  # Keep the game playable while DB is offline.
            self.available = False
            self.last_error = self._friendly_error(error)
            return False

    def save_result(self, username, score, level_reached):
        """Create/reuse a player and automatically save one game session."""
        try:
            with closing(self._connect()) as connection:
                with connection:
                    with connection.cursor() as cursor:
                        cursor.execute(
                            """
                            INSERT INTO players (username)
                            VALUES (%s)
                            ON CONFLICT (username)
                            DO UPDATE SET username = EXCLUDED.username
                            RETURNING id;
                            """,
                            (username,),
                        )
                        player_id = cursor.fetchone()[0]

                        cursor.execute(
                            """
                            INSERT INTO game_sessions
                                (player_id, score, level_reached)
                            VALUES (%s, %s, %s);
                            """,
                            (player_id, score, level_reached),
                        )
            self.available = True
            self.last_error = ""
            return True
        except Exception as error:
            self.available = False
            self.last_error = self._friendly_error(error)
            return False

    def get_personal_best(self, username):
        """Return a player's highest saved score, or zero for a new player."""
        try:
            with closing(self._connect()) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT COALESCE(MAX(gs.score), 0)
                        FROM players AS p
                        LEFT JOIN game_sessions AS gs ON gs.player_id = p.id
                        WHERE p.username = %s;
                        """,
                        (username,),
                    )
                    best = cursor.fetchone()[0]
            self.available = True
            self.last_error = ""
            return int(best)
        except Exception as error:
            self.available = False
            self.last_error = self._friendly_error(error)
            return 0

    def get_top_scores(self, limit=10):
        """Return the best ten saved sessions for the leaderboard screen."""
        try:
            with closing(self._connect()) as connection:
                with connection.cursor() as cursor:
                    cursor.execute(
                        """
                        SELECT p.username,
                               gs.score,
                               gs.level_reached,
                               TO_CHAR(gs.played_at, 'YYYY-MM-DD')
                        FROM game_sessions AS gs
                        JOIN players AS p ON p.id = gs.player_id
                        ORDER BY gs.score DESC,
                                 gs.level_reached DESC,
                                 gs.played_at ASC
                        LIMIT %s;
                        """,
                        (limit,),
                    )
                    rows = cursor.fetchall()
            self.available = True
            self.last_error = ""
            return rows
        except Exception as error:
            self.available = False
            self.last_error = self._friendly_error(error)
            return []

    @staticmethod
    def _friendly_error(error):
        """Make database errors short enough to display inside the window."""
        message = str(error).strip().splitlines()[0] if str(error).strip() else "Unknown error"
        if len(message) > 95:
            message = message[:92] + "..."
        return message

