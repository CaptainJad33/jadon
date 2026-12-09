"""Sensors for Jadon statistics."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from homeassistant.components.sensor import SensorEntity, SensorStateClass
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import DeviceInfo
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import JadonCoordinator


@dataclass(frozen=True, kw_only=True)
class JadonSensorDescription:
    """Describe a Jadon statistic sensor."""

    key: str
    name: str
    icon: str
    state_class: SensorStateClass | None = SensorStateClass.MEASUREMENT


SENSORS: tuple[JadonSensorDescription, ...] = (
    JadonSensorDescription(
        key="online_count",
        name="Joueurs en ligne",
        icon="mdi:account-group",
    ),
    JadonSensorDescription(
        key="registered_players",
        name="Joueurs inscrits",
        icon="mdi:account-multiple",
    ),
    JadonSensorDescription(
        key="games_count",
        name="Jeux disponibles",
        icon="mdi:gamepad-variant",
    ),
    JadonSensorDescription(
        key="total_games_played",
        name="Parties jouées",
        icon="mdi:controller-classic",
    ),
    JadonSensorDescription(
        key="saved_scores",
        name="Scores enregistrés",
        icon="mdi:counter",
    ),
    JadonSensorDescription(
        key="unlocked_achievements",
        name="Succès débloqués",
        icon="mdi:medal",
    ),
    JadonSensorDescription(
        key="latest_score",
        name="Dernier score",
        icon="mdi:trophy",
        state_class=None,
    ),
)


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up the Jadon sensors."""
    coordinator: JadonCoordinator = hass.data[DOMAIN][entry.entry_id]
    async_add_entities(
        JadonSensor(coordinator, entry, description)
        for description in SENSORS
    )


class JadonSensor(CoordinatorEntity[JadonCoordinator], SensorEntity):
    """Represent one statistic from the Jadon website."""

    entity_description: JadonSensorDescription
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: JadonCoordinator,
        entry: ConfigEntry,
        description: JadonSensorDescription,
    ) -> None:
        super().__init__(coordinator)
        self.entity_description = description
        self._attr_name = description.name
        self._attr_icon = description.icon
        self._attr_state_class = description.state_class
        self._attr_unique_id = f"{entry.entry_id}_{description.key}"
        self._key = description.key
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, entry.entry_id)},
            name="Jadon",
            manufacturer="Jadon",
            configuration_url="https://jadon.fr",
        )

    @property
    def native_value(self) -> int | None:
        """Return the sensor value."""
        data: dict[str, Any] = self.coordinator.data or {}
        if self._key == "latest_score":
            scores = data.get("recent_scores", [])
            return int(scores[0]["score"]) if scores else None
        value = data.get(self._key)
        return int(value) if value is not None else None

    @property
    def extra_state_attributes(self) -> dict[str, Any] | None:
        """Expose useful lists and context without creating dozens of entities."""
        data: dict[str, Any] = self.coordinator.data or {}
        if self._key == "online_count":
            return {
                "joueurs": data.get("online_players", []),
                "fenetre_presence_minutes": data.get("presence_window_minutes", 5),
            }
        if self._key == "games_count":
            return {"jeux": data.get("games", [])}
        if self._key == "saved_scores":
            return {
                "derniers_scores": data.get("recent_scores", []),
                "meilleurs_scores_par_jeu": data.get("best_scores", []),
            }
        if self._key == "latest_score":
            scores = data.get("recent_scores", [])
            latest = scores[0] if scores else {}
            return {
                "joueur": latest.get("player"),
                "jeu": latest.get("game"),
                "date": latest.get("created_at"),
                "10_derniers_scores": scores,
            }
        return None
