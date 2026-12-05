#!/usr/bin/env python3
"""Preview images of the enclosure -> cad/out/*.png   (python3 cad/render.py)"""
from pathlib import Path
import numpy as np
from PIL import Image
import enclosure as e

OUT = Path(__file__).parent / "out"
COL = dict(diffuser=(.97, .97, .97), shell=(.95, .93, .85), carrier=(.85, .85, .85), cover=(.55, .68, .85), ring=(.15, .15, .15),
           devkit=(.1, .4, .2), pigtail=(.3, .3, .3), shifter=(.15, .25, .8), capacitor=(.55, .3, .6))


def shot(name, items, direction, up, size=(1100, 900)):
    """Tiny orthographic z-buffer renderer, so no OpenGL is needed. `direction` points at the camera."""
    ss = 2; w, h = size[0] * ss, size[1] * ss
    d = np.array(direction, float); d /= np.linalg.norm(d)
    r = np.cross(up, d); r /= np.linalg.norm(r); u = np.cross(d, r)
    M = np.array([r, u, d]); light = np.array([-.35, .5, .8]); light /= np.linalg.norm(light)
    meshes = []
    for shape, col, _ in items:
        v, t = shape.val().tessellate(0.05, 0.2)
        meshes.append((np.array([q.toTuple() for q in v]) @ M.T, np.array(t), np.array(col)))
    allv = np.vstack([m[0] for m in meshes]); lo, hi = allv.min(0), allv.max(0)
    k = 0.92 * min(w / (hi[0] - lo[0]), h / (hi[1] - lo[1])); c = (lo + hi) / 2
    img = np.ones((h, w, 3)); zb = np.full((h, w), -1e9)
    for v, t, col in meshes:
        p = np.c_[(v[:, 0] - c[0]) * k + w / 2, h / 2 - (v[:, 1] - c[1]) * k, v[:, 2]]
        for tri, tv in zip(p[t], v[t]):
            n = np.cross(tv[1] - tv[0], tv[2] - tv[0]); ln = np.linalg.norm(n)
            x0, y0 = np.maximum(np.floor(tri[:, :2].min(0)).astype(int), 0)
            x1, y1 = np.ceil(tri[:, :2].max(0)).astype(int) + 1
            (ax, ay, az), (bx, by, bz), (cx, cy, cz) = tri
            den = (by - cy) * (ax - cx) + (cx - bx) * (ay - cy)
            if ln < 1e-12 or abs(den) < 1e-9:
                continue
            n = n / ln; n = n if n[2] > 0 else -n
            X, Y = np.meshgrid(np.arange(x0, min(x1, w)) + .5, np.arange(y0, min(y1, h)) + .5)
            l1 = ((by - cy) * (X - cx) + (cx - bx) * (Y - cy)) / den
            l2 = ((cy - ay) * (X - cx) + (ax - cx) * (Y - cy)) / den
            l3 = 1 - l1 - l2; z = l1 * az + l2 * bz + l3 * cz
            zs = zb[y0:y0 + X.shape[0], x0:x0 + X.shape[1]]
            m = (l1 >= -1e-6) & (l2 >= -1e-6) & (l3 >= -1e-6) & (z > zs)
            zs[m] = z[m]
            img[y0:y0 + X.shape[0], x0:x0 + X.shape[1]][m] = col * (.35 + .65 * max(0, n @ light))
    edge = np.zeros((h, w), bool)
    edge[1:] |= abs(np.diff(zb, axis=0)) > .6; edge[:, 1:] |= abs(np.diff(zb, axis=1)) > .6
    img[edge] *= .45
    img = img.reshape(size[1], ss, size[0], ss, 3).mean((1, 3))
    Image.fromarray((img * 255).clip(0, 255).astype("uint8")).save(OUT / name)


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    p = dict(shell=e.shell(), diffuser=e.diffuser(), carrier=e.carrier(), cover=e.cover(), **e.components())
    it = lambda names, dz={}, op={}: [(p[n].translate((0, 0, dz.get(n, 0))), COL[n], op.get(n, 1)) for n in names]
    shot("cover_loaded.png", it(["cover", "devkit", "pigtail", "shifter"]), (-.5, -.9, -1.2), (0, 0, -1))
    shot("cover_empty.png", it(["cover"]), (.5, -.9, -1.2), (0, 0, -1))
    shot("shell_inside.png", it(["shell"]), (-.4, -.8, 1.2), (0, 0, 1))
    shot("carrier_ring.png", it(["carrier", "ring"]), (-.3, -.6, -1.2), (0, 1, 0))
    shot("exploded.png", it(list(p), dict(diffuser=15, ring=35, carrier=50, capacitor=58, shifter=85, devkit=85, pigtail=85, cover=95)),
         (1, -1, .55), (0, 0, 1), (900, 1300))
    shot("closed_bottom.png", it(["shell", "cover", "pigtail", "devkit"]), (.5, -1.3, .6), (0, 0, 1))
    half = e.box(e.PXC, 99, -99, 99, -9, 99)
    shot("section_pigtail.png", [(p[n].intersect(half), COL[n], 1) for n in ("shell", "diffuser", "carrier", "cover", "pigtail", "ring")],
         (-1, 0, 0), (0, 0, 1))
