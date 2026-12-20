# Device MAC Linker

Device MAC Linker stores a manually supplied network MAC address as a Home Assistant device-registry connection on one selected device. Home Assistant can use that connection to recognize that device and devices from other integrations as sharing hardware.

Each config entry manages one existing Home Assistant device. The integration does not discover devices, probe the network, or request credentials.

## Install

### HACS

Add the public repository to HACS as a custom repository: choose **Custom repositories**, enter the repository URL, select **Integration**, and install **Device MAC Linker**. Inclusion in HACS's default store requires separate submission and approval.

### Manual installation

Copy `custom_components/device_mac_linker` into `<Home Assistant config>/custom_components/device_mac_linker`, then restart Home Assistant Core.

## Configure a link

1. In Home Assistant, go to **Settings → Devices & services → Add integration** and select **Device MAC Linker**.
2. Select the existing device-registry device to update.
3. Enter its MAC address. Colon-separated, hyphen-separated, dotted, and compact forms are accepted. The value is stored in uppercase colon-separated form.
4. Confirm the new config entry. It appears as a service integration, not as a built-in helper.

One entry can link one selected device. Add another entry to manage another selected device. The integration does not rename the selected device. It creates a synthetic link device for each entry, with the selected device's name and normalized MAC in the synthetic name. The config-entry title also includes the MAC to aid finding the link. A read-only diagnostic `MAC link` sensor exposes the address and uses `mdi:lan-connect`.

## Change or remove a link

Use the config entry's **Configure** action to change its MAC. Device MAC Linker reconciles the originally saved and current MAC values so an earlier integration-owned value does not remain after repeated edits. It preserves unrelated registry connections and does not change the selected device's name, manufacturer, model, or identifiers.

Removing the config entry removes a network-MAC connection only if Device MAC Linker added it. A connection that was present before the link was created is not claimed and will not be removed. Unloading or reloading the integration does not remove a connection.

## Limitations and safety

- MAC addresses are entered manually. There is no searchable selector of devices that already have a MAC.
- A registry connection is metadata, not a reachability test or proof that the MAC belongs to the selected hardware. Check the address before saving; a wrong value can make Home Assistant associate unrelated devices.
- Home Assistant Core applies MAC collision checks. In the tested Core 2026.12.3, duplicate MAC connections are accepted for devices owned by distinct config entries, but rejected for different devices owned by the same config entry. Device MAC Linker uses the supported registry API and does not bypass these checks. Behavior may differ across Core versions or ownership arrangements.
- The integration does not automatically migrate a MAC it did not record as integration-owned. If an earlier version or manual edit left extra connections, inspect the device registry before removing anything.
- The integration and registry behavior have been exercised with Home Assistant Core 2026.12.3. Other Core versions have not been verified.
- The address is visible in the config-entry title, synthetic device name, and diagnostic sensor state. Treat screenshots and diagnostic exports as potentially identifying; redact device names and MACs before sharing them.

## Troubleshooting

If a config entry displays a warning or error indicator, do not infer its cause from the icon alone. Open the entry details and inspect Home Assistant's logs around the setup time. Confirm that the selected device still exists in the device registry. Do not delete and recreate the entry or manually change registry connections until the saved entry values and current connections have been compared.

For a MAC that remains after editing, compare the entry's original saved MAC, current configured MAC, ownership flag, and the selected device's registry connections. Only remove an old connection after confirming it belongs to this link; preserve connections that predate the integration or belong to another integration.

## Compatibility and support

The currently verified Home Assistant Core version is 2026.12.3. Compatibility with other Core versions is not yet established. When reporting an issue, include the Home Assistant Core version, integration version, relevant sanitized log lines, and the steps to reproduce. Do not include real device names, MAC addresses, credentials, or unredacted diagnostic exports in a public issue.

Report bugs or request features at the [GitHub issue tracker](https://github.com/michiel-homelab/device-mac-linker-ha-integration/issues).
