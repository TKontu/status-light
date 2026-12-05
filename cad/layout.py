#!/usr/bin/env python3
"""Labelled layout drawing, seen from the back with the cover off -> cad/out/layout.png"""
import math
from pathlib import Path
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Rectangle, Polygon
import enclosure as e

fig, ax = plt.subplots(figsize=(9, 8.6), dpi=130)
t = [math.radians(a) for a in range(0, 361, 2)]


def clipped_circle(r, **kw):
    pts = [(r * math.cos(a), max(r * math.sin(a), -e.YF_OUT)) for a in t]
    ax.add_patch(Polygon(pts, closed=True, **kw))


def label(x, y, text, tx, ty, **kw):
    ax.annotate(text, (x, y), (tx, ty), fontsize=9, ha="center", va="center",
                arrowprops=dict(arrowstyle="-", color="#555", lw=0.7), **kw)


clipped_circle(e.R_OUT, fc="#efe9d8", ec="#333", lw=1.4)
clipped_circle(e.R_IN, fc="#faf7ee", ec="#999", lw=0.8)
ax.add_patch(Circle((0, 0), e.FRONT_R, fill=False, ec="#bbb", ls=(0, (2, 2)), lw=0.8))
# ring and LEDs (they are in front, under everything else)
ax.add_patch(Circle((0, 0), e.RING_OD / 2, fc="#3a3a3a", ec="none", alpha=.35))
ax.add_patch(Circle((0, 0), e.RING_ID / 2, fc="#faf7ee", ec="none"))
# carrier window for the ring pads
ax.add_patch(Rectangle((-9, -25.6), 18, 11.6, fc="none", ec="#777", ls="--", lw=0.8))
# devkit
ax.add_patch(Rectangle((e.DX0, e.DY0), e.DEV_W, e.DEV_L, fc="#2f6b3c", ec="#123", lw=1, alpha=.85))
xc = (e.DX0 + e.DX1) / 2
ax.add_patch(Rectangle((xc - 9, e.DY1 - 25.5), 18, 25.5, fc="#c9c9c9", ec="#555", lw=.8))       # WROOM can
ax.add_patch(Rectangle((xc - 9, e.DY1 - 6.3), 18, 6.3, fc="#1b1b1b", ec="none"))               # antenna
ax.add_patch(Rectangle((xc - 4, e.DY0 - e.DEV_USB_OUT), 8, 5, fc="#bbb", ec="#555", lw=.8))    # micro-USB
sx, sy, _ = e.SHIFTER; sc = e.DY1 - 6.3 - 8.5
ax.add_patch(Rectangle((xc - sx / 2, sc - sy / 2), sx, sy, fc="#2b4fbf", ec="#123", lw=.8, alpha=.9))
# pins: V5 / G16 sides
for i in range(19):
    y = e.DY0 + (e.DEV_L - 18 * 2.54) / 2 + i * 2.54
    for x in (e.DX0 + 1.3, e.DX1 - 1.3):
        ax.add_patch(Circle((x, y), .45, fc="#d9b44a", ec="none"))
# pigtail
p = e.PXC
prof = [(0, e.PIG_W), (25, e.PIG_W - .9), (e.PIG_RELIEF_START - 5, 11), (e.PIG_RELIEF_START, e.PIG_RELIEF_W), (e.PIG_L, e.PIG_RELIEF_W)]
pts = [(p + w / 2, e.PY0 + y) for y, w in prof] + [(p - w / 2, e.PY0 + y) for y, w in prof[::-1]]
ax.add_patch(Polygon(pts, closed=True, fc="#444", ec="#111", lw=1))
ax.add_patch(Rectangle((p - 6, e.PY1 + .2), 12, 2.7, fc="#7d93b8", ec="#334", lw=.8))            # gate
ax.add_patch(Rectangle((p - e.PIG_JACKET / 2, e.PY1), e.PIG_JACKET, 9, fc="#222", ec="none"))
# capacitor
ax.add_patch(Rectangle((-2, -13), 8, 12, fc="#7a4c8f", ec="#333", lw=.8))
# screw posts and carrier pins
for x, y in e.BOSSES:
    ax.add_patch(Circle((x, y), e.BOSS_D / 2, fc="#d7cfb6", ec="#555")); ax.add_patch(Circle((x, y), 1.7, fc="white", ec="#555"))
for x, y in e.POSTS:
    ax.add_patch(Circle((x, y), 2.2, fc="#7d93b8", ec="#334"))

label(xc, e.DY0 + 12, "ESP32 devkit\n55 × 28\nparts towards ring", xc - 27, -42)
label(xc, e.DY1 - 3, "antenna\n(keep clear)", -42, 41)
label(xc, sc, "level shifter\non the metal can", xc + 10, 47)
label(xc, e.DY0, "micro-USB\n(flashing)", xc - 2, -44)
label(p, e.PY0 + 15, "USB-C pigtail\n13 × 7.6", p + 21, -41)
label(p, e.PY1 + 1.5, "gate + cable tie", p + 25, 22)
label(2, -7, "470 µF cap\n(in ring centre)", 3, -36)
label(-8, -20, "ring pads\nwindow", -47, -12)
label(*e.BOSSES[0], "M2.5 screw\npost", -46, 18)
label(*e.POSTS[0], "pin: holds\nring carrier", -46, 32)
label(e.DX1 - 1.3, e.DY0 + 2, "V5 row", e.DX1 + 5, e.DY0 - 13)
label(e.DX0 + 1.3, e.DY0 + 2, "G16 row", e.DX0 - 9, e.DY0 - 9)
label(e.RING_OD / 2 - 1, 8, "LED ring\n(in front)", 47, 3)
label(0, -e.YF_OUT, f"flat {2 * math.sqrt(e.R_OUT ** 2 - e.YF_OUT ** 2):.0f} mm: both USB ports", 30, -46)
ax.text(0, -51.5, f"Seen from the back, cover off (the devkit shows its underside).  Back Ø {2 * e.R_OUT:.1f}, front Ø {2 * e.FRONT_R:.0f} (dashed), depth {e.D:.1f} mm",
        ha="center", fontsize=10)
ax.set_xlim(-55, 55); ax.set_ylim(-54, 50); ax.set_aspect("equal"); ax.axis("off")
fig.tight_layout()
fig.savefig(Path(__file__).parent / "out" / "layout.png")
