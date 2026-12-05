"""Decoder tests. Run with: uv run --with pytest pytest -q (no Home Assistant needed)."""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

# Load const.py and decode.py on their own, without the package __init__
# (which imports Home Assistant).
_PKG = Path(__file__).resolve().parents[1] / "custom_components" / "de_ev_charger"
for _name in ("const", "decode"):
    _spec = importlib.util.spec_from_file_location(f"de_ev_charger.{_name}", _PKG / f"{_name}.py")
    _mod = importlib.util.module_from_spec(_spec)
    sys.modules[f"de_ev_charger.{_name}"] = _mod
    _spec.loader.exec_module(_mod)

from de_ev_charger.decode import Schedule, decode, schedule_payload  # noqa: E402

CHARGING = {
    "101": 300,
    "102": json.dumps(
        {"L1": [2304, 159, 36], "L2": [0, 0, 0], "L3": [0, 0, 0], "t": 312, "e": 52, "d": 94200}
    ),
    "105": json.dumps({"c": 118, "d": 20160}),
    "107": "[6,8,10,13,16]",
    "109": "WORKING",
    "140": True,
    "150": 16,
    "151": json.dumps({"m": 2, "dt": 0, "ss": "00:00", "se": "08:00"}),
    "152": 16,
}


def test_charging_reading() -> None:
    s = decode(CHARGING)
    assert s.status == "charging"
    assert s.charging is True
    assert s.voltage == 230.4
    assert s.current == 15.9
    assert s.power == round(230.4 * 15.9 / 1000, 3)
    assert s.temperature == 31.2
    assert s.session_energy == 5.2
    assert s.session_duration == 9420
    assert s.last_session_energy == 11.8
    assert s.last_session_duration == 20160
    assert s.current_setpoint == 16
    assert s.allowed_currents == tuple(range(6, 17))
    assert s.schedule == Schedule(enabled=True, start="00:00", end="08:00")


def test_stale_current_is_zeroed_when_not_charging() -> None:
    dps = {**CHARGING, "101": 200, "109": "IDLEINS", "140": False}
    s = decode(dps)
    assert s.status == "plugged_in"
    assert s.charging is False
    assert s.current == 0.0
    assert s.power == 0.0
    assert s.voltage == 230.4


def test_sleep_with_work_state_300_counts_as_charging() -> None:
    dps = {**CHARGING, "109": "SLEEP"}
    del dps["140"]
    s = decode(dps)
    assert s.status == "charging"
    assert s.charging is True


def test_missing_dps_do_not_crash() -> None:
    s = decode({"109": "IDLE"})
    assert s.status == "idle"
    assert s.voltage is None
    assert s.power == 0.0
    assert s.schedule == Schedule(enabled=False, start="00:00", end="00:00")
    assert s.allowed_currents == tuple(range(6, 17))


def test_schedule_payload_round_trips() -> None:
    sched = Schedule(enabled=True, start="23:30", end="07:45")
    payload = schedule_payload(sched)
    assert payload == '{"m":2,"dt":0,"ss":"23:30","se":"07:45"}'
    assert decode({"151": payload}).schedule == sched
    assert schedule_payload(Schedule(False, "00:00", "08:00")).startswith('{"m":0,')
