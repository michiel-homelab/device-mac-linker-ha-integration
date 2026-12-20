# Device MAC Linker for Home Assistant

Device MAC Linker lets you add a verified network MAC address to an existing Home
Assistant device-registry entry. Home Assistant can then use that shared
connection to show matching devices from other integrations under **Linked
devices**. See the [integration documentation](https://github.com/michiel-homelab/device-mac-linker-ha-integration/blob/main/docs/index.md)
for installation, configuration, limitations, and troubleshooting.

## Features

- Select an existing Home Assistant device and manually enter its network MAC.
- Normalize colon-separated, hyphen-separated, dotted, or compact MAC input to uppercase colon-separated form.
- Preserve unrelated device-registry connections.
- Edit a link through its config-entry **Configure** flow. Reconcile both the original saved MAC and the current value so repeated edits do not leave an older integration-owned MAC behind.
- Remove a MAC on config-entry removal only when Device MAC Linker added it. A connection that existed beforehand is not claimed or removed.
- Create a read-only diagnostic `MAC link` sensor and a synthetic link device for each entry. The entry title and synthetic device name include the normalized MAC for search; the selected device is not renamed. The sensor uses `mdi:lan-connect`.
- Store the mapping in Home Assistant. The integration does not scan the network or request device credentials.

Each config entry manages one existing device. Create a separate entry for each additional device.

## Limitations

- MACs are entered manually. Selecting a known MAC from a searchable list of other devices is not currently supported.
- A MAC connection is Home Assistant registry metadata; it does not prove that the device is reachable or that the address belongs to the selected hardware.
- Home Assistant Core applies MAC collision checks. In the tested Core 2026.12.3, duplicate MAC connections are accepted for devices owned by distinct config entries, but rejected for different devices owned by the same config entry. Device MAC Linker uses the supported registry API and does not bypass these checks. Behavior may differ across Core versions or ownership arrangements.
- Compatibility has been exercised against Home Assistant Core 2026.12.3. Other Core versions have not been verified; registry behavior should be re-tested before upgrading.
- The public repository can be added to HACS as a custom repository. Inclusion in HACS's default store requires separate submission and approval.

## Installation

For detailed instructions, see the [integration documentation](https://github.com/michiel-homelab/device-mac-linker-ha-integration/blob/main/docs/index.md).

Install from HACS by adding the public repository as a custom repository, choosing **Integration**, and installing **Device MAC Linker**. Inclusion in HACS's default store requires separate submission and approval. For manual installation, copy `custom_components/device_mac_linker` into the Home Assistant
configuration's `custom_components` directory, restart Home Assistant Core, then
add **Device MAC Linker** from **Settings → Devices & services → Add integration**.
Manage configured entries under **Integrations**.

## Safety

- Confirm the MAC belongs to the selected physical device. A wrong MAC can make Home Assistant associate unrelated devices.
- The integration changes only the selected device's network-MAC connection; it does not overwrite that device's name, manufacturer, model, or identifiers.
- If the MAC was already present before setup, the integration does not own it and will not remove it when the config entry is removed.
- Disabling or reloading the integration does not remove a registry connection. Removal only cleans up a connection the integration owns.

## Validation

Run from the repository root:

```sh
python3 -m unittest discover -s tests -v
ruff check .
ruff format --check .
```

The tests cover MAC normalization, registry-connection handling, ownership-safe updates/removal, link naming, and sensor metadata. Config-flow and cross-integration linking should also be checked against a running Home Assistant instance.
