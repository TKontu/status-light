#!/usr/bin/env python3
"""Status light enclosure, round version, parametric (CadQuery, mm).   Run:  python3 cad/enclosure.py

Shape: a cone from a ring-sized front out to the diameter the devkit and pigtail need, a short
cylinder at the back, and a flat cut at the bottom where both USB ports come out.

Axes: z=0 is the front face, z=D the back, the case axis is x=y=0. y- is the bottom (flat, cables).
Seen from the BACK, x+ is right. Writes STL (print orientation) + STEP to cad/out and stops with
an error if any parts or components collide.

[M] caliper-measured  [P] scaled from the photos, about +-0.5  [E] estimate
"""
import math
import sys
from pathlib import Path
import cadquery as cq

# ---------------- components ----------------
RING_OD = 50.0        # [M]
RING_ID = 34.6        # [M]
RING_PCB = 1.6        # [M]
LED_H = 1.6           # [M]
DEV_L = 55.0          # [M] board without the USB connector
DEV_W = 27.9          # [P]
DEV_PCB = 1.6         # [M]
DEV_TOP = 3.2         # [M] tallest part on top (WROOM shield)
DEV_PARTS = 2.0       # [E] height of the other parts on top (buttons, regulator, capacitors)
DEV_USB_OUT = 1.0     # [M] micro-USB overhang past the board edge
DEV_UNDER = 4.0       # [M] room below the board: header plastic 3.2 + trimmed pin stubs, under 4
PIG_W = 13.0          # [M] overmold width at the socket face
PIG_T = 7.6           # [M] overmold thickness
PIG_L = 39.0          # [M] face to the end of the ribbed strain relief (start of plain cable)
PIG_RELIEF_START = 31.0  # [M] face to the start of the ribbed strain relief
PIG_GROOVE = 8.9      # [P] face to the middle of the groove around the overmold
PIG_RELIEF_W = 8.0    # [M]
PIG_JACKET = 3.7      # [P]
SHIFTER = (13.0, 15.5, 2.9)  # [P] x, y; height incl. parts [E]

# ---------------- case ----------------
LAYER = 0.16          # print layer height; thin walls are whole layers
FRONT = 4 * LAYER     # front wall, same for every light
WALL = 2.0            # side wall, measured square to the surface
BACK = 2.0
GAP = 3.4             # LED top to front wall
DIFFUSER = True       # thin printed ring between LEDs and front wall: two diffusion layers
DIFF_GAP = 1.2        # LED top to diffuser
DIFF_T = 4 * LAYER    # diffuser thickness
CARRIER = 2.0
WIRING = 5.0          # between devkit parts and ring carrier (level shifter lives here)
FRONT_R = RING_OD / 2 + 1.0   # outside radius of the front face
BOSS_D = 7.0
INSERT_D, INSERT_DEPTH = 3.4, 6.5   # M2.5 heat-set insert, 3.5 mm OD: check its datasheet
CLEAR = 0.15
USB_SLOT = True       # opening for emergency micro-USB flashing
USB_SLOT_W, USB_SLOT_H = 12.0, 8.0   # fits a micro-USB plug's overmold
SQUEEZE = 0.25        # clamp on the soft overmold
CLIP, FENCE, PAD = 1.2, 1.4, 0.8

# ---------------- derived: depth ----------------
Z_CAR = FRONT + GAP + LED_H + RING_PCB           # carrier front face = ring back
Z_CAR_B = Z_CAR + CARRIER
Z_PLATE = Z_CAR_B + max(WIRING + DEV_TOP + DEV_PCB + DEV_UNDER, PIG_T + PAD + 1.0)
D = Z_PLATE + BACK
Z_PCB_B = Z_PLATE - DEV_UNDER; Z_PCB_T = Z_PCB_B - DEV_PCB
Z_PIG_B = Z_PLATE - PAD; Z_PIG_T = Z_PIG_B - PIG_T

# ---------------- derived: layout, then centred on the smallest circle ----------------
_dx0 = 0.6 + CLIP + CLEAR
_px0 = _dx0 + DEV_W + CLEAR + FENCE + CLEAR
_flat = 0.0                                          # inner face of the flat, before centring
_dy0 = _flat + DEV_USB_OUT + 0.3
_fp = [(_dx0 - CLIP - 0.6, _dx0 + DEV_W + 0.2, _flat, _dy0 + DEV_L + 0.3),            # devkit + clips
       (_px0 - FENCE - CLEAR, _px0 + PIG_W + CLEAR + FENCE, _flat, _flat - WALL + PIG_L + 3.2)]  # pigtail
_pts = [(x, y) for f in _fp for x in f[:2] for y in f[2:]]
CX, CY = min(((max(math.hypot(x - a / 20, y - b / 20) for x, y in _pts), a / 20, b / 20)
              for a in range(0, 1000) for b in range(0, 1300)))[1:]
R_IN = max(math.hypot(x - CX, y - CY) for x, y in _pts) + 0.4
R_OUT = R_IN + WALL
DX0 = _dx0 - CX; DX1 = DX0 + DEV_W
DY0 = _dy0 - CY; DY1 = DY0 + DEV_L
PX0 = _px0 - CX; PX1 = PX0 + PIG_W; PXC = (PX0 + PX1) / 2
YF = CY - _flat                     # inner face of the flat is at y = -YF
YF_OUT = YF + WALL
PY0 = -YF_OUT; PY1 = PY0 + PIG_L
FP = [(a - CX, b - CX, c - CY, d - CY) for a, b, c, d in _fp]

# cone: outer surface from (FRONT_R, 0) to (R_OUT, Z_CONE); the cone must end in front of the
# frontmost part that reaches the full radius
Z_CONE = min(Z_PCB_T - DEV_PARTS, Z_PIG_T) - 0.6
_dr, _dz = R_OUT - FRONT_R, Z_CONE
_n = math.hypot(_dr, _dz); NR, NZ = -_dz / _n, _dr / _n          # inward normal of the cone
def r_in(z):
    """Inner radius of the case at depth z."""
    r = FRONT_R + WALL * NR + (z - WALL * NZ) * _dr / _dz
    return min(r, R_IN)
Z_CONE_IN = WALL * NZ + (R_IN - FRONT_R - WALL * NR) * _dz / _dr  # where the inner cone meets R_IN


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cyl(x, y, d, z0, z1):
    return cq.Workplane("XY").circle(d / 2).extrude(z1 - z0).translate((x, y, z0))


def revolve(pts):
    """Solid of revolution about the z axis from an (r, z) outline."""
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))


def inner_solid(top):
    return revolve([(0, FRONT), (r_in(FRONT), FRONT), (R_IN, Z_CONE_IN), (R_IN, top), (0, top)])


def free(x, y, r, extra=()):
    """True if a circle at (x, y) of radius r stays clear of the devkit and pigtail areas."""
    for x0, x1, y0, y1 in list(FP) + list(extra):
        dx = max(x0 - x, 0, x - x1); dy = max(y0 - y, 0, y - y1)
        if math.hypot(dx, dy) < r:
            return False
    return True


def spots(radius, r, n, targets, avoid=()):
    """n positions on a circle that are free, each as close as possible to a target angle."""
    ex = [(x - d, x + d, y - d, y + d) for x, y, d in avoid]
    ok = [a for a in range(0, 360) if free(radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a)), r, ex)
          and radius * math.sin(math.radians(a)) > -YF + r + 1]
    out = []
    for t in targets[:n]:
        a = min(ok, key=lambda a: abs((a - t + 180) % 360 - 180))
        out.append((radius * math.cos(math.radians(a)), radius * math.sin(math.radians(a))))
    return out


BOSSES = spots(R_IN - BOSS_D / 2 + 0.3, BOSS_D / 2 + 0.3, 3, [180, 0, 70])
_rp = r_in(Z_CAR_B) - 2.6
POSTS = spots(_rp, 2.6, 3, [150, 30, 100], [(x, y, BOSS_D / 2 + 0.5) for x, y in BOSSES])


def usb_slot():
    """Centre (x, z) of the micro-USB opening."""
    return (DX0 + DX1) / 2, Z_PCB_T - 1.35


def shell():
    out = revolve([(0, 0), (FRONT_R - 0.6, 0), (FRONT_R + 0.6 * _dr / _dz, 0.6), (R_OUT, Z_CONE),
                   (R_OUT, Z_PLATE), (0, Z_PLATE)])
    s = out.intersect(box(-99, 99, -YF_OUT, 99, -1, 99))
    s = s.cut(inner_solid(Z_PLATE + 1).intersect(box(-99, 99, -YF, 99, -1, 99)))
    inner = inner_solid(Z_PLATE).intersect(box(-99, 99, -YF - 0.1, 99, -1, 99))
    for x, y in BOSSES:
        boss = cyl(x, y, BOSS_D, 0, Z_PLATE)
        for k in (1.05, 1.1):   # merge it into the wall
            boss = boss.union(cyl(x * k, y * k, BOSS_D, 0, Z_PLATE))
        s = s.union(boss.intersect(inner))
        s = s.cut(cyl(x, y, INSERT_D, Z_PLATE - INSERT_DEPTH, Z_PLATE + 1))
    if DIFFUSER:   # small pads on the inside of the front: keep an air gap in front of the diffuser
        z_top = Z_CAR - RING_PCB - LED_H - DIFF_GAP - DIFF_T
        for i in range(6):
            pad = box(-1.0, 1.0, RING_OD / 2 - 2.6, RING_OD / 2 - 0.6, FRONT - 0.1, z_top)
            s = s.union(pad.rotate((0, 0, 0), (0, 0, 1), 60 * i))
    # notch for the pigtail, open to the back so the cover drops in with it fitted
    s = s.cut(box(PX0 - 0.2, PX1 + 0.2, -YF_OUT - 1, -YF + 0.01, Z_PIG_T + SQUEEZE, Z_PLATE + 1))
    if USB_SLOT:   # open to the back like the pigtail notch: no bridge to print; the cover's tab closes it
        xc, zc = usb_slot()
        w, h = USB_SLOT_W / 2, USB_SLOT_H / 2
        s = s.cut(box(xc - w, xc + w, -YF_OUT - 1, -YF + 0.01, zc - h, Z_PLATE + 2).edges("|Y").fillet(1.5))
    return s


def carrier():
    """Plate behind the ring. It rests on the cone, the bosses key it, the cover posts hold it."""
    c = revolve([(0, Z_CAR), (r_in(Z_CAR) - 0.25, Z_CAR), (r_in(Z_CAR_B) - 0.25, Z_CAR_B), (0, Z_CAR_B)])
    c = c.intersect(box(-99, 99, -YF + 0.25, 99, 0, 99))
    c = c.cut(cyl(0, 0, RING_ID - 1.0, Z_CAR - 1, Z_CAR_B + 1))
    arcs = cyl(0, 0, RING_OD + 3.2, Z_CAR - 1.1, Z_CAR + 0.2).cut(cyl(0, 0, RING_OD + 0.4, Z_CAR - 2, Z_CAR + 1))
    for a in (45, 135, 225, 315):
        c = c.union(arcs.intersect(box(10, 40, -5, 5, Z_CAR - 2, Z_CAR + 1).rotate((0, 0, 0), (0, 0, 1), a)))
    c = c.cut(box(-9, 9, -25.6, -14, Z_CAR - 2, Z_CAR_B + 1))   # solder pad window, bottom
    for x, y in BOSSES:
        c = c.cut(cyl(x, y, BOSS_D + 0.6, Z_CAR - 2, Z_CAR_B + 1))
        for k in (1.05, 1.1, 1.15):
            c = c.cut(cyl(x * k, y * k, BOSS_D + 0.6, Z_CAR - 2, Z_CAR_B + 1))
    return c


def diffuser():
    """Thin ring over the LEDs. Feet stand on the ring board between LEDs: turn it so they do."""
    z1 = Z_CAR - RING_PCB - LED_H - DIFF_GAP
    z0 = z1 - DIFF_T
    d = cyl(0, 0, RING_OD + 0.4, z0, z1).cut(cyl(0, 0, RING_ID - 0.6, z0 - 1, z1 + 1))
    d = d.intersect(revolve([(0, z0 - 1), (r_in(z0) - 0.3, z0 - 1), (r_in(z1 + 1) - 0.3, z1 + 1), (0, z1 + 1)]))
    for i in range(12):   # LEDs sit at 15 + 30*i degrees in this model
        d = d.union(box(20.4, 22.6, -0.9, 0.9, z1 - 0.01, Z_CAR - RING_PCB).rotate((0, 0, 0), (0, 0, 1), 30 * i))
    return d


def cover():
    c = revolve([(0, Z_PLATE), (R_OUT, Z_PLATE), (R_OUT, D - 0.6), (R_OUT - 0.6, D), (0, D)])
    c = c.intersect(box(-99, 99, -YF_OUT, 99, 0, 99))
    e = Z_PLATE + 0.3  # overlap into the plate
    for x, y in BOSSES:   # M2.5 countersunk screws
        c = c.cut(cyl(x, y, 2.8, Z_PLATE - 1, D + 1))
        c = c.cut(cq.Workplane("XY").circle(1.4).workplane(offset=1.5).circle(2.6).loft().translate((x, y, D - 1.5)))
    # locating lip, wherever the wall is free
    lip = cyl(0, 0, 2 * (R_IN - 0.2), Z_PLATE - 2, e).cut(cyl(0, 0, 2 * (R_IN - 1.4), Z_PLATE - 3, e + 1))
    for x0, x1, y0, y1 in FP:
        lip = lip.cut(box(x0 - 0.6, x1 + 0.6, y0 - 9, y1 + 0.6, Z_PLATE - 3, e + 1))
    for x, y in BOSSES:
        for k in (1.0, 1.05, 1.1, 1.15):
            lip = lip.cut(cyl(x * k, y * k, BOSS_D + 1.0, Z_PLATE - 3, e + 1))
    c = c.union(lip.intersect(box(-99, 99, -YF + 0.2, 99, 0, 99)))
    # devkit: supports under the four board ends only (headers sit in between)
    for x0, x1 in ((DX0 + 0.2, DX0 + 5.5), (DX1 - 5.5, DX1 - 0.2)):
        c = c.union(box(x0, x1, DY0, DY0 + 2.5, Z_PCB_B, e))
        c = c.union(box(x0, x1, DY1 - 2.5, DY1, Z_PCB_B, e))
    # shared fence: rigid hooks for the devkit on one side, pigtail channel on the other
    fx0, fx1 = DX1 + CLEAR, PX0 - CLEAR
    top = Z_PCB_T - 1.4
    gy = PY0 + PIG_GROOVE
    ym = (DY0 + DY1) / 2
    c = c.union(box(fx0, fx1, gy - 0.4, max(PY1 + 1, ym + 11.5), top, e))

    def hook(x, sign, yc):
        p = [(x, Z_PCB_T - 0.1), (x + sign * 0.55, Z_PCB_T - 0.1), (x, top)]
        return cq.Workplane("XZ").polyline(p).close().extrude(-6).translate((0, yc - 3, 0))

    for yc in (ym - 8, ym + 8):
        c = c.union(hook(fx0 + 0.01, -1, yc))
        cx = DX0 - CLEAR
        c = c.union(box(cx - CLIP, cx, yc - 3, yc + 3, top, e)).union(hook(cx - 0.01, 1, yc))
    if USB_SLOT:   # tab that fills the top of the micro-USB notch in the wall
        xc, zc = usb_slot()
        w, h = USB_SLOT_W / 2 - CLEAR, USB_SLOT_H / 2
        tab = box(xc - w, xc + w, -YF_OUT, -YF, zc + h + CLEAR, e).edges("|Y").fillet(1.3)
        c = c.union(tab.intersect(box(-99, 99, -99, 99, zc + h + CLEAR, e)))
    # pigtail: pad (also closes the wall notch), outer fence, groove ribs, gate
    c = c.union(box(PX0, PX1, -YF_OUT, PY1 + 2.9, Z_PIG_B, e))
    ox0 = PX1 + CLEAR
    c = c.union(box(ox0, ox0 + FENCE, gy - 0.4, PY1 - 8, Z_PLATE - 6.5, e))
    c = c.union(box(fx1 - 0.1, fx1 + 0.55, gy - 0.4, gy + 0.4, Z_PLATE - 6.0, e))
    c = c.union(box(ox0 - 0.55, ox0 + 0.1, gy - 0.4, gy + 0.4, Z_PLATE - 6.0, e))
    zc = Z_PIG_B - PIG_T / 2
    g0, g1 = PY1 + 0.2, PY1 + 2.9
    gate = box(fx1 - 0.1, PXC + 6, g0, g1, zc - 2.5, e)
    sw = (PIG_JACKET + 0.4) / 2
    gate = gate.cut(box(PXC - sw, PXC + sw, g0 - 1, g1 + 1, zc - 5, zc)).cut(
        cq.Workplane("XZ").circle(sw).extrude(-10).translate((PXC, g0 - 3, zc)))
    c = c.union(gate)
    # posts that hold the ring carrier against the cone
    for x, y in POSTS:
        c = c.union(cyl(x, y, 4.4, Z_CAR_B + 0.1, e))
    # vents under the devkit
    xc = (DX0 + DX1) / 2
    for i in range(4):
        c = c.cut(box(xc - 7, xc + 7, ym - 9 + 5 * i, ym - 7.4 + 5 * i, Z_PLATE - 0.01, D + 1))
    return c


def components():
    ring = cyl(0, 0, RING_OD, Z_CAR - RING_PCB, Z_CAR).cut(cyl(0, 0, RING_ID, 0, 40))
    for i in range(12):
        ring = ring.union(box(20, 25, -2.5, 2.5, Z_CAR - RING_PCB - LED_H, Z_CAR - RING_PCB)
                          .rotate((0, 0, 0), (0, 0, 1), 15 + 30 * i))
    xc = (DX0 + DX1) / 2
    dev = box(DX0, DX1, DY0, DY1, Z_PCB_T, Z_PCB_B)
    dev = dev.union(box(DX0 + 2.6, DX1 - 2.6, DY0, DY1, Z_PCB_T - DEV_PARTS, Z_PCB_T))
    dev = dev.union(box(xc - 9, xc + 9, DY1 - 25.5, DY1, Z_PCB_T - DEV_TOP, Z_PCB_T))
    dev = dev.union(box(xc - 4, xc + 4, DY0 - DEV_USB_OUT, DY0 + 4, Z_PCB_T - 2.7, Z_PCB_T))
    for x in (DX0, DX1 - 2.5):     # header plastic plus trimmed pin stubs
        dev = dev.union(box(x, x + 2.5, DY0 + 3.2, DY1 - 3.2, Z_PCB_B, Z_PCB_B + DEV_UNDER - 0.2))
    prof = [(0, PIG_W), (PIG_GROOVE - .65, PIG_W), (PIG_GROOVE - .65, PIG_W - 1.2),
            (PIG_GROOVE + .65, PIG_W - 1.2), (PIG_GROOVE + .65, PIG_W - .4), (20, PIG_W - .9),
            (PIG_RELIEF_START - 5, 11), (PIG_RELIEF_START, PIG_RELIEF_W), (PIG_L, PIG_RELIEF_W)]
    pts = [(PXC + w / 2, PY0 + y) for y, w in prof] + [(PXC - w / 2, PY0 + y) for y, w in prof[::-1]]
    pig = cq.Workplane("XY").polyline(pts).close().extrude(PIG_T).translate((0, 0, Z_PIG_T))
    pig = pig.union(cq.Workplane("XZ").circle(PIG_JACKET / 2).extrude(-7)
                    .translate((PXC, PY1 - 0.5, Z_PIG_B - PIG_T / 2)))
    sx, sy, sz = SHIFTER
    z1 = Z_PCB_T - DEV_TOP - 1.0   # 1 mm foam tape on the WROOM shield
    sc = DY1 - 6.3 - 8.5
    shf = box(xc - sx / 2, xc + sx / 2, sc - sy / 2, sc + sy / 2, z1 - sz, z1)
    cap = cq.Workplane("XZ").circle(4).extrude(-12).translate((2, -13, Z_CAR_B + 0.5))
    return dict(ring=ring, devkit=dev, pigtail=pig, shifter=shf, capacitor=cap)


def vol(a, b):
    try:
        return a.intersect(b).val().Volume()
    except Exception:
        return 0.0


def coupon():
    """Cup that sits over the ring: four front-wall thicknesses at the real LED distance."""
    h = GAP + LED_H + RING_PCB
    c = cyl(0, 0, RING_OD + 5, 0, 1.2 + h).cut(cyl(0, 0, RING_OD + 1, 1.2, 99))
    for (sx, sy), t in zip(((1, 1), (-1, 1), (-1, -1), (1, -1)), [k * LAYER for k in (3, 4, 5, 6)]):
        q = box(*sorted((0, sx * 40)), *sorted((0, sy * 40)), t, 1.3)
        c = c.cut(q.intersect(cyl(0, 0, RING_OD + 1, 0, 2)))
    if DIFFUSER:
        h_pad = GAP - DIFF_GAP - DIFF_T
        for i in range(6):
            c = c.union(box(-1.0, 1.0, RING_OD / 2 - 2.6, RING_OD / 2 - 0.6, 0.3, 1.2 + h_pad)
                        .rotate((0, 0, 0), (0, 0, 1), 60 * i))
    for q in range(4):   # 1..4 notches on the rim identify 3 / 4 / 5 / 6 layers
        for k in range(q + 1):
            a = 45 + 90 * q + (k - q / 2) * 6
            c = c.cut(box(RING_OD / 2 + 1.6, 40, -0.6, 0.6, h - 1, h + 2).rotate((0, 0, 0), (0, 0, 1), a))
    return c


def main():
    out = Path(__file__).parent / "out"; out.mkdir(exist_ok=True)
    sh, ca, co = shell(), carrier(), cover()
    parts = dict(shell=sh, carrier=ca, cover=co)
    if DIFFUSER:
        parts["diffuser"] = diffuser()
    comp = components()
    print(f"case: front {2 * FRONT_R:.1f}, back {2 * R_OUT:.1f} mm across, {D:.1f} deep, "
          f"flat {2 * math.sqrt(R_OUT ** 2 - YF_OUT ** 2):.1f} wide; cone to z={Z_CONE:.1f} "
          f"({math.degrees(math.atan2(_dr, _dz)):.0f} deg)")
    bad = []
    for n, p in parts.items():
        if p.solids().size() != 1 or not p.val().isValid():
            bad.append(f"{n}: {p.solids().size()} solids, valid={p.val().isValid()}")
    allp = {**parts, **comp}; names = list(allp)
    for i, a in enumerate(names):
        for b in names[i + 1:]:
            v = vol(allp[a], allp[b])
            lim = PIG_W * WALL * SQUEEZE * 1.1 if {a, b} == {"shell", "pigtail"} else 0.05
            if v > lim:
                bad.append(f"{a} x {b}: {v:.2f} mm3")
    # closing: the loaded cover pushes straight in
    for dz in (0.5, 1, 2, 3, 5, 7, 9, 12, 15):
        for n, p in dict(cover=co, devkit=comp["devkit"], pigtail=comp["pigtail"], shifter=comp["shifter"]).items():
            for t in ("shell", "carrier"):
                v = vol(p.translate((0, 0, dz)), allp[t])
                if v > 0.05:
                    bad.append(f"closing, {dz} mm open: {n} x {t}: {v:.2f} mm3")
    flip = lambda p: p.rotate((0, 0, 0), (1, 0, 0), 180)
    test_c = co.intersect(box(DX1 + .1, 99, -99, PY1 + 3.5, 0, 99))
    test_s = sh.intersect(box(DX1 + .1, 99, -99, -YF + 9, Z_PIG_T - 4, 99))
    prints = {"front_shell": sh, **({"diffuser": parts["diffuser"]} if DIFFUSER else {}), "ring_carrier": flip(ca), "back_cover": flip(co), "test_wall_coupon": coupon(),
              "test_pigtail_cover": flip(test_c), "test_pigtail_shell": test_s}
    for n, p in prints.items():
        bb = p.val().BoundingBox()
        p = p.translate((-bb.center.x, -bb.center.y, -bb.zmin))
        cq.exporters.export(p, str(out / f"{n}.stl"), tolerance=0.02, angularTolerance=0.1)
        cq.exporters.export(p, str(out / f"{n}.step"))
        print(f"  {n}: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen:.1f}, {p.val().Volume()/1000:.1f} cm3, {p.solids().size()} solid(s)")
    asm = cq.Assembly()
    cols = dict(diffuser=(1, 1, 1, .6), shell=(1, 1, 1, .35), carrier=(.9, .9, .9, 1), cover=(.6, .7, .8, 1), ring=(.1, .1, .1, 1),
                devkit=(.1, .3, .15, 1), pigtail=(.2, .2, .2, 1), shifter=(.1, .2, .7, 1), capacitor=(.3, .3, .6, 1))
    for n, p in allp.items():
        asm.add(p, name=n, color=cq.Color(*cols[n]))
    asm.export(str(out / "assembly.step"))
    if bad:
        sys.exit("PROBLEMS:\n  " + "\n  ".join(bad))
    print("OK: every part is one valid solid, no collisions")


if __name__ == "__main__":
    main()
