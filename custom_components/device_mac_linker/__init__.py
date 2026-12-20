"""Set up and remove manually configured device-MAC connections."""

from __future__ import annotations

import logging
from typing import Any

from .const import CONF_DEVICE_ID, CONF_MAC, CONF_OWNS_CONNECTION
from .mac_connections import (
    DeviceNotFoundError,
    mac_link_title,
    remove_mac_connection,
    replace_mac_connection,
)

_LOGGER = logging.getLogger(__name__)
PLATFORMS = ("sensor",)


def _configured_mac(entry: Any) -> str:
    """Use the edited option when present, otherwise the initial setup value."""
    return entry.options.get(CONF_MAC, entry.data[CONF_MAC])


async def async_setup_entry(hass: Any, entry: Any) -> bool:
    """Ensure the configured connection is present after HA starts or reloads."""
    # Import HA here, not at module import time. It keeps the small, pure helper
    # tests runnable in an ordinary Python environment without Home Assistant.
    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.helpers import device_registry as dr

    registry = dr.async_get(hass)
    device_id = entry.data[CONF_DEVICE_ID]
    old_mac = entry.data[CONF_MAC]
    current_mac = _configured_mac(entry)

    try:
        connection_is_owned = replace_mac_connection(
            registry,
            device_id,
            old_macs={old_mac, current_mac},
            new_mac=current_mac,
            remove_old=entry.data.get(CONF_OWNS_CONNECTION, False),
        )
    except DeviceNotFoundError:
        _LOGGER.error(
            "The selected device %s is no longer in Home Assistant's registry",
            device_id,
        )
        return False
    except HomeAssistantError:
        _LOGGER.exception(
            "Home Assistant could not add the MAC to device %s", device_id
        )
        return False

    # Keep existing links searchable by MAC after upgrading from older titles.
    device = registry.async_get(device_id)
    title = mac_link_title(device.name if device else None, current_mac)
    if entry.title != title:
        hass.config_entries.async_update_entry(entry, title=title)

    if (
        old_mac != current_mac
        or entry.data.get(CONF_OWNS_CONNECTION, False) != connection_is_owned
    ):
        hass.config_entries.async_update_entry(
            entry,
            data={
                **entry.data,
                CONF_MAC: current_mac,
                CONF_OWNS_CONNECTION: connection_is_owned,
            },
        )

    entry.async_on_unload(entry.add_update_listener(async_reload_entry))
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_reload_entry(hass: Any, entry: Any) -> None:
    """Reload the status entity when the configured MAC changes."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_remove_entry(hass: Any, entry: Any) -> None:
    """Remove only a connection this integration originally added.

    Home Assistant calls this hook when the config entry is removed, not during
    a normal reload. That lets the connection survive restarts and reloads.
    """
    if not entry.data.get(CONF_OWNS_CONNECTION, False):
        return

    from homeassistant.exceptions import HomeAssistantError
    from homeassistant.helpers import device_registry as dr

    registry = dr.async_get(hass)
    device_id = entry.data[CONF_DEVICE_ID]
    mac = _configured_mac(entry)

    try:
        remove_mac_connection(registry, device_id, mac)
    except DeviceNotFoundError:
        # The device may have been removed first; there is then nothing to undo.
        _LOGGER.debug("Device %s was removed before its MAC link", device_id)
    except HomeAssistantError:
        _LOGGER.exception(
            "Home Assistant could not remove the MAC from device %s", device_id
        )


async def async_unload_entry(hass: Any, entry: Any) -> bool:
    """Unload the status entity when the config entry is unloaded."""
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
