# Diesel1 v1.1 — KiCad correction verification

**As-Built — Owner Confirmed Circuit; Sponsor Native ERC Passed 2026-12-04.**

## Original native findings — sponsor report, 2026-12-04

The sponsor successfully opened the original owner-confirmed `.kicad_sch` in
KiCad on Windows, received an older-format notice, and did not save or modify it.
PM reviewed the ERC report. The supplied findings were:

| Native finding | Original result |
| --- | --- |
| `power_pin_not_driven` | 1 error: U1 GND power-input pin |
| `lib_symbol_issues` | 15 warnings: missing `Diesel1Draft` library |
| `endpoint_off_grid` | 50 warnings |
| Total | 66 findings |

These are sponsor-provided baseline results, not a native run performed here.

## Implemented corrections

- One **PWR_FLAG** (`#FLG01`) declares the existing GND source. It is an annotation
  with a zero-length `power_out` pin, not a physical part, and is excluded from
  the physical inventory and BOM. No physical pin's name, number or type changed.
- All nine symbol definitions (eight original logical types plus PWR_FLAG) are
  generated into both the embedded symbols and `Diesel1.kicad_sym` using the
  same serializer. Definitions compare equal after the library-name prefix.
- Project-local `sym-lib-table` uses `${KIPRJMOD}/Diesel1.kicad_sym`.
  All instances now reference `Diesel1`, with a minimal metadata-only project.
- Whole-layout scale is exactly 1.27. Electrical positions, local pin endpoints,
  wire endpoints, junctions and label attachments are on the 1.27 mm grid.
  No independently rounded or snapped connection points were used.
- The sheet and PDF/SVG master are A2 landscape. Physical topology is unchanged.

## Offline verification

| Check | Result |
| --- | --- |
| Original retained package checksums | PASS before preparation; protected-file comparison repeated during packaging |
| Physical component inventory | IDENTICAL: 15 components; CSV byte-identical to original |
| Original versus corrected physical pin-to-net mapping | IDENTICAL: all 39 physical pins |
| Existing 11 resistor/capacitor/transistor values | PASS |
| Physical pin numbers, names and electrical types | IDENTICAL to original |
| MOSFET pin mapping | PASS: 1 Source, 2 Gate, 3 Drain |
| DS18B20 | PASS: red=3.3V, yellow=GPIO18 DATA, black=GND; R7=4.7 kOhm pull-up |
| Supply nets and short checks | PASS: 5V, 3.3V and GND remain separate |
| Connection grid | PASS: 202 inspected placements/attachments, zero off-grid points |
| Embedded/external symbol definitions | PASS: nine matching definitions; all instance references resolve structurally |
| Portable project-local path | PASS: relative project URI; checked at two unrelated simulated project roots |
| PWR_FLAG | PASS: GND only; not counted among 15 components/39 physical pins |
| SVG versus native schematic | PASS: all rendered physical/flag pin locations and net assignments match |
| Generator reproducibility | Repeated independently from included model/generator during package verification; see preparation completion report |

`connectivity-check.json` records the machine-readable static results.
No ERC rules were disabled, no violations excluded, no severity changed and no
fictitious physical component introduced.

## Sponsor native acceptance and PM verification — 2026-12-04

**Sponsor successfully performed native KiCad ERC on Windows: 0 errors,
0 warnings.** This result is sponsor-reported through PM, not an OC native run.
The report and exact KiCad version were not supplied to this package; no raw
native report is invented or bundled. PM independently verified candidate ZIP
integrity, archive SHA-256, all 13 manifest checksums, portable library
configuration and PDF rendering. These PM checks are reported, not OC's work.

OC performed the offline checks above and the accepted-package comparison:
only validation status, associated documentation and regenerated hashes changed
from the successfully tested candidate. The schematic electrical objects,
library configuration, symbol geometry and ERC settings remain unchanged.
The original owner-confirmed package and tested candidate ZIP remain baselines.
Neither `kicad-cli` nor `eeschema` is installed in the OC environment; no software
was installed and no native ERC was run by OC. Static PASS results alone do not
establish native ERC acceptance; native acceptance is attributed to the sponsor.
PDF/SVG are common-model review exports, not native KiCad renders.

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


## Preserved physical uncertainties

Allecin remains the transistor supplier, not an asserted semiconductor
manufacturer. Microchip DS20005695A remains the reference pinout datasheet.
Fitted manufacturer/orientation, component ratings, physical connector numbering
and mating orientation remain unverified. U1 shows only used board signals.
No footprint or PCB layout is included. Recorded multimeter observations are
not logic-threshold or oscilloscope measurements.

Original circuit source: retained owner-confirmed package, not the failed PCB.
Model SHA-256: `3c9a8e7b7897fec4fa1fe1ebcffa03dce0a1ac38ac013e85ce6cd74a0781b340`.
No production firmware, hardware, automations or dashboards were modified.
