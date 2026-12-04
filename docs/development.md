# Diesel1 — Development History

## 1. Project Background and Objectives

Diesel1 originated from a practical requirement to automate a VEVOR 8 kW diesel air heater used for greenhouse freeze protection in central Georgia, USA.

The greenhouse heating system incorporates three heat sources:

- Diesel heater — primary heat source.
- Electric heater — automatic backup.
- Propane heater — emergency backup.

The diesel heater is equipped with a CY-29 controller and operates from a 12V battery maintained by an AC-powered battery charger.

The original objective was simply to automate heater startup and shutdown. As development progressed, the project expanded to include heating-level adjustment, operating-status monitoring, fault detection and ultimately autonomous temperature control independent of Home Assistant.

## 2. Initial Approach — Mechanical Button Actuation

The first approach involved using a SwitchBot Bot mechanical actuator to physically press the CY-29 controller's POWER button.

A SwitchBot Bot was purchased, and a custom 3D-printed holder was fabricated to position the actuator and controller together.

The mechanical arrangement was successfully assembled and tested. Using the SwitchBot mobile application, the actuator could be commanded to physically press the heater controller's POWER button.

The mechanical portion of the solution was therefore functional.

However, the SwitchBot Hub Mini could not be made to operate successfully in the greenhouse. Without a functioning hub, the intended integration with the greenhouse's automated temperature-control system could not be established.

Although the heater could be controlled manually through the mobile application, this did not satisfy the requirement for unattended freeze protection.

The mechanical approach was abandoned in favor of investigating the heater's wireless remote control.

## 3. RF Investigation — An Abandoned Approach

The heater's supplied RF remote control provides four buttons:

- ON
- OFF
- UP
- DOWN

Emulating the remote offered an opportunity to control both heater power and heating level without making a direct electrical connection to the heater.

RF transmissions from the original remote were successfully captured for all four buttons. However, attempts to reproduce and transmit the captured signals never resulted in a response from the heater.

A significant limitation of the experimental setup was the absence of an independent means of monitoring the attempted RF transmissions.

Consequently, it was not possible to establish:

- Whether the transmitter was actually emitting an RF signal.
- Whether any emitted signal matched the captured remote-control transmission.
- Whether the heater was receiving but rejecting the reproduced commands.

The underlying cause of the failure was never conclusively established. The investigation did not demonstrate that RF emulation was inherently unworkable, only that the available implementation and diagnostic equipment were insufficient to establish successful operation.

With the arrival of spring 2026, the immediate need for greenhouse heating diminished. Further development was suspended, and the RF investigation was left unresolved.

The project resumed in August 2026, when an existing ESP32-based interface schematic was discovered that offered a potential means of communicating directly with the heater through its wired controller interface.

At the time, this was believed to be a UART-based communication system.

This discovery initiated a new phase of development that ultimately provided a more capable architecture, including continuous heater telemetry in addition to command control.

## 4. Wired Interface — Original Hardware Concept

An existing ESP32-C3 interface schematic provided the starting point for investigating the heater's wired communication bus.

The reference design incorporated separate MOSFET-based receive and transmit circuits to interface the ESP32 with the heater's single-wire DATA connection.

The project adapted this concept to a conventional 38-pin ESP32-WROOM-32 development board.

Principal hardware changes included:

- GPIO16 assigned to receive.
- GPIO17 assigned to transmit.
- Heater-derived 5V used to power the development board.
- Use of the development board's onboard 3.3V regulator.
- Through-hole 2N7000 MOSFETs.

At this stage, the communication interface was believed to use a UART-based protocol. That assumption would subsequently prove incorrect.

## 5. Custom PCB Development

A custom carrier PCB was developed to accommodate the ESP32 development board and its associated interface components.

The design progressed through Revisions A, B and C.

Five PCBs were fabricated. Unfortunately, both transistor footprints contained a dimensional error that electrically connected all three transistor pads.

A subsequent inspection of the original Revision C manufacturing files established the cause:

| Property | Measurement |
|---|---:|
| Adjacent transistor pad spacing | 1.270 mm |
| Copper pad diameter | 1.400 mm |
| Adjacent copper overlap | 0.130 mm |

The overlap existed in the copper artwork itself, independently of soldering or component installation.

Revision C corrected silkscreen information but retained the defective copper geometry.

None of the fabricated PCBs was used in the operational installation.

This experience reinforced the importance of verifying footprint geometry, copper clearance and electrical connectivity before submitting a PCB design for fabrication.

## 6. Production Protoboard Construction

Rather than undertake another PCB fabrication cycle, the interface circuit was constructed manually on protoboard.

The working implementation retained the original MOSFET interface concept and incorporated the adapted ESP32 GPIO assignments and power supply arrangement.

A 49 kΩ resistor was added between the transmit transistor's gate and ground to provide a defined inactive state during ESP32 initialization.

The resulting protoboard became the production Diesel1 hardware.

The operational circuit is documented in [Hardware Documentation](hardware.md), with the owner-confirmed schematic available in the [hardware directory](../hardware/).

The defective custom carrier remains part of the development history but is not a production design.

## 7. Protocol Reverse Engineering

### 7.1 The UART Assumption

Early software development concentrated on conventional serial communication.

Various receive and transmit configurations were investigated, including signal inversion and different approaches to decoding the received data.

These experiments produced indications of electrical activity but did not establish reliable communication with the heater.

Attempts to interpret the traffic as conventional UART data were unsuccessful.

### 7.2 Discovery of the Pulse-Coded Protocol

Further investigation established that the controller and heater communicate using a proprietary pulse-width-encoded protocol rather than conventional asynchronous serial communication.

Information is encoded through the duration of high and low signal intervals.

The ESP32's Remote Control peripheral (RMT) provided a suitable mechanism for capturing and generating the required pulse sequences.

This discovery represented a major turning point in the project.

Once the protocol was interpreted correctly, development shifted from attempting to receive serial bytes to identifying valid pulse sequences, decoding status words and reproducing controller commands.

### 7.3 Passive Monitoring

Passive monitoring established the recurring communication pattern between the CY-29 controller and the heater.

The controller normally initiates a status exchange approximately once per second.

Decoded heater responses provided information associated with:

- Standby operation.
- Startup.
- Heating level.
- Normal heating operation.
- Shutdown and cooldown.
- Component activity.
- Fault conditions.

Several interpretations were established by comparing decoded status words with the physical controller display and observing the heater during actual operating cycles.

Not every status field has been conclusively decoded. Confirmed observations and provisional interpretations are distinguished in the [Protocol Documentation](protocol.md).

## 8. Command Transmission Development

After establishing reliable passive monitoring, development progressed to transmitting commands onto the shared communication bus.

The principal commands identified were:

| Command | Code | Function |
|---|---|---|
| POWER | 0xB2 | Heater power toggle |
| UP | 0xB3 | Increase heating level |
| DOWN | 0xB4 | Decrease heating level |
| STATUS | 0xB6 | Normal controller status request |

The STATUS command is part of the native controller's recurring communication. Production control uses the observed bus activity rather than replacing the CY-29 controller.

Command transmission required considerably more engineering than simply reproducing a valid pulse sequence.

The ESP32 must coexist with the original controller, minimize interference with normal communication and identify suitable opportunities to transmit commands.

Development therefore incorporated:

- Continuous passive bus monitoring.
- Validation of received pulse sequences.
- Communication cadence monitoring.
- Transmission scheduling.
- Pre-transmission eligibility checks.
- Single-attempt command transmission.
- Observation of subsequent heater behavior.

A central acceptance requirement was that successful transmission alone did not constitute successful command execution.

The heater's actual response had to be observed.

This addressed the same fundamental verification problem encountered during the earlier RF investigation.

## 9. Reliability Engineering

### 9.1 Operational Requirements

Because Diesel1 is intended for unattended greenhouse freeze protection, reliability became a primary design requirement.

A controller that operates successfully during supervised testing but becomes unavailable during an overnight freeze is not an acceptable production solution.

The project established several operational principles:

- Preserve the heater's native safety protections.
- Base command eligibility on current heater conditions.
- Avoid blind command retries.
- Recover automatically from temporary communication interruptions.
- Avoid persistent software-generated lockouts.
- Do not require manual intervention following routine power interruptions.
- Preserve operation during temporary network or Home Assistant outages wherever possible.

### 9.2 Shutdown and Cooldown

Early command-verification logic underestimated the duration of the heater's shutdown and cooldown sequence.

Observed cooldown periods exceeded the original five-minute verification allowance.

The software could consequently interpret a normal shutdown as an unsuccessful command and enter a reconciliation-required state.

The STOP verification allowance was increased to accommodate the heater's extended cooldown behavior.

More importantly, persistent reconciliation requirements were subsequently removed as a condition for restoring normal command availability.

### 9.3 Persistent Software Lockouts

During development, routine power interruptions exposed a significant reliability problem.

Diesel1 could return online with valid heater communication while its controls remained unavailable.

This was incompatible with unattended freeze protection.

The reliability architecture was revised to eliminate persistent software-generated command lockouts and restore eligibility automatically when valid current operating conditions were established.

This change did not remove the heater's native safety protections or permit unrestricted command transmission.

The distinction between a temporary safety-related command restriction and an indefinite software-generated lockout became a fundamental design principle.

### 9.4 Standby Status Classification

Initial software recognized a single raw status word as indicating standby.

Further observation established that the least significant hexadecimal digit could vary while the heater remained in standby, including changes associated with battery voltage and charging conditions.

Restricting standby recognition to one exact status word caused legitimate operating conditions to be rejected.

The standby classifier was revised to recognize a bounded range of observed and provisionally interpreted standby values.

The relationship between the trailing digit and supply voltage remains subject to further validation.

### 9.5 Communication Timing and Edge Counts

Another reliability issue arose from requiring an exact aggregate GPIO edge count between successive communication exchanges.

Although the decoded pulse sequence was valid, additional observed edges could cause the transmission eligibility checks to reject otherwise acceptable communication.

The aggregate edge-count requirement was removed as an admission condition while retaining strict pulse-sequence validation and other transmission safeguards.

The revised implementation restored command availability without relaxing the fundamental requirements for valid communication and controlled transmission scheduling.

### 9.6 Functional Acceptance

Reliability improvements were evaluated against actual heater behavior rather than compilation success or software installation alone.

The production controller was required to demonstrate that commands became available under appropriate operating conditions, that the heater responded correctly and that normal availability returned automatically following shutdown and cooldown.

This distinction between software deployment and operational acceptance became an important part of the project's development methodology.

## 10. Diesel1 Version 1.0 — Home Assistant Integration

Version 1.0 established the operational integration between the diesel heater, ESPHome and Home Assistant.

The installation provides:

- Manual heater power control.
- Heating-level adjustment.
- Raw heater status monitoring.
- Decoded operating information.
- Command availability indicators.
- Communication diagnostics.
- Automated greenhouse heating through Home Assistant.

The production heating strategy uses the following temperature thresholds:

| Function | Temperature |
|---|---:|
| Diesel heater START | At or below 36°F |
| Increase heating level | Below 35°F |
| Decrease heating level | Above 38°F |
| Diesel heater STOP | Above 41°F |
| Electric backup ON | Below 34°F |
| Electric backup OFF | Above 36°F |

A shared ten-minute interval restricts successive automated heating-level adjustments.

The intended operating strategy is to maintain greenhouse temperature using the lowest practical diesel heating level, with additional heating capacity introduced only when required.

Morning solar gain normally provides the conditions necessary to shut down the diesel heater.

Automatic shutdown was observed on November 28, 2026, and automatic startup was observed on December 2, 2026, during normal greenhouse operation.

Automated heating-level adjustments remain subject to further operational verification.

The independent electric backup remains available if diesel heating is insufficient or unavailable, provided AC power is available.

## 11. Diesel1 Version 1.1 — Local Temperature Monitoring

Although Version 1.0 provided automated heating through Home Assistant, its temperature-control decisions depended on external infrastructure.

A loss of network connectivity or Home Assistant availability could prevent new automated heating commands from being issued.

The next development stage introduced a DS18B20 temperature sensor connected directly to Diesel1.

The sensor interface consists of:

- GPIO18 for sensor DATA.
- 3.3V sensor supply.
- Common ground.
- 4.7 kΩ DATA pull-up resistor.

The sensor was added without changing the existing heater communication circuitry.

Version 1.1 was deployed on November 29, 2026.

The local temperature reading is available through both ESPHome and Home Assistant.

At this stage, the sensor is being evaluated against the existing greenhouse temperature sensor. The original Home Assistant temperature source remains authoritative for automated heating decisions.

Initial comparisons identified a significant difference between the two sensor readings, requiring further investigation before the local sensor can assume control responsibility.

The introduction of local temperature monitoring establishes the hardware foundation for future autonomous operation.

## 12. Fault-Code Discovery

On December 3, 2026, a controlled fuel pump disconnection test established the first confirmed heater fault-status mapping.

With heater power disconnected, the fuel pump electrical connector was unplugged and heater power restored.

The CY-29 controller immediately announced an oil pump disconnection, displayed error E-04 and inhibited manual heater startup.

Diesel1 continuously received raw status:

`0x3003`

The status was repeated approximately once per second.

This observation suggests that:

- A leading hexadecimal digit of 3 identifies a fault-status class.
- The trailing hexadecimal digit represents a zero-based error number.

The numbering convention is consistent with the previously observed heating-level encoding.

However, E-04 remains the only experimentally confirmed fault mapping at the time of writing.

This discovery demonstrated that Diesel1 can detect at least certain heater faults without waiting for a failed heating cycle or a subsequent decline in greenhouse temperature.

Future fault-monitoring enhancements are intended to provide dashboard indications, mobile notifications and audible announcements while preserving the heater's native fault-handling behavior.

## 13. AI-Assisted Development and Project Management

Diesel1 was developed using a collaborative, AI-assisted engineering workflow.

The project owner established operational requirements, performed physical construction, conducted equipment testing and retained final authority over production changes.

ChatGPT assisted with project management, architecture, technical investigation, requirements development, engineering review and documentation.

OpenCode assisted with implementation, source-code analysis, testing, compilation and preparation of engineering deliverables.

The workflow evolved to emphasize:

- Explicit development scope.
- Review before implementation.
- Separation of experimental and production configurations.
- Preservation of accepted production baselines.
- Controlled deployment.
- Verification against physical equipment.
- Documentation of unresolved assumptions and limitations.

AI-generated designs and software were not assumed to be correct solely because they were generated, compiled or installed successfully.

The defective PCB footprints, incorrect protocol assumptions and software-generated lockouts illustrate why independent review and physical validation remain essential.

## 14. Lessons Learned

Several engineering lessons emerged throughout development.

### Evaluate the complete solution

The SwitchBot mechanical actuator successfully performed its intended physical function. However, the inability to establish hub connectivity prevented the complete system from satisfying its automation requirements.

Individual component success does not necessarily establish system-level success.

### Verify the complete communication path

Successful signal capture does not establish successful signal reproduction or physical transmission. Similarly, successful transmission does not establish that the receiving equipment has accepted or executed a command.

The RF investigation demonstrated the importance of having sufficient diagnostic equipment to independently verify each stage of the communication path.

Without that capability, it may be impossible to isolate the underlying cause of a failure.

### Verify protocol assumptions early

The initial UART assumption consumed development effort before the actual pulse-coded communication method was established.

### Validate PCB geometry before fabrication

The transistor-pad overlap could have been identified through appropriate design-rule and connectivity checks before manufacturing.

### Observe the physical equipment

Controller displays, audible announcements and actual heater behavior provided essential evidence for interpreting protocol data.

### Do not confuse deployment with acceptance

Successful compilation, installation and network connectivity do not demonstrate that an automated control system fulfills its operational requirements.

### Design for automatic recovery

Unattended freeze protection cannot depend on an operator being available to clear a software-generated lockout.

### Preserve native equipment protections

External automation should complement the heater's existing safety mechanisms rather than bypass them.

### Separate confirmed observations from hypotheses

Protocol interpretations, fault mappings and hardware assumptions must be identified according to their actual validation status.

### Maintain independent backup systems

The greenhouse's electric and emergency propane heating capabilities remain important even after successful diesel heater automation.

### Recognize when to change direction

The mechanical and RF approaches were reasonable solutions to the original requirements. Neither ultimately satisfied the complete operational objective.

Redirecting development toward the wired interface provided capabilities that the original approaches were not designed to deliver, including continuous operational telemetry and fault detection.

## 15. Future Development — Autonomous Heating Control

The planned Version 1.2 development stage will move diesel temperature-control decisions into the ESP32 itself.

The objective is to allow Diesel1 to continue providing greenhouse freeze protection during interruptions affecting:

- Home Assistant.
- Wi-Fi connectivity.
- Local network infrastructure.
- AC power, while sufficient battery capacity remains available.

Planned capabilities include:

- Local temperature-based startup and shutdown.
- Automatic heating-level adjustment.
- Configurable temperature thresholds.
- Configurable heating-level adjustment interval.
- Local automatic-control enable/disable.
- Home Assistant supervisory monitoring and manual control.
- Fault monitoring and notification when the required notification infrastructure is available.

Autonomous control will require validation of the local temperature sensor, appropriate handling of invalid sensor readings and verification that the existing heater command safeguards remain effective.

Only one automatic controller should have responsibility for diesel heating decisions at a time.

The existing Home Assistant diesel-control automations will therefore remain authoritative until local control has been developed, tested and accepted.

The independent electric backup will remain part of the overall greenhouse protection strategy.

## 16. Development Milestones

| Period | Milestone | Outcome |
|---|---|---|
| 2025–2026 heating season | SwitchBot mechanical actuation | Mechanical operation successful; automation unsuccessful |
| Early 2026 | RF remote emulation | All four remote transmissions captured; attempted command transmission unverified |
| Spring–summer 2026 | Seasonal development suspension | Immediate heating requirement diminished |
| August 2026 | Wired interface investigation | Development resumed |
| 2026 | Custom carrier PCB | Fabricated but unusable |
| 2026 | Production protoboard | Operational |
| 2026 | Pulse-coded protocol identification | Established |
| 2026 | Passive heater monitoring | Operational |
| 2026 | Heater command transmission | Operational |
| November 2026 | Automatic software recovery | Implemented |
| November 2026 | Version 1.0 Home Assistant control | Operational |
| November 28, 2026 | Automatic heater shutdown | Verified |
| November 29, 2026 | Version 1.1 local temperature monitoring | Deployed; sensor validation underway |
| December 2, 2026 | Automatic heater startup | Verified |
| December 3, 2026 | First confirmed fault-status mapping | E-04 / 0x3003 |
| December 2026 | GitHub documentation | In progress |
| Future | Version 1.2 autonomous control | Planned |

## 17. Conclusion

Diesel1 began as an attempt to mechanically press a heater's power button.

The initial mechanical actuator worked, but its supporting automation infrastructure could not be established. Subsequent RF experimentation successfully captured the remote-control signals but did not establish successful command transmission or heater response.

After a seasonal interruption in development, the discovery of a potential wired interface in August 2026 provided a new direction.

Through hardware development, protocol reverse engineering, software implementation and reliability improvements, the project evolved into a bidirectional diesel heater integration capable of automated control and continuous operational monitoring.

The project remains focused on its original practical purpose: reliable, unattended greenhouse freeze protection.

The unsuccessful approaches are retained in this development history because they contributed directly to the architecture, engineering decisions and operational requirements of the working system.

---

Development status as of December 3, 2026.
