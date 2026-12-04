# Diesel1 portable KiCad-corrected hardware package

**As-Built — Owner Confirmed Circuit; Sponsor Native ERC Passed 2026-12-04.**

This is the accepted status revision of the successfully tested corrected package,
based on the preserved owner-confirmed
as-built package. Physical inventory/connectivity is unchanged: 15 components,
39 physical pin connections and 11 checked values. The only additional symbol
is a nonphysical GND PWR_FLAG.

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


## Generation and package contents

`circuit-definition.json` is the common electrical/geometry source.
`generate.py` uses only that adjacent file and the Python 3 standard library
to create a new output directory:

```text
python3 generate.py new-output-directory
```

Generation refuses to overwrite an existing directory. It does not require the
original staging path, read a global KiCad table, install software, run firmware
tools or invoke native KiCad/ERC. The vector PDF is rendered from the same
generated SVG scene using a standard-library-only exporter. Standard PDF
Helvetica/Helvetica-Bold fonts are referenced, not bundled. No browser is needed.
All package filenames are retained from the previous revision where practical.

The project file is intentionally metadata-only; it does not change ERC
severities or add exclusions. `SHA256.json` covers all other package files and
excludes itself. The full exported package and library table must stay together.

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


See [hardware documentation](docs/hardware.md),
[verification](VERIFICATION.md) and [static check results](connectivity-check.json).
**Sponsor native Windows KiCad ERC passed on 2026-12-04: 0 errors, 0 warnings.**
PM independently verified the tested candidate ZIP integrity, SHA-256, all 13
manifest checksums, portable library configuration and PDF rendering.
OC performed static checking and regenerated only validation-status annotations,
associated documentation and checksums. Electrical content, symbol geometry,
libraries and ERC settings are unchanged from that candidate.
Sponsor validation is recorded from PM's report; no OC native ERC run is claimed.
Original physical uncertainties and non-native export/print limitations remain.
