"""Constants for the dé EV Charger (local) integration.

DP numbers and decoding rules come from lachand/EV_charger's `depow_v2`
profile (MIT), which matches tuya_local's config for product gxrtu5vljdthtd3g.
"""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "de_ev_charger"

CONF_DEVICE_ID: Final = "device_id"
CONF_LOCAL_KEY: Final = "local_key"
CONF_PROTOCOL_VERSION: Final = "protocol_version"
CONF_SCAN_INTERVAL: Final = "scan_interval"

PROTOCOL_AUTO: Final = "auto"
PROTOCOL_VERSIONS: Final = ("3.5", "3.4", "3.3")
DEFAULT_SCAN_INTERVAL_S: Final = 30
MIN_SCAN_INTERVAL_S: Final = 10
MAX_SCAN_INTERVAL_S: Final = 600

# A failed poll keeps the last good reading for this many polls before the
# entities go unavailable. Tuya chargers drop the odd read (one local slot,
# Wi-Fi hiccups), and flapping to "unavailable" every few minutes is noise.
FAILED_POLLS_BEFORE_UNAVAILABLE: Final = 3

# Data points (depow_v2 / dé EV Charger).
DP_WORK_STATE: Final = "101"  # int: 200 ready, 204 paused, 300 charging
DP_METRICS: Final = "102"  # JSON: L1 [dV, dA, ...], t (0.1 C), e (0.1 kWh), d (0.1 s)
DP_ALARM: Final = "104"
DP_LAST_SESSION: Final = "105"  # JSON: c (0.1 kWh), d (s) of the last completed session
DP_ADJUST_CURRENT: Final = "107"  # JSON list of the app's current presets
DP_WORK_STATE_DEBUG: Final = "109"  # str: SLEEP, IDLE, IDLEINS, WORKING, ...
DP_DO_CHARGE: Final = "140"  # bool: start/stop charging
DP_CURRENT_TARGET: Final = "150"  # int: setpoint in A
DP_SCHEDULE: Final = "151"  # JSON: {"m": 2 on | 0 off, "dt": 0, "ss": "HH:MM", "se": "HH:MM"}
DP_MAX_CURRENT: Final = "152"  # int: hardware maximum in A

WORK_STATE_CODE_CHARGING: Final = 300
WORK_STATE_CHARGING: Final = "WORKING"

STATUS_MAP: Final[dict[str, str]] = {
    "SLEEP": "sleep",
    "IDLE": "idle",
    "IDLEINS": "plugged_in",
    "WORKING": "charging",
    "WAIT": "waiting",
    "ERRORPAUSE": "fault",
    "PAUSE": "paused",
    "STOP": "charged",
}
STATUS_OPTIONS: Final = tuple(dict.fromkeys(STATUS_MAP.values()))

# IEC 61851 floor; the ceiling comes from DP 152.
MIN_CURRENT_A: Final = 6
FALLBACK_MAX_CURRENT_A: Final = 16
