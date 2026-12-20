"""Diagnostic entity for a manually linked device MAC."""

from __future__ import annotations

from typing import Any

from homeassistant.components.sensor import SensorEntity
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.entity import EntityCategory

from .const import CONF_DEVICE_ID, CONF_MAC
from .mac_connections import mac_link_device_name, mac_link_sensor_data


async def async_setup_entry(hass: Any, entry: Any, async_add_entities: Any) -> None:
    """Expose the configured MAC as a diagnostic sensor on the linked device."""
    mac = entry.options.get(CONF_MAC, entry.data[CONF_MAC])
    device = dr.async_get(hass).async_get(entry.data[CONF_DEVICE_ID])
    device_name = device.name if device else None
    async_add_entities([DeviceMacLinkSensor(entry.entry_id, mac, device_name)])


class DeviceMacLinkSensor(SensorEntity):
    """Show a linked MAC so HA recognizes this as a configured helper entity."""

    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_has_entity_name = True
    _attr_icon = "mdi:lan-connect"
    _attr_name = "MAC link"
    _attr_should_poll = False

    def __init__(self, unique_id: str, mac: str, device_name: str | None) -> None:
        """Set stable entity identity, state, and named synthetic device."""
        self._attr_unique_id, self._attr_native_value, self._connections = (
            mac_link_sensor_data(unique_id, mac)
        )
        self._device_name = mac_link_device_name(device_name, mac)

    @property
    def device_info(self) -> DeviceInfo:
        """Describe the per-link synthetic device and its network MAC."""
        return DeviceInfo(name=self._device_name, connections=self._connections)
