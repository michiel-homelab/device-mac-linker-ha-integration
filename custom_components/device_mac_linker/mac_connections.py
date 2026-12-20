"""Small, testable helpers for managing network-MAC device connections.

This module deliberately does not import Home Assistant. Keeping the core
set-manipulation logic independent makes it easy to test without starting HA.
"""

from __future__ import annotations

import re
from typing import Protocol

NETWORK_MAC_CONNECTION = "mac"


class InvalidMacError(ValueError):
    """The supplied value is not a recognizable 48-bit MAC address."""


class DeviceNotFoundError(LookupError):
    """The selected device no longer exists in Home Assistant's registry."""


class DeviceEntryLike(Protocol):
    """The device-registry fields this module needs."""

    connections: set[tuple[str, str]]


class DeviceRegistryLike(Protocol):
    """The two synchronous registry methods used by these helpers."""

    def async_get(self, device_id: str) -> DeviceEntryLike | None:
        """Return a device entry, or None when its ID is stale."""

    def async_update_device(
        self, device_id: str, *, new_connections: set[tuple[str, str]]
    ) -> object:
        """Replace a device's connections with the supplied complete set."""


def normalize_mac(value: str) -> str:
    """Return a MAC in uppercase colon-separated form.

    Colons, hyphens, dots, and spaces are accepted as input separators. The
    registry stores one canonical spelling, so equivalent inputs stay equal.
    """
    if not isinstance(value, str):
        raise InvalidMacError("Enter the MAC address as text.")

    compact = re.sub(r"[:.\-\s]", "", value)
    if re.fullmatch(r"[0-9A-Fa-f]{12}", compact) is None:
        raise InvalidMacError("Enter a complete 48-bit MAC address.")

    uppercase = compact.upper()
    return ":".join(uppercase[index : index + 2] for index in range(0, 12, 2))


def mac_link_device_name(device_name: str | None, mac: str) -> str:
    """Name this link's synthetic device with its canonical MAC."""
    return f"{device_name or 'Device'} ({normalize_mac(mac)})"


def mac_link_title(device_name: str | None, mac: str) -> str:
    """Include a canonical MAC in the entry title so HA search can find it."""
    return f"{device_name or 'Device'} MAC link ({normalize_mac(mac)})"


def mac_link_sensor_data(
    unique_id: str, mac: str
) -> tuple[str, str, set[tuple[str, str]]]:
    """Return stable entity data using HA's lowercase registry MAC form."""
    normalized_mac = normalize_mac(mac)
    return (
        unique_id,
        normalized_mac,
        {(NETWORK_MAC_CONNECTION, normalized_mac.lower())},
    )


def _get_device(registry: DeviceRegistryLike, device_id: str) -> DeviceEntryLike:
    """Find the selected device and give callers a clear error if it vanished."""
    device = registry.async_get(device_id)
    if device is None:
        raise DeviceNotFoundError(f"Device {device_id!r} is no longer in the registry.")
    return device


def add_mac_connection(registry: DeviceRegistryLike, device_id: str, mac: str) -> bool:
    """Add one network-MAC connection without disturbing existing connections.

    Return True only when the registry changed. Passing the same MAC again is
    safe and does not create duplicate state.
    """
    normalized_mac = normalize_mac(mac)
    device = _get_device(registry, device_id)
    existing_connections = set(device.connections)

    if any(
        connection_type == NETWORK_MAC_CONNECTION
        and value.lower() == normalized_mac.lower()
        for connection_type, value in existing_connections
    ):
        return False

    # HA's update method replaces the full connection set, so carry every
    # existing connection forward. HA stores network MACs in lowercase.
    registry.async_update_device(
        device_id,
        new_connections=existing_connections
        | {(NETWORK_MAC_CONNECTION, normalized_mac.lower())},
    )
    return True


def replace_mac_connection(
    registry: DeviceRegistryLike,
    device_id: str,
    *,
    old_macs: set[str],
    new_mac: str,
    remove_old: bool,
) -> bool:
    """Replace owned stale MACs and return whether the new MAC is owned.

    ``old_macs`` may contain both the original data value and the most recent
    options value. Only remove them when this integration owns the old link.
    """
    normalized_new = normalize_mac(new_mac).lower()
    normalized_old = {normalize_mac(mac).lower() for mac in old_macs}
    device = _get_device(registry, device_id)
    existing_connections = set(device.connections)

    if remove_old:
        existing_connections = {
            connection
            for connection in existing_connections
            if not (
                connection[0] == NETWORK_MAC_CONNECTION
                and connection[1].lower() in normalized_old
            )
        }

    new_connection = (NETWORK_MAC_CONNECTION, normalized_new)
    new_connection_is_owned = new_connection not in existing_connections
    if new_connection_is_owned:
        existing_connections.add(new_connection)

    if existing_connections != set(device.connections):
        registry.async_update_device(device_id, new_connections=existing_connections)
    return new_connection_is_owned


def remove_mac_connection(
    registry: DeviceRegistryLike, device_id: str, mac: str
) -> bool:
    """Remove only the exact network-MAC connection requested by the user.

    Return False if that connection is already absent. Other connection types
    and other MACs are left untouched.
    """
    normalized_mac = normalize_mac(mac)
    device = _get_device(registry, device_id)
    existing_connections = set(device.connections)

    matching_connections = {
        (connection_type, value)
        for connection_type, value in existing_connections
        if connection_type == NETWORK_MAC_CONNECTION
        and value.lower() == normalized_mac.lower()
    }
    if not matching_connections:
        return False

    registry.async_update_device(
        device_id,
        new_connections=existing_connections - matching_connections,
    )
    return True
