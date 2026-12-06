#!/usr/bin/env python3
"""Builds the KiCad schematic of one status light and checks it.

    python3 docs/schematic/build.py

Writes statuslight.kicad_sch (open it in KiCad 9), runs KiCad's electrical rules check, exports the
netlist and compares every net with the intended wiring below, then exports PDF and SVG.
Needs kicad-cli on the PATH. Parts are connected by net labels, so every connection is named.
"""
import json
import re
import subprocess
import sys
import uuid
from pathlib import Path

HERE = Path(__file__).parent
SCH = HERE / "statuslight.kicad_sch"
ROOT = str(uuid.uuid5(uuid.NAMESPACE_URL, "statuslight/root"))
_n = 0


def uid():
    global _n
    _n += 1
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"statuslight/{_n}"))


def q(s):
    return '"' + str(s).replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n") + '"'


FONT = "(effects (font (size 1.27 1.27)))"
G = 2.54  # grid

# ---------------------------------------------------------------- symbols
# Each symbol: name, body (w, h in grid units), pins: (number, name, side, slot from the top), type
# DevKit rows are named L/R by position counted from the USB end; L = the row with V5.
DEVKIT_L = ["V5", "CMD", "SD3", "SD2", "G13", "GND", "G12", "G14", "G27", "G26",
            "G25", "G33", "G32", "G35", "G34", "SN", "SP", "EN", "3V3"]
DEVKIT_R = ["CLK", "SD0", "SD1", "G15", "G2", "G0", "G4", "G16", "G17", "G5",
            "G18", "G19", "GND", "G21", "RXD", "TXD", "G22", "G23", "GND"]
SYMBOLS = {
    "ESP32_DevKit_38": dict(ref="U", w=8, h=20, pins=[(f"L{i + 1}", n, "L", i) for i, n in enumerate(DEVKIT_L)]
                            + [(f"R{i + 1}", n, "R", i) for i, n in enumerate(DEVKIT_R)]),
    "LevelShifter_BSS138_4ch": dict(ref="U", w=8, h=7, pins=[
        ("1", "LV1", "L", 0), ("2", "LV2", "L", 1), ("3", "LV", "L", 2), ("4", "GND", "L", 3),
        ("5", "LV3", "L", 4), ("6", "LV4", "L", 5),
        ("7", "HV1", "R", 0), ("8", "HV2", "R", 1), ("9", "HV", "R", 2), ("10", "GND", "R", 3),
        ("11", "HV3", "R", 4), ("12", "HV4", "R", 5)]),
    "WS2812_Ring_12": dict(ref="LED", w=8, h=5, pins=[
        ("1", "DI", "L", 0), ("2", "5V", "L", 1), ("3", "GND", "L", 2), ("4", "DO", "R", 0)]),
    "USB_C_Pigtail_2wire": dict(ref="J", w=6, h=3, pins=[("1", "VBUS", "R", 0), ("2", "GND", "R", 1)]),
    "R": dict(ref="R", two_pin=True),
    "C_Polarized": dict(ref="C", two_pin=True, polar=True),
}


def pin_xy(sym, side, slot):
    """Pin connection point in symbol coordinates (y up)."""
    s = SYMBOLS[sym]
    x = -(s["w"] / 2 + 1) * G if side == "L" else (s["w"] / 2 + 1) * G
    return x, (s["h"] / 2 - 1 - slot) * G


def sym_def(name):
    s = SYMBOLS[name]
    hide = "(pin_numbers (hide yes)) (pin_names (offset 0) (hide yes))" if s.get("two_pin") else "(pin_names (offset 0.762))"
    out = [f'(symbol {q("statuslight:" + name)} {hide} (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'(property "Reference" {q(s["ref"])} (at 0 0 0) {FONT})',
           f'(property "Value" {q(name)} (at 0 0 0) {FONT})',
           '(property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))',
           '(property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) (hide yes)))']
    if s.get("two_pin"):
        if s.get("polar"):
            gfx = ('(polyline (pts (xy -2.032 0.762) (xy 2.032 0.762)) (stroke (width 0.254) (type default)) (fill (type none)))'
                   '(polyline (pts (xy -2.032 -0.762) (xy 2.032 -0.762)) (stroke (width 0.508) (type default)) (fill (type none)))'
                   '(text "+" (at -1.524 2.032 0) (effects (font (size 1.27 1.27))))')
            pins = [("1", 0, 3.81, 270, 3.048), ("2", 0, -3.81, 90, 3.048)]
        else:
            gfx = '(rectangle (start -2.54 -1.016) (end 2.54 1.016) (stroke (width 0.254) (type default)) (fill (type none)))'
            pins = [("1", -3.81, 0, 0, 1.27), ("2", 3.81, 0, 180, 1.27)]
        out.append(f'(symbol {q(name + "_0_1")} {gfx})')
        out.append(f'(symbol {q(name + "_1_1")} ' + " ".join(
            f'(pin passive line (at {x} {y} {a}) (length {ln}) (name "~" {FONT}) (number {q(n)} {FONT}))'
            for n, x, y, a, ln in pins) + ")")
    else:
        w, h = s["w"] * G / 2, s["h"] * G / 2
        out.append(f'(symbol {q(name + "_0_1")} (rectangle (start {-w} {h}) (end {w} {-h}) '
                   f'(stroke (width 0.254) (type default)) (fill (type background))))')
        pins = []
        for num, pname, side, slot in s["pins"]:
            x, y = pin_xy(name, side, slot)
            ang = 0 if side == "L" else 180
            pins.append(f'(pin passive line (at {x} {y} {ang}) (length 2.54) (name {q(pname)} {FONT}) (number {q(num)} {FONT}))')
        out.append(f'(symbol {q(name + "_1_1")} ' + " ".join(pins) + ")")
    out.append("(embedded_fonts no))")
    return "\n".join(out)


def pin_points_2(sym):
    if SYMBOLS[sym].get("polar"):
        return {"1": (0, 3.81), "2": (0, -3.81)}
    return {"1": (-3.81, 0), "2": (3.81, 0)}


# ---------------------------------------------------------------- placement and nets
items = []
placed = {}   # ref -> (sym, x, y)


def place(sym, ref, value, x, y, fields=()):
    placed[ref] = (sym, x, y)
    s = SYMBOLS[sym]
    pins = [p[0] for p in s["pins"]] if "pins" in s else ["1", "2"]
    top = (s.get("h", 3) / 2) * G + 2.0
    props = [f'(property "Reference" {q(ref)} (at {x} {y - top - 2.6} 0) {FONT})',
             f'(property "Value" {q(value)} (at {x} {y - top} 0) {FONT})',
             f'(property "Footprint" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))',
             f'(property "Datasheet" "" (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))']
    for k, v in fields:
        props.append(f'(property {q(k)} {q(v)} (at {x} {y} 0) (effects (font (size 1.27 1.27)) (hide yes)))')
    if s.get("two_pin") and not s.get("polar"):
        props[0] = f'(property "Reference" {q(ref)} (at {x} {y - 2.6} 0) {FONT})'
        props[1] = f'(property "Value" {q(value)} (at {x} {y + 2.6} 0) {FONT})'
    elif s.get("two_pin"):
        props[0] = f'(property "Reference" {q(ref)} (at {x + 2.6} {y - 1.3} 0) (effects (font (size 1.27 1.27)) (justify left)))'
        props[1] = f'(property "Value" {q(value)} (at {x + 2.6} {y + 1.3} 0) (effects (font (size 1.27 1.27)) (justify left)))'
    items.append(f'(symbol (lib_id {q("statuslight:" + sym)}) (at {x} {y} 0) (unit 1) (exclude_from_sim no) '
                 f'(in_bom yes) (on_board yes) (dnp no) (uuid {q(uid())}) ' + " ".join(props) + " "
                 + " ".join(f'(pin {q(p)} (uuid {q(uid())}))' for p in pins)
                 + f' (instances (project "statuslight" (path {q("/" + ROOT)} (reference {q(ref)}) (unit 1)))))')


def pin_pos(ref, num):
    sym, x, y = placed[ref]
    s = SYMBOLS[sym]
    if s.get("two_pin"):
        px, py = pin_points_2(sym)[num]
    else:
        side, slot = next((p[2], p[3]) for p in s["pins"] if p[0] == num)
        px, py = pin_xy(sym, side, slot)
    return round(x + px, 3), round(y - py, 3)   # schematic y points down


def label(ref, num, net, stub=2 * G, at=None):
    """Short wire from the pin outwards, with a net label at its end (or `at` mm along it)."""
    x, y = pin_pos(ref, num)
    sym = placed[ref][0]
    if SYMBOLS[sym].get("polar"):
        dy = -stub if num == "1" else stub
        x2, y2, ang, just = x, y + dy, (90 if num == "1" else 270), "left"
    elif SYMBOLS[sym].get("two_pin"):
        dx = -stub if num == "1" else stub
        x2, y2, ang, just = x + dx, y, (180 if num == "1" else 0), ("right" if num == "1" else "left")
    else:
        side = next(p[2] for p in SYMBOLS[sym]["pins"] if p[0] == num)
        dx = -stub if side == "L" else stub
        x2, y2, ang, just = x + dx, y, (180 if side == "L" else 0), ("right" if side == "L" else "left")
    lx, ly = x2, y2
    if at is not None:   # label partway along the wire; it then reads away from the pin
        lx, ly, ang, just = x + (at if x2 > x else -at), y, 0, "left"
    items.append(f'(wire (pts (xy {x} {y}) (xy {x2} {y2})) (stroke (width 0) (type default)) (uuid {q(uid())}))')
    items.append(f'(label {q(net)} (at {lx} {ly} {ang}) (effects (font (size 1.27 1.27)) (justify {just} bottom)) (uuid {q(uid())}))')


def nc(ref, num):
    x, y = pin_pos(ref, num)
    items.append(f'(no_connect (at {x} {y}) (uuid {q(uid())}))')


def text(s, x, y, size=1.27):
    items.append(f'(text {q(s)} (exclude_from_sim no) (at {x} {y} 0) (effects (font (size {size} {size})) (justify left top)) (uuid {q(uid())}))')


# Intended wiring: net -> list of (ref, pin). This is also what the check compares against.
NETS = {
    "+5V": [("J1", "1"), ("U1", "L1"), ("U2", "9"), ("LED1", "2"), ("C1", "1")],
    "GND": [("J1", "2"), ("U1", "L6"), ("U2", "4"), ("U2", "10"), ("LED1", "3"), ("C1", "2")],
    "+3V3": [("U1", "L19"), ("U2", "3")],
    "DATA_3V3": [("U1", "R8"), ("R1", "1")],
    "DATA_R": [("R1", "2"), ("U2", "1")],
    "DATA_5V": [("U2", "7"), ("LED1", "1")],
}

place("USB_C_Pigtail_2wire", "J1", "USB-C pigtail, 2-wire", 40.64, 60.96, [("Note", "power input, 5 V")])
place("ESP32_DevKit_38", "U1", "AZ-Delivery ESP32 DevKit, 38-pin", 101.6, 76.2,
      [("Note", "L = row with V5, R = other row; numbers count from the USB end")])
_g16 = (101.6 + 5 * G, 76.2 - 2 * G)                 # U1 pin R8 (G16)
place("R", "R1", "330", _g16[0] + 4 * G + 3.81, _g16[1])
place("LevelShifter_BSS138_4ch", "U2", "4-ch level shifter, BSS138", 190.5, 66.04)
place("C_Polarized", "C1", "470 µF ≥ 6.3 V", 223.52, 101.6)
place("WS2812_Ring_12", "LED1", "WS2812 ring, 12 LEDs", 256.54, 66.04)

for net, pins in NETS.items():
    for ref, num in pins:
        if (ref, num) == ("R1", "1"):
            continue          # the G16 wire ends on this pin
        if (ref, num) == ("U1", "R8"):
            label(ref, num, net, stub=4 * G, at=0.6 * G)
        else:
            label(ref, num, net)
used = {(r, n) for pins in NETS.values() for r, n in pins}
for ref, (sym, _, _) in placed.items():
    for p in SYMBOLS[sym].get("pins", []):
        if (ref, p[0]) not in used:
            nc(ref, p[0])

text("Status light, one unit.  Parts are joined by net labels: same name = same wire.\n"
     "\n"
     "Wire colours:  +5V red,  GND black,  DATA green.  5 V and GND 24 AWG, data 28 AWG.\n"
     "U1 pins: L1 = V5, L6 = GND, L19 = 3V3 (row nearest the pigtail);  R8 = G16 (other row).\n"
     "   Counted from the USB end.  Don't use L2 = CMD: some boards print it as GND, it isn't.\n"
     "C1: + to +5V, soldered at the ring's pads.  R1 sits at U1's G16 pin.\n"
     "Power from J1 OR U1's micro-USB, never both.  Optional: 1 A polyfuse in series with J1 VBUS.\n"
     "If the LEDs glitch, replace U2 with a 74AHCT125:  VCC +5V, GND, 1OE GND, 1A = DATA_R, 1Y = DATA_5V,\n"
     "   unused inputs to GND, unused OE to +5V.", 20.32, 132.08)

doc = ["(kicad_sch (version 20250114) (generator \"statuslight_build\") (generator_version \"9.0\")",
       f"(uuid {q(ROOT)}) (paper \"A4\")",
       '(title_block (title "Status light") (rev "1") (comment 1 "Generated by docs/schematic/build.py - edit that, not this file"))',
       "(lib_symbols", *[sym_def(n) for n in SYMBOLS], ")",
       *items,
       '(sheet_instances (path "/" (page "1")))',
       "(embedded_fonts no))"]
SCH.write_text("\n".join(doc) + "\n")
# the same symbols as a project library, so KiCad finds them when the schematic is opened or checked
(HERE / "statuslight.kicad_sym").write_text(
    '(kicad_symbol_lib (version 20241209) (generator "statuslight_build") (generator_version "9.0")\n'
    + "\n".join(sym_def(n).replace('(symbol "statuslight:', '(symbol "', 1) for n in SYMBOLS) + ")\n")
(HERE / "sym-lib-table").write_text(
    '(sym_lib_table (version 7)\n  (lib (name "statuslight")(type "KiCad")(uri "${KIPRJMOD}/statuslight.kicad_sym")(options "")(descr "Status light parts"))\n)\n')
pro = HERE / "statuslight.kicad_pro"
if not pro.exists():
    pro.write_text(json.dumps({"meta": {"filename": "statuslight.kicad_pro", "version": 3}}, indent=2) + "\n")


# ---------------------------------------------------------------- checks
def run(*a):
    r = subprocess.run(["kicad-cli", *a], capture_output=True, text=True)
    if r.returncode not in (0, 5):
        sys.exit(f"kicad-cli {' '.join(a)} failed:\n{r.stdout}\n{r.stderr}")
    return r


problems = []
erc = HERE / "erc.json"
run("sch", "erc", "--format", "json", "--severity-all", "-o", str(erc), str(SCH))
viol = [v for s in json.loads(erc.read_text())["sheets"] for v in s["violations"]]
for v in viol:
    problems.append(f"ERC {v['severity']}: {v['type']}: {v['description']}")
erc.unlink()

net = HERE / "netlist.net"
run("sch", "export", "netlist", "--format", "kicadsexpr", "-o", str(net), str(SCH))
got = {}
for m in re.finditer(r'\(net \(code "?\d+"?\) \(name "([^"]+)"\)(.*?)\)\s*(?=\(net |\)\s*\)\s*$)', net.read_text(), re.S):
    name = m.group(1).lstrip("/")
    nodes = set(re.findall(r'\(node \(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)))
    if not name.startswith("unconnected"):
        got[name] = nodes
net.unlink()
for name, pins in NETS.items():
    if got.get(name) != set(pins):
        problems.append(f"net {name}: expected {sorted(pins)}, netlist has {sorted(got.get(name, []))}")
for name in set(got) - set(NETS):
    problems.append(f"unexpected net {name}: {sorted(got[name])}")

run("sch", "export", "pdf", "-o", str(HERE / "statuslight.pdf"), str(SCH))
run("sch", "export", "svg", "-o", str(HERE), str(SCH))
try:   # PNG preview for the docs
    import pymupdf
    run("sch", "export", "pdf", "--exclude-drawing-sheet", "-o", str(HERE / "_bare.pdf"), str(SCH))
    doc_ = pymupdf.open(HERE / "_bare.pdf"); page = doc_[0]
    box = None
    for d in page.get_drawings():
        if d["rect"].width > page.rect.width * 0.9:
            continue      # page background
        box = d["rect"] if box is None else box | d["rect"]
    for b in page.get_text("blocks"):
        box = box | pymupdf.Rect(b[:4])
    page.get_pixmap(dpi=200, clip=box + (-12, -12, 12, 12)).save(HERE / "statuslight.png")
    doc_.close(); (HERE / "_bare.pdf").unlink()
except ImportError:
    pass

print(f"{len(got)} nets, {sum(len(v) for v in got.values())} connections, {len(viol)} ERC findings")
if problems:
    sys.exit("PROBLEMS:\n  " + "\n  ".join(problems))
print("OK: ERC clean, every net matches the intended wiring")
