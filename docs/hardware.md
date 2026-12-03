# Diesel1 v1.1 as-built hardware

**As-Built — Owner Confirmed Circuit; Pending Native KiCad Validation.**

This documents the owner-confirmed operating protoboard circuit. An independent
schematic review found no discrepancies against the specified circuit. This is not native KiCad validation or electrical testing.

## Development board and power supply

U1 is a **Teyleten Robot ESP32-WROOM-32, 38-pin development board**.
Incoming heater-connector 5V feeds the board's **5V input**. Its onboard regulator
provides the 3.3V rail; there is **no external regulator**.
The heater, board and sensor share ground.

Owner-confirmed C1 (10 µF) and C2 (100 nF) are installed across incoming 5V and
GND. Their package type, voltage ratings and polarity, where applicable, are
not independently documented here.

## RX interface and polarity

Q2 is a through-hole 2N7000: gate to heater DATA, source to GND,
drain pulled up to 3.3V by R1 (1 kΩ). R2 (100 Ω) connects the drain to GPIO16.

The RX interface **inverts** the heater DATA signal: DATA high turns Q2 on
and pulls GPIO16 low; DATA low turns Q2 off and R1 pulls GPIO16 high.
This describes circuit polarity, not measured switching thresholds.

## TX interface and polarity

Q1 is a through-hole 2N7000: source to GND; drain connected to heater DATA
through R3 (1 kΩ). GPIO17 drives its gate through R4 (100 Ω).
R6 (49 kΩ) connects the gate, on the transistor side of R4, to GND.
R5 (10 kΩ) pulls heater DATA up to incoming 5V.

GPIO17 high turns Q1 on and pulls DATA down through R3.
GPIO17 low turns Q1 off and **releases DATA**, allowing its pull-up to act.
Thus software “idle low” describes GPIO17, **not** a low heater DATA voltage.
Heater DATA is not connected directly to an ESP32 GPIO.

### Transistor supplier versus datasheet manufacturer

Q1/Q2 are **Allecin-supplied through-hole 2N7000s**. Allecin is identified as
supplier; the installed semiconductor manufacturer has not been established.
**Microchip Technology Inc. is the reference datasheet manufacturer only**,
not an asserted manufacturer of the fitted parts.

The [Microchip 2N7000 datasheet DS20005695A](https://ww1.microchip.com/downloads/en/devicedoc/2n7000-n-channel-enhancement-mode-vertical-dmos-fet-data-sheet-20005695a.pdf),
Table 3-1 (page 6), specifies **pin 1=Source, 2=Gate, 3=Drain**.
Package orientation views are on pages 1 and 9. These physical numbers are used
for the transistor symbols; the original 2N7002 numbering/footprint is not reused.
Physical lead orientation on the fitted devices has not been independently
verified against a fitted-part manufacturer datasheet.

## Component inventory

| Reference | Value / part | Function / connection |
| --- | --- | --- |
| J1 | Heater connector | Logical 5V / GND / DATA |
| U1 | Teyleten Robot ESP32-WROOM-32 | 38-pin; onboard regulator |
| Q1 / Q2 | 2N7000, through-hole TO-92 | Allecin supplied; 1=S 2=G 3=D |
| R1 | 1 kOhm | RX drain to 3.3 V |
| R2 | 100 Ohm | RX drain to GPIO16 |
| R3 | 1 kOhm | TX drain to heater DATA |
| R4 | 100 Ohm | GPIO17 to TX gate |
| R5 | 10 kOhm | Heater DATA to 5 V |
| R6 | 49 kOhm | TX gate to GND; later addition |
| R7 | 4.7 kOhm | GPIO18 DATA to 3.3 V |
| C1 | 10 uF — installed | Incoming 5 V to GND |
| C2 | 100 nF — installed | Incoming 5 V to GND |
| J2 / U2 | 3-wire cable / DS18B20 | Red 3.3V / Yellow DATA / Black GND |

The [machine-readable inventory](../hardware/component-inventory.csv) lists individual
components and pin-to-net assignments. Reference designators are documentation
identifiers, not a claim that the protoboard carries matching silkscreen.

## DS18B20 wiring

| Wire | Connection |
| --- | --- |
| Red | 3.3V / VDD |
| Yellow | DATA / DQ, GPIO18; centre cable conductor |
| Black | Common GND |

R7 is **4.7 kΩ between GPIO18 DATA and 3.3V**. The sensor is powered from
3.3V, not the incoming 5V supply.
Connector labels are logical signals. Physical connector pin numbers and mating
orientation have not been verified and must not be inferred from drawing order.

## Recorded voltage measurements

| Location / condition | Owner-recorded multimeter observation |
| --- | --- |
| Incoming heater supply | 5.04–5.08 V |
| Regulated board rail | 3.33 V |
| Heater DATA during communication | 2.3–4.8 V |

These are multimeter observations, **not digital logic thresholds**, waveform
captures or measured high/low logic levels. No new measurements were made for
this documentation revision.

## Construction

The operating unit was hand-built on **protoboard**. The five fabricated PCBs
were never used because of transistor-pad shorts; PCB development history will
be documented separately. This package does not provide a PCB layout or certify
the failed boards for use.

## Schematic references and validation

- [Editable KiCad schematic](../hardware/Diesel1-v1.1-as-built.kicad_sch)
- [SVG review drawing](../hardware/Diesel1-v1.1-as-built.svg)
- [PDF review drawing](../hardware/Diesel1-v1.1-as-built.pdf)
- [Common circuit definition](../hardware/circuit-definition.json)
- [Generator](../hardware/generate.py)
- [Logical connectivity and component-value results](../hardware/connectivity-check.json)
- [Verification notes](../hardware/VERIFICATION.md)

The KiCad schematic and SVG are generated from the same common circuit
definition. Chromium prints the PDF directly from that SVG; the PDF is not
redrawn separately. The custom checker reconstructs all 39 pin connections from
the serialized KiCad symbols, wires and net labels and checks the specified
component values, transistor G/S/D mapping, separate supply rails and the
confirmed 3.3V sensor supply. This is **not KiCad ERC**.

**Native KiCad validation and ERC have not been performed.** KiCad tooling was
unavailable. SVG/PDF are non-native visual-review artifacts. Before treating
these as native-validated release artifacts, open/save in KiCad, verify embedded
symbols and connectivity, run and review ERC, and generate native exports.
U1 shows used signals only, not all 38 header pins. Connector/header physical
numbering remains unverified. No footprints or manufacturing-ready PCB are
included. Component ratings and fitted transistor package orientation have not
been independently verified. No production hardware, firmware, configuration or
automation changes were made.
