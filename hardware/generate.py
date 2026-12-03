"""Regenerate owner-confirmed KiCad/SVG/PDF, inventory and notes from JSON.
Usage: python3 generate.py [new-output-directory]
Requires Python 3 standard library and Chromium (or CHROMIUM environment path).
No native KiCad parsing, rendering or ERC is performed.
"""
import csv
import hashlib
import html
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import uuid

WORK = Path(__file__).resolve().parent
STEM = "Diesel1-v1.1-as-built"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, "VEVOR-CY29-ESPHome/as-built/v1.1/draft1"))
model = json.loads((WORK/"circuit-definition.json").read_text())
DS = model["datasheet"]["url"]
LIB = model["libraries"]
components = model["components"]
wires = model["wires"]
labels = model["labels"]
junctions = model["junctions"]
notes = model["notes"]
MODEL_HASH = hashlib.sha256(json.dumps(model,sort_keys=True,ensure_ascii=False).encode()).hexdigest()

def uid(name):
    return str(uuid.uuid5(uuid.UUID(ROOT_UUID), name))

def text(s,x,y,size=2.4,bold=False):
    return dict(kind="text",text=s,x=x,y=y,size=size,bold=bold)

def qs(s):
    return json.dumps(str(s), ensure_ascii=False)


def effects(size=1.27, left=False, bold=False, hidden=False):
    return f'(effects (font (size {size} {size}){" bold" if bold else ""}){" (justify left)" if left else ""}{" hide" if hidden else ""})'


def shape_kicad(g):
    stroke = '(stroke (width 0.25) (type default))'
    if g["kind"] == "line":
        a, b = g["a"], g["b"]
        return f'(polyline (pts (xy {a[0]} {-a[1]}) (xy {b[0]} {-b[1]})) {stroke} (fill (type none)))'
    if g["kind"] == "rect":
        a, b = g["a"], g["b"]
        return f'(rectangle (start {a[0]} {-a[1]}) (end {b[0]} {-b[1]}) {stroke} (fill (type none)))'
    if g["kind"] == "circle":
        return f'(circle (center {g["x"]} {-g["y"]}) (radius {g["r"]}) {stroke} (fill (type none)))'
    return f'(text {qs(g["text"])} (at {g["x"]} {-g["y"]} 0) {effects(g["size"], True, g["bold"])})'


def schematic():
    result = [
        f'(kicad_sch (version 20230121) (generator "diesel1_asbuilt_generator")',
        f'(uuid {ROOT_UUID}) (paper "A3")',
        f'(title_block (title {qs(model["title"])}) (date "2026-12-03") (rev "v1.1 Owner Confirmed")',
        f'(comment 1 {qs(model["status"])}) (comment 2 "Native KiCad validation and ERC NOT performed"))',
        '(lib_symbols',
    ]
    for name, lib in LIB.items():
        result += [f'(symbol "Diesel1Draft:{name}" (pin_names (offset 0.8)) (in_bom yes) (on_board no)',
                   f'(property "Reference" "X" (at 0 0 0) {effects(hidden=True)})',
                   f'(property "Value" {qs(name)} (at 0 0 0) {effects(hidden=True)})',
                   f'(symbol "{name}_0_1"']
        result.extend(shape_kicad(g) for g in lib["graphics"])
        result += [')', f'(symbol "{name}_1_1"']
        for p in lib["pins"]:
            result.append(
                f'(pin {p["type"]} line (at {p["x"]} {-p["y"]} {p["angle"]}) (length {p["length"]}) '
                f'(name {qs(p["name"])} {effects(1.1)}) (number {qs(p["number"])} {effects(1.0)}))')
        result += ['))']
    result += [')']
    for i, (a, b) in enumerate(wires):
        result.append(f'(wire (pts (xy {a[0]} {a[1]}) (xy {b[0]} {b[1]})) (stroke (width 0) (type default)) (uuid {uid("wire"+str(i))}))')
    for i, p in enumerate(junctions):
        result.append(f'(junction (at {p[0]} {p[1]}) (diameter 0) (color 0 0 0 0) (uuid {uid("junction"+str(i))}))')
    for i, l in enumerate(labels):
        x, y = l["at"]
        result.append(f'(label {qs(l["net"])} (at {x} {y} 0) {effects(1.1,True)} (uuid {uid("label"+str(i))}))')
    for i, g in enumerate(notes):
        result.append(f'(text {qs(g["text"])} (at {g["x"]} {g["y"]} 0) {effects(g["size"],True,g["bold"])} (uuid {uid("note"+str(i))}))')
    for c in components:
        u = uid(c["ref"])
        fx, fy = c["field"]
        result.append(f'(symbol (lib_id "Diesel1Draft:{c["lib"]}") (at {c["x"]} {c["y"]} 0) (unit 1) '
                      f'(in_bom yes) (on_board no) (dnp no) (uuid {u})')
        result += [
            f'(property "Reference" {qs(c["ref"])} (at {fx} {fy} 0) {effects(1.5,True)})',
            f'(property "Value" {qs(c["value"])} (at {fx} {fy+3} 0) {effects(1.3,True)})',
            f'(property "Footprint" "" (at {fx} {fy} 0) {effects(hidden=True)})',
            f'(property "Datasheet" {qs(DS if c["ref"] in ("Q1","Q2") else "")} (at {fx} {fy} 0) {effects(hidden=True)})',
            f'(property "Verification" {qs(c["status"])} (at {fx} {fy} 0) {effects(hidden=True)})',
        ]
        for p in LIB[c["lib"]]["pins"]:
            result.append(f'(pin {qs(p["number"])} (uuid {uid(c["ref"]+"pin"+p["number"])}))')
        result.append(f'(instances (project {qs(STEM)} (path "/{ROOT_UUID}" (reference {qs(c["ref"])}) (unit 1))))')
        result.append(')')
    return "\n".join(result + [')', ''])


def svg_shape(g, ox=0, oy=0):
    kind = g["kind"]
    if kind in ("line", "rect"):
        a, b = g["a"], g["b"]
        if kind == "line":
            return f'<line x1="{a[0]+ox}" y1="{a[1]+oy}" x2="{b[0]+ox}" y2="{b[1]+oy}"/>'
        return f'<rect x="{min(a[0],b[0])+ox}" y="{min(a[1],b[1])+oy}" width="{abs(a[0]-b[0])}" height="{abs(a[1]-b[1])}"/>'
    if kind == "circle":
        return f'<circle cx="{g["x"]+ox}" cy="{g["y"]+oy}" r="{g["r"]}"/>'
    color = "#a33b00" if ("PENDING" in g["text"] or "DRAFT" in g["text"] or g["text"].startswith("P")) else "#172333"
    return (f'<text x="{g["x"]+ox}" y="{g["y"]+oy}" font-size="{g["size"]}" '
            f'font-weight="{700 if g["bold"] else 400}" fill="{color}" stroke="none">{html.escape(g["text"])}</text>')


def pin_end(p):
    a = math.radians(p["angle"])
    return p["x"] + p["length"] * math.cos(a), p["y"] - p["length"] * math.sin(a)


def svg():
    result = ['<svg xmlns="http://www.w3.org/2000/svg" width="420mm" height="297mm" viewBox="0 0 420 297">',
              f'<metadata>{html.escape(json.dumps({"model_sha256":MODEL_HASH,"native_kicad_validated":False,"erc_performed":False}))}</metadata>',
              '<rect width="420" height="297" fill="white"/>',
              '<g font-family="Arial, DejaVu Sans, sans-serif" fill="none" stroke="#243449" stroke-width="0.25">',
              '<rect x="5" y="5" width="410" height="287"/>']
    for a, b in wires:
        result.append(f'<line stroke="#087443" x1="{a[0]}" y1="{a[1]}" x2="{b[0]}" y2="{b[1]}"/>')
    for c in components:
        result.append(f'<g data-ref="{c["ref"]}">')
        result.extend(svg_shape(g, c["x"], c["y"]) for g in LIB[c["lib"]]["graphics"])
        for p in LIB[c["lib"]]["pins"]:
            x, y = c["x"] + p["x"], c["y"] + p["y"]
            ex, ey = pin_end(p)
            ex, ey = ex + c["x"], ey + c["y"]
            result.append(f'<line data-pin="{p["number"]}" data-net="{c["pins"][p["number"]]}" x1="{x}" y1="{y}" x2="{ex}" y2="{ey}"/>')
            result.append(f'<circle cx="{x}" cy="{y}" r="0.4" stroke="#087443"/>')
            if p["name"]:
                # Explicit logical names; transistor labels carry manufacturer pin numbers.
                name = (f'{p["name"]} ({p["number"]})' if c["ref"] in ("Q1", "Q2") else p["name"])
                result.append(svg_shape(text(name, (x+ex)/2+0.8, (y+ey)/2-0.8, 1.6)))
        fx, fy = c["field"]
        result.extend([svg_shape(text(c["ref"], fx, fy, 2.4, True)),
                       svg_shape(text(c["value"], fx, fy+3, 2.1))])
        result.append('</g>')
    for x, y in junctions:
        result.append(f'<circle cx="{x}" cy="{y}" r="0.7" fill="#087443" stroke="none"/>')
    for l in labels:
        x, y = l["at"]
        result.append(svg_shape(text(l["net"], x+0.7, y-1.2, 1.8)))
    result.extend(svg_shape(g) for g in notes)
    result.append('</g></svg>')
    return "\n".join(result)


def parse_sexpr(s):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', s)
    stack = []
    root = []
    current = root
    for t in tokens:
        if t == '(':
            child = []
            current.append(child)
            stack.append(current)
            current = child
        elif t == ')':
            assert stack, "Unbalanced closing parenthesis"
            current = stack.pop()
        else:
            current.append(json.loads(t) if t.startswith('"') else t)
    assert not stack and len(root) == 1, "Unbalanced schematic"
    return root[0]


def child(node, key):
    return next(x for x in node if isinstance(x, list) and x[0] == key)


def children(node, key):
    return [x for x in node if isinstance(x, list) and x[0] == key]


def point_on(p, a, b):
    return (abs((p[0]-a[0])*(b[1]-a[1])-(p[1]-a[1])*(b[0]-a[0])) < 1e-5
            and min(a[0],b[0])-1e-5 <= p[0] <= max(a[0],b[0])+1e-5
            and min(a[1],b[1])-1e-5 <= p[1] <= max(a[1],b[1])+1e-5)


def validate_serialized(sch):
    # Reconstruct connectivity from the emitted KiCad text, not the input net dict.
    doc = parse_sexpr(sch)
    assert doc[0] == "kicad_sch"
    libs = {x[1]: x for x in children(child(doc,"lib_symbols"),"symbol")}
    endpoints = {}
    pin_types = {}
    for c in children(doc,"symbol"):
        props={x[1]:x[2] for x in children(c,"property")}
        ref=props["Reference"]
        at=child(c,"at");ox,oy=float(at[1]),float(at[2])
        lib=libs[child(c,"lib_id")[1]]
        ps=[]
        for unit in children(lib,"symbol"):ps.extend(children(unit,"pin"))
        for p in ps:
            a=child(p,"at");num=child(p,"number")[1]
            endpoints[(ref,num)]=(round(ox+float(a[1]),5),round(oy-float(a[2]),5))
            pin_types[(ref,num)]=child(p,"name")[1]
    segs=[]
    for w in children(doc,"wire"):
        ps=children(child(w,"pts"),"xy")
        segs.append([tuple(map(float,p[1:3])) for p in ps])
    labs=[(x[1],tuple(map(float,child(x,"at")[1:3]))) for x in children(doc,"label")]
    points=set(endpoints.values())|{p for _,p in labs}|{p for seg in segs for p in seg}
    parent={p:p for p in points}
    def root(p):
        while parent[p]!=p:
            parent[p]=parent[parent[p]];p=parent[p]
        return p
    def union(a,b):parent[root(a)]=root(b)
    for a,b in segs:
        for p in points:
            if point_on(p,a,b):union(a,p)
    named={}
    for name,p in labs:
        if name in named:union(p,named[name])
        else:named[name]=p
    by_root={}
    for name,p in labs:by_root.setdefault(root(p),set()).add(name)
    assert all(len(v)==1 for v in by_root.values()),"Short between named nets"
    expected={}
    for c in components:
        for num,net in c["pins"].items():expected[(c["ref"],num)]=net
    actual={key:next(iter(by_root.get(root(pos),set())),None) for key,pos in endpoints.items()}
    assert actual==expected, f"Serialized connectivity mismatch: {[(k,expected.get(k),v) for k,v in actual.items() if expected.get(k)!=v]}"
    # Independently enumerated owner-supplied circuit contract.
    contract={
        "Q2":{"1":"GND","2":"HEATER_DATA","3":"RX_DRAIN"},
        "Q1":{"1":"GND","2":"TX_GATE","3":"TX_DRAIN"},
        "R1":{"1":"V3V3","2":"RX_DRAIN"},"R2":{"1":"RX_DRAIN","2":"GPIO16_RX"},
        "R3":{"1":"HEATER_DATA","2":"TX_DRAIN"},"R4":{"1":"GPIO17_TX","2":"TX_GATE"},
        "R5":{"1":"HEATER_5V","2":"HEATER_DATA"},"R6":{"1":"TX_GATE","2":"GND"},
        "R7":{"1":"V3V3","2":"ONEWIRE_DATA"},
        "C1":{"1":"HEATER_5V","2":"GND"},"C2":{"1":"HEATER_5V","2":"GND"},
    }
    for ref,pins in contract.items():
        for num,net in pins.items():assert actual[(ref,num)]==net
    for ref in ("Q1","Q2"):
        assert [pin_types[(ref,n)] for n in ("1","2","3")]==["S","G","D"]
    assert actual[("U1","GPIO18")]==actual[("U2","DQ")]==actual[("J2","DATA")]=="ONEWIRE_DATA"
    assert actual[("J2","VDD")]==actual[("U2","VDD")]=="V3V3"
    assert actual[("U1","5V")]=="HEATER_5V" and actual[("U1","3V3")]=="V3V3"
    assert len({root(named[n]) for n in ("V3V3","HEATER_5V","GND")}) == 3
    assert actual[("J2","GND")]==actual[("U2","GND")]=="GND"
    assert actual[("J1","5V")]=="HEATER_5V" and actual[("J1","GND")]=="GND"
    assert actual[("J1","DATA")]=="HEATER_DATA"
    assert actual[("U1","GPIO16")]=="GPIO16_RX" and actual[("U1","GPIO17")]=="GPIO17_TX"
    assert actual[("U1","GND")]=="GND"
    expected_values={"R1":"1 kOhm","R2":"100 Ohm","R3":"1 kOhm","R4":"100 Ohm",
                     "R5":"10 kOhm","R6":"49 kOhm","R7":"4.7 kOhm",
                     "C1":"10 uF","C2":"100 nF","Q1":"2N7000 / TO-92","Q2":"2N7000 / TO-92"}
    serialized_values={}
    for c in children(doc,"symbol"):
        props={p[1]:p[2] for p in children(c,"property")}
        serialized_values[props["Reference"]]=props["Value"]
    for ref,value in expected_values.items():
        assert serialized_values[ref]==value,(ref,serialized_values[ref],value)
    assert model["sensor_wiring"]=={"red":"V3V3","yellow":"ONEWIRE_DATA","black":"GND",
                                    "data_gpio":"GPIO18","data_centre_conductor":True}
    return {"status":"PASS","component_count":len(components),"pin_connection_count":len(actual),
            "serialized_kicad_connectivity_checked":True,"gate_source_drain_mapping_checked":True,
            "sensor_vdd_connected_to_3v3":True,"supply_rails_separate":True,"component_values_checked":expected_values,"sensor_wire_colors_checked":True,"named_net_short_check":"PASS",
            "native_kicad_validation":False,"erc_performed":False,
            "limitation":"Independent S-expression/geometry/net-label checker, NOT KiCad parser or ERC.",
            "connections":[{"reference":r,"pin":n,"net":v} for (r,n),v in sorted(actual.items())]}

def hardware_document():
    inventory_rows = "\n".join("| "+" | ".join(row)+" |" for row in model["inventory"])
    v = model["measurements"]
    return f"""# Diesel1 v1.1 as-built hardware

**{model["status"]}**

This documents the owner-confirmed operating protoboard circuit. The owner
reports an independent schematic review found no discrepancies against the
specified circuit. This is not native KiCad validation or electrical testing.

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

The [Microchip 2N7000 datasheet DS20005695A]({DS}),
Table 3-1 (page 6), specifies **pin 1=Source, 2=Gate, 3=Drain**.
Package orientation views are on pages 1 and 9. These physical numbers are used
for the transistor symbols; the original 2N7002 numbering/footprint is not reused.
Physical lead orientation on the fitted devices has not been independently
verified against a fitted-part manufacturer datasheet.

## Component inventory

| Reference | Value / part | Function / connection |
| --- | --- | --- |
{inventory_rows}

The [machine-readable inventory](../component-inventory.csv) lists individual
components and pin-to-net assignments. Reference designators are documentation
identifiers, not a claim that the protoboard carries matching silkscreen.

## DS18B20 wiring

| Wire | Connection |
| --- | --- |
| Red | 3.3V / VDD |
| Yellow | DATA / DQ, GPIO18; centre cable conductor |
| Black | Common GND |

R7 is **4.7 kΩ between GPIO18 DATA and 3.3V**. The sensor is powered from
3.3V; its VDD is not left unresolved and is not connected to incoming 5V.
Connector labels are logical signals. Physical connector pin numbers and mating
orientation have not been verified and must not be inferred from drawing order.

## Recorded voltage measurements

| Location / condition | Owner-recorded multimeter observation |
| --- | --- |
| Incoming heater supply | {v["heater_supply_v"]} V |
| Regulated board rail | {v["regulated_rail_v"]} V |
| Heater DATA during communication | {v["data_communicating_v"]} V |

These are multimeter observations, **not digital logic thresholds**, waveform
captures or measured high/low logic levels. No new measurements were made for
this documentation revision.

## Construction

The operating unit was hand-built on **protoboard**. The five fabricated PCBs
were never used because of transistor-pad shorts; PCB development history will
be documented separately. This package does not provide a PCB layout or certify
the failed boards for use.

## Schematic references and validation

- [Editable KiCad schematic](../{STEM}.kicad_sch)
- [SVG review drawing](../{STEM}.svg)
- [PDF review drawing](../{STEM}.pdf)
- [Common circuit definition](../circuit-definition.json)
- [Generator](../generate.py)
- [Logical connectivity and component-value results](../connectivity-check.json)
- [Verification notes](../VERIFICATION.md)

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
"""

def render_pdf(out):
    chromium = os.environ.get("CHROMIUM") or shutil.which("chromium") or shutil.which("chromium-browser")
    if not chromium:
        raise RuntimeError("Chromium is required for the matching PDF export")
    # Prefer the explicitly supplied cache directory on the HA host; portable
    # runs may use the platform's normal temporary-directory selection.
    cache = os.environ.get("DIESEL1_RENDER_CACHE")
    with tempfile.TemporaryDirectory(prefix="diesel1-render-",dir=cache) as td:
        t = Path(td)
        wrapper = t/"review.html"
        wrapper.write_text('<!doctype html><html><head><meta charset="utf-8">'
            '<title>Diesel1 v1.1 owner-confirmed as-built</title><style>'
            '@page{size:420mm 297mm;margin:0}html,body{margin:0;padding:0;background:white}'
            'svg{display:block}@media screen{svg{width:100vw;height:auto}}'
            '@media print{html,body,svg{width:420mm;height:297mm}}</style></head><body>'
            +(out/(STEM+".svg")).read_text()+'</body></html>')
        cmd=[chromium,"--headless","--no-sandbox","--disable-gpu","--disable-dev-shm-usage",
             "--disable-background-networking","--no-first-run","--no-default-browser-check",
             "--user-data-dir="+str(t/"profile"),"--no-pdf-header-footer",
             "--print-to-pdf="+str(out/(STEM+".pdf")),
             "--screenshot="+str(t/"review.png"),"--window-size=1680,1188",wrapper.as_uri()]
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        if r.returncode:
            raise RuntimeError(r.stderr[-1500:])
        assert (out/(STEM+".pdf")).read_bytes().startswith(b"%PDF")
        if os.environ.get("DIESEL1_REVIEW_PNG"):
            shutil.copyfile(t/"review.png",os.environ["DIESEL1_REVIEW_PNG"])

def main():
    out=Path(sys.argv[1]).resolve() if len(sys.argv)>1 else WORK/"regenerated-owner-confirmed"
    assert not out.exists(),"Refusing to overwrite an existing output directory"
    sch=schematic()
    check=validate_serialized(sch)
    check["model_sha256"]=MODEL_HASH
    out.mkdir(parents=True)
    (out/"circuit-definition.json").write_text(json.dumps(model,indent=2,ensure_ascii=False)+"\n")
    (out/"generate.py").write_text(Path(__file__).read_text())
    (out/(STEM+".kicad_sch")).write_text(sch)
    (out/(STEM+".svg")).write_text(svg())
    (out/"connectivity-check.json").write_text(json.dumps(check,indent=2)+"\n")
    with (out/"component-inventory.csv").open("w",newline="") as f:
        w=csv.writer(f)
        w.writerow(["Reference","Value","Logical connections","Supplier","Manufacturer","Verification status"])
        for c in components:
            w.writerow([c["ref"],c["value"],"; ".join(f"{p}={n}" for p,n in c["pins"].items()),
                        c.get("supplier",""),c.get("manufacturer",""),c["status"]])
    (out/"docs").mkdir()
    (out/"docs"/"hardware.md").write_text(hardware_document())
    report=f"""# Owner-confirmed as-built verification

**{model["status"]}**

The original draft is retained separately and was not overwritten.
{model["review"]}

The common definition is `circuit-definition.json`; `generate.py` loads it
directly and produces the schematic, SVG, PDF, CSV inventory and documentation.
To regenerate into a new directory: `python3 generate.py new-output-directory`.
Python 3 and Chromium are required; KiCad is not invoked.

Model SHA-256: `{MODEL_HASH}`.
The reference Microchip datasheet SHA-256 is
`{model["datasheet"]["download_sha256"]}`.
Allecin is the owner-confirmed supplier, not an asserted manufacturer.

## Automated checks

- All {check["pin_connection_count"]} serialized schematic pin-to-net assignments: PASS.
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

{chr(10).join("- "+p for p in model["pending"])}

See [hardware documentation](docs/hardware.md) for circuitry, inventory,
datasheet attribution and measurements. No production files were changed.
"""
    (out/"VERIFICATION.md").write_text(report)
    render_pdf(out)
    files={str(p.relative_to(out)):hashlib.sha256(p.read_bytes()).hexdigest()
           for p in sorted(out.rglob("*")) if p.is_file()}
    (out/"SHA256.json").write_text(json.dumps(files,indent=2)+"\n")
    print(json.dumps({k:v for k,v in check.items() if k!="connections"},indent=2))
    print("Deliverables:",out)

if __name__=="__main__":
    main()
