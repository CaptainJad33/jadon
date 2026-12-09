"""Sensors for Jadon."""
from __future__ import annotations

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry, async_add_entities) -> None:
    """Create Jadon statistic sensors."""
    coordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        [
            JadonSensor(coordinator, entry, "online_count", "Joueurs en ligne", "mdi:account-group", "online_count"),
            JadonSensor(coordinator, entry, "players_count", "Joueurs inscrits", "mdi:account-multiple", "players_count"),
            JadonSensor(coordinator, entry, "games_count", "Jeux disponibles", "mdi:gamepad-variant", "games_count"),
            JadonSensor(coordinator, entry, "scores_count", "Scores enregistrés", "mdi:counter", "scores_count"),
            JadonSensor(coordinator, entry, "latest_score", "Dernier score", "mdi:trophy", "latest_score"),
        ]
    )


class JadonSensor(CoordinatorEntity, SensorEntity):
    """Representation of one Jadon statistic."""

    _attr_has_entity_name = True
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator, entry: ConfigEntry, key: str, name: str, icon: str, data_key: str) -> None:
        super().__init__(coordinator)
        self._key = key
        self._data_key = data_key
        self._attr_name = name
        self._attr_icon = icon
        self._attr_unique_id = f"{entry.entry_id}_{key}"
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Jadon",
            manufacturer="Jadon",
            configuration_url="https://jadon.fr",
        )

    @property
    def native_value(self):
        data = self.coordinator.data or {}
        if self._key == "latest_score":
            latest = data.get("latest_scores", [])
            return int(latest[0].get("score", 0)) if latest else 0
        return int(data.get(self._data_key, 0))

    @property
    def extra_state_attributes(self):
        data = self.coordinator.data or {}
        if self._key == "online_count":
            return {"joueurs": data.get("online_users", []), "fenetre_presence_minutes": data.get("presence_window_minutes", 5)}
        if self._key == "latest_score":
            latest = data.get("latest_scores", [])
            return {"joueur": latest[0].get("player") if latest else None, "jeu": latest[0].get("game") if latest else None, "date": latest[0].get("created_at") if latest else None}
        if self._key == "scores_count":
            return {"derniers_scores": data.get("latest_scores", [])}
        if self._key == "games_count":
            return {"jeux": data.get("games", [])}
        return None
