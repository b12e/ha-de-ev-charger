"""Turn one raw DPS read into a ChargerState. Pure: no I/O, no Home Assistant."""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from .const import (
    DP_ADJUST_CURRENT,
    DP_ALARM,
    DP_CURRENT_TARGET,
    DP_DO_CHARGE,
    DP_LAST_SESSION,
    DP_MAX_CURRENT,
    DP_METRICS,
    DP_SCHEDULE,
    DP_WORK_STATE,
    DP_WORK_STATE_DEBUG,
    FALLBACK_MAX_CURRENT_A,
    MIN_CURRENT_A,
    STATUS_MAP,
    WORK_STATE_CHARGING,
    WORK_STATE_CODE_CHARGING,
)


@dataclass(frozen=True, slots=True)
class Schedule:
    enabled: bool
    start: str  # "HH:MM"
    end: str  # "HH:MM"


@dataclass(frozen=True, slots=True)
class ChargerState:
    status: str | None
    raw_state: str
    charging: bool
    do_charge: bool | None
    voltage: float | None  # V
    current: float  # A
    power: float  # kW
    temperature: float | None  # C
    session_energy: float | None  # kWh
    session_duration: int | None  # s
    last_session_energy: float | None  # kWh
    last_session_duration: int | None  # s
    current_setpoint: int | None  # A
    max_current: int | None  # A
    current_presets: tuple[int, ...]
    alarm: str | None
    schedule: Schedule

    @property
    def allowed_currents(self) -> tuple[int, ...]:
        """1 A steps from the lowest app preset (or 6 A) to the hardware max."""
        low = min(self.current_presets) if self.current_presets else MIN_CURRENT_A
        if self.max_current is not None:
            high = self.max_current
        elif self.current_presets:
            high = max(self.current_presets)
        else:
            high = FALLBACK_MAX_CURRENT_A
        return tuple(range(low, high + 1)) if high >= low else (low,)


def decode(dps: dict[str, Any]) -> ChargerState:
    metrics = _json_object(dps.get(DP_METRICS))
    last = _json_object(dps.get(DP_LAST_SESSION))
    schedule = _json_object(dps.get(DP_SCHEDULE))

    raw_state = (_text(dps.get(DP_WORK_STATE_DEBUG)) or "UNKNOWN").upper()
    work_state = _int(dps.get(DP_WORK_STATE))
    do_charge = _bool(dps.get(DP_DO_CHARGE))
    # Some units report SLEEP once the display goes dark mid-charge while
    # DP 101 stays at 300.
    asleep_but_charging = raw_state == "SLEEP" and work_state == WORK_STATE_CODE_CHARGING
    charging = raw_state == WORK_STATE_CHARGING or do_charge is True or asleep_but_charging

    voltage = current = None
    l1 = metrics.get("L1")
    if isinstance(l1, list) and len(l1) >= 2:
        voltage = _float(l1[0], scale=0.1)
        current = _float(l1[1], scale=0.1)
    # The charger keeps echoing the last current after a session ends.
    metered_current = (current or 0.0) if charging else 0.0
    power_kw = round((voltage or 0.0) * metered_current / 1000.0, 3)

    temperature = _float(metrics.get("t"), scale=0.1)

    return ChargerState(
        status=STATUS_MAP["WORKING"] if asleep_but_charging else STATUS_MAP.get(raw_state),
        raw_state=raw_state,
        charging=charging,
        do_charge=do_charge,
        voltage=voltage,
        current=round(metered_current, 1),
        power=power_kw,
        temperature=temperature,
        session_energy=_float(metrics.get("e"), scale=0.1, digits=2),
        session_duration=_seconds(metrics.get("d"), scale=0.1),
        last_session_energy=_float(last.get("c"), scale=0.1, digits=2),
        last_session_duration=_seconds(last.get("d"), scale=1.0),
        current_setpoint=_int(dps.get(DP_CURRENT_TARGET)),
        max_current=_int(dps.get(DP_MAX_CURRENT)),
        current_presets=_int_list(dps.get(DP_ADJUST_CURRENT)),
        alarm=_alarm_text(dps.get(DP_ALARM)),
        schedule=Schedule(
            enabled=schedule.get("m", 0) == 2,
            start=_text(schedule.get("ss")) or "00:00",
            end=_text(schedule.get("se")) or "00:00",
        ),
    )


def schedule_payload(schedule: Schedule) -> str:
    """The DP 151 string for a schedule, in the charger's compact JSON."""
    return json.dumps(
        {"m": 2 if schedule.enabled else 0, "dt": 0, "ss": schedule.start, "se": schedule.end},
        separators=(",", ":"),
    )


def _json_object(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return raw
    if isinstance(raw, str):
        try:
            value = json.loads(raw)
        except json.JSONDecodeError:
            return {}
        return value if isinstance(value, dict) else {}
    return {}


def _int_list(raw: Any) -> tuple[int, ...]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return ()
    if not isinstance(raw, list):
        return ()
    return tuple(sorted({v for v in (_int(item) for item in raw) if v is not None}))


def _text(raw: Any) -> str | None:
    if raw is None:
        return None
    text = str(raw).strip()
    return text or None


def _int(raw: Any) -> int | None:
    if isinstance(raw, bool):
        return None
    try:
        return int(raw)
    except (TypeError, ValueError):
        return None


def _float(raw: Any, *, scale: float, digits: int = 1) -> float | None:
    if raw is None or isinstance(raw, bool):
        return None
    try:
        return round(float(raw) * scale, digits)
    except (TypeError, ValueError):
        return None


def _seconds(raw: Any, *, scale: float) -> int | None:
    value = _float(raw, scale=scale, digits=3)
    return None if value is None else int(value)


def _bool(raw: Any) -> bool | None:
    if isinstance(raw, bool):
        return raw
    if isinstance(raw, int):
        return bool(raw)
    if isinstance(raw, str):
        lowered = raw.strip().lower()
        if lowered in {"true", "1", "on"}:
            return True
        if lowered in {"false", "0", "off"}:
            return False
    return None


def _alarm_text(raw: Any) -> str | None:
    if raw is None:
        return None
    if isinstance(raw, str):
        return raw.strip() or None
    try:
        return json.dumps(raw, separators=(",", ":"))
    except TypeError:
        return str(raw)
