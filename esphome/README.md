# Diesel1 v1.0 publication source

This is a sanitized copy of the preserved **v1.0 baseline dated 2026-11-29**,
not the current v1.1 development installation. The baseline's existing project
metadata (`diesel1.gpio17-production`, `reliability-2`) is retained deliberately;
it has not been relabeled or upgraded.

**This publication copy has not been independently compiled, installed or
physically tested.** See the repository [README](../README.md),
[protocol documentation](../docs/protocol.md), [hardware documentation](../docs/hardware.md),
[development history](../docs/development.md) and [testing documentation](../docs/testing.md).
These links target the existing repository when this package's directories are
merged at repository root, not documents duplicated inside the staging package.

## Hardware and dependencies

- The documented classic ESP32-WROOM-32 development board (Teyleten Robot,
  38-pin) and the documented 2N7000 interface circuit with common ground.
- Board 5V input and onboard 3.3V regulation as described in the hardware docs.
  Use the documented heater communication-connector supply, not an assumed
  direct connection to the heater's main battery supply.
- RX GPIO16 and TX GPIO17 are fixed in this accepted source; do not repurpose them.
- ESPHome's built-in components plus the four included local C++ headers.
  The YAML selects `esp32dev` and the Arduino framework and retains its
  SDK configuration options and cache/IRAM compile guards unchanged.
- Headers use ESPHome APIs and ESP-IDF/FreeRTOS GPIO/RMT facilities supplied by
  the selected ESP32 toolchain. No external-component download is declared.

No ESPHome/framework version is pinned in this baseline. A supported build
version or compatibility range has not been established by this publication
exercise. Do not assume that current documentation proves this older source
builds unchanged on every release. No compiler or ESPHome build was invoked.

**There is no DS18B20, 1-Wire integration or onboard temperature entity in this
v1.0 package.** Automation temperature input must come from a separate existing
Home Assistant sensor. Hardware documentation may also describe a later sensor
addition; that does not add it to these source files.

## File placement and substitutions

Keep `diesel1.yaml` and all four `diesel1_prod_*.h` files together in the same
ESPHome configuration directory. Relative includes and the relative
`build/diesel1-production` build path are retained.

Copy `secrets.example.yaml` to your own ESPHome `secrets.yaml`, or merge its six
keys into an existing secrets file without overwriting other devices' secrets.
Replace **every** example value. The all-zero API key is fictitious, public and
insecure: generate your own unique base64-encoded 32-byte API encryption key
using the ESPHome setup workflow. Choose private Wi-Fi, OTA and fallback-AP
credentials; never publish your real secrets file.

| Secret key | Supply your own value |
| --- | --- |
| `wifi_ssid` | Your Wi-Fi network name |
| `wifi_password` | Your Wi-Fi password |
| `api_key` | Your unique 32-byte base64 API encryption key |
| `ota_password` | Your OTA password |
| `fallback_ap_ssid` | Your fallback/setup access-point name |
| `fallback_ap_password` | Your fallback/setup access-point password |

The baseline's generic `diesel1` hostname and `Diesel1` friendly name are kept.
If another device already uses that hostname, choose a unique device name before
your own build and map the resulting Home Assistant entity IDs. The existing
`id_name` substitution is retained, but `esphome.name` is a literal: changing
`id_name` alone does not rename the node. There are no static IP addresses or
private development paths in this publication firmware.

The existing local HTTP web server on port 80 has **no authentication configured**.
That baseline behavior is unchanged. Keep it on a trusted network; this package
does not add web authentication or certify network hardening.

## Home Assistant and commissioning

After your separately reviewed installation, add the device through the
Home Assistant ESPHome integration and use your own API encryption key.
Confirm the actual entity IDs shown by your installation; example IDs are not
guaranteed auto-generated names. The example card and automations use the
native `button.press` controls, not a replacement service or transaction script.

Review wiring, supply levels, transistor orientation and the documented
commissioning/testing limitations before enabling heater control. Map and inspect
the eligibility, communication and raw-status entities before adding automation.
Install the automation examples disabled until commissioning and environmental
thresholds have been reviewed locally; do not bypass the firmware's guards.

No compilation, flashing, heater command or commissioning test is included in
this source-publication work. See [Home Assistant examples](../home-assistant/README.md)
and [publication review](../PUBLICATION-REVIEW.md) for remaining substitutions.
