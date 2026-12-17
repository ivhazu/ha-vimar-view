"""Thermostat weekly program (T1/T2/T3), on/off behaviour and timed manual duration."""
import asyncio
import json
from types import SimpleNamespace
from unittest.mock import patch

import pytest
from homeassistant.exceptions import ServiceValidationError

from custom_components.vimar_cloud import climate, number, program, select, services
from custom_components.vimar_cloud.const import (
    CHANGE_OVER_COOLING,
    CHANGE_OVER_HEATING,
    SFE_CMD_CHANGE_OVER_MODE,
    SFE_CMD_COOL_PROGRAM_SETPOINTS,
    SFE_CMD_HEAT_PROGRAM_SETPOINTS,
    SFE_CMD_HEAT_PROGRAM_WEEKLY,
    SFE_CMD_OFF_BEHAVIOUR,
    SFE_CMD_ON_BEHAVIOUR,
    SFE_CMD_TIMED_MANUAL,
    SFE_STATE_CHANGE_OVER_MODE,
    SFE_STATE_COOL_PROGRAM_SETPOINTS,
    SFE_STATE_HEAT_PROGRAM_SETPOINTS,
    SFE_STATE_HEAT_PROGRAM_WEEKLY,
    SFE_STATE_OFF_BEHAVIOUR,
    SFE_STATE_ON_BEHAVIOUR,
    SFE_STATE_TIMED_MANUAL,
)

IDSF = 7973384
# Levels 1-3 (T1-T3) as the Vimar app shows them: weekdays T3 06:00-07:40 and 17:20-23:00, else T2
WEEKDAY = [2] * 18 + [3] * 5 + [2] * 29 + [3] * 17 + [2] * 3
WEEKEND = [2] * 24 + [3] * 45 + [2] * 3
# As the gateway sends it (captured from a thermostat zone): the same levels counted from 0
WEEK = json.dumps([[x - 1 for x in WEEKDAY]] * 5 + [[x - 1 for x in WEEKEND]] * 2, separators=(",", ":"))


class FakeClient:
    def __init__(self) -> None:
        self.states = {
            SFE_STATE_HEAT_PROGRAM_WEEKLY: WEEK,
            SFE_STATE_HEAT_PROGRAM_SETPOINTS: "[16.0,19.0,21.0]",
            SFE_STATE_ON_BEHAVIOUR: "Auto",
            SFE_STATE_OFF_BEHAVIOUR: "Absence",
            SFE_STATE_TIMED_MANUAL: "60",
        }
        self.sent: list[tuple[str, str]] = []

    def get_state(self, idsf, sfetype):
        assert idsf == IDSF
        return self.states.get(sfetype)

    async def set_climate_value(self, idsf, cmd, value):
        assert idsf == IDSF
        self.sent.append((cmd, value))


def run(coro):
    return asyncio.run(coro)


def test_week_round_trip_matches_the_gateway_format():
    week = program.parse_week(WEEK)
    assert len(week) == 7 and len(week[0]) == 72
    assert week[0] == WEEKDAY and week[6] == WEEKEND
    assert program.format_week(week) == WEEK
    assert program.slot_minutes(72) == 20


def test_unused_program_is_all_t1():
    week = program.parse_week(json.dumps([[0] * 72] * 7))
    assert week == [[1] * 72] * 7


def test_bad_weeks_are_rejected():
    assert program.parse_week(None) is None
    assert program.parse_week("[[1,1],[1,1]]") is None
    assert program.parse_week("not json") is None
    assert program.parse_week(json.dumps([[5] * 72] * 7)) is None
    with pytest.raises(ValueError):
        program.format_week([[4] * 72] * 7)


def test_day_from_periods():
    day = program.day_from_periods(
        [{"start": "06:00", "end": "07:40", "level": 3}, {"start": "17:20", "end": "23:00", "level": 3}], 2, 72)
    assert day == WEEKDAY
    assert program.day_from_periods([{"start": "23:00", "end": "24:00", "level": 3}], 1, 72)[-3:] == [3, 3, 3]
    assert program.day_from_periods([{"start": "23:00", "end": "00:00", "level": 3}], 1, 72)[-3:] == [3, 3, 3]


@pytest.mark.parametrize("period", [
    {"start": "06:10", "end": "07:00", "level": 2},  # not on a 20-minute boundary
    {"start": "08:00", "end": "07:00", "level": 2},  # ends before it starts
    {"start": "06:00", "end": "07:00", "level": 4},  # no T4
    {"start": "25:00", "end": "26:00", "level": 2},
])
def test_day_from_periods_rejects(period):
    with pytest.raises(ValueError):
        program.day_from_periods([period], 1, 72)


def test_day_from_text():
    assert program.day_from_text("".join(map(str, WEEKDAY)), 72) == WEEKDAY
    with pytest.raises(ValueError):
        program.day_from_text("12", 72)
    with pytest.raises(ValueError):
        program.day_from_text("4" * 72, 72)


def test_climate_shows_the_program_as_text():
    entity = climate.VimarClimate.__new__(climate.VimarClimate)
    entity._client, entity._idsf = FakeClient(), IDSF
    attrs = entity.extra_state_attributes
    assert attrs["heat_program"][0] == "".join(map(str, WEEKDAY))
    assert attrs["heat_program"][6] == "".join(map(str, WEEKEND))
    assert attrs["program_slot_minutes"] == 20
    assert "cool_program" not in attrs
    assert "heat_program" in climate.VimarClimate._unrecorded_attributes


def test_t2_change_sends_all_three_temperatures():
    client = FakeClient()
    entity = number.VimarProgramSetpointNumber(
        client, IDSF, "heat", 1, SFE_STATE_HEAT_PROGRAM_SETPOINTS, SFE_CMD_HEAT_PROGRAM_SETPOINTS, None, "entry")
    assert entity.native_value == 19.0
    assert entity.unique_id == f"entry_{IDSF}_heat_program_t2"
    run(entity.async_set_native_value(19.5))
    assert client.sent == [(SFE_CMD_HEAT_PROGRAM_SETPOINTS, "[16.0,19.5,21.0]")]


def test_cooling_temperatures_support_the_summer_editor_values():
    client = FakeClient()
    client.states[SFE_STATE_COOL_PROGRAM_SETPOINTS] = "[4.0,4.1,4.2]"
    entity = number.VimarProgramSetpointNumber(
        client, IDSF, "cool", 2, SFE_STATE_COOL_PROGRAM_SETPOINTS,
        SFE_CMD_COOL_PROGRAM_SETPOINTS, None, "entry")
    assert entity.entity_registry_enabled_default is False
    assert entity.native_min_value == 4.0
    assert entity.native_step == 0.1
    assert entity.native_value == 4.2
    run(entity.async_set_native_value(4.3))
    assert client.sent == [(SFE_CMD_COOL_PROGRAM_SETPOINTS, "[4.0,4.1,4.3]")]


def test_timed_manual_duration():
    client = FakeClient()
    entity = number.VimarTimedManualNumber(client, IDSF, None, "entry")
    assert entity.native_value == 60
    run(entity.async_set_native_value(30.0))
    assert client.sent == [(SFE_CMD_TIMED_MANUAL, "30")]


def _behaviour(client, index):
    entity = select.VimarThermostatSelect.__new__(select.VimarThermostatSelect)
    _, state_sfe, cmd_sfe, options, _, _ = select.THERMOSTAT_SETTINGS[index]
    entity._client, entity._idsf = client, IDSF
    entity._state_sfe, entity._cmd_sfe, entity._options = state_sfe, cmd_sfe, options
    entity._attr_options = list(options.values())
    return entity


def test_behaviour_selects():
    client = FakeClient()
    on, off = _behaviour(client, 0), _behaviour(client, 1)
    assert on.current_option == "Automatico"
    assert on.options == ["Automatico", "Manuale", "Riduzione"]
    assert off.current_option == "Economy"
    assert off.options == ["Spento", "Economy", "Protezione"]
    run(on.async_select_option("Manuale"))
    run(off.async_select_option("Spento"))
    run(off.async_select_option("Economy"))
    assert client.sent == [
        (SFE_CMD_ON_BEHAVIOUR, "Manual"),
        (SFE_CMD_OFF_BEHAVIOUR, "Off"),
        (SFE_CMD_OFF_BEHAVIOUR, "Absence"),
    ]
    with pytest.raises(ServiceValidationError):
        run(off.async_select_option("Riduzione"))


def test_season_does_not_change_the_active_preset():
    client = FakeClient()
    client.states[SFE_STATE_CHANGE_OVER_MODE] = CHANGE_OVER_HEATING
    season = _behaviour(client, 2)
    assert season.current_option == "Inverno"
    assert season.options == ["Estate", "Inverno"]
    run(season.async_select_option("Estate"))
    assert client.sent == [(SFE_CMD_CHANGE_OVER_MODE, CHANGE_OVER_COOLING)]


def _service_call(monkeypatch, client, **data):
    hass = SimpleNamespace()
    monkeypatch.setattr(services, "_thermostat", lambda hass, entity_id: (client, IDSF))
    data = services.WEEKLY_PROGRAM_SCHEMA({"entity_id": "climate.zona_giorno", **data})
    return run(services._async_set_weekly_program(hass, SimpleNamespace(data=data)))


def test_service_changes_only_the_chosen_days(monkeypatch):
    client = FakeClient()
    result = _service_call(monkeypatch, client, days=["sat", "sun"], base_level=1,
                           periods=[{"start": "08:00", "end": "22:00", "level": 3}])
    (cmd, value), = client.sent
    assert cmd == SFE_CMD_HEAT_PROGRAM_WEEKLY
    week = json.loads(value)
    assert week[:5] == [[x - 1 for x in WEEKDAY]] * 5
    assert week[5] == week[6] == [0] * 24 + [2] * 42 + [0] * 6  # T1, then T3 08:00-22:00
    assert result["program"][5].count("3") == 42 and result["slot_minutes"] == 20


def test_service_sends_nothing_when_nothing_changes(monkeypatch):
    client = FakeClient()
    _service_call(monkeypatch, client, days=["mon"], levels="".join(map(str, WEEKDAY)))
    assert client.sent == []


def test_service_needs_periods_or_levels():
    import voluptuous as vol
    with pytest.raises(vol.Invalid):
        services.WEEKLY_PROGRAM_SCHEMA({"entity_id": "climate.x"})
    with pytest.raises(vol.Invalid):
        services.WEEKLY_PROGRAM_SCHEMA({"entity_id": "climate.x", "levels": "1", "periods": []})


def test_service_requires_the_days():
    import voluptuous as vol
    with pytest.raises(vol.Invalid):
        services.WEEKLY_PROGRAM_SCHEMA({"entity_id": "climate.x", "levels": "1" * 72})
    with pytest.raises(vol.Invalid):
        services.WEEKLY_PROGRAM_SCHEMA({"entity_id": "climate.x", "days": [], "levels": "1" * 72})


def test_settings_are_configuration_entities():
    from homeassistant.const import EntityCategory
    from custom_components.vimar_cloud import number, select, switch

    entry = SimpleNamespace(entry_id="e1")
    client = FakeClient()
    with patch.object(select, "device_info_for_idsf", lambda *a: None), \
         patch.object(switch, "device_info_for_idsf", lambda *a: None):
        on, off, season = (select.VimarThermostatSelect(client, IDSF, entry, *cfg)
                           for cfg in select.THERMOSTAT_SETTINGS)
        anticip = switch.VimarOptimizationSwitch(client, IDSF, entry)
    t1 = number.VimarProgramSetpointNumber(client, IDSF, "heat", 0, "s", "c", None, "e1")
    timed = number.VimarTimedManualNumber(client, IDSF, None, "e1")
    for ent in (on, off, anticip, t1, timed):
        assert ent.entity_category == EntityCategory.CONFIG
    assert season.entity_category is None
