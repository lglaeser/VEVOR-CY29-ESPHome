# Diesel1 — Testing and Validation

## 1. Introduction

Diesel1 was developed through a series of incremental engineering, software verification, physical acceptance and operational testing stages.

The primary objective was to establish a reliable interface between the VEVOR CY-29 diesel heater controller and Home Assistant without compromising the heater's native operating and safety functions.

Because the heater is used for unattended greenhouse freeze protection, particular emphasis was placed on:

- Reliable command execution.
- Accurate interpretation of heater status.
- Automatic recovery following interruptions.
- Protection against unintended command transmission.
- Preservation of native startup and shutdown sequences.
- Elimination of persistent software lockouts requiring operator intervention.

This document summarizes recorded engineering test results and firsthand operational observations through December 4, 2026.

## 2. Testing Methodology

Testing was divided into six categories:

| Category | Purpose |
|---|---|
| Protocol observation | Identify communications structure and operating-state information |
| Proof of concept | Establish physical command transmission capability |
| Software verification | Validate command logic, timing and safeguards |
| Target compilation | Verify compatibility with the ESP32 and ESPHome environment |
| Physical acceptance | Confirm actual heater response |
| Operational validation | Confirm performance under greenhouse operating conditions |

Software simulation and successful compilation were not considered substitutes for physical acceptance.

Development records, source snapshots, test results and supporting documentation were retained in a historical engineering archive.

## 3. Protocol Validation

### 3.1 Passive Communications Monitoring

The initial wired-interface investigation was based on the assumption that the controller used a conventional UART protocol.

UART-based experiments did not produce valid, consistently decodable communications.

Subsequent investigation established that the interface used a pulse-width-encoded communications protocol.

Passive monitoring identified:

- Periodic controller communications.
- Controller command identifiers.
- Heater response words.
- Heating-level information.
- Standby, startup, running and shutdown status patterns.

### 3.2 Controller Command Identification

Physical operation of the CY-29 controller was compared with observed communications.

| Command | Observed identifier |
|---|---|
| Periodic status exchange | `0xB6` |
| POWER | `0xB2` |
| UP | `0xB3` |
| DOWN | `0xB4` |

These observations established the foundation for subsequent command-transmission development.

### 3.3 Status Validation

Heater status information was compared with the physical controller display during:

- Standby.
- Startup.
- Established heating.
- Heating-level changes.
- Shutdown and cooldown.
- Return to standby.

All six heating levels were identified.

Brief intermediate operating states could be missed by normal Home Assistant history sampling. Consequently, the absence of an intermediate state in recorded history does not establish that the heater skipped that operating stage.

## 4. Command Transmission Proof of Concept

**Date:** November 21, 2026

The initial transmission objective was deliberately limited to a single UP command.

This approach allowed the transmission mechanism to be evaluated before introducing general-purpose heater control.

Early testing identified a scheduling problem that prevented reliable command submission within the required transmission window.

The firmware was corrected to use an ESPHome high-frequency loop request while waiting for an eligible transmission opportunity.

The second live GPIO17 B3 test successfully demonstrated physical heater response and was formally accepted as the working development baseline.

| Item | Result |
|---|---|
| Command | `0xB3` — UP |
| Transmission interface | GPIO17 |
| Target | ESP32 |
| ESPHome version | 2026.10.2 |
| Compile job | `f8ada24b21a8` |
| Runtime revision | `up-once-level1-reviewed-1` |
| Target compilation | PASS |
| Physical command response | PASS |
| Proof-of-concept acceptance | COMPLETE |

This milestone established that Diesel1 could do more than passively monitor communications: it could successfully transmit a command recognized by the physical heater.

## 5. Production Firmware Verification

### 5.1 Initial Production Implementation

**Engineering review:** November 22, 2026

Following successful proof-of-concept testing, the firmware was expanded to support repeatable START, STOP, UP and DOWN operations.

The production implementation introduced command eligibility, transaction management, transmission timing restrictions, passive outcome verification and resource cleanup.

The recorded verification results included:

| Verification activity | Result |
|---|---:|
| Source and model checks | 142 passed |
| Command/status eligibility model cases | 262,144 |
| POWER-selection model cases | 65,536 |
| Cooldown-membership model cases | 65,536 |
| Firmware static assertions | PASS |
| ESP32 target compilation | PASS |

The native C++ controller execution tests prepared during this stage were not executed because a suitable host compiler was unavailable in the development environment.

The model checks therefore must not be interpreted as execution of the complete production C++ controller.

### 5.2 Target Compilation

| Item | Result |
|---|---|
| Compile job | `11ab870d0a76` |
| Runtime revision | `diesel1-repeatable-review-2` |
| ESPHome | 2026.10.2 |
| ESP-IDF | 5.5.6 |
| RAM utilization | 27.3% |
| Flash utilization | 52.1% |
| Compilation exit code | 0 |

Successful compilation established target compatibility but did not independently establish physical command execution or electrical timing.

## 6. Reliability Engineering and Regression Testing

### 6.1 Automatic Recovery

**Date:** November 27, 2026

Operational experience identified circumstances in which the original production implementation could remain inhibited following an interrupted transaction, power interruption or unresolved command outcome.

This behavior was unacceptable for unattended greenhouse freeze protection.

The reliability correction removed persistent software authorization dependencies and introduced automatic recovery based on current validated heater communications.

The revised implementation was tested using the actual four production C++ headers with simulated ESP32 input/output and timing.

All 28 recorded acceptance cases passed.

Test coverage included:

- Standby recovery following reboot.
- Recovery without manual reconciliation.
- START transmission and running-state verification.
- STOP transmission and cooldown protection.
- UP and DOWN level-change verification.
- Heating-level limits.
- Protection during recognized operating transitions.
- Recovery following communication interruptions.
- Recovery following failed transmission submission.
- Missing transmission-completion callbacks.
- Transient resource-cleanup failures.
- Initialization and callback-registration failures.
- Command-verification timeouts.
- Receiver recovery following valid communications.
- Protection against foreign interrupt ownership.
- Duplicate and stale API request rejection.
- Prevention of automatic command replay.
- Recovery following malformed communications.

These tests established software behavior under controlled simulated conditions.

They did not establish that every simulated failure had been reproduced on the physical heater.

### 6.2 Standby Classification and Command Admission

Further operational testing identified that valid standby status words could vary.

An overly restrictive standby classifier prevented command eligibility when the heater was physically in standby but reported a different status word.

The classifier was expanded to recognize the provisional standby range:

`0x200A` through `0x200F`

Command admission was also revised to accommodate observed variations in communications cadence while retaining conservative transmission timing requirements.

The resulting software tests included:

- Recognition of all six provisional standby values.
- START, STOP, UP and DOWN admission and completion.
- Manual POWER, UP and DOWN admission.
- Communications cadence qualification.
- Conservative transmission-window prediction.
- Insufficient transmission-window rejection.
- Automatic recovery following invalid communications.
- Preservation of command-result diagnostics.
- Transmission timing boundary checks.
- Resource initialization and cleanup.

**Result:** All 36 focused test cases passed against the production C++ headers using simulated ESP32 hardware and timing.

### 6.3 Aggregate Edge-Count Correction

A subsequent physical deployment identified another command-admission problem.

The firmware required an exact aggregate GPIO interrupt count of 52 between qualified exchanges.

Actual operation produced valid decoded communications with aggregate counts of 60 and 67.

The exact-count requirement prevented the firmware from reaching command readiness despite otherwise valid communications.

Investigation established that the aggregate interrupt count was not equivalent to the validated decoded-frame structure.

The exact-count admission requirement was removed while retaining the aggregate count as diagnostic information.

The correction preserved:

- Strict decoded-frame validation.
- Communications cadence qualification.
- Boundary and timestamp consistency checks.
- Immediate bus-inactivity checks.
- Transmission timing restrictions.
- Driver and electrical safeguards.
- Resource cleanup.
- Single-attempt transmission.
- Passive command-outcome verification.

### 6.4 Final Regression Results

| Test group | Cases passed |
|---|---:|
| Existing combined-reliability tests | 36 |
| Additional aggregate edge-count tests | 37 |
| **Total final regression tests** | **73** |

The tests were compiled using C++17 with compiler warnings treated as errors and undefined-behavior sanitization enabled.

The additional tests established that:

- Aggregate counts of 60 and 67 permitted command readiness.
- Alternating aggregate counts did not prevent qualification.
- All four production commands remained eligible under valid operating conditions.
- Unexpected bus activity continued to prevent unsafe submission.
- Malformed communications continued to inhibit transmission.
- Invalid cadence, timestamps and boundary conditions continued to prevent readiness.

The pre-correction production headers failed the new observed-count regression test, demonstrating that the test detected the original defect.

The corrected production headers passed.

### 6.5 Final Production Compilation

**Date:** November 27, 2026

| Item | Result |
|---|---|
| Compile job | `727808a50a7e` |
| Runtime revision | `diesel1-reliability-2` |
| ESPHome | 2026.11.1 |
| ESP-IDF | 5.5.6 |
| RAM utilization | 26.7% |
| Flash utilization | 51.2% |
| Configuration validation | PASS |
| Compilation exit code | 0 |

Only the production core header was modified for the aggregate edge-count correction.

The production YAML and remaining three production headers were unchanged.

The runtime revision string remained unchanged during this correction. Consequently, the compile job identifier and source checksums were required to distinguish the corrected build from its predecessor.

Subsequent development introduced explicit project versioning to improve configuration traceability.

## 7. Physical Heater Acceptance

Following installation of the corrected production firmware, physical operation was evaluated by the project owner.

Observed operation included:

- Availability of manual heater controls.
- Successful heater startup.
- Heating-level adjustment.
- Normal heater shutdown.
- Completion of the native cooldown sequence.
- Automatic return to standby and command readiness.

The November 27 reliability correction was accepted for supervised operational use following physical confirmation of nominal heater operation.

Physical acceptance was based on actual heater behavior rather than command submission alone.

A comprehensive command-by-command physical acceptance matrix was not retained for every production revision. Consequently, this document does not claim that every simulated regression case was independently reproduced on the physical heater.

## 8. Greenhouse Operational Validation

### 8.1 Temperature-Based Automation

Diesel1 was integrated with Home Assistant to provide automated greenhouse heating.

The initial operating thresholds were:

| Function | Temperature |
|---|---:|
| Diesel heater START | 36°F or below |
| Increase heating level | Below 35°F |
| Decrease heating level | Above 38°F |
| Diesel heater STOP | Above 41°F |
| Heating-level adjustment interval | 10 minutes |

The existing electric heater remained independently controlled as backup freeze protection.

### 8.2 Automatic Shutdown

**Date:** November 28, 2026

The heater was observed operating at heating level 1 while greenhouse temperature gradually increased.

The heater remained operational at a reported greenhouse temperature of 41.0°F.

At a subsequent reported temperature of 41.4°F, Home Assistant initiated automatic shutdown.

The heater entered its normal shutdown sequence.

**Result:** PASS — temperature-based automatic STOP demonstrated under actual greenhouse operating conditions.

### 8.3 Automatic Startup

**Date:** December 2, 2026

The greenhouse temperature reached 36.0°F while the outside garden temperature was approximately 33.1°F.

Home Assistant initiated heater startup without manual intervention.

The heater completed startup and entered established heating operation at level 1.

**Result:** PASS — temperature-based automatic START demonstrated under actual greenhouse operating conditions.

### 8.4 Automatic Heating-Level Adjustment

#### Automatic DOWN — Controlled Operational Test

A controlled operational test was conducted while the actual greenhouse temperature was between 36°F and 38°F.

The heater was operating at heating level 1. The heating level was manually increased to level 2 to introduce additional heat into the greenhouse.

The additional heat caused the greenhouse temperature to rise above the configured 38°F threshold.

Home Assistant automatically initiated the DOWN command through Diesel1, and the heater returned to heating level 1 without further manual intervention.

This test validated the complete operational control chain:

- Actual greenhouse temperature measurement.
- Configured temperature threshold crossing.
- Home Assistant automation execution.
- Diesel1 command transmission.
- Physical heater response.

The test used actual greenhouse temperature changes rather than simulated sensor readings or artificially modified automation thresholds.

**Result:** PASS — automatic heating-level reduction demonstrated under controlled greenhouse operating conditions.

#### Automatic UP

Manual heating-level increases have been demonstrated.

The automatic UP function is implemented in Home Assistant but remains pending operational validation under actual greenhouse temperature conditions.

**Result:** PENDING — automatic heating-level increase.

#### Automation Acceptance Summary

| Automation function | Result |
|---|---|
| Automatic START | PASS |
| Automatic STOP | PASS |
| Automatic DOWN | PASS |
| Automatic UP | PENDING |

Three of the four temperature-based automation functions have been operationally validated.

### 8.5 Operational Heating Performance

During observed greenhouse operation, heating level 1 was sufficient to maintain greenhouse temperature above the surrounding outdoor temperature.

The intended operating strategy is to maintain continuous low-level heating when necessary, increasing output only when greenhouse temperature requires additional heat.

Morning solar gain subsequently allows the heater to shut down.

These observations support the intended operating strategy but do not establish performance under every possible outdoor temperature or weather condition.

## 9. Battery Endurance Testing

**Date:** December 2, 2026

The heater operates from a 12V battery supported by a battery maintenance charger.

To investigate battery endurance, the maintenance charger was disconnected while the heater remained connected to the battery.

The heater was operated at heating level 1 for approximately 12 hours.

At the end of the observed operating period, battery terminal voltage was approximately 12.6V.

| Test parameter | Observation |
|---|---|
| Battery charger | Disconnected |
| Heater operating level | 1 |
| Operating duration | Approximately 12 hours |
| Final measured battery voltage | 12.6V |
| Low-voltage fault observed | No |

**Result:** PASS — approximately 12 hours of battery-supported heater operation demonstrated under the observed conditions.

The test did not establish maximum battery endurance, remaining battery capacity, performance at higher heating levels or guaranteed operation during an extended power outage.

The originally anticipated low-voltage fault was not produced.

## 10. Version 1.1 Temperature Sensor Validation

### 10.1 DS18B20 Integration

**Date:** November 29, 2026

A DS18B20 temperature sensor was added to the Diesel1 hardware using GPIO18.

The objective was to establish a locally connected temperature measurement source for future autonomous greenhouse heating control.

Initial implementation was limited to temperature monitoring.

The existing production command-control headers were preserved without modification.

Following firmware installation:

- The ESP32 resumed normal communications.
- Heater command readiness returned automatically.
- The DS18B20 produced temperature readings.
- Temperature readings were available through Home Assistant.
- Temperature readings were available through the ESPHome web interface.

**Result:** PASS — temperature sensor integration and reporting.

### 10.2 Temperature Measurement Comparison

The DS18B20 was compared with the existing greenhouse Bluetooth temperature sensor.

Both sensors were positioned close together to reduce differences caused by location.

A persistent discrepancy of approximately 5–6°F was observed, with the DS18B20 reporting the lower temperature.

The cause of the discrepancy has not been established.

The DS18B20 has therefore not been accepted as the authoritative greenhouse control sensor.

| Validation activity | Status |
|---|---|
| Electrical integration | PASS |
| Temperature acquisition | PASS |
| Home Assistant reporting | PASS |
| ESPHome web reporting | PASS |
| Relative temperature agreement | NOT ACCEPTED |
| Autonomous control authorization | PENDING |

Further comparison with a replacement sensor is planned.

No software calibration offset has been accepted as a substitute for establishing the cause of the discrepancy.

## 11. Heater Fault Detection

### 11.1 Controlled Fuel Pump Disconnection Test

**Date:** December 3, 2026

A controlled test was performed to investigate the relationship between native heater fault indications and Diesel1 raw status information.

With heater power disconnected, the fuel pump electrical connector was disconnected.

Heater power was then restored.

The CY-29 controller:

- Announced that the oil pump was disconnected.
- Displayed fault code E-04.
- Prevented normal heater startup.

Diesel1 repeatedly reported the raw status word:

`0x3003`

No ignition attempt was required to produce the fault.

### 11.2 Confirmed Result

| Observation | Result |
|---|---|
| Native controller fault | E-04 |
| Fault description | Fuel pump malfunction/disconnection |
| Diesel1 raw status | `0x3003` |
| Fault detected before ignition | Yes |
| Repeated fault-status reporting | Yes |

**Result:** PASS — correlation between native E-04 and raw status `0x3003` established.

This test provides evidence supporting a provisional fault-word interpretation in which the low-order value represents the displayed fault number minus one.

Other fault-code mappings remain hypotheses until independently observed.

The test did not establish automatic fault clearing, automatic restart or recovery behavior following correction of the physical fault.

Diesel1 does not override native heater fault protection.

## 12. Hardware Documentation Verification

**Date:** December 3, 2026

The as-built schematic was reconstructed from the original circuit design and the project owner's confirmation of the installed hardware.

Custom automated schematic consistency checks were performed.

| Verification activity | Result |
|---|---|
| Component pin connections | 39 passed |
| Specified component-value checks | 11 passed |
| MOSFET pin mapping | PASS |
| DS18B20 supply and wiring | PASS |
| Supply-net separation | PASS |
| Named-net consistency | PASS |
| Owner schematic review | No discrepancies reported |

Recorded physical multimeter observations included:

| Measurement | Observed value |
|---|---|
| Incoming heater-derived supply | 5.04–5.08V |
| Regulated ESP32 supply | 3.33V |
| DATA during communications | 2.3–4.8V |

The DATA measurements were obtained using a multimeter and do not establish individual pulse amplitudes, logic thresholds or waveform timing.

The automated schematic checks establish consistency with the documented circuit definition. They are not independent electrical measurements of the installed hardware.

Native KiCad validation and electrical rules checking remain outstanding.

The original unsuccessful custom PCB is not represented as a validated manufacturing design.

## 13. Consolidated Acceptance Status

| Capability | Status |
|---|---|
| Passive protocol monitoring | Demonstrated |
| Physical command transmission | Demonstrated |
| Six heating-level identification | Demonstrated |
| Manual heater startup and shutdown | Demonstrated |
| Manual heating-level adjustment | Demonstrated |
| Native cooldown observation | Demonstrated |
| Automatic return to command readiness | Demonstrated in observed operation |
| Automatic recovery logic | Software validated |
| Command admission and timing safeguards | Software validated |
| Final production regression suite | 73 cases passed |
| ESP32 target compilation | Passed |
| Temperature-based automatic START | Operationally validated |
| Temperature-based automatic STOP | Operationally validated |
| Automatic heating-level reduction | Operationally validated |
| Automatic heating-level increase | Pending operational validation |
| Battery-supported operation | Approximately 12 hours demonstrated |
| DS18B20 integration | Passed |
| DS18B20 temperature agreement | Not accepted |
| E-04 fault-status correlation | Confirmed |
| Other native fault-code mappings | Unverified |
| As-built schematic consistency | Passed custom checks |
| Native KiCad validation/ERC | Pending |
| Autonomous local heating control | Planned |

## 14. Outstanding Validation

Future testing and validation activities include:

1. Operational confirmation of automatic heating-level increases.
2. Resolution of the DS18B20 temperature measurement discrepancy.
3. Additional observation of native heater fault codes.
4. Validation of fault notifications and recovery reporting if implemented.
5. Native KiCad schematic validation and electrical rules checking.
6. Extended seasonal operational monitoring.
7. Validation of autonomous local temperature-based control when implemented.
8. Validation of local control during Home Assistant and network unavailability.

These activities are not represented as completed capabilities.

## 15. Testing Limitations

Diesel1 is an independently developed interface for a reverse-engineered heater communications protocol.

The testing program does not constitute manufacturer certification or formal safety certification.

Important limitations include:

- Software simulation cannot establish physical electrical behavior.
- Successful compilation does not establish physical command recognition.
- Experimentally derived timing restrictions do not guarantee collision-free communications.
- Observed heater-state changes do not establish exclusive command causation.
- Short-lived operating states may not appear in recorded Home Assistant history.
- Battery endurance depends on battery condition, capacity, heater operating level and environmental conditions.
- Compatibility with other heater models, controllers or firmware revisions has not been established.
- Long-term reliability under all environmental and operating conditions has not been established.

Native heater protection remains authoritative.

Independent backup freeze protection is retained in the greenhouse installation.

## 16. Engineering Evidence and Traceability

Historical development and testing records were preserved before development-environment cleanup on November 28, 2026.

The archive was independently checksum-verified before the original development files were removed.

**Archive:** `diesel1-reference-2026-11-28.tar.gz`

**SHA-256:**

`532e7a4d7d86d0955ed5dc096c34b432642ed2201b54cf5a1ebdcb4f56405b4a`

Principal supporting engineering records include the following files within the archived development workspace:

| Evidence record | Subject |
|---|---|
| `diesel1-gpio17-poc-acceptance-2026-11-21.md` | Live command-transmission acceptance |
| `diesel1-production-final-2026-11-22/REVIEW.md` | Production firmware verification |
| `diesel1-production-final-2026-11-22/verification.json` | Source and model verification |
| `diesel1-production-final-2026-11-22/compile-result.json` | Target compilation |
| `diesel1-reliability-20261127/tests/results.txt` | Reliability acceptance cases |
| `diesel1-reliability-20261127/tests/results-ubsan.txt` | Sanitized C++ test execution |
| `diesel1-admission-20261127/RESULTS.md` | Combined reliability and admission testing |
| `diesel1-edgecount-20261127/RESULTS.md` | Final regression and compilation results |
| `diesel1-edgecount-20261127/edgecount.results.txt` | Additional edge-count regression tests |
| `diesel1-edgecount-20261127/previous-regressions.results.txt` | Previous regression coverage |

The original engineering archive is retained privately as historical project evidence. Its contents are not necessarily included in this public repository.

Operational observations are based on project-owner observations and development records.

Hardware documentation verification is available separately in the repository's hardware package.

See also:

- [Protocol Documentation](protocol.md)
- [Hardware Documentation](hardware.md)
- [Development History](development.md)
- [Hardware Verification](../hardware/VERIFICATION.md)

## 17. Conclusion

Diesel1 has progressed from experimental passive communications monitoring to an operational heater-control interface integrated with Home Assistant.

The project has demonstrated successful physical command transmission, repeatable heater operation, automatic temperature-based startup, shutdown and heating-level reduction, and improved software recovery behavior.

The final November 27 production correction passed 73 regression cases using the actual production C++ headers with simulated ESP32 hardware and timing, followed by successful target compilation and physical operational acceptance.

Three of the four temperature-based automation functions have been operationally validated. Automatic heating-level increase remains the outstanding automation acceptance test.

Subsequent testing demonstrated battery-supported operation, local temperature sensor integration and identification of a native heater fault through raw communications.

Version 1.0 establishes the operational Home Assistant-controlled heating baseline.

Version 1.1 introduces local temperature monitoring, with sensor accuracy validation remaining outstanding.

Version 1.2 is intended to extend the system to autonomous local greenhouse heating control.

Testing and operational validation remain ongoing.

---

*Last updated: December 4, 2026.*
