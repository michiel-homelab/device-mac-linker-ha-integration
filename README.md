# Device MAC Linker for Home Assistant

A custom Home Assistant integration for manually adding a network-MAC connection to an existing device-registry entry, so Home Assistant can link that device to matching devices from other integrations.

## Goals

- Select an existing Home Assistant device and associate its verified MAC address with it.
- Preserve the device's existing identifiers and connections.
- Make the association editable and removable without patching the integration that owns the device.
- Keep the scope focused on MAC-based linking; do not overwrite names, manufacturers, models, or other integration-owned details.

## Approach

The integration will provide a configuration flow for choosing a device and entering its MAC address. It will validate and normalize the address, then update the selected device through Home Assistant's device registry by adding a `CONNECTION_NETWORK_MAC` connection. Home Assistant can then show matching entries under **Linked devices**.

The association is manually configured and stored by this integration. It does not scan the network or require device credentials.

## Safety and compatibility

- The entered MAC must belong to the selected physical device.
- Existing device connections must be preserved; removing a mapping must remove only the connection managed by this integration.
- Warn about invalid addresses, duplicate mappings, and devices that are no longer available.
- This approach relies on Home Assistant's Python device-registry API, so compatibility must be tested against supported Home Assistant Core versions.

## Status

Design/planning stage. No implementation is included yet.
