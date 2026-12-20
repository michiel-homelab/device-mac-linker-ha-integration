"""Tests for adding and removing manual network-MAC connections."""

import unittest
from dataclasses import dataclass, field

from custom_components.device_mac_linker.mac_connections import (
    DeviceNotFoundError,
    InvalidMacError,
    add_mac_connection,
    mac_link_device_name,
    mac_link_sensor_data,
    mac_link_title,
    normalize_mac,
    remove_mac_connection,
    replace_mac_connection,
)


@dataclass
class FakeDevice:
    """The small part of a Home Assistant device entry used by these tests."""

    connections: set[tuple[str, str]] = field(default_factory=set)


class FakeDeviceRegistry:
    """A predictable stand-in for HA's device registry in unit tests."""

    def __init__(self, devices: dict[str, FakeDevice]) -> None:
        self.devices = devices

    def async_get(self, device_id: str) -> FakeDevice | None:
        return self.devices.get(device_id)

    def async_update_device(
        self, device_id: str, *, new_connections: set[tuple[str, str]]
    ) -> None:
        self.devices[device_id].connections = set(new_connections)


class NormalizeMacTests(unittest.TestCase):
    def test_accepts_common_mac_formats_and_normalizes_them(self) -> None:
        examples = (
            "02:00:00:00:00:0A",
            "02-00-00-00-00-0a",
            "02000000000a",
            "0200.0000.000a",
        )

        for value in examples:
            with self.subTest(value=value):
                self.assertEqual(normalize_mac(value), "02:00:00:00:00:0A")

    def test_rejects_blank_or_malformed_mac(self) -> None:
        for value in ("", "   ", "unknown", "02:00:00:00:00", "not-a-mac"):
            with self.subTest(value=value):
                with self.assertRaises(InvalidMacError):
                    normalize_mac(value)

    def test_rejects_non_text_input(self) -> None:
        with self.assertRaises(InvalidMacError):
            normalize_mac(None)  # type: ignore[arg-type]


class MacConnectionTests(unittest.TestCase):
    def test_synthetic_device_name_includes_canonical_mac(self) -> None:
        self.assertEqual(
            mac_link_device_name("Fixture device", "02:00:00:00:00:02"),
            "Fixture device (02:00:00:00:00:02)",
        )

    def test_link_title_contains_canonical_mac_for_search(self) -> None:
        self.assertEqual(
            mac_link_title("Fixture device", "02:00:00:00:00:0A"),
            "Fixture device MAC link (02:00:00:00:00:0A)",
        )

    def test_sensor_data_uses_registry_canonical_mac_and_entry_id(self) -> None:
        self.assertEqual(
            mac_link_sensor_data("entry-1", "02:00:00:00:00:0B"),
            (
                "entry-1",
                "02:00:00:00:00:0B",
                {("mac", "02:00:00:00:00:0b")},
            ),
        )

    def test_add_preserves_existing_connections_and_is_idempotent(self) -> None:
        original = {("bluetooth", "sensor-1"), ("mac", "02:00:00:00:00:0C")}
        registry = FakeDeviceRegistry({"device-1": FakeDevice(original)})

        added = add_mac_connection(registry, "device-1", "02-00-00-00-00-0a")
        added_again = add_mac_connection(registry, "device-1", "02:00:00:00:00:0A")

        self.assertTrue(added)
        self.assertFalse(added_again)
        self.assertEqual(
            registry.devices["device-1"].connections,
            original | {("mac", "02:00:00:00:00:0a")},
        )

    def test_add_is_idempotent_for_lowercase_registry_mac(self) -> None:
        existing = {("mac", "02:00:00:00:00:0a")}
        registry = FakeDeviceRegistry({"device-1": FakeDevice(existing)})

        self.assertFalse(add_mac_connection(registry, "device-1", "02:00:00:00:00:0A"))
        self.assertEqual(registry.devices["device-1"].connections, existing)

    def test_replace_owned_mac_removes_stale_original_and_current_value(self) -> None:
        connections = {
            ("mac", "02:00:00:00:00:01"),
            ("mac", "02:00:00:00:00:02"),
            ("bluetooth", "sensor-1"),
        }
        registry = FakeDeviceRegistry({"device-1": FakeDevice(connections)})

        new_owned = replace_mac_connection(
            registry,
            "device-1",
            old_macs={"02:00:00:00:00:01", "02:00:00:00:00:02"},
            new_mac="00:11:22:33:44:55",
            remove_old=True,
        )

        self.assertTrue(new_owned)
        self.assertEqual(
            registry.devices["device-1"].connections,
            {("bluetooth", "sensor-1"), ("mac", "00:11:22:33:44:55")},
        )

    def test_replace_non_owned_mac_preserves_existing_connection(self) -> None:
        connections = {("mac", "02:00:00:00:00:01")}
        registry = FakeDeviceRegistry({"device-1": FakeDevice(connections)})

        new_owned = replace_mac_connection(
            registry,
            "device-1",
            old_macs={"02:00:00:00:00:01"},
            new_mac="00:11:22:33:44:55",
            remove_old=False,
        )

        self.assertTrue(new_owned)
        self.assertEqual(
            registry.devices["device-1"].connections,
            {("mac", "02:00:00:00:00:01"), ("mac", "00:11:22:33:44:55")},
        )

    def test_remove_deletes_only_the_requested_mac_connection(self) -> None:
        connections = {
            ("bluetooth", "sensor-1"),
            ("mac", "02:00:00:00:00:0A"),
            ("mac", "02:00:00:00:00:0C"),
        }
        registry = FakeDeviceRegistry({"device-1": FakeDevice(connections)})

        removed = remove_mac_connection(registry, "device-1", "02-00-00-00-00-0a")

        self.assertTrue(removed)
        self.assertEqual(
            registry.devices["device-1"].connections,
            {("bluetooth", "sensor-1"), ("mac", "02:00:00:00:00:0C")},
        )

    def test_missing_connection_is_a_no_op(self) -> None:
        registry = FakeDeviceRegistry({"device-1": FakeDevice()})

        self.assertFalse(
            remove_mac_connection(registry, "device-1", "02:00:00:00:00:0A")
        )

    def test_missing_device_is_reported(self) -> None:
        registry = FakeDeviceRegistry({})

        with self.assertRaises(DeviceNotFoundError):
            add_mac_connection(registry, "missing-device", "02:00:00:00:00:0A")

        with self.assertRaises(DeviceNotFoundError):
            remove_mac_connection(registry, "missing-device", "02:00:00:00:00:0A")


if __name__ == "__main__":
    unittest.main()
