"""Set up, reconfigure (new IP or local key) and the poll interval."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.config_entries import ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_NAME
from homeassistant.core import callback
from homeassistant.helpers.selector import (
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    SelectSelectorMode,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .client import ChargerClient, ChargerError, async_detect_version
from .const import (
    CONF_DEVICE_ID,
    CONF_LOCAL_KEY,
    CONF_PROTOCOL_VERSION,
    CONF_SCAN_INTERVAL,
    DEFAULT_SCAN_INTERVAL_S,
    DOMAIN,
    MAX_SCAN_INTERVAL_S,
    MIN_SCAN_INTERVAL_S,
    PROTOCOL_AUTO,
    PROTOCOL_VERSIONS,
)

_PROTOCOL_SELECTOR = SelectSelector(
    SelectSelectorConfig(
        options=[PROTOCOL_AUTO, *PROTOCOL_VERSIONS],
        mode=SelectSelectorMode.DROPDOWN,
        translation_key="protocol_version",
    )
)
_PASSWORD = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))


async def _async_validate(host: str, device_id: str, local_key: str, protocol: str) -> str:
    """Return the working protocol version, or raise ChargerError."""
    if protocol == PROTOCOL_AUTO:
        version = await async_detect_version(host, device_id, local_key)
        if version is None:
            raise ChargerError("no protocol version answered")
        return version
    await ChargerClient(host, device_id, local_key, protocol).async_read_dps()
    return protocol


class DeChargerConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID].strip()
            await self.async_set_unique_id(device_id)
            self._abort_if_unique_id_configured()
            try:
                version = await _async_validate(
                    user_input[CONF_HOST].strip(),
                    device_id,
                    user_input[CONF_LOCAL_KEY],
                    user_input[CONF_PROTOCOL_VERSION],
                )
            except ChargerError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME].strip(),
                    data={
                        CONF_HOST: user_input[CONF_HOST].strip(),
                        CONF_DEVICE_ID: device_id,
                        CONF_LOCAL_KEY: user_input[CONF_LOCAL_KEY],
                        CONF_PROTOCOL_VERSION: version,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME, default="EV Charger"): str,
                vol.Required(CONF_HOST): str,
                vol.Required(CONF_DEVICE_ID): str,
                vol.Required(CONF_LOCAL_KEY): _PASSWORD,
                vol.Required(CONF_PROTOCOL_VERSION, default=PROTOCOL_AUTO): _PROTOCOL_SELECTOR,
            }
        )
        return self.async_show_form(
            step_id="user",
            data_schema=self.add_suggested_values_to_schema(schema, user_input),
            errors=errors,
        )

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        entry = self._get_reconfigure_entry()
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                version = await _async_validate(
                    user_input[CONF_HOST].strip(),
                    entry.data[CONF_DEVICE_ID],
                    user_input[CONF_LOCAL_KEY],
                    user_input[CONF_PROTOCOL_VERSION],
                )
            except ChargerError:
                errors["base"] = "cannot_connect"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data_updates={
                        CONF_HOST: user_input[CONF_HOST].strip(),
                        CONF_LOCAL_KEY: user_input[CONF_LOCAL_KEY],
                        CONF_PROTOCOL_VERSION: version,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=entry.data[CONF_HOST]): str,
                vol.Required(CONF_LOCAL_KEY, default=entry.data[CONF_LOCAL_KEY]): _PASSWORD,
                vol.Required(
                    CONF_PROTOCOL_VERSION, default=entry.data[CONF_PROTOCOL_VERSION]
                ): _PROTOCOL_SELECTOR,
            }
        )
        return self.async_show_form(step_id="reconfigure", data_schema=schema, errors=errors)

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: Any) -> OptionsFlow:
        return DeChargerOptionsFlow()


class DeChargerOptionsFlow(OptionsFlow):
    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return self.async_create_entry(
                data={CONF_SCAN_INTERVAL: int(user_input[CONF_SCAN_INTERVAL])}
            )
        current = self.config_entry.options.get(CONF_SCAN_INTERVAL, DEFAULT_SCAN_INTERVAL_S)
        schema = vol.Schema(
            {
                vol.Required(CONF_SCAN_INTERVAL, default=current): NumberSelector(
                    NumberSelectorConfig(
                        min=MIN_SCAN_INTERVAL_S,
                        max=MAX_SCAN_INTERVAL_S,
                        step=5,
                        unit_of_measurement="s",
                        mode=NumberSelectorMode.BOX,
                    )
                )
            }
        )
        return self.async_show_form(step_id="init", data_schema=schema)
