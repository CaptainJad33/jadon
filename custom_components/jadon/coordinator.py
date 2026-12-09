"""MariaDB polling coordinator for Jadon."""

from __future__ import annotations

import logging
from datetime import datetime
from typing import Any

import pymysql
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PASSWORD, CONF_PORT, CONF_USERNAME
from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import (
    CONF_DATABASE,
    CONF_SSL,
    DEFAULT_SCAN_INTERVAL,
    DOMAIN,
    PRESENCE_WINDOW_MINUTES,
)

_LOGGER = logging.getLogger(__name__)


class JadonCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Fetch Jadon statistics directly from its MariaDB database."""

    config_entry: ConfigEntry

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        self.hass = hass
        self.entry = entry
        super().__init__(
            hass,
            _LOGGER,
            name="Jadon",
            update_interval=DEFAULT_SCAN_INTERVAL,
        )

    def _connection(self):
        """Create a short-lived read-only database connection."""
        data = self.entry.data
        options: dict[str, Any] = {
            "host": data[CONF_HOST],
            "port": int(data[CONF_PORT]),
            "user": data[CONF_USERNAME],
            "password": data[CONF_PASSWORD],
            "database": data[CONF_DATABASE],
            "charset": "utf8mb4",
            "connect_timeout": 8,
            "read_timeout": 8,
            "write_timeout": 8,
            "autocommit": True,
            "cursorclass": pymysql.cursors.DictCursor,
        }
        if data.get(CONF_SSL, False):
            options["ssl_verify_cert"] = True
            options["ssl_verify_identity"] = True
        return pymysql.connect(**options)

    @staticmethod
    def _as_text(value: Any) -> str | None:
        """Convert database date/time values to a simple ISO-like string."""
        if value is None:
            return None
        if isinstance(value, datetime):
            return value.isoformat(sep=" ")
        return str(value)

    def _fetch_data(self) -> dict[str, Any]:
        """Run read-only queries; execute this function in HA's executor."""
        connection = self._connection()
        try:
            with connection.cursor() as cursor:
                cursor.execute("SELECT COUNT(*) AS value FROM users")
                registered_players = int(cursor.fetchone()["value"])

                cursor.execute(
                    """
                    SELECT u.username, up.last_seen_at
                    FROM user_presence AS up
                    INNER JOIN users AS u ON u.id = up.user_id
                    WHERE up.last_seen_at >= (NOW() - INTERVAL 5 MINUTE)
                    ORDER BY up.last_seen_at DESC, u.username ASC
                    """
                )
                online_players = [
                    {
                        "username": str(row["username"] or ""),
                        "last_seen_at": self._as_text(row["last_seen_at"]),
                    }
                    for row in cursor.fetchall()
                ]

                cursor.execute(
                    """
                    SELECT id, name, slug, lower_is_better
                    FROM games
                    WHERE is_visible = 1
                    ORDER BY name ASC
                    """
                )
                games = [
                    {
                        "id": int(row["id"]),
                        "name": str(row["name"]),
                        "slug": str(row["slug"]),
                        "lower_is_better": bool(row["lower_is_better"]),
                    }
                    for row in cursor.fetchall()
                ]

                cursor.execute(
                    """
                    SELECT COUNT(*) AS value
                    FROM game_scores AS gs
                    INNER JOIN games AS g ON g.id = gs.game_id
                    WHERE g.is_visible = 1
                    """
                )
                saved_scores = int(cursor.fetchone()["value"])

                cursor.execute(
                    "SELECT COALESCE(SUM(games_played), 0) AS value FROM user_stats"
                )
                total_games_played = int(cursor.fetchone()["value"])

                cursor.execute(
                    """
                    SELECT COUNT(*) AS value
                    FROM user_achievements AS ua
                    INNER JOIN achievements AS a ON a.id = ua.achievement_id
                    INNER JOIN games AS g ON g.id = a.game_id
                    WHERE g.is_visible = 1
                    """
                )
                unlocked_achievements = int(cursor.fetchone()["value"])

                cursor.execute(
                    """
                    SELECT gs.score, gs.player_name, gs.created_at,
                           g.name AS game_name, g.slug AS game_slug
                    FROM game_scores AS gs
                    INNER JOIN games AS g ON g.id = gs.game_id
                    WHERE g.is_visible = 1
                    ORDER BY gs.created_at DESC, gs.id DESC
                    LIMIT 10
                    """
                )
                recent_scores = [
                    {
                        "score": int(row["score"]),
                        "player": str(row["player_name"]),
                        "game": str(row["game_name"]),
                        "game_slug": str(row["game_slug"]),
                        "created_at": self._as_text(row["created_at"]),
                    }
                    for row in cursor.fetchall()
                ]

                # Jadon supports games where a lower score is better (MiniGolf).
                # Rank separately for each game using its lower_is_better flag.
                cursor.execute(
                    """
                    SELECT game_name, game_slug, player, best_score,
                           updated_at, rank_position
                    FROM (
                        SELECT
                            g.name AS game_name,
                            g.slug AS game_slug,
                            u.username AS player,
                            gbs.best_score,
                            gbs.updated_at,
                            ROW_NUMBER() OVER (
                                PARTITION BY g.id
                                ORDER BY
                                    CASE WHEN g.lower_is_better = 1
                                         THEN gbs.best_score END ASC,
                                    CASE WHEN g.lower_is_better = 0
                                         THEN gbs.best_score END DESC,
                                    gbs.updated_at ASC
                            ) AS rank_position
                        FROM game_best_scores AS gbs
                        INNER JOIN games AS g ON g.id = gbs.game_id
                        INNER JOIN users AS u ON u.id = gbs.user_id
                        WHERE g.is_visible = 1
                    ) AS ranked_scores
                    WHERE rank_position <= 3
                    ORDER BY game_name ASC, rank_position ASC
                    """
                )
                best_scores = [
                    {
                        "game": str(row["game_name"]),
                        "game_slug": str(row["game_slug"]),
                        "player": str(row["player"]),
                        "score": int(row["best_score"]),
                        "rank": int(row["rank_position"]),
                        "updated_at": self._as_text(row["updated_at"]),
                    }
                    for row in cursor.fetchall()
                ]

            return {
                "online_count": len(online_players),
                "online_players": online_players,
                "registered_players": registered_players,
                "games_count": len(games),
                "games": games,
                "saved_scores": saved_scores,
                "total_games_played": total_games_played,
                "unlocked_achievements": unlocked_achievements,
                "recent_scores": recent_scores,
                "best_scores": best_scores,
                "presence_window_minutes": PRESENCE_WINDOW_MINUTES,
            }
        finally:
            connection.close()

    async def _async_update_data(self) -> dict[str, Any]:
        """Poll MariaDB without blocking Home Assistant's event loop."""
        try:
            return await self.hass.async_add_executor_job(self._fetch_data)
        except pymysql.MySQLError as err:
            _LOGGER.warning("Impossible de lire les statistiques Jadon depuis MariaDB: %s", err)
            raise UpdateFailed(f"Connexion MariaDB Jadon impossible: {err}") from err
        except (OSError, TimeoutError) as err:
            raise UpdateFailed(f"Connexion réseau Jadon impossible: {err}") from err
