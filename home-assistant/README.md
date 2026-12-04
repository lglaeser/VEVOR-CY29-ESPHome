# Home Assistant examples for Diesel1 v1.0

These are isolated publication examples, not an installer. Nothing here was
loaded into Home Assistant or physically tested during publication preparation.
See the repository [README](../README.md), [hardware](../docs/hardware.md),
[protocol](../docs/protocol.md), [development](../docs/development.md) and
[testing](../docs/testing.md) documentation, and the
[firmware placement and secrets guide](../esphome/README.md).

## Required reference substitutions

Replace every example entity ID wherever it occurs, including nested conditions,
action targets and the entire dashboard card. Example Diesel1 entity IDs denote
real v1.0 component roles; they are not a guarantee of the names created by your
ESPHome integration. There are no installation-specific device IDs in the
exported examples: the source automations already use entity-targeted
`button.press` actions, which are preserved.

| Example reference | Required substitution |
| --- | --- |
| `binary_sensor.diesel1_command_reconciliation_required` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `binary_sensor.diesel1_down_eligible` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `binary_sensor.diesel1_start_eligible` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `binary_sensor.diesel1_stop_eligible` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `binary_sensor.diesel1_up_eligible` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `binary_sensor.diesel1_valid_heater_messages_present` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `button.diesel1_down` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `button.diesel1_power` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `button.diesel1_up` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `sensor.diesel1_command_state` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `sensor.diesel1_heater_status_age` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `sensor.diesel1_raw_heater_status` | Corresponding Diesel1 v1.0 entity; map to your actual entity ID |
| `sensor.example_temperature_f` | Separate existing temperature sensor, reporting °F; NOT supplied by v1.0 |

Also choose unique automation IDs for `example_diesel1_power` and
`example_diesel1_heating_level`. Keep branch trigger IDs (`power_start`,
`power_stop`, `level_up`, `level_down`) paired with their matching trigger
conditions. Device host/friendly-name substitutions can change actual entity IDs.
No sponsor entity IDs, device IDs, automation IDs or private network details
are required by this package.

## Automation installation and actual behavior

Each file in `automations/` contains **one automation mapping** for the
Home Assistant automation editor's YAML mode. Create separate automations,
replace references, and paste each mapping into its own editor. If maintaining
a list-based `automations.yaml` yourself, add each mapping as one list item;
do not paste a mapping over an existing automation list. Preserve other
automations and keep these examples disabled until independently commissioned.

Use an external temperature sensor reporting **°F**. Numeric thresholds are
values in the sensor's reported units; the examples do not convert Celsius.
The v1.1 DS18B20 sensor is neither required nor referenced.

| Function | Implemented crossing trigger | Additional eligibility condition |
| --- | --- | --- |
| START | Strictly below 36°F | START Eligible is on |
| STOP | Strictly above 41°F | STOP Eligible is on |
| UP | Strictly below 35°F | UP Eligible is on |
| DOWN | Strictly above 38°F | DOWN Eligible is on |

POWER is used for both START and STOP, with their respective eligibility
conditions. UP/DOWN use the matching button. The action is `button.press`;
do not substitute API calls or add retries.

**These are temperature-crossing automations, not continuous thermostats.**
Being beyond a threshold alone is not a repeated trigger. A false eligibility
condition, firmware rejection, missed crossing or trigger ignored during a
running automation is not retried automatically while temperature stays beyond
the threshold. A change to eligibility alone does not retrigger either automation.
The strict START condition does not include exactly 36°F; this is deliberately
preserved from the source.

Heating-level adjustment has one **shared lockout interval**: `mode: single`
and a trailing 10-minute delay in either action branch. While a branch is
running, further UP or DOWN triggers do not start another run and are not queued.
The delay follows the button action; it is not a repeating 10-minute schedule
or a wait for confirmed heater success. No new startup, retry or periodic
triggers were added. Both execution modes and delays are preserved.

The only description correction changes DOWN's stale wording from 35°F to
38°F. The actual DOWN trigger was already above 38°F and is unchanged.

**Sponsor-reported validation:** automatic START, STOP and DOWN have been
operationally validated; automatic UP remains pending operational validation.
That statement is supplied project history, not a test executed on this
sanitized package or a guarantee for another installation.

## Standalone dashboard card

`dashboard/diesel1-card.yaml` is a single native `picture-elements` card.
In a dashboard's manual-card YAML editor, paste the card mapping after replacing
all example references. Do not replace the whole dashboard configuration.

The current source presentation is preserved, including the controller-style
readout, raw heater status, heater message freshness, online status, provisional
heating-level/status symbols, blocked/available controls and confirmation prompts.
POWER, UP and DOWN keep the existing eligibility, freshness, reconciliation and
button-availability conditions. The signal symbol is intentionally a pending
decoder placeholder; its empty state list is retained, not filled with guessed
status meanings.

**Frontend dependencies:** standard Home Assistant `picture-elements`,
`conditional`, `image`, `icon` and `state-label` elements, standard Material
Design icons and embedded SVG data images. No HACS/Marketplace custom card,
card-mod, remote image host or additional public asset file is required by this
card's configuration. A compatible Home Assistant frontend remains necessary;
the sanitized card has not been installed or browser-rendered here.

The Garden view's other cards, statistics graph, external temperature entities
and v1.1 temperature additions are not included.

The original readout includes provisional status/heat-level decoding and a
standby voltage-style presentation. These UI interpretations are retained;
they are not newly calibrated voltage measurements, verified signal strength
or proof that every displayed status is eligible for a command. The accepted
firmware's separate eligibility entities remain authoritative for controls.
No visual labels or broad status-display mappings expand firmware eligibility.

## Independent electric backup heater

The electric heater is a separate environmental backup, not part of Diesel1
firmware. No sponsor-specific backup-heater switch, model, service or automation
is included or required. This package neither controls that backup nor claims
an automatic failover/interlock. Any installation's backup protection must be
reviewed independently; do not assume these crossing-trigger examples provide it.
