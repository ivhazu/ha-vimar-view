"""Vimar Cloud select platform for load control and thermostat settings."""
from __future__ import annotations

import logging

from homeassistant.components.select import SelectEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.const import EntityCategory
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .api import VimarCloudClient
from .const import (
    CHANGE_OVER_COOLING,
    CHANGE_OVER_HEATING,
    DOMAIN,
    LOAD_STATE_AUTO,
    LOAD_STATE_FORCED_OFF,
    LOAD_STATE_FORCED_ON,
    SFE_CMD_CHANGE_OVER_MODE,
    SFE_CMD_OFF_BEHAVIOUR,
    SFE_CMD_ON_BEHAVIOUR,
    SFE_STATE_CHANGE_OVER_MODE,
    SFE_STATE_LOAD,
    SFE_STATE_OFF_BEHAVIOUR,
    SFE_STATE_ON_BEHAVIOUR,
)
from .device_info import device_info_for_idsf

_LOGGER = logging.getLogger(__name__)

# Modalità che l'utente può impostare. "Forced off" non è un comando valido:
# lo imposta solo il gateway quando il consumo supera la soglia di distacco.
SELECTABLE_OPTIONS = [LOAD_STATE_AUTO, LOAD_STATE_FORCED_ON]


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    client: VimarCloudClient = hass.data[DOMAIN][entry.entry_id]
    entities = []
    for idsf, device in client.devices.items():
        if device.get("device_type") == "load_control":
            entities.append(VimarLoadSelect(client, idsf, entry))
        elif device.get("device_type") == "thermostat":
            sfetypes = device.get("sfetypes") or []
            for cfg in THERMOSTAT_SETTINGS:
                if cfg[1] in sfetypes:
                    entities.append(VimarThermostatSelect(client, idsf, entry, *cfg))
    async_add_entities(entities)


# Mode a thermostat takes when it is switched on / off from outside the Vimar app (its keys,
# HomeKit...): use the labels in VIEW's configuration screens. The protocol
# values differ from the display names and from the active HA climate presets.
ON_BEHAVIOUR_OPTIONS = {"Auto": "Automatico", "Manual": "Manuale", "Reduction": "Riduzione"}
OFF_BEHAVIOUR_OPTIONS = {"Off": "Spento", "Absence": "Economy", "Protection": "Protezione"}
SEASON_OPTIONS = {CHANGE_OVER_COOLING: "Estate", CHANGE_OVER_HEATING: "Inverno"}
THERMOSTAT_SETTINGS = [
    ("Modo all'accensione", SFE_STATE_ON_BEHAVIOUR, SFE_CMD_ON_BEHAVIOUR, ON_BEHAVIOUR_OPTIONS,
     "on_behaviour", "mdi:power-on"),
    ("Modo allo spegnimento", SFE_STATE_OFF_BEHAVIOUR, SFE_CMD_OFF_BEHAVIOUR, OFF_BEHAVIOUR_OPTIONS,
     "off_behaviour", "mdi:power-off"),
    ("Stagione", SFE_STATE_CHANGE_OVER_MODE, SFE_CMD_CHANGE_OVER_MODE, SEASON_OPTIONS,
     "season", "mdi:calendar"),
]


class VimarThermostatSelect(SelectEntity):
    """Thermostat configuration backed by one gateway state and command."""

    _attr_has_entity_name = True

    def __init__(self, client, idsf, entry, name, state_sfe, cmd_sfe, options, suffix, icon) -> None:
        self._client = client
        self._idsf = idsf
        self._state_sfe = state_sfe
        self._cmd_sfe = cmd_sfe
        self._options = options
        self._attr_name = name
        self._attr_icon = icon
        self._attr_options = list(options.values())
        self._attr_unique_id = f"{entry.entry_id}_{idsf}_{suffix}"
        self._attr_device_info = device_info_for_idsf(client, idsf, entry)
        # On/off behaviour are settings; the season stays among the controls
        if suffix != "season":
            self._attr_entity_category = EntityCategory.CONFIG

    async def async_added_to_hass(self) -> None:
        self._client.register_state_callback(self._on_update)

    async def async_will_remove_from_hass(self) -> None:
        self._client.unregister_state_callback(self._on_update)

    @callback
    def _on_update(self, updated):
        if self._idsf in updated:
            self.async_write_ha_state()

    @property
    def current_option(self) -> str | None:
        return self._options.get(self._client.get_state(self._idsf, self._state_sfe))

    async def async_select_option(self, option: str) -> None:
        value = next((v for v, name in self._options.items() if name == option), None)
        if value is None:
            raise ServiceValidationError(f"'{option}' is not one of {self._attr_options}")
        await self._client.set_climate_value(self._idsf, self._cmd_sfe, value)


class VimarLoadSelect(SelectEntity):
    _attr_has_entity_name = True

    def __init__(self, client: VimarCloudClient, idsf: int, entry: ConfigEntry) -> None:
        self._client = client
        self._idsf = idsf
        self._attr_name = "Modalità"
        self._attr_unique_id = f"{DOMAIN}_{idsf}_load_select"
        self._attr_device_info = device_info_for_idsf(client, idsf, entry)

    async def async_added_to_hass(self) -> None:
        self._client.register_state_callback(self._on_update)

    async def async_will_remove_from_hass(self) -> None:
        self._client.unregister_state_callback(self._on_update)

    @callback
    def _on_update(self, updated):
        if self._idsf in updated:
            self.async_write_ha_state()

    @property
    def options(self) -> list[str]:
        # "Forced off" compare tra le opzioni solo mentre è attivo, così lo stato
        # viene mostrato correttamente ma non si può selezionare.
        if self.current_option == LOAD_STATE_FORCED_OFF:
            return [*SELECTABLE_OPTIONS, LOAD_STATE_FORCED_OFF]
        return SELECTABLE_OPTIONS

    @property
    def current_option(self):
        state = self._client.get_state(self._idsf, SFE_STATE_LOAD)
        if state is None:
            return None
        if state.startswith("Auto"):
            return LOAD_STATE_AUTO
        if state == "Forced on":
            return LOAD_STATE_FORCED_ON
        if state == "Forced off":
            return LOAD_STATE_FORCED_OFF
        return LOAD_STATE_AUTO

    async def async_select_option(self, option: str) -> None:
        if option not in SELECTABLE_OPTIONS:
            if option == self.current_option:
                return  # già attivo, niente da inviare
            raise ServiceValidationError(
                f"'{option}' cannot be selected: it is set automatically by the "
                "Vimar gateway when the disconnect threshold is exceeded"
            )
        await self._client.set_load(self._idsf, option)
