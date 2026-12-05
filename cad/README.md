# Enclosure

`enclosure.py` is the source (CadQuery). `out/` holds the STL (already in print orientation), STEP and preview images.

```
pip install cadquery pillow matplotlib
python3 cad/enclosure.py     # parts + collision check
python3 cad/render.py        # preview images
python3 cad/layout.py        # labelled layout drawing
```

![Exploded view](out/exploded.png)

![Layout seen from the back](out/layout.png)

Round, tapered: **52 mm across at the front** (just over the ring), widening in a cone to **77.7 mm at the back**, 25.0 mm deep. The bottom has a flat, 49 mm wide, where both USB ports come out; the light can stand on it.

The back diameter is set by the devkit and the pigtail lying side by side. The script fits the smallest circle around them and places the screws and pins in the free spaces.

## Printing

PETG, 0.4 mm nozzle, **0.16 mm layers**, 3 perimeters, **no supports**. Print the files as they lie. The front wall and diffuser are exactly 4 layers (0.64 mm); if you use another layer height, set `FRONT` and `DIFF_T` to a multiple of it.

For the light-carrying parts (front shell, diffuser) in transparent PETG:

- **Build plate:** a textured plate gives the front a frosted face that diffuses well. A smooth plate gives a glossy, clearer face.
- **Top and bottom pattern:** concentric looks best on round parts. Lines show as stripes in the glow.
- **Infill:** 100 %, so no infill pattern shows through.
- **Testing:** the wall coupon shows the effect of each setting. Print it with the same settings as the shell.

Per part:

- **Front shell:** front face down. The cone overhangs 42° from vertical: printable without supports, but near the limit, so print the shell slowly with good cooling. Both port openings are notches open to the back edge, so there are no bridges. Its front is 0.64 mm (`FRONT`), the same for every light; each light's brightness is set in software. Light also comes through the cone, so the sides glow softly; the three screw posts may show as faint darker stripes.
- **Back cover:** outside face down. The devkit clips are thin, so print them slowly.
- **Ring carrier:** white, arcs up.
- **Diffuser:** white or natural PETG, flat side down, feet up. Four 0.16 mm layers, 100 % infill, concentric pattern.

## Parts

| File | What | Print |
|---|---|---|
| `front_shell` | Cone with the front wall, screw posts with inserts, diffuser pads | translucent PETG, front down |
| `diffuser` | 0.64 mm ring over the LEDs, feet between the LEDs | white or natural PETG, flat side down |
| `ring_carrier` | Plate the ring is taped to; rests on the cone | white PETG, arcs up |
| `back_cover` | Holds the devkit (clips) and the pigtail (channel, gate); a tab closes the top of the micro-USB notch; 3 screws | any PETG, outside down |
| `test_pigtail_cover` + `test_pigtail_shell` | Just the pigtail channel and wall notch, to check the fit | once |
| `test_wall_coupon` | Cup over the ring with 3 / 4 / 5 / 6 layer quarters and diffuser pads | once, same settings as the shell |
| `assembly.step` | Everything assembled, with the components, for CAD viewers | - |

## Where the dimensions come from

Marked at the top of `enclosure.py`: `[M]` caliper-measured, `[P]` scaled from the photos (about ±0.5 mm), `[E]` estimated. Everything that sets the size is measured except the devkit width (`DEV_W`, 27.9 mm). The script checks every change for collisions.

## Checks the script runs

- Every printed part is one valid solid.
- No part or component overlaps another. The only allowed overlap is the 0.25 mm squeeze on the pigtail.
- The cover, with the devkit and pigtail on it, can be pushed straight in without hitting anything.
