"""Sample-and-hold integration of the power pushed by the Vimar cloud."""
from types import SimpleNamespace

import pytest

from custom_components.vimar_cloud.energy import MAX_STEP_SECONDS, PowerIntegrator


def test_steady_load_without_updates_is_counted():
    # 250 W for a whole night with no update from the cloud: ticks every 60 s
    it = PowerIntegrator()
    assert it.sample(250.0, 0.0, 1, True) == 0.0
    kwh = sum(it.tick(t, 1, True) for t in range(60, 8 * 3600 + 1, 60))
    assert kwh == pytest.approx(2.0)  # 250 W × 8 h


def test_previous_power_holds_until_the_change():
    it = PowerIntegrator()
    it.sample(1000.0, 0.0, 1, True)
    kwh = sum(it.tick(t, 1, True) for t in range(60, 1800, 60))
    kwh += it.sample(0.0, 1800.0, 1, True)
    assert kwh == pytest.approx(0.5)  # 1 kW for half an hour
    assert it.tick(1860.0, 1, True) == 0.0


def test_disconnection_is_not_integrated():
    it = PowerIntegrator()
    it.sample(500.0, 0.0, 1, True)
    assert it.tick(60.0, 1, True) == pytest.approx(500 * 60 / 3.6e6)
    assert it.tick(120.0, 1, False) == 0.0          # disconnected
    assert it.tick(180.0, 1, False) == 0.0
    assert it.sample(400.0, 3600.0, 2, True) == 0.0  # new session: fresh start
    assert it.tick(3660.0, 2, True) == pytest.approx(400 * 60 / 3.6e6)


def test_reading_from_an_old_session_is_not_carried_over():
    it = PowerIntegrator()
    it.sample(500.0, 0.0, 1, True)
    assert it.sample(500.0, 60.0, 2, True) == 0.0  # reconnected in between


def test_home_assistant_frozen_is_not_integrated():
    it = PowerIntegrator()
    it.sample(1000.0, 0.0, 1, True)
    assert it.tick(MAX_STEP_SECONDS + 1, 1, True) == 0.0
    assert it.tick(MAX_STEP_SECONDS + 61, 1, True) == pytest.approx(1000 * 60 / 3.6e6)


def test_invalid_power_keeps_the_last_valid_one():
    it = PowerIntegrator()
    it.sample(100.0, 0.0, 1, True)
    it.sample(float("nan"), 60.0, 1, True)
    assert it.power_w == 100.0


def test_sensor_ticks_and_updates(monkeypatch):
    from custom_components.vimar_cloud import sensor

    clock = [0.0]
    monkeypatch.setattr(sensor.time, "monotonic", lambda: clock[0])
    client = SimpleNamespace(
        session_id=1, connected=True,
        get_state=lambda idsf, sfe: "300",
    )
    ent = sensor.VimarEnergySensor(client, 1, "Consumo", None, "u")
    ent.async_write_ha_state = lambda: None
    ent._feed()
    for t in range(60, 3601, 60):
        clock[0] = float(t)
        ent._on_tick()
    assert ent.native_value == pytest.approx(0.3)  # 300 W for one hour, no updates
