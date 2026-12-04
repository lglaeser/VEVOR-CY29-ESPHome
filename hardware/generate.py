"""Portable corrected Diesel1 schematic package generator.

Usage: python3 generate.py NEW_OUTPUT_DIRECTORY
Requires Python 3 standard library only. Does not invoke KiCad or ERC.
All electrical content, geometry, library definitions and baseline contracts
are loaded from the adjacent circuit-definition.json. No source-stage paths.
"""
from pathlib import Path
from decimal import Decimal
import copy
import csv
import hashlib
import html
import io
import json
import math
import re
import sys
import uuid
import xml.etree.ElementTree as ET

WORK = Path(__file__).resolve().parent
STEM = "Diesel1-v1.1-as-built"
LIBNAME = "Diesel1"
ROOT_UUID = "79b12fc5-0d94-5fa4-aa2a-3a75af083e4c"
SCALE = Decimal("1.27")
GRID_NM = 1270000


def sha(value):
    return hashlib.sha256(value).hexdigest()


def canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False).encode()


def uid(name):
    return str(uuid.uuid5(uuid.UUID(ROOT_UUID), name))


def num(value):
    # Serialization precision only: eliminate binary-float rendering noise.
    # Electrical transform values are exact integral multiples of 1.27 mm.
    value = Decimal(str(value)).quantize(Decimal("0.000001"))
    return format(value, "f").rstrip("0").rstrip(".") if value % 1 else str(int(value))


def scaled(value):
    return num(Decimal(str(value)) * SCALE)


def qs(value):
    return json.dumps(str(value), ensure_ascii=False)


def text(value, x, y, size, bold=False):
    return dict(kind="text", text=value, x=x, y=y, size=size, bold=bold)


def effects(size=1.27, left=False, bold=False, hidden=False):
    return (f'(effects (font (size {num(size)} {num(size)}){" bold" if bold else ""})'
            f'{" (justify left)" if left else ""}{" hide" if hidden else ""})')


def shape_kicad(shape):
    stroke = '(stroke (width 0.3175) (type default))'
    kind = shape["kind"]
    if kind in ("line", "rect"):
        a, b = shape["a"], shape["b"]
        if kind == "line":
            return (f'(polyline (pts (xy {num(a[0])} {num(-a[1])}) '
                    f'(xy {num(b[0])} {num(-b[1])})) {stroke} (fill (type none)))')
        return (f'(rectangle (start {num(a[0])} {num(-a[1])}) '
                f'(end {num(b[0])} {num(-b[1])}) {stroke} (fill (type none)))')
    if kind == "circle":
        return (f'(circle (center {num(shape["x"])} {num(-shape["y"])}) '
                f'(radius {num(shape["r"])}) {stroke} (fill (type none)))')
    return (f'(text {qs(shape["text"])} (at {num(shape["x"])} {num(-shape["y"])} 0) '
            f'{effects(shape["size"], True, shape["bold"])})')


def library_symbol(name, library, embedded=False):
    ident = LIBNAME + ":" + name if embedded else name
    is_power = library.get("power", False)
    in_bom = "no" if is_power else "yes"
    reference = "#FLG" if is_power else "X"
    # The exact same body is emitted in both library representations.
    result = [
        f'(symbol {qs(ident)}{" (power)" if is_power else ""} '
        f'(pin_names (offset {scaled(0.8)})) (in_bom {in_bom}) (on_board no)',
        f'(property "Reference" {qs(reference)} (at 0 0 0) {effects(hidden=True)})',
        f'(property "Value" {qs(name)} (at 0 0 0) {effects(hidden=True)})',
        f'(symbol "{name}_0_1"',
    ]
    result.extend(shape_kicad(g) for g in library["graphics"])
    result += [")", f'(symbol "{name}_1_1"']
    for pin in library["pins"]:
        result.append(
            f'(pin {pin["type"]} line '
            f'(at {num(pin["x"])} {num(-pin["y"])} {pin["angle"]}) '
            f'(length {num(pin["length"])}){" hide" if pin.get("hide") else ""} '
            f'(name {qs(pin["name"])} {effects(float(SCALE)*1.1)}) '
            f'(number {qs(pin["number"])} {effects(float(SCALE))}))'
        )
    return "\n".join(result + ["))"])


def native_library(model):
    return "\n".join([
        '(kicad_symbol_lib (version 20220914) (generator "diesel1_asbuilt_generator")',
        *[library_symbol(n, lib) for n, lib in model["libraries"].items()], ")", "",
    ])


def schematic(model):
    result = [
        '(kicad_sch (version 20230121) (generator "diesel1_asbuilt_generator")',
        f'(uuid {ROOT_UUID}) (paper "A2")',
        f'(title_block (title {qs(model["title"])}) (date {qs(model["date"])}) '
        f'(rev {qs(model["revision"])}) (comment 1 {qs(model["status"])}) '
        '(comment 2 "Sponsor Windows KiCad ERC: 0 errors, 0 warnings; 2026-12-04"))',
        "(lib_symbols",
        *[library_symbol(n, lib, embedded=True) for n, lib in model["libraries"].items()],
        ")",
    ]
    for i, (a, b) in enumerate(model["wires"]):
        result.append(
            f'(wire (pts (xy {num(a[0])} {num(a[1])}) (xy {num(b[0])} {num(b[1])})) '
            f'(stroke (width 0) (type default)) (uuid {uid("wire"+str(i))}))'
        )
    for i, p in enumerate(model["junctions"]):
        result.append(
            f'(junction (at {num(p[0])} {num(p[1])}) (diameter 0) (color 0 0 0 0) '
            f'(uuid {uid("junction"+str(i))}))'
        )
    for i, label in enumerate(model["labels"]):
        x, y = label["at"]
        result.append(
            f'(label {qs(label["net"])} (at {num(x)} {num(y)} 0) '
            f'{effects(2.286, True)} (uuid {uid("label"+str(i))}))'
        )
    for i, note in enumerate(model["notes"]):
        result.append(
            f'(text {qs(note["text"])} (at {num(note["x"])} {num(note["y"])} 0) '
            f'{effects(note["size"], True, note["bold"])} (uuid {uid("note"+str(i))}))'
        )
    for comp in model["components"] + model["annotations"]:
        annotation = comp.get("physical") is False
        fx, fy = comp["field"]
        result.append(
            f'(symbol (lib_id "{LIBNAME}:{comp["lib"]}") '
            f'(at {num(comp["x"])} {num(comp["y"])} 0) (unit 1) '
            f'(in_bom {"no" if annotation else "yes"}) (on_board no) (dnp no) '
            f'(uuid {uid(comp["ref"])})'
        )
        # Reference hidden only for the nonphysical power declaration.
        result += [
            f'(property "Reference" {qs(comp["ref"])} (at {num(fx)} {num(fy)} 0) '
            f'{effects(3.048, True, hidden=annotation)})',
            f'(property "Value" {qs(comp["value"])} '
            f'(at {num(fx)} {num(Decimal(str(fy))+Decimal("3.81"))} 0) {effects(2.667, True)})',
            f'(property "Footprint" "" (at {num(fx)} {num(fy)} 0) {effects(hidden=True)})',
            f'(property "Datasheet" {qs(model["datasheet"]["url"] if comp["ref"] in ("Q1","Q2") else "")} '
            f'(at {num(fx)} {num(fy)} 0) {effects(hidden=True)})',
            f'(property "Verification" {qs(comp["status"])} (at {num(fx)} {num(fy)} 0) {effects(hidden=True)})',
        ]
        for pin in model["libraries"][comp["lib"]]["pins"]:
            result.append(f'(pin {qs(pin["number"])} (uuid {uid(comp["ref"]+"pin"+pin["number"])}))')
        result.append(
            f'(instances (project {qs(STEM)} (path "/{ROOT_UUID}" '
            f'(reference {qs(comp["ref"])}) (unit 1))))'
        )
        result.append(")")
    return "\n".join(result + [")", ""])


def svg_shape(shape, ox=0, oy=0):
    kind = shape["kind"]
    if kind in ("line", "rect"):
        a, b = shape["a"], shape["b"]
        if kind == "line":
            return (f'<line x1="{num(a[0]+ox)}" y1="{num(a[1]+oy)}" '
                    f'x2="{num(b[0]+ox)}" y2="{num(b[1]+oy)}"/>')
        return (f'<rect x="{num(min(a[0],b[0])+ox)}" y="{num(min(a[1],b[1])+oy)}" '
                f'width="{num(abs(a[0]-b[0]))}" height="{num(abs(a[1]-b[1]))}"/>')
    if kind == "circle":
        return f'<circle cx="{num(shape["x"]+ox)}" cy="{num(shape["y"]+oy)}" r="{num(shape["r"])}"/>'
    color = "#a33b00" if ("Pending" in shape["text"] or "Sponsor Native ERC Passed" in shape["text"] or shape["text"].startswith("P")) else "#172333"
    return (f'<text x="{num(shape["x"]+ox)}" y="{num(shape["y"]+oy)}" '
            f'font-size="{num(shape["size"])}" font-weight="{700 if shape["bold"] else 400}" '
            f'fill="{color}" stroke="none">{html.escape(shape["text"])}</text>')


def svg(model):
    result = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="594mm" height="420mm" viewBox="0 0 594 420">',
        f'<metadata>{html.escape(json.dumps({"model_sha256":sha(canonical(model)),"native_erc_passed":model["native_validation"]["passed"],"native_validation":model["native_validation"],"grid_mm":1.27}))}</metadata>',
        '<rect width="594" height="420" fill="white"/>',
        '<g font-family="Arial, DejaVu Sans, sans-serif" fill="none" stroke="#243449" stroke-width="0.3175">',
        '<rect x="6.35" y="6.35" width="520.7" height="364.49"/>',
    ]
    for a, b in model["wires"]:
        result.append(f'<line stroke="#087443" x1="{num(a[0])}" y1="{num(a[1])}" x2="{num(b[0])}" y2="{num(b[1])}"/>')
    for comp in model["components"] + model["annotations"]:
        result.append(f'<g data-ref="{comp["ref"]}" data-physical="{str(comp.get("physical") is not False).lower()}">')
        result.extend(svg_shape(g, comp["x"], comp["y"]) for g in model["libraries"][comp["lib"]]["graphics"])
        for pin in model["libraries"][comp["lib"]]["pins"]:
            x, y = comp["x"] + pin["x"], comp["y"] + pin["y"]
            angle = math.radians(pin["angle"])
            ex = x + pin["length"] * math.cos(angle)
            ey = y - pin["length"] * math.sin(angle)
            result.append(
                f'<line data-pin="{pin["number"]}" data-net="{comp["pins"][pin["number"]]}" '
                f'x1="{num(x)}" y1="{num(y)}" x2="{num(round(ex,6))}" y2="{num(round(ey,6))}"/>'
            )
            result.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="0.508" stroke="#087443"/>')
            if pin["name"] and not pin.get("hide"):
                name = f'{pin["name"]} ({pin["number"]})' if comp["ref"] in ("Q1","Q2") else pin["name"]
                result.append(svg_shape(text(name, (x+ex)/2+1.016, (y+ey)/2-1.016, 2.032)))
        fx, fy = comp["field"]
        if comp.get("physical") is not False:
            result.append(svg_shape(text(comp["ref"], fx, fy, 3.048, True)))
        result.append(svg_shape(text(comp["value"], fx, fy+3.81, 2.667)))
        result.append("</g>")
    for x, y in model["junctions"]:
        result.append(f'<circle cx="{num(x)}" cy="{num(y)}" r="0.889" fill="#087443" stroke="none"/>')
    for label in model["labels"]:
        x, y = label["at"]
        result.append(svg_shape(text(label["net"], x+0.889, y-1.524, 2.286)))
    result.extend(svg_shape(g) for g in model["notes"])
    return "\n".join(result + ["</g></svg>", ""])


def parse_sexpr(source):
    tokens = re.findall(r'"(?:\\.|[^"\\])*"|[()]|[^\s()]+', source)
    outer, stack = [], []
    current = outer
    for token in tokens:
        if token == "(":
            child = []
            current.append(child)
            stack.append(current)
            current = child
        elif token == ")":
            assert stack, "Unbalanced closing parenthesis"
            current = stack.pop()
        else:
            current.append(json.loads(token) if token.startswith('"') else token)
    assert not stack and len(outer) == 1, "Unbalanced document"
    return outer[0]


def children(node, name):
    return [v for v in node if isinstance(v, list) and v and v[0] == name]


def child(node, name):
    return next(iter(children(node, name)))


def nm(value):
    result = Decimal(str(value)) * 1000000
    assert result == result.to_integral_value(), "Sub-nanometre coordinate"
    return int(result)


def on_segment(point, a, b):
    return ((point[0]-a[0])*(b[1]-a[1]) == (point[1]-a[1])*(b[0]-a[0])
            and min(a[0],b[0]) <= point[0] <= max(a[0],b[0])
            and min(a[1],b[1]) <= point[1] <= max(a[1],b[1]))


def inspect_schematic(source, check_grid=False):
    doc = parse_sexpr(source)
    assert doc[0] == "kicad_sch"
    libraries = {lib[1]: lib for lib in children(child(doc,"lib_symbols"),"symbol")}
    endpoints, pin_definitions, values, locations = {}, {}, {}, []
    annotations = {}
    for inst in children(doc,"symbol"):
        props = {p[1]:p[2] for p in children(inst,"property")}
        ref = props["Reference"]
        assert ref not in values, "Duplicate reference"
        values[ref] = props["Value"]
        at = child(inst,"at")
        assert at[3] == "0", "Unexpected rotation"
        ox, oy = nm(at[1]), nm(at[2])
        locations.append(("symbol:"+ref, (ox,oy)))
        lib = libraries[child(inst,"lib_id")[1]]
        pins = [pin for unit in children(lib,"symbol") for pin in children(unit,"pin")]
        for pin in pins:
            at = child(pin,"at")
            number = child(pin,"number")[1]
            px, py = nm(at[1]), nm(at[2])
            endpoint = (ox+px, oy-py)
            endpoints[(ref,number)] = endpoint
            pin_definitions[(ref,number)] = (child(pin,"name")[1],pin[1],at[3])
            locations += [("pin:"+ref+":"+number, endpoint), ("local_pin:"+ref+":"+number,(px,py))]
        if ref.startswith("#"):
            assert child(inst,"in_bom")[1] == "no"
            assert child(inst,"on_board")[1] == "no"
            annotations[ref] = props
    segments = []
    for i, wire in enumerate(children(doc,"wire")):
        pair = [tuple(nm(v) for v in p[1:3]) for p in children(child(wire,"pts"),"xy")]
        assert len(pair) == 2 and pair[0] != pair[1]
        segments.append(pair)
        locations += [(f"wire:{i}:{j}",p) for j,p in enumerate(pair)]
    labels = [(lab[1],tuple(nm(v) for v in child(lab,"at")[1:3])) for lab in children(doc,"label")]
    locations += [("label:"+name,point) for name,point in labels]
    junctions = [tuple(nm(v) for v in child(j,"at")[1:3]) for j in children(doc,"junction")]
    locations += [("junction",p) for p in junctions]
    points = set(endpoints.values()) | {p for _,p in labels} | set(junctions) | {p for s in segments for p in s}
    parents = {p:p for p in points}
    def root(p):
        while parents[p] != p:
            parents[p] = parents[parents[p]]
            p = parents[p]
        return p
    def union(a,b):
        parents[root(a)] = root(b)
    for a,b in segments:
        for point in points:
            if on_segment(point,a,b):
                union(a,point)
    named = {}
    for name,point in labels:
        if name in named:
            union(named[name],point)
        else:
            named[name] = point
    names_by_root = {}
    for name,point in labels:
        names_by_root.setdefault(root(point),set()).add(name)
    assert all(len(v)==1 for v in names_by_root.values()), "Differently named nets shorted"
    connections = {}
    for key,point in endpoints.items():
        names = names_by_root.get(root(point),set())
        assert len(names)==1, ("Unlabelled or ambiguous pin",key)
        connections[key] = next(iter(names))
    physical = {key:net for key,net in connections.items() if not key[0].startswith("#")}
    assert len({root(named[n]) for n in ("GND","V3V3","HEATER_5V")}) == 3
    if check_grid:
        failures = [(name,p) for name,p in locations if any(coord % GRID_NM for coord in p)]
        assert not failures, ("Off-grid connection",failures)
    return dict(doc=doc, physical=physical, connections=connections,
                pin_definitions=pin_definitions, values=values, locations=locations,
                libraries=libraries, annotations=annotations)


def physical_contract(model):
    result = {}
    for comp in model["components"]:
        result[comp["ref"]] = {k:copy.deepcopy(v) for k,v in comp.items() if k not in {"x","y","field"}}
        result[comp["ref"]]["pin_definitions"] = [
            {key:pin[key] for key in ("number","name","type","angle")}
            for pin in model["libraries"][comp["lib"]]["pins"]]
    return result


def inventory_csv(model):
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["Reference","Value","Logical connections","Supplier","Manufacturer","Verification status"])
    for c in model["components"]:
        writer.writerow([c["ref"],c["value"],"; ".join(f"{p}={n}" for p,n in c["pins"].items()),
                         c.get("supplier",""),c.get("manufacturer",""),c["status"]])
    return stream.getvalue().encode()


def validate(model, sch, lib, table, project, svg_text):
    assert physical_contract(model) == model["baseline_physical_contract"]
    assert len(model["components"]) == 15
    actual = inspect_schematic(sch,check_grid=True)
    expected = {(c["reference"],c["pin"]):c["net"] for c in model["baseline_pin_connections"]}
    assert len(expected)==39 and actual["physical"]==expected
    assert actual["connections"][("#FLG01","1")]=="GND"
    assert set(actual["annotations"])=={"#FLG01"}
    assert actual["pin_definitions"][("#FLG01","1")][1]=="power_out"
    for ref,comp in model["baseline_physical_contract"].items():
        for pin in comp["pin_definitions"]:
            assert actual["pin_definitions"][(ref,pin["number"])] == (
                pin["name"],pin["type"],str(pin["angle"]))
    values = {"R1":"1 kOhm","R2":"100 Ohm","R3":"1 kOhm","R4":"100 Ohm",
              "R5":"10 kOhm","R6":"49 kOhm","R7":"4.7 kOhm",
              "C1":"10 uF","C2":"100 nF","Q1":"2N7000 / TO-92","Q2":"2N7000 / TO-92"}
    for ref,value in values.items():
        assert actual["values"][ref]==value
    for ref in ("Q1","Q2"):
        assert [actual["pin_definitions"][(ref,n)][0] for n in ("1","2","3")]==["S","G","D"]
    assert actual["physical"][("U1","GPIO18")]==actual["physical"][("U2","DQ")]==actual["physical"][("J2","DATA")]=="ONEWIRE_DATA"
    assert actual["physical"][("U2","VDD")]==actual["physical"][("J2","VDD")]=="V3V3"
    assert actual["physical"][("U2","GND")]==actual["physical"][("J2","GND")]=="GND"
    assert model["sensor_wiring"]=={"red":"V3V3","yellow":"ONEWIRE_DATA","black":"GND","data_gpio":"GPIO18","data_centre_conductor":True}
    assert sha(inventory_csv(model))==model["baseline_inventory_sha256"]
    library_doc = parse_sexpr(lib)
    assert library_doc[0]=="kicad_symbol_lib"
    external = {item[1]:item for item in children(library_doc,"symbol")}
    assert len(external)==9
    for name,embedded in actual["libraries"].items():
        assert name.startswith(LIBNAME+":")
        suffix=name.split(":",1)[1]
        normalized=copy.deepcopy(embedded)
        normalized[1]=suffix
        assert normalized==external[suffix], ("Embedded/library mismatch",suffix)
    lib_table=parse_sexpr(table)
    configured=children(lib_table,"lib")
    assert len(configured)==1 and child(configured[0],"name")[1]==LIBNAME
    uri=child(configured[0],"uri")[1]
    assert uri=="${KIPRJMOD}/Diesel1.kicad_sym"
    assert set(json.loads(project))=={"meta"}, "Unexpected project ERC override or exclusion"
    assert json.loads(project)["meta"]["filename"]==STEM+".kicad_pro"
    assert not re.search(r"(?i)erc_exclusions|no_connect|rule_severities|exclude_from_erc",sch+table+project+lib)
    for root in (Path("/portable-a"),Path("/portable-b/Windows-copy")):
        target=Path(uri.replace("${KIPRJMOD}",str(root)))
        assert target==root/"Diesel1.kicad_sym"
    svg_doc=ET.fromstring(svg_text)
    svg_connections={}
    ns="{http://www.w3.org/2000/svg}"
    for group in svg_doc.iter(ns+"g"):
        ref=group.attrib.get("data-ref")
        if not ref:
            continue
        for line in group.findall(ns+"line"):
            if "data-pin" in line.attrib:
                key=(ref,line.attrib["data-pin"])
                svg_connections[key]=line.attrib["data-net"]
                native_point=dict(actual["locations"])["pin:"+ref+":"+line.attrib["data-pin"]]
                assert native_point==(nm(line.attrib["x1"]),nm(line.attrib["y1"]))
    assert svg_connections==actual["connections"]
    return {
        "status":"PASS","physical_component_count":15,"physical_pin_connection_count":39,
        "pin_connection_count":39,"physical_inventory_byte_identical":True,
        "physical_contract_and_pin_types_unchanged":True,
        "original_vs_corrected_physical_connections":"IDENTICAL",
        "component_values_checked":values,"gate_source_drain_mapping_checked":True,
        "sensor_wiring_and_supply_checked":True,"supply_rails_separate":True,
        "named_net_short_check":"PASS","connection_grid_mm":1.27,
        "electrical_grid_points_checked":len(actual["locations"]),
        "off_grid_points":0,"embedded_external_library_definitions_equal":True,
        "library_symbol_count":9,"portable_library_uri":uri,
        "portable_resolution_simulations":2,
        "nonphysical_annotations":[{"reference":"#FLG01","symbol":"Diesel1:PWR_FLAG","net":"GND","in_bom":False}],
        "pwr_flag_not_in_physical_inventory":True,"erc_suppression_or_severity_changes":False,
        "svg_native_pin_positions_and_nets_equal":True,
        "native_kicad_validation":model["native_validation"]["passed"],
        "erc_performed":model["native_validation"]["performed"],
        "native_erc_passed":model["native_validation"]["passed"],
        "native_status":"SPONSOR Windows KiCad ERC PASS: 0 errors, 0 warnings; 2026-12-04",
        "native_validation":copy.deepcopy(model["native_validation"]),
        "static_verification":{"performed_by":"OC","method":"Offline custom structural, geometry and connectivity checks; not native ERC"},
        "pm_verification":copy.deepcopy(model["pm_verification"]),
        "model_sha256":sha(canonical(model)),
        "limitation":"Custom offline structural/geometry/connectivity checks, not native parsing or ERC.",
        "connections":[{"reference":r,"pin":p,"net":net} for (r,p),net in sorted(actual["physical"].items())],
    }


LIB_TABLE = """(sym_lib_table
  (lib (name "Diesel1")(type "KiCad")(uri "${KIPRJMOD}/Diesel1.kicad_sym")(options "")(descr "Project-local Diesel1 as-built symbols"))
)
"""


def project_file():
    return json.dumps({"meta":{"filename":STEM+".kicad_pro","version":1}},indent=2)+"\n"


def print_assessment():
    return """## Paper size and reduced-print legibility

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
"""


def opening_instructions():
    return f"""## Opening the portable KiCad project

1. Extract the **entire package** into a writable directory. Do not open a file
   inside the ZIP viewer or copy only the schematic.
2. Keep `{STEM}.kicad_pro`, `{STEM}.kicad_sch`, `sym-lib-table` and
   `Diesel1.kicad_sym` together in the same directory.
3. In KiCad's Project Manager, open `{STEM}.kicad_pro`; then open its schematic.
   This establishes the project root before symbol-library resolution.
4. The project-local library table maps `Diesel1` to
   `${{KIPRJMOD}}/Diesel1.kicad_sym`. `${{KIPRJMOD}}` is KiCad's project directory,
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
"""


def verification_document(model, checks):
    return f"""# Diesel1 v1.1 — KiCad correction verification

**{model["status"]}**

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
- Project-local `sym-lib-table` uses `${{KIPRJMOD}}/Diesel1.kicad_sym`.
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
| Connection grid | PASS: {checks["electrical_grid_points_checked"]} inspected placements/attachments, zero off-grid points |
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

{opening_instructions()}

{print_assessment()}

## Preserved physical uncertainties

Allecin remains the transistor supplier, not an asserted semiconductor
manufacturer. Microchip DS20005695A remains the reference pinout datasheet.
Fitted manufacturer/orientation, component ratings, physical connector numbering
and mating orientation remain unverified. U1 shows only used board signals.
No footprint or PCB layout is included. Recorded multimeter observations are
not logic-threshold or oscilloscope measurements.

Original circuit source: retained owner-confirmed package, not the failed PCB.
Model SHA-256: `{checks["model_sha256"]}`.
No production firmware, hardware, automations or dashboards were modified.
"""


def hardware_document(model):
    inventory = "\n".join("| "+" | ".join(row)+" |" for row in model["inventory"])
    return f"""# Diesel1 v1.1 as-built hardware

**{model["status"]}**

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
[DS20005695A]({model["datasheet"]["url"]}), Table 3-1 page 6, assigns
1=Source, 2=Gate, 3=Drain; orientation views appear on pages 1 and 9.
The original 2N7002 numbering/footprint is not reused.

## Physical component inventory

| Reference | Value / part | Function / connection |
| --- | --- | --- |
{inventory}

The [CSV inventory](../component-inventory.csv) is byte-identical to the original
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

- [KiCad project](../{STEM}.kicad_pro)
- [Editable schematic](../{STEM}.kicad_sch)
- [Project-local symbols](../Diesel1.kicad_sym)
- [Project library table](../sym-lib-table)
- [SVG](../{STEM}.svg) and [PDF](../{STEM}.pdf)
- [Common definition](../circuit-definition.json) and [generator](../generate.py)
- [Static results](../connectivity-check.json) and [verification](../VERIFICATION.md)

{opening_instructions()}

{print_assessment()}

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
"""


def readme(model):
    return f"""# Diesel1 portable KiCad-corrected hardware package

**{model["status"]}**

This is the accepted status revision of the successfully tested corrected package,
based on the preserved owner-confirmed
as-built package. Physical inventory/connectivity is unchanged: 15 components,
39 physical pin connections and 11 checked values. The only additional symbol
is a nonphysical GND PWR_FLAG.

{opening_instructions()}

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

{print_assessment()}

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
"""


def vector_pdf(svg_source, paper_mm=(594,420), fit_scale=1):
    """Render the exact supported SVG scene as deterministic vector PDF.

    No native KiCad rendering is implied. All leaf primitives are checked and
    unsupported SVG features fail explicitly rather than silently disappearing.
    Text uses standard PDF WinAnsi Helvetica/Helvetica-Bold; this scene contains
    no text outside that character repertoire.
    """
    root=ET.fromstring(svg_source)
    width,height=paper_mm
    point_scale=72/25.4*fit_scale
    page_height=height*72/25.4
    commands=[]
    counts={}
    def number(v):
        return f"{v:.6f}".rstrip("0").rstrip(".") if v else "0"
    def x(v):
        return number(float(v)*point_scale)
    def y(v):
        return number(page_height-float(v)*point_scale)
    def color(value,stroke=False):
        assert re.fullmatch(r"#[0-9a-fA-F]{6}",value) or value=="white",value
        value="#ffffff" if value=="white" else value
        parts=[int(value[i:i+2],16)/255 for i in (1,3,5)]
        return " ".join(number(v) for v in parts)+(" RG" if stroke else " rg")
    def quoted(value):
        data=value.encode("cp1252")
        return "("+"".join(
            "\\"+chr(b) if b in (40,41,92) else chr(b) if 32<=b<=126 else f"\\{b:03o}"
            for b in data)+")"
    def visit(node,inherited):
        kind=node.tag.rsplit("}",1)[-1]
        if kind=="metadata":
            return
        style=dict(inherited)
        style.update(node.attrib)
        assert "transform" not in style and "style" not in style,"Unsupported SVG transform/style"
        if kind in ("svg","g"):
            for entry in node:
                visit(entry,style)
            return
        assert kind in {"line","rect","circle","text"},kind
        counts[kind]=counts.get(kind,0)+1
        fill=style.get("fill","#000000")
        stroke=style.get("stroke","none")
        commands.append("q")
        if fill!="none":
            commands.append(color(fill))
        if stroke!="none":
            commands.extend([color(stroke,True),x(style.get("stroke-width",1))+" w"])
        if kind=="text":
            assert fill!="none"
            font="F2" if int(style.get("font-weight","400"))>=600 else "F1"
            commands.append(
                f'BT /{font} {x(style["font-size"])} Tf 1 0 0 1 '
                f'{x(style["x"])} {y(style["y"])} Tm {quoted(node.text or "")} Tj ET')
        else:
            if kind=="line":
                commands.append(f'{x(style["x1"])} {y(style["y1"])} m {x(style["x2"])} {y(style["y2"])} l')
            elif kind=="rect":
                bottom=float(style.get("y",0))+float(style["height"])
                commands.append(f'{x(style.get("x",0))} {y(bottom)} {x(style["width"])} {x(style["height"])} re')
            else:
                cx=float(style["cx"])*point_scale
                cy=page_height-float(style["cy"])*point_scale
                radius=float(style["r"])*point_scale
                k=radius*0.5522847498307936
                commands.append(f'{number(cx+radius)} {number(cy)} m')
                for coords in [
                    (cx+radius,cy+k,cx+k,cy+radius,cx,cy+radius),
                    (cx-k,cy+radius,cx-radius,cy+k,cx-radius,cy),
                    (cx-radius,cy-k,cx-k,cy-radius,cx,cy-radius),
                    (cx+k,cy-radius,cx+radius,cy-k,cx+radius,cy),
                ]:
                    commands.append(" ".join(number(v) for v in coords)+" c")
                commands.append("h")
            if kind=="line":
                commands.append("S" if stroke!="none" else "n")
            else:
                commands.append("B" if fill!="none" and stroke!="none" else
                                "f" if fill!="none" else "S" if stroke!="none" else "n")
        commands.append("Q")
    visit(root,{"fill":"#000000","stroke":"none","stroke-width":"1"})
    stream=("\n".join(commands)+"\n").encode("ascii")
    objects=[
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        (f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {number(width*72/25.4)} {number(page_height)}] "
         "/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> /Contents 4 0 R >>").encode(),
        f"<< /Length {len(stream)} >>\nstream\n".encode()+stream+b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold /Encoding /WinAnsiEncoding >>",
    ]
    result=bytearray(b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n")
    offsets=[0]
    for i,obj in enumerate(objects,1):
        offsets.append(len(result))
        result.extend(f"{i} 0 obj\n".encode()+obj+b"\nendobj\n")
    xref=len(result)
    result.extend(f"xref\n0 {len(objects)+1}\n0000000000 65535 f \n".encode())
    for offset in offsets[1:]:
        result.extend(f"{offset:010d} 00000 n \n".encode())
    result.extend(
        f"trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode())
    expected={}
    for node in root.iter():
        name=node.tag.rsplit("}",1)[-1]
        if name in {"line","rect","circle","text"}:
            expected[name]=expected.get(name,0)+1
    assert counts==expected,"Incomplete SVG to PDF translation"
    return bytes(result),counts


def render_pdf(out):
    result,counts=vector_pdf((out/(STEM+".svg")).read_text())
    (out/(STEM+".pdf")).write_bytes(result)
    return counts


def main():
    model=json.loads((WORK/"circuit-definition.json").read_text())
    assert len(sys.argv)==2,"Provide a new output directory"
    out=Path(sys.argv[1]).resolve()
    assert not out.exists(),"Refusing to overwrite an existing output directory"
    sch,lib,table,project,visual=schematic(model),native_library(model),LIB_TABLE,project_file(),svg(model)
    check=validate(model,sch,lib,table,project,visual)
    out.mkdir(parents=True)
    (out/"docs").mkdir()
    files={
        STEM+".kicad_sch":sch, "Diesel1.kicad_sym":lib,
        "sym-lib-table":table, STEM+".kicad_pro":project,
        STEM+".svg":visual,
        "circuit-definition.json":json.dumps(model,indent=2,ensure_ascii=False)+"\n",
        "generate.py":Path(__file__).read_text(),
        "connectivity-check.json":json.dumps(check,indent=2)+"\n",
        "VERIFICATION.md":verification_document(model,check),
        "README.md":readme(model), "docs/hardware.md":hardware_document(model),
    }
    for name,content in files.items():
        (out/name).write_text(content)
    (out/"component-inventory.csv").write_bytes(inventory_csv(model))
    render_pdf(out)
    manifest={str(p.relative_to(out)):sha(p.read_bytes()) for p in sorted(out.rglob("*")) if p.is_file()}
    (out/"SHA256.json").write_text(json.dumps(manifest,indent=2)+"\n")
    print(json.dumps({k:v for k,v in check.items() if k!="connections"},indent=2))
    print("Generated accepted status revision:",out)


if __name__=="__main__":
    main()
