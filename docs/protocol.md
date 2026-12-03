# VEVOR CY-29 Communication Protocol

## 1. Scope

This document describes the reverse-engineered communication protocol used by the VEVOR 8kW diesel air heater equipped with a CY-29 digital controller.

The information presented here is based on physical observations, captured communication traffic, operational testing and analysis of the Diesel1 production implementation.

This is not a manufacturer specification.

Throughout this document, distinctions are made between:

- **Observed:** Behavior recorded during physical testing.
- **Implemented:** Behavior defined by the Diesel1 software.
- **Provisional:** Interpretations supported by observations but not yet conclusively established.
- **Unknown:** Areas requiring further investigation.

Compatibility with other CY-29 controller revisions or VEVOR heater models has not been established.

## 2. Physical Communication Layer

### 2.1 Communication Method

The CY-29 uses a proprietary single-wire, pulse-width encoded communication protocol rather than conventional asynchronous UART communication.

A normal communication exchange consists of:

1. An 8-bit controller message.
2. A short inter-frame separating interval.
3. A 16-bit heater status message.
4. An idle interval before the next exchange.

Normal exchanges occur approximately once per second.

Both controller messages and heater responses are observed on the same DATA wire.

### 2.2 Signal Polarity

The Diesel1 hardware interface uses an inverting transistor receive circuit and a transistor pull-down transmit circuit.

| Condition | ESP32 TX GPIO | Heater DATA | ESP32 RX GPIO |
| --- | --- | --- | --- |
| Released / Idle | LOW | HIGH | LOW |
| Asserted | HIGH | LOW | HIGH |

Unless otherwise stated, pulse polarities throughout this document refer to the signal observed at the ESP32 receive GPIO.

A HIGH pulse at the ESP32 receiver corresponds to a LOW pulse on the heater DATA wire.

The electrical limits of the heater communication bus have not been fully characterized. Direct connection of the DATA wire to an ESP32 GPIO is not recommended.

## 3. Pulse Encoding

### 3.1 Nominal Timing

The following nominal timings are used by the production implementation.

| Element | LOW Duration | HIGH Duration |
| --- | --- | --- |
| Leader | — | 30 ms |
| Binary 0 | 4 ms | 8 ms |
| Binary 1 | 8 ms | 4 ms |

Each data bit occupies a nominal 12 ms, regardless of its binary value.

A logical zero is represented by a short LOW interval followed by a long HIGH interval.

A logical one is represented by a long LOW interval followed by a short HIGH interval.

### 3.2 Waveform Representation

```text
ESP32 receive polarity
Not to scale

Leader:
      ┌──────────────────────────────┐
──────┘            30 ms             └────

Binary 0:
          ┌────────────────┐
──────────┘      8 ms      └────
   4 ms

Binary 1:
                  ┌────────┐
──────────────────┘  4 ms  └────
       8 ms
```

### 3.3 Nominal Message Duration

| Message | Calculation | Duration |
| --- | --- | --- |
| Controller command | 30 + (8 × 12) ms | 126 ms |
| Heater status | 30 + (16 × 12) ms | 222 ms |

The heater status duration is derived from the nominal encoding.

Including the inter-frame separator, the nominal combined exchange occupies approximately 349–351 ms.

### 3.4 Receiver Tolerances

The production decoder validates:

- Leader duration.
- Individual LOW and HIGH pulse durations.
- Combined duration of each data bit.
- Inter-frame separator duration.
- Expected signal polarity.
- Message length.

These acceptance windows are implementation-specific. They should not be interpreted as manufacturer-specified protocol tolerances.

## 4. Message Structure

### 4.1 Bit Ordering

Messages are transmitted most-significant bit first (MSB-first).

The receiver reconstructs each message by shifting the accumulated value left and appending the newly decoded bit.

```cpp
value = (value << 1) | decoded_bit;
```

The protocol does not use conventional UART start, stop or parity bits.

No separate checksum or CRC has been identified. The possible existence of other integrity-checking mechanisms remains unknown.

### 4.2 Controller Commands

Controller messages contain eight data bits following the leader.

| Command | Hexadecimal | Binary |
| --- | --- | --- |
| POWER | 0xB2 | 10110010 |
| UP | 0xB3 | 10110011 |
| DOWN | 0xB4 | 10110100 |
| Periodic poll | 0xB6 | 10110110 |

The original CY-29 controller periodically transmits 0xB6 during normal operation.

Diesel1 observes these exchanges but does not independently generate periodic 0xB6 polling messages.

### 4.3 Power Toggle

The protocol uses a single POWER command, 0xB2, for both startup and shutdown.

Separate START and STOP wire commands have not been identified.

Diesel1 determines the intended action from the current observed heater state:

| Current State | POWER Interpretation |
| --- | --- |
| Standby | START |
| Running | STOP |
| Startup | Inhibited by Diesel1 |
| Cooldown | Inhibited by Diesel1 |
| Unknown | Inhibited by Diesel1 |

These restrictions are imposed by Diesel1 and do not necessarily reflect restrictions imposed by the original CY-29 controller.

### 4.4 Heater Status Messages

Heater status messages contain sixteen data bits following the leader.

For documentation purposes, status words are represented as four hexadecimal digits.

```text
0x2C40

   2    C    4    0
   │    └─┬──┘    │
   │      │       └── Level or standby indication
   │      └────────── Component and phase information
   └───────────────── Observed normal-status prefix
```

The complete meaning of all four hexadecimal digits has not yet been established.

## 5. Heater Status Decoding

### 5.1 Standby

The following range is provisionally recognized as standby by Diesel1:

```text
0x200A through 0x200F
```

Observed examples include:

| Status | Apparent Controller Indication |
| --- | --- |
| 0x200B | P11 |
| 0x200C | P12 |
| 0x200D | P13 |
| 0x200E | P14 |

The final hexadecimal digit appears to correspond to the whole-number supply voltage displayed by the CY-29 controller.

Voltage scaling, rounding and calibration have not been established.

The accepted standby range is an implementation policy, not an authoritative definition of all possible standby status words.

### 5.2 Normal Heating Operation

All six heating levels have been identified.

| Heating Level | Status Word |
| --- | --- |
| HL1 | 0x2C40 |
| HL2 | 0x2C41 |
| HL3 | 0x2C42 |
| HL4 | 0x2C43 |
| HL5 | 0x2C44 |
| HL6 | 0x2C45 |

The heating level is calculated as:

```cpp
level = status - 0x2C40 + 1;
```

This calculation applies only to recognized normal-running status words.

### 5.3 Startup Sequence

A representative observed startup sequence at HL1 is:

```text
0x200C  Standby
   |
0x2040  Initial startup
   |
0x2840  Fan active
   |
0x2940  Fan and glow plug active
   |
0x2D40  Fan, fuel pump and glow plug active
   |
0x2C40  Normal heating operation
```

The component interpretations are based on comparisons with the activity indicators displayed by the physical CY-29 controller.

The production classifier recognizes startup words with high bytes of 0x20, 0x28, 0x29 or 0x2D and low bytes between 0x40 and 0x45.

These observed sequences are not mandatory transition graphs. Individual stages may be brief, omitted from captures or subject to variation.

### 5.4 Shutdown and Cooldown

A representative observed shutdown sequence is:

```text
0x2C40  Normal heating operation
   |
0x24C0  Initial shutdown
   |
0x2CC0  Shutdown phase
   |
0x29C0  Fan and glow plug active
   |
0x28C0  Fan active
   |
0x200C  Standby
```

Diesel1 recognizes the following cooldown status words:

- 0x24C0
- 0x2CC0
- 0x29C0
- 0x28C0

The final standby word may vary with supply voltage.

Shutdown initiation must not be confused with completion of the cooldown cycle. Electrical power must remain available throughout the heater's native shutdown process.

## 6. Component Activity Decoding

### 6.1 Bit-Level Interpretation

One objective of the project was to reproduce the CY-29 controller's component activity indicators in Home Assistant.

Rather than associate each complete status word with a fixed set of icons, the middle two hexadecimal digits are examined as an eight-bit field.

```cpp
flags = (raw_status >> 4) & 0xFF;
```

The following provisional bit assignments have been supported by operational observations.

| Component | Extracted Field Mask | Raw Status Mask |
| --- | --- | --- |
| Fan | 0x80 | 0x0800 |
| Fuel pump | 0x40 | 0x0400 |
| Glow plug | 0x10 | 0x0100 |

Each component indicator can be evaluated independently.

```cpp
fan       = (flags & 0x80) != 0;
fuel_pump = (flags & 0x40) != 0;
glow_plug = (flags & 0x10) != 0;
```

### 6.2 Representative Component States

| Status | Fan | Fuel Pump | Glow Plug |
| --- | --- | --- | --- |
| 0x200C | OFF | OFF | OFF |
| 0x2040 | OFF | OFF | OFF |
| 0x2840 | ON | OFF | OFF |
| 0x2940 | ON | OFF | ON |
| 0x2D40 | ON | ON | ON |
| 0x2C40 | ON | ON | OFF |
| 0x24C0 | OFF | ON | OFF |
| 0x2CC0 | ON | ON | OFF |
| 0x29C0 | ON | OFF | ON |
| 0x28C0 | ON | OFF | OFF |

These are the indicator states predicted by the proposed masks. They should not be interpreted as independent electrical measurements of the heater components.

Operational comparisons between the physical CY-29 display and the Home Assistant dashboard have supported this interpretation.

### 6.3 Remaining Status Bits

Additional bits appear to be associated with heating and shutdown phases.

Their precise meanings have not been conclusively established.

The component-bit interpretation remains provisional and may require revision as additional controller states and fault conditions are captured.

## 7. Receive Implementation

Diesel1 uses the ESP32 Remote Control (RMT) peripheral for pulse capture and transmission.

Two receive decoding paths are maintained:

- A passive diagnostic decoder.
- A stricter decoder used for command admission and verification.

### 7.1 Strict Exchange Structure

The strict decoder requires a capture containing exactly 52 signed pulse durations.

| Raw Index | Description |
| --- | --- |
| 0 | Controller leader |
| 1–16 | Eight controller data bits |
| 17 | Inter-frame LOW separator |
| 18 | Heater leader |
| 19–50 | Sixteen heater data bits |
| 51 | Capture-ending LOW interval |

Positive durations represent HIGH intervals.

Negative durations represent LOW intervals.

The final capture duration must equal -40,000 microseconds.

This final duration is a receiver capture requirement and should not be interpreted as evidence of a precisely timed physical protocol delimiter.

Only exchanges containing the controller byte 0xB6 qualify for command admission.

### 7.2 Passive Decoder

The passive decoder is less restrictive and permits diagnostic observation of messages that do not qualify for command transmission.

It searches captured traffic for valid leaders and pulse-encoded messages without requiring the controller byte to equal 0xB6.

This separation allows continued diagnostic visibility while maintaining more conservative requirements for active control.

## 8. Command Transmission and Bus Arbitration

### 8.1 Design Challenge

The original CY-29 controller remains connected and operational.

Consequently, the ESP32 must transmit commands on a communication bus already being used by another controller.

Diesel1 does not replace the original controller or assume exclusive ownership of the bus.

### 8.2 Receive-Qualified Transmission

Before accepting a command, Diesel1 requires:

- Successful hardware preflight.
- Three stable exchanges.
- Exchange arrival intervals between 900 and 1,100 ms.
- Latest accepted status less than 1,500 ms old.
- At least three qualified exchanges and two cadence samples.
- Sufficient predicted transmission time.
- A recognized and eligible heater state.
- No other command awaiting execution or verification.

These requirements are Diesel1 safeguards rather than established protocol requirements.

### 8.3 Cadence Prediction

The implementation maintains rolling histories of up to eight exchange periods and eight exchange spans.

A conservative prediction of the next exchange period is calculated using:

```text
predicted_period = min(994000, lo - (hi - lo))
```

Where:

- `lo` is the minimum observed recent period.
- `hi` is the maximum observed recent period.
- All values are expressed in microseconds.

The 994 ms cap is an experimentally selected implementation policy, not a guaranteed controller timing specification.

### 8.4 Transmission Scheduling

The implementation uses the following scheduling parameters:

| Parameter | Value |
| --- | --- |
| Target transmission start after heater-frame end | 60 ms |
| Reserved scheduling budget | 545 ms |
| Additional safety margin | 20 ms |
| Nominal command waveform duration | 126 ms |

The reserved scheduling budget is intentionally larger than the actual command waveform.

Immediately before transmission, the implementation rechecks receive activity and the predicted available time.

If the required conditions are not satisfied, the transmission opportunity is skipped.

### 8.5 Transmitter Configuration

| Parameter | Value |
| --- | --- |
| RMT transmit clock | 1 MHz |
| Symbol memory | 64 symbols |
| Queue depth | 1 |
| Encoded command | 9 RMT symbols |
| Repeat loop count | 0 |
| End-of-transmission GPIO level | LOW |
| Completion watchdog | 200 ms |

Each command is submitted once. Automatic retransmission is deliberately avoided because the POWER command is a toggle and repeating an uncertain command could reverse its intended effect.

### 8.6 Arbitration Limitations

The implementation uses predictive, receive-qualified transmission scheduling.

It does not implement a formal bus ownership handshake or collision-resolution protocol.

An unexpected transmission by the original controller could occur after the final receive check.

**Collision-free operation is not guaranteed.**

## 9. Command Outcome Verification

Successful completion of an ESP32 transmission does not establish that the heater accepted or acted upon the command.

Diesel1 monitors subsequent validated heater status messages to determine the observed outcome.

| Command | Verification Deadline | Expected Evidence |
| --- | --- | --- |
| START | 120 seconds | Recognized startup or running state |
| STOP | 1,200 seconds | Recognized standby with three stable exchanges |
| UP | 10 seconds | Expected next heating level with three stable exchanges |
| DOWN | 10 seconds | Expected previous heating level with three stable exchanges |

Recognition of a cooldown status indicates that shutdown has begun, not that shutdown has completed.

The extended STOP verification deadline accommodates the heater's potentially lengthy protective cooldown cycle.

Communication loss or an uncertain command outcome does not trigger automatic retransmission.

Historical command failures do not permanently prevent subsequent operation. Control availability is restored automatically when current communication and safety conditions permit.

Observed status changes provide evidence consistent with command execution, but do not conclusively establish causation.

## ## 10. Fault Status Encoding

### 10.1 Confirmed fault detection

On December 3, 2026, a controlled fuel pump disconnection test established the first confirmed fault-status mapping.

Test procedure:

1. Place the heater in standby and allow it to cool completely.
2. Disconnect heater power.
3. Disconnect the fuel pump electrical connector.
4. Restore heater power.

The CY-29 controller immediately announced an oil pump disconnection, displayed E-04 and inhibited manual heater startup.

Diesel1 continuously received raw heater status `0x3003` at approximately one-second intervals.

No ignition attempt was required to detect the fault.

### 10.2 Proposed fault encoding

The observed status suggests the following encoding:

- Most significant hexadecimal digit `3`: fault status.
- Least significant hexadecimal digit: zero-based error number.

This numbering convention is consistent with the previously observed heating-level encoding.

```cpp
bool fault = (raw_status & 0xF000) == 0x3000;
uint8_t error_number = (raw_status & 0x000F) + 1;
```

This decoding remains provisional until additional distinct fault codes are captured.

### 10.3 Fault mapping

| Controller error | Raw status | Description | Validation |
|---|---|---|---|
| E-02 | 0x3001 | Power voltage/current fault | Predicted |
| E-03 | 0x3002 | Glow plug malfunction | Predicted |
| E-04 | 0x3003 | Fuel pump malfunction | Confirmed |
| E-05 | 0x3004 | Over-temperature | Predicted |
| E-06 | 0x3005 | Fan motor malfunction | Predicted |
| E-08 | 0x3007 | Secondary ignition failure | Predicted |
| E-09 | 0x3008 | Temperature sensor fault | Predicted |
| E-10 | 0x3009 | Primary ignition failure | Predicted |

The error descriptions originate from the CY-29 controller documentation. Predicted raw status values have not been experimentally verified.

### 10.4 Operational significance

The continuous transmission of fault status makes near-real-time fault monitoring possible, including faults detected while the heater is in standby.

Potential applications include:

- Home Assistant dashboard fault indication.
- Mobile phone notifications.
- Audible fault announcements.
- Early warning of greenhouse heating system failures.

Fault monitoring should remain observational and must not bypass native heater protections, automatically clear heater faults or initiate blind restart attempts.

No production firmware changes were required to capture the confirmed fault status. Automated fault notification remains a planned enhancement.

## 11. Remaining Research

The following areas require additional investigation:

- Electrical characteristics and permissible loading of the DATA bus.
- Measured pulse timing distributions and operating tolerances.
- Complete interpretation of status-word fields.
- Fault and error status encoding.
- Standby voltage scaling and calibration.
- Additional controller commands.
- Long-press command behavior.
- Command acknowledgment semantics.
- Behavior during simultaneous controller transmissions.
- Compatibility with other CY-29 revisions and related heater controllers.

Additional captures, operational observations and reproducible testing will be incorporated into this document as they become available.

## 12. Implementation Reference

This document describes the production implementation associated with:

- Project version: `v1.1.0-dev.20261129.1`
- Runtime revision: `diesel1-reliability-2`

Relevant source files:

```text
diesel1.yaml
diesel1_prod_core.h
diesel1_prod_adapter.h
diesel1_prod_runtime.h
diesel1_prod_guard.h
```

The project version and runtime revision identify different software layers, not different wire protocols.

## 13. Disclaimer

This protocol documentation is the result of independent reverse engineering and is not affiliated with or endorsed by VEVOR.

The information applies to the tested equipment and implementation. It should not be considered a complete manufacturer specification.

The original heater's combustion management, protective shutdown and safety mechanisms must remain operational.

