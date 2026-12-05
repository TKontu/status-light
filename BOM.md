# Bill of materials

Quantities are for **one light**. Double them for the night light plus the chore light.

## Electronics

| # | Part | Qty | Have it? | Notes |
|---|---|---|---|---|
| 1 | AZ-Delivery ESP32 devkit, 38-pin, ESP32-WROOM-32, micro-USB | 1 | yes (1 in photos) | Headers are already soldered on; the pins get trimmed, see ASSEMBLY.md |
| 2 | WS2812 ring, 12 LEDs, 50 mm ("WS2812-12") | 1 | yes (1 in photos) | File off the break-off tabs first |
| 3 | 4-channel BSS138 level shifter, about 13 × 15.5 mm | 1 | yes (1 in photos) | Try this first |
| 4 | USB-C female pigtail, 2-wire | 1 | yes (1 in photos) | **Test it with a C-to-C cable** (ARCHITECTURE 2.3) |
| 5 | Resistor 330 Ω (up to 470 Ω), 1/4 W | 1 | yes (spares) | Data line |
| 6 | Electrolytic capacitor, 220 to 1000 µF, **max 8 × 12 mm** | 1 | yes (spares) | Any 220 to 1000 µF, 6.3 V or more, works. Choose one no bigger than 8 × 12 mm; a 220 µF is usually smaller |
| 7 | USB supply, 5 V, 1 A or more, and cable | 1 | yes | |
| 8 | Optional: 74AHCT125 (DIP-14 or SO-14) | 1 | buy if needed | Replaces #3 if the LEDs glitch |
| 9 | Optional: polyfuse, 1 A hold | 1 | buy | In series with the red wire |

## Mechanical

| # | Part | Qty | Notes |
|---|---|---|---|
| 10 | Heat-set insert M2.5, about 3.5 mm outside, 4 to 5 mm long | 3 | Hole is 3.4 mm: check the insert's datasheet, change `INSERT_D` if needed |
| 11 | Countersunk screw M2.5 × 6 | 3 | Back cover |
| 12 | Cable tie, 2.5 mm wide | 1 | Stops the pigtail being pulled out |
| 13 | Double-sided foam tape, 1 mm | about 5 cm | Ring to carrier, shifter to ESP32 module |
| 14 | Wire: 24 AWG red/black, 28 AWG for data | about 30 cm | |
| 15 | Heat shrink, Kapton tape | some | |

## Printed parts (PETG)

| File in `cad/out/` | Qty | Material | Solid weight |
|---|---|---|---|
| `front_shell.stl` | 1 | translucent / natural PETG | 17 g |
| `ring_carrier.stl` | 1 | white PETG (reflects light forward) | 5 g |
| `diffuser.stl` | 1 | white or natural PETG | 1 g |
| `back_cover.stl` | 1 | any PETG | 14 g |
| `test_pigtail_cover.stl`, `test_pigtail_shell.stl` | 1 each, once | any PETG | 5 g |
| `test_wall_coupon.stl` | 1, once | the translucent PETG | 5 g |

Weights are for solid parts at about 1.27 g/cm³. Print settings are in [cad/README.md](cad/README.md#printing).

## Tools

Soldering iron (also sets the inserts), flush cutters, multimeter, caliper, small file, hot glue (optional).
