"""Thin async wrapper around tinytuya for one charger.

Reads never write. The charger beeps on every DP write, so writes only happen
when an entity is asked to change a value that differs from the last reading.
"""

from __future__ import annotations

import asyncio
import logging
from typing import Any

import tinytuya

from .const import DP_CURRENT_TARGET, DP_DO_CHARGE, DP_SCHEDULE, PROTOCOL_VERSIONS
from .decode import ChargerState, Schedule, decode, schedule_payload

LOGGER = logging.getLogger(__name__)

SOCKET_TIMEOUT_S = 5
SOCKET_RETRY_LIMIT = 1
IO_TIMEOUT_S = 20


class ChargerError(Exception):
    """The charger could not be read or did not accept a command."""


class ChargerClient:
    def __init__(self, host: str, device_id: str, local_key: str, version: str) -> None:
        self.host = host
        self.device_id = device_id
        self._local_key = local_key
        self.version = version
        # The charger serves one local connection at a time, so every read and
        # write goes through this lock. tinytuya opens and closes the socket per
        # call (non-persistent), which leaves the slot free between polls.
        self._lock = asyncio.Lock()

    def _device(self) -> tinytuya.Device:
        device = tinytuya.Device(
            dev_id=self.device_id,
            address=self.host,
            local_key=self._local_key,
            version=float(self.version),
        )
        device.set_socketTimeout(SOCKET_TIMEOUT_S)
        device.set_socketRetryLimit(SOCKET_RETRY_LIMIT)
        return device

    async def _run(self, func_name: str, *args: Any) -> Any:
        def _call() -> Any:
            device = self._device()
            try:
                return getattr(device, func_name)(*args)
            finally:
                device.close()

        async with self._lock:
            try:
                async with asyncio.timeout(IO_TIMEOUT_S):
                    return await asyncio.to_thread(_call)
            except TimeoutError as err:
                raise ChargerError(f"Charger at {self.host} did not answer in time") from err
            except Exception as err:  # noqa: BLE001 - tinytuya raises a wide variety
                raise ChargerError(f"Charger at {self.host}: {err}") from err

    async def async_read_dps(self) -> dict[str, Any]:
        payload = await self._run("status")
        if not isinstance(payload, dict):
            raise ChargerError(f"Unexpected status payload: {type(payload).__name__}")
        if "Error" in payload:
            raise ChargerError(f"Charger at {self.host}: {payload['Error']}")
        dps = payload.get("dps")
        if not isinstance(dps, dict) or not dps:
            raise ChargerError(f"Charger at {self.host} returned no data points")
        return dps

    async def async_read(self) -> ChargerState:
        return decode(await self.async_read_dps())

    async def _async_write(self, dp: str, value: Any) -> None:
        LOGGER.debug("Writing DP %s = %r", dp, value)
        # None is the normal bare ACK on protocol 3.4/3.5; only an "Error" key
        # is a real failure.
        response = await self._run("set_value", dp, value)
        if isinstance(response, dict) and "Error" in response:
            raise ChargerError(f"DP {dp} write failed: {response['Error']}")

    async def async_set_charging(self, enabled: bool) -> None:
        await self._async_write(DP_DO_CHARGE, enabled)

    async def async_set_current(self, amps: int) -> None:
        await self._async_write(DP_CURRENT_TARGET, amps)

    async def async_set_schedule(self, schedule: Schedule) -> None:
        await self._async_write(DP_SCHEDULE, schedule_payload(schedule))


async def async_detect_version(host: str, device_id: str, local_key: str) -> str | None:
    """The first protocol version the charger answers on, or None."""
    for version in PROTOCOL_VERSIONS:
        try:
            await ChargerClient(host, device_id, local_key, version).async_read_dps()
        except ChargerError as err:
            LOGGER.debug("Protocol %s failed: %s", version, err)
            continue
        return version
    return None
