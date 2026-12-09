"""Issue #23: potenza negativa (immissione in rete) = 0 W per i kWh di consumo."""
import logging
import math
from types import SimpleNamespace

from custom_components.vimar_cloud.sensor import consumption_power_w


def test_positive_power_unchanged():
    assert consumption_power_w(SimpleNamespace(entity_id="sensor.x"), 250.0) == 250.0


def test_negative_power_counts_as_zero_and_logs_once(caplog):
    ent = SimpleNamespace(entity_id="sensor.gestione_carichi_consumo_totale")
    with caplog.at_level(logging.INFO):
        assert consumption_power_w(ent, -60.0) == 0.0
        assert consumption_power_w(ent, -250.0) == 0.0
    msgs = [r.getMessage() for r in caplog.records if "negative power" in r.getMessage()]
    assert len(msgs) == 1 and "sensor.gestione_carichi_consumo_totale" in msgs[0]


def test_non_finite_is_skipped():
    assert consumption_power_w(SimpleNamespace(entity_id="sensor.x"), math.nan) is None
