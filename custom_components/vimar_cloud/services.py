"""Servizi dell'integrazione.

`vimar_cloud.rebuild_energy_history` ricalcola lo storico a lungo termine (le
statistiche orarie usate dalla dashboard Energia) di un sensore kWh
dell'integrazione partendo dallo storico della potenza corrispondente: per ogni
ora, kWh = potenza media dell'ora (W) / 1000. Utile se lo storico dell'energia è
stato rovinato da un bug, mentre quello della potenza è corretto (issue #10).

Con `source: vimar` (solo per il consumo totale dell'energy manager) si usano
invece i kWh misurati da Vimar: valori orari veri per gli ultimi 7 giorni,
totale giornaliero distribuito sulle ore per i giorni precedenti (fino a 366).
Utile quando anche lo storico della potenza è sbagliato (HA spento, integrazione
disconnessa).
"""
from __future__ import annotations

from datetime import datetime, timedelta
import logging
from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv, entity_registry as er
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .program import (
    DAYS,
    day_from_periods,
    day_from_text,
    format_week,
    merge_days,
    parse_week,
    slot_minutes,
    week_as_text,
)

_LOGGER = logging.getLogger(__name__)

SERVICE_REBUILD_ENERGY_HISTORY = "rebuild_energy_history"
ATTR_START = "start"
ATTR_END = "end"
ATTR_SOURCE = "source"
SOURCE_POWER = "power"
SOURCE_VIMAR = "vimar"
CONSUMPTION_SSTYPE = "SS_EnergyConsumption_GL"

REBUILD_SCHEMA = vol.Schema({
    vol.Required("entity_id"): cv.entity_id,
    vol.Required(ATTR_START): cv.datetime,
    vol.Optional(ATTR_END): cv.datetime,
    vol.Optional(ATTR_SOURCE, default=SOURCE_POWER): vol.In([SOURCE_POWER, SOURCE_VIMAR]),
})

# unique_id del sensore kWh → unique_id del sensore di potenza da cui è calcolato
_ENERGY_TO_POWER_SUFFIX = (
    ("_total_kwh", "_total_power"),
    ("_automation_kwh", "_automation_power"),
    ("_kwh", "_power"),
)


def power_unique_id(energy_unique_id: str) -> str | None:
    for energy_suffix, power_suffix in _ENERGY_TO_POWER_SUFFIX:
        if energy_unique_id.endswith(energy_suffix):
            return energy_unique_id[: -len(energy_suffix)] + power_suffix
    return None


def _row_start(row: dict) -> datetime:
    start = row["start"]
    if isinstance(start, (int, float)):
        return dt_util.utc_from_timestamp(start)
    return dt_util.as_utc(start)


def floor_hour(when: datetime) -> datetime:
    return dt_util.as_utc(when).replace(minute=0, second=0, microsecond=0)


def compute_rows(
    hourly_mean_w: dict[datetime, float | None],
    start: datetime,
    end: datetime,
    base_sum: float,
    base_state: float,
    old_states: dict[datetime, float] | None = None,
) -> list[dict]:
    """Righe orarie {start, state, sum} da `start` (incluso) a `end` (escluso).

    Si ricalcola solo `sum` (quello che usa la dashboard Energia). `state` resta
    la lettura originale del sensore, dove c'era, altrimenti l'ultima nota: se
    fosse ricalcolato anche lui, alla fine del periodo non combacerebbe più con il
    valore reale del sensore e nel grafico dello storico comparirebbe un salto.
    """
    old_states = old_states or {}
    rows: list[dict] = []
    total = 0.0
    state = base_state
    hour = start
    while hour < end:
        mean = hourly_mean_w.get(hour)
        if mean is not None and mean > 0:
            total += mean / 1000.0  # W medi su un'ora → kWh
        if old_states.get(hour) is not None:
            state = old_states[hour]
        rows.append({
            "start": hour,
            "state": round(state, 4),
            "sum": round(base_sum + total, 4),
        })
        hour += timedelta(hours=1)
    return rows


async def _async_rebuild(hass: HomeAssistant, call: ServiceCall) -> ServiceResponse:
    from homeassistant.components.recorder import get_instance
    from homeassistant.components.recorder.statistics import (
        async_import_statistics,
        get_metadata,
        statistics_during_period,
    )

    energy_id: str = call.data["entity_id"]
    registry = er.async_get(hass)
    energy_entry = registry.async_get(energy_id)
    if energy_entry is None or energy_entry.platform != DOMAIN:
        raise ServiceValidationError(f"{energy_id} is not a Vimar View Cloud sensor")
    power_uid = power_unique_id(energy_entry.unique_id or "")
    power_id = registry.async_get_entity_id("sensor", DOMAIN, power_uid) if power_uid else None
    if power_id is None:
        raise ServiceValidationError(f"{energy_id} is not an energy (kWh) sensor computed from power")

    now_hour = floor_hour(dt_util.utcnow())
    start = floor_hour(call.data[ATTR_START])
    end = min(floor_hour(call.data.get(ATTR_END) or now_hour), now_hour)
    if start >= end:
        raise ServiceValidationError("The start must be at least one full hour in the past")

    source = call.data.get(ATTR_SOURCE, SOURCE_POWER)
    vimar_wh: dict[datetime, float] = {}
    if source == SOURCE_VIMAR:
        from .telemetry import vimar_hourly_wh

        client = hass.data.get(DOMAIN, {}).get(energy_entry.config_entry_id)
        telemetry = getattr(client, "telemetry", None)
        idsf = telemetry.series.get(CONSUMPTION_SSTYPE) if telemetry is not None else None
        if not (energy_entry.unique_id or "").endswith("_total_kwh") or idsf is None:
            raise ServiceValidationError(
                "The Vimar source is available only for the total consumption sensor "
                "of the energy manager, when Vimar provides the consumption telemetry"
            )
        hourly_tel, daily = telemetry.series_data(idsf)
        vimar_wh = vimar_hourly_wh(hourly_tel, daily, start, end, dt_util.now().date())
        if not vimar_wh:
            raise ServiceValidationError("Vimar has no consumption data for the chosen range")

    instance = get_instance(hass)

    def _read() -> tuple[dict, dict, dict]:
        meta = get_metadata(hass, statistic_ids={energy_id})
        power = statistics_during_period(hass, start, end, {power_id}, "hour", None, {"mean"})
        before = statistics_during_period(
            hass, start - timedelta(days=31), start, {energy_id}, "hour", None, {"sum", "state"}
        )
        current = statistics_during_period(hass, start, end, {energy_id}, "hour", None, {"sum", "state"})
        return meta, power, {"before": before.get(energy_id, []), "current": current.get(energy_id, [])}

    meta, power, energy = await instance.async_add_executor_job(_read)
    if energy_id not in meta:
        raise ServiceValidationError(f"{energy_id} has no long-term statistics yet")
    metadata = dict(meta[energy_id][1])

    hourly = {_row_start(r): r.get("mean") for r in power.get(power_id, [])}
    # Fonte Vimar: kWh misurati da Vimar dove ci sono (Wh in un'ora = W medi),
    # potenza per le ore che Vimar non copre (es. oggi).
    hourly.update(vimar_wh)
    last_before = energy["before"][-1] if energy["before"] else {}
    base_sum = float(last_before.get("sum") or 0.0)
    base_state = float(last_before.get("state") or 0.0)
    old_states = {_row_start(r): r.get("state") for r in energy["current"]}
    rows = compute_rows(hourly, start, end, base_sum, base_state, old_states)

    async_import_statistics(hass, metadata, rows)

    # Le ore successive a `end` restano come sono, spostate dello stesso delta,
    # così il grafico non mostra salti al confine.
    old_end_sum = energy["current"][-1].get("sum") if energy["current"] else None
    delta = round(rows[-1]["sum"] - float(old_end_sum), 4) if old_end_sum is not None else 0.0
    if delta:
        instance.async_adjust_statistics(energy_id, end, delta, metadata.get("unit_of_measurement") or "kWh")

    rebuilt_kwh = round(rows[-1]["sum"] - base_sum, 3)
    _LOGGER.info(
        "Vimar: rebuilt %s from %s, %d hours, %.3f kWh (adjustment after end: %+.3f kWh)",
        energy_id, power_id, len(rows), rebuilt_kwh, delta,
    )
    return {
        "entity_id": energy_id,
        "power_entity_id": power_id,
        "hours": len(rows),
        "source": source,
        "hours_from_vimar": sum(1 for r in rows if r["start"] in vimar_wh),
        "hours_without_data": sum(1 for r in rows if hourly.get(r["start"]) is None),
        "energy_kwh": rebuilt_kwh,
        "adjustment_after_end_kwh": delta,
    }


# ─── Thermostat weekly program ────────────────────────────────────────────────

SERVICE_SET_WEEKLY_PROGRAM = "set_weekly_program"
SEASON_HEAT = "heat"
SEASON_COOL = "cool"

PERIOD_SCHEMA = vol.Schema({
    vol.Required("start"): cv.string,
    vol.Required("end"): cv.string,
    vol.Required("level"): vol.All(vol.Coerce(int), vol.In([1, 2, 3])),
})

WEEKLY_PROGRAM_SCHEMA = vol.All(
    vol.Schema({
        vol.Required("entity_id"): cv.entity_id,
        vol.Optional("season", default=SEASON_HEAT): vol.In([SEASON_HEAT, SEASON_COOL]),
        # Required on purpose: forgetting it must not overwrite the whole week
        vol.Required("days"): vol.All(cv.ensure_list, vol.Length(min=1), [vol.In(DAYS)]),
        vol.Exclusive("levels", "program"): cv.string,
        vol.Exclusive("periods", "program"): vol.All(cv.ensure_list, [PERIOD_SCHEMA]),
        vol.Optional("base_level", default=1): vol.All(vol.Coerce(int), vol.In([1, 2, 3])),
    }),
    cv.has_at_least_one_key("levels", "periods"),
)


def _thermostat(hass: HomeAssistant, entity_id: str):
    """The client and the idsf behind a climate entity of this integration."""
    entry = er.async_get(hass).async_get(entity_id)
    if entry is None or entry.platform != DOMAIN or entry.domain != "climate":
        raise ServiceValidationError(f"{entity_id} is not a Vimar View Cloud thermostat")
    client = hass.data.get(DOMAIN, {}).get(entry.config_entry_id)
    prefix, suffix = f"{entry.config_entry_id}_", "_climate"
    uid = entry.unique_id or ""
    if client is None or not (uid.startswith(prefix) and uid.endswith(suffix)):
        raise ServiceValidationError(f"{entity_id} is not available")
    return client, int(uid[len(prefix):-len(suffix)])


async def _async_set_weekly_program(hass: HomeAssistant, call: ServiceCall) -> ServiceResponse:
    from .const import (
        SFE_CMD_COOL_PROGRAM_WEEKLY,
        SFE_CMD_HEAT_PROGRAM_WEEKLY,
        SFE_STATE_COOL_PROGRAM_WEEKLY,
        SFE_STATE_HEAT_PROGRAM_WEEKLY,
    )

    client, idsf = _thermostat(hass, call.data["entity_id"])
    heating = call.data["season"] == SEASON_HEAT
    state_sfe = SFE_STATE_HEAT_PROGRAM_WEEKLY if heating else SFE_STATE_COOL_PROGRAM_WEEKLY
    cmd_sfe = SFE_CMD_HEAT_PROGRAM_WEEKLY if heating else SFE_CMD_COOL_PROGRAM_WEEKLY
    week = parse_week(client.get_state(idsf, state_sfe))
    if week is None:
        raise ServiceValidationError(f"{call.data['entity_id']} has no weekly program")
    slots = len(week[0])
    try:
        if "levels" in call.data:
            day = day_from_text(call.data["levels"], slots)
        else:
            day = day_from_periods(call.data["periods"], call.data["base_level"], slots)
    except (KeyError, ValueError) as err:
        raise ServiceValidationError(str(err)) from err
    new_week = merge_days(week, call.data["days"], day)
    if new_week != week:
        await client.set_climate_value(idsf, cmd_sfe, format_week(new_week))
    return {"program": week_as_text(new_week), "slot_minutes": slot_minutes(slots)}


def async_register_services(hass: HomeAssistant) -> None:
    if not hass.services.has_service(DOMAIN, SERVICE_SET_WEEKLY_PROGRAM):
        async def _program_handler(call: ServiceCall) -> ServiceResponse:
            return await _async_set_weekly_program(hass, call)

        hass.services.async_register(
            DOMAIN,
            SERVICE_SET_WEEKLY_PROGRAM,
            _program_handler,
            schema=WEEKLY_PROGRAM_SCHEMA,
            supports_response=SupportsResponse.OPTIONAL,
        )

    if hass.services.has_service(DOMAIN, SERVICE_REBUILD_ENERGY_HISTORY):
        return

    async def _handler(call: ServiceCall) -> ServiceResponse:
        return await _async_rebuild(hass, call)

    hass.services.async_register(
        DOMAIN,
        SERVICE_REBUILD_ENERGY_HISTORY,
        _handler,
        schema=REBUILD_SCHEMA,
        supports_response=SupportsResponse.OPTIONAL,
    )
