"""User interface for adding and editing one manual MAC link per device."""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant import config_entries
from homeassistant.core import callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.selector import DeviceSelector

from .const import CONF_DEVICE_ID, CONF_MAC, CONF_OWNS_CONNECTION, DOMAIN
from .mac_connections import (
    DeviceNotFoundError,
    InvalidMacError,
    add_mac_connection,
    mac_link_title,
    normalize_mac,
    replace_mac_connection,
)


class DeviceMacLinkerConfigFlow(config_entries.ConfigFlow, domain=DOMAIN):
    """Create a mapping between one existing HA device and its network MAC."""

    VERSION = 1

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Ask which device to update and which MAC it owns."""
        errors: dict[str, str] = {}

        if user_input is not None:
            device_id = user_input[CONF_DEVICE_ID]

            try:
                mac = normalize_mac(user_input[CONF_MAC])
            except InvalidMacError:
                errors["base"] = "invalid_mac"
            else:
                registry = dr.async_get(self.hass)
                device = registry.async_get(device_id)

                if device is None:
                    errors["base"] = "device_not_found"
                else:
                    await self.async_set_unique_id(device_id)
                    self._abort_if_unique_id_configured()

                    try:
                        # Make the registry update now so collision errors can be
                        # shown in the form instead of leaving a broken entry.
                        added_by_this_integration = add_mac_connection(
                            registry, device_id, mac
                        )
                    except HomeAssistantError:
                        errors["base"] = "mac_conflict"
                    except DeviceNotFoundError:
                        errors["base"] = "device_not_found"
                    else:
                        return self.async_create_entry(
                            title=mac_link_title(device.name, mac),
                            data={
                                CONF_DEVICE_ID: device_id,
                                CONF_MAC: mac,
                                CONF_OWNS_CONNECTION: added_by_this_integration,
                            },
                        )

        return self.async_show_form(
            step_id="user",
            data_schema=vol.Schema(
                {
                    vol.Required(CONF_DEVICE_ID): DeviceSelector(),
                    vol.Required(CONF_MAC): str,
                }
            ),
            errors=errors,
        )

    @staticmethod
    @callback
    def async_get_options_flow(
        config_entry: config_entries.ConfigEntry,
    ) -> DeviceMacLinkerOptionsFlow:
        """Return the editor for this device's MAC mapping."""
        return DeviceMacLinkerOptionsFlow()


class DeviceMacLinkerOptionsFlow(config_entries.OptionsFlow):
    """Edit a mapping without changing unrelated device information."""

    async def async_step_init(
        self, user_input: dict[str, Any] | None = None
    ) -> config_entries.ConfigFlowResult:
        """Replace this mapping's MAC while preserving all other connections."""
        errors: dict[str, str] = {}
        current_mac = self.config_entry.options.get(
            CONF_MAC, self.config_entry.data[CONF_MAC]
        )

        if user_input is not None:
            try:
                new_mac = normalize_mac(user_input[CONF_MAC])
            except InvalidMacError:
                errors["base"] = "invalid_mac"
            else:
                device_id = self.config_entry.data[CONF_DEVICE_ID]
                registry = dr.async_get(self.hass)
                device = registry.async_get(device_id)

                if device is None:
                    errors["base"] = "device_not_found"
                else:
                    old_connection_was_owned = self.config_entry.data.get(
                        CONF_OWNS_CONNECTION, False
                    )
                    try:
                        new_connection_is_owned = replace_mac_connection(
                            registry,
                            device_id,
                            old_macs={
                                current_mac,
                                self.config_entry.data[CONF_MAC],
                            },
                            new_mac=new_mac,
                            remove_old=old_connection_was_owned,
                        )
                    except HomeAssistantError:
                        errors["base"] = "mac_conflict"
                    else:
                        entry_updates: dict[str, Any] = {
                            "data": {
                                **self.config_entry.data,
                                CONF_MAC: new_mac,
                                CONF_OWNS_CONNECTION: new_connection_is_owned,
                            }
                        }
                        new_title = mac_link_title(device.name, new_mac)
                        if self.config_entry.title != new_title:
                            entry_updates["title"] = new_title
                        self.hass.config_entries.async_update_entry(
                            self.config_entry, **entry_updates
                        )
                        return self.async_create_entry(
                            title="",
                            data={CONF_MAC: new_mac},
                        )

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema({vol.Required(CONF_MAC, default=current_mac): str}),
            errors=errors,
        )
