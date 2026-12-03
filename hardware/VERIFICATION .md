# Owner-confirmed as-built verification

**As-Built — Owner Confirmed Circuit; Pending Native KiCad Validation.**

The original draft is retained separately and was not overwritten.
Owner reports independent schematic review completed with no discrepancies against specified circuit.

The common definition is `circuit-definition.json`; `generate.py` loads it
directly and produces the schematic, SVG, PDF, CSV inventory and documentation.
To regenerate into a new directory: `python3 generate.py new-output-directory`.
Python 3 and Chromium are required; KiCad is not invoked.

Model SHA-256: `d127e55f53fea11a2676dd45201efb3de1eec12d38d76e35eb23190b2ed018b4`.
The reference Microchip datasheet SHA-256 is
`cb7944aa030ee7bc56ad918b644c9f75eadf4b58e841ed09420724f9917b23ea`.
Allecin is the owner-confirmed supplier, not an asserted manufacturer.

## Automated checks

- All 39 serialized schematic pin-to-net assignments: PASS.
- All 11 specified resistor/capacitor/transistor values: PASS.
- Q1/Q2 source=1, gate=2, drain=3: PASS against reference symbol mapping.
- Sensor red=3.3V, yellow=GPIO18 DATA, black=GND and R7 pull-up: PASS.
- Distinct incoming 5V, regulated 3.3V and GND nets: PASS.
- No short between differently named nets: PASS.

These are custom S-expression, geometry and net-label checks, NOT native KiCad
parser validation or ERC. No electrical testing was performed. The PDF is
printed from the same generated SVG. Visual export review is a separate manual
step and is not an ERC result.

## Remaining limitations

- P1  Native KiCad open/save, symbol validation and ERC remain required.
- P2  Physical connector numbering and mating orientation remain unverified.
- P3  Board symbol shows used signals only, not the full 38-pin header.
- P4  Allecin is supplier; installed transistor manufacturer not established.
- P5  Physical package orientation and component ratings not independently checked.
- P6  No footprints or PCB layout; SVG/PDF are non-native review exports.

See [hardware documentation](docs/hardware.md) for circuitry, inventory,
datasheet attribution and measurements. No production files were changed.
