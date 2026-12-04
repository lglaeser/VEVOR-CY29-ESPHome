# Diesel1 v1.0 publication review

Prepared **2026-12-04** for PM/sponsor acceptance in `VEVOR-CY29-ESPHome`.
Status: **sanitized source publication candidate; not independently compiled,
installed or physically tested**. No GitHub operation was performed.

## Baseline and scope

The authoritative input is the preserved `v1.0-baseline-20261129` five-source-file
snapshot. Every input file matched its existing SHA256 manifest before work and
again during final static verification. No source was substituted from the
current v1.1 development installation. Baseline project metadata remains
`diesel1.gpio17-production` / `reliability-2`; the package label v1.0 does not
rewrite that metadata. DS18B20/1-Wire is absent.

## Complete publication inventory

- `esphome/README.md`
- `esphome/diesel1.yaml`
- `esphome/diesel1_prod_core.h`
- `esphome/diesel1_prod_adapter.h`
- `esphome/diesel1_prod_runtime.h`
- `esphome/diesel1_prod_guard.h`
- `esphome/secrets.example.yaml`
- `home-assistant/README.md`
- `home-assistant/automations/diesel1_power.yaml`
- `home-assistant/automations/diesel1_heating_level.yaml`
- `home-assistant/dashboard/diesel1-card.yaml`
- `PUBLICATION-REVIEW.md`
- `SHA256.json`

`SHA256.json` lists the 12 other publication files using relative paths. It
excludes itself to avoid a self-referential checksum. It contains no source
credentials, baseline secret values, absolute paths or private provenance.

## Sanitization and changes by file

| File(s) | Change/category |
| --- | --- |
| `esphome/diesel1.yaml` | Exactly two original lines, 151 and 152: fallback-AP SSID and password literals replaced with `!secret fallback_ap_ssid` and `!secret fallback_ap_password`. Existing API/Wi-Fi/OTA secret references and all other bytes are retained. |
| Four `esphome/diesel1_prod_*.h` files | Copied byte-for-byte; no header sanitization or functional change required. |
| `esphome/secrets.example.yaml` | Six fictitious example values only, including a deliberately insecure all-zero example API key. No real secrets file was read or copied. |
| `home-assistant/automations/diesel1_power.yaml` | Exported one complete automation, replaced installation-specific entity references and automation ID with documented examples; preserved all executable structure and button actions. |
| `home-assistant/automations/diesel1_heating_level.yaml` | Same reference/ID sanitization; additionally corrected the DOWN **description** from 35°F to 38°F in this publication copy only. Trigger was already above 38°F. No functional field changed. |
| `home-assistant/dashboard/diesel1-card.yaml` | Extracted only the existing standalone Diesel1 card; entity-reference substitutions only. Preserved 45 top-level elements, inline SVGs, symbols, readouts, button confirmations and restrictions. |
| README files and this review | New publication/installation and limitation documentation; no private source values or local filesystem paths. |

YAML exports use block collections and quoted text while retaining the original
data structure. Empty mapping/list values are retained rather than deleted or
reinterpreted. Firmware YAML was not reformatted. No discretionary refactoring,
optimization, protocol, GPIO, timing, classification, recovery, verification,
cleanup, safeguard, transaction or diagnostic changes were made.

## Automation provenance and behavior

Both current Diesel1 automations were read through the supported Home Assistant
automation-editor API at **2026-12-04 12:59:01 UTC**. Complete read-only file
extractions were checked for equality against those API results. Private
original identifiers and the substitution map are retained outside this package.

| Function | Implemented trigger | Required condition | Preserved action |
| --- | --- | --- | --- |
| START | Temperature crosses to strictly below 36°F | START Eligible on | POWER `button.press` |
| STOP | Temperature crosses to strictly above 41°F | STOP Eligible on | POWER `button.press` |
| UP | Temperature crosses to strictly below 35°F | UP Eligible on | UP `button.press` |
| DOWN | Temperature crosses to strictly above 38°F | DOWN Eligible on | DOWN `button.press` |

START is **not inclusive at 36°F**. Both automations retain `mode: single`.
Heating level retains a trailing 10-minute delay in either branch: one shared
lockout, not a periodic adjustment schedule. During the running branch, further
level triggers are ignored rather than queued. The delay follows the button
action, not confirmed heater success.

Crossing triggers do not automatically retry false-eligibility, firmware-rejected,
missed or lockout-ignored commands while temperature remains beyond a threshold.
Eligibility changes alone do not trigger another run. Existing scalar/list forms
of source conditions and entity references are retained.

The actual source actions are standard, entity-targeted `button.press`; no
installation-specific device ID or replacement custom action is needed.
The external temperature sensor must report °F. It is not provided by v1.0.

Sponsor-provided operational history: automatic START, STOP and DOWN validated;
automatic UP pending operational validation. This publication work did not
repeat or independently verify those operational tests.

## Dashboard provenance and compatibility

The source was the existing **Garden view** in the Overview dashboard, third
card (JSON Pointer `/views/1/cards/2`), exported read-only at
**2026-12-04 12:59:01 UTC**. The complete export artifact, not its truncated
tool preview, was used. No other Garden content is included.

All referenced device components correspond to named v1.0 sensors, binary
sensors or buttons. No v1.1 temperature entity is referenced. Existing online
and freshness indication, raw status, provisional heat-level/status symbols,
POWER/UP/DOWN confirmations and eligibility/reconciliation restrictions remain.

Custom frontend requirements: **none found**. Only standard picture-elements,
conditional, image, icon and state-label elements, Material Design icons and
embedded SVG data images are used. All 69 SVG
image occurrences parsed as XML without scripts or external image dependencies.
No public image files or URLs to the sponsor's installation are required.

The source's provisional status flags, broad heat-level display mappings,
standby voltage-style display and pending signal-decoder placeholder are
preserved, not newly validated or interpreted as calibrated measurements.
The signal placeholder's empty state list is retained intentionally.
Firmware eligibility is independent of those display interpretations.

## Required substitutions and dependencies

- Replace all six example secrets with your own values; never deploy the
  public all-zero example API key or example passwords.
- Map all example entity IDs in the Home Assistant README to local v1.0 entities.
  `sensor.example_temperature_f` is a separate existing °F temperature input.
- Choose unique example automation IDs. Keep branch trigger IDs paired with
  their conditions and preserve button targets.
- A unique ESPHome hostname is required if `diesel1` is already used locally.
  Do not assume changing the retained `id_name` substitution changes the literal
  hostname.
- Required hardware: documented classic ESP32 board/interface and power wiring.
  GPIO16 RX/GPIO17 TX remain fixed. No temperature probe is required by v1.0.
- Build dependencies: ESPHome built-ins and the four local headers, ESP32
  Arduino framework and the ESP-IDF/FreeRTOS APIs and SDK options used by the
  unchanged baseline. No external ESPHome component is declared.
- Existing local web server remains unauthenticated HTTP on port 80; no security
  hardening or public-network exposure is authorized or implied.
- An independent electric backup heater is outside firmware/example scope.
  No sponsor-specific backup-heater dependency, failover or interlock is added.

## Static verification results

| Check | Result |
| --- | --- |
| Original five-file baseline against retained manifest | PASS before preparation and at finalization |
| Four C++ headers byte-identical to baseline | PASS |
| Firmware comparison, including parsed structure | PASS: only approved fallback-AP secret substitutions |
| All secret references have fictitious example entries | PASS: exactly six matching keys; `!secret` tags preserved |
| YAML syntax | PASS: all five YAML files parsed with mikefarah yq, including ESPHome custom tags |
| Automation preservation | PASS: complete parsed structures equal source after the approved ID/entity substitutions and one description correction |
| Dashboard preservation | PASS: complete parsed structure equals source after entity substitutions |
| Home Assistant references vs v1.0 component roles | PASS; external °F temperature sensor explicitly identified |
| Control actions | PASS: seven retained `button.press` occurrences across the two automations and card |
| Complete-package privacy scan | PASS: file contents and decoded data URLs; original AP literals and private identifiers absent |
| Embedded SVG assets | PASS: offline XML parsing; no script or external SVG references found |
| Protected source/configuration files | PASS: final hashes equal pre-work values |
| Installed dashboard configuration | PASS: final supported read-only export equals pre-work configuration |

These are offline syntax, comparison, asset and privacy checks—not firmware
regression tests, an ESPHome component-schema check, compilation, native HA
activation, browser rendering or physical heater testing.

## Outstanding limitations and PM acceptance

1. This sanitized copy has not been compiled, installed, loaded, exercised or
   independently physically tested. Do not publish it as such.
2. The baseline pins no toolchain version. Its supported build version/range
   remains unverified; no framework migration or compile-guard adjustment was
   attempted. If a functional change is needed, obtain separate PM approval.
3. Example references must be replaced and commissioned locally. Automation
   behavior is deliberately preserved, including strict thresholds and no retry.
4. Automatic UP remains operationally unvalidated per the sponsor's statement.
5. No screenshot tool is available, and the example was not installed. Browser
   rendering/interaction of the sanitized card remains for the recipient/PM.
6. Links to repository README and `docs/` files are relative merge-time links.
   Existing GitHub content was not accessed or changed, so exact remote document
   names and link resolution must be checked by PM before publication. Existing
   repository documentation is not duplicated in this package.
7. Static privacy scans and source inspection found no confidential content;
   PM/sponsor review of the public candidate remains required.

The original baseline, production firmware sources, Home Assistant automations,
configuration and installed dashboards were not modified. No firmware compilation,
installation, device/service restart, heater command, operating-condition change,
historical archive retrieval or GitHub interaction occurred.
