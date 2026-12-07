# Diesel1 v1.1 as-built hardware

## As-Built Hardware Photographs

<p align="center">
  <img src="../images/diesel1-hardware.jpg" width="500">
  <br>
  <strong>Complete Assembly with ESP32 Installed</strong>
</p>

<p align="center">
  <img src="../images/diesel1-hardware-top.jpg" width="500">
  <br>
  <strong>Protoboard – Component Side</strong>
</p>

<p align="center">
  <img src="../images/diesel1-hardware-bottom.jpg" width="500">
  <br>
  <strong>Protoboard – Solder Side</strong>
</p>

**As-Built — Owner Confirmed Circuit; Sponsor Native ERC Passed 2026-12-04.**

## Development board and power

U1 is the Teyleten Robot ESP32-WROOM-32 **38-pin** development board.
Heater-connector 5V feeds its 5V input; the onboard regulator supplies 3.3V.
There is no external regulator. All grounds are common. Owner-confirmed C1
(10 µF) and C2 (100 nF) are installed across incoming 5V and GND.

## RX and TX circuitry and polarity

Q2 RX: 2N7000 gate to heater DATA, source to GND, R1 1 kOhm from 3.3V
to drain, R2 100 Ohm from drain to GPIO16. DATA high drives GPIO16 low;
DATA low lets the drain pull-up drive GPIO16 high.

Q1 TX: 2N7000 source to GND, R3 1 kOhm from drain to heater DATA,
R4 100 Ohm from GPIO17 to gate, R6 49 kOhm from gate to GND on Q1's
side of R4. R5 10 kOhm pulls DATA to incoming 5V.
GPIO17 high pulls DATA down through R3; GPIO17 low releases DATA.
Software “idle low” refers to GPIO17, not the heater DATA voltage.

Q1/Q2 are **Allecin-supplied** through-hole 2N7000s; the installed manufacturer
is not established. **Microchip is the reference datasheet manufacturer only.**
[DS20005695A](https://ww1.microchip.com/downloads/en/devicedoc/2n7000-n-channel-enhancement-mode-vertical-dmos-fet-data-sheet-20005695a.pdf), Table 3-1 page 6, assigns
1=Source, 2=Gate, 3=Drain; orientation views appear on pages 1 and 9.
The original 2N7002 numbering/footprint is not reused.

## Physical component inventory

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

The [CSV inventory](../hardware/component-inventory.csv) is byte-identical to the original
owner-confirmed inventory. **PWR_FLAG is not a physical component.** It declares
GND as externally supplied for schematic ERC only. No physical pin type changed.

## DS18B20 wiring

- Red: 3.3V / VDD.
- Yellow: DATA / DQ, GPIO18, centre cable conductor.
- Black: common GND.
- R7: 4.7 kOhm between GPIO18 DATA and 3.3V.

Connector labels and board signal identifiers are logical, not verified physical
header/connector numbering. Outer-conductor colors are owner confirmed; mating
orientation and actual connector pin numbering remain unverified.

## Measurements and construction

Recorded owner multimeter observations: heater supply **5.04–5.08 V**, regulated
rail **3.33 V**, DATA while communicating **2.3–4.8 V**. These are not logic
thresholds, waveform captures or new measurements from this revision.

The operational board is hand-built on protoboard. The five fabricated boards
were not used because of transistor-pad shorts; development history is separate.
This package is not a PCB layout or manufacturing certification.

## Portable schematic files

- [KiCad project](../hardware/Diesel1-v1.1-as-built.kicad_pro)
- [Editable schematic](../hardware/Diesel1-v1.1-as-built.kicad_sch)
- [Project-local symbols](../hardware/Diesel1.kicad_sym)
- [Project library table](../hardware/sym-lib-table)
- [SVG](../hardware/Diesel1-v1.1-as-built.svg) and [PDF](../hardware/Diesel1-v1.1-as-built.pdf)
- [Common definition](../hardware/circuit-definition.json) and [generator](../hardware/generate.py)
- [Static results](../hardware/connectivity-check.json) and [verification](../hardware/VERIFICATION.md)

## Opening the portable KiCad project

1. Extract the **entire package** into a writable directory. Do not open a file
   inside the ZIP viewer or copy only the schematic.
2. Keep `Diesel1-v1.1-as-built.kicad_pro`, `Diesel1-v1.1-as-built.kicad_sch`, `sym-lib-table` and
   `Diesel1.kicad_sym` together in the same directory.
3. In KiCad's Project Manager, open `Diesel1-v1.1-as-built.kicad_pro`; then open its schematic.
   This establishes the project root before symbol-library resolution.
4. The project-local library table maps `Diesel1` to
   `${KIPRJMOD}/Diesel1.kicad_sym`. `${KIPRJMOD}` is KiCad's project directory,
   not an environment variable you need to configure manually. No global symbol
   library additions or original staging paths are required.
5. Run native ERC with the standard **50-mil / 1.27 mm connection grid**.
   Sponsor already reported native Windows KiCad ERC on 2026-12-04:
   **0 errors and 0 warnings**, without exclusions or rule changes. Any future
   electrical edits require renewed validation; keep the report with release records.

The `.kicad_pro` file contains only minimal project metadata. It anchors the
project directory and leaves ERC rules/severities at KiCad defaults.
Schematic/library serialization retains the previously native-opened legacy
format rather than claiming an untested format migration. KiCad may offer to
upgrade the file format when you save; that prompt is separate from ERC.
Work on a copy of this accepted package, not the preserved baseline directories.


## Paper size and reduced-print legibility

The master SVG/PDF and KiCad sheet are **A2 landscape, 594 × 420 mm**.
The original layout was uniformly enlarged by 1.27, not independently snapped
or electrically rearranged. All original electrical coordinates were integral
millimetres; multiplying by 1.27 maps each exactly to a 50-mil grid index.

At whole-sheet fit:

| Paper, landscape | Best-case linear scale from A2 | Smallest SVG pin text | Typical note text |
| --- | --- | --- | --- |
| A2 | 100% | 5.76 pt | 7.56 pt |
| A4 | 50% | 2.88 pt | 3.78 pt |
| US Letter | 47.04% | 2.71 pt | 3.56 pt |

These are geometric estimates with zero margins; ordinary printer margins make
text smaller. A4/Letter full-sheet prints are **overview-only, not recommended
for wiring or pin verification**. Use PDF zoom, A2 printing, cropped section
printing or tiled/poster printing at 100% for connection review. This is a
calculated legibility assessment, not a visual or physical print inspection:
Chromium rendering timed out and no independent PDF viewer is available here.
No native KiCad export was produced. PM subsequently independently verified the
candidate PDF rendering. No new visual rendering inspection is claimed by OC
for these status-only regenerated exports. Pin numbers/nets require zoom at reduced
size. The PDF uses standard Helvetica fonts and SVG uses system sans-serif;
minor glyph-width differences may occur, but geometry and text are shared.


## Validation limits

The original owner-confirmed circuit was independently reviewed with no circuit
discrepancies reported. Sponsor native ERC on 2026-12-04 then identified one
undriven-GND error, 15 missing-library warnings and 50 off-grid warnings.
The corrected package addressed those classes without an electrical redesign.
**Sponsor successfully performed native Windows KiCad ERC on 2026-12-04:
0 errors, 0 warnings.** This is the sponsor result reported by PM, not an OC
native run. PM independently verified candidate archive/checksums, portable
library configuration and PDF rendering. OC performed offline static checks.
Static checking and the non-native PDF/SVG exports do not prove native ERC.
Fitted transistor orientation/manufacturer and component ratings still need
physical confirmation. No production changes or heater interactions were made.
