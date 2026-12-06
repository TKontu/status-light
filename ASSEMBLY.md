# Assembly

## 1. Before printing the case

1. **Pigtail test.** USB-C charger, C-to-C cable, measure red to black. About 5 V: good. 0 V: use an A-to-C cable with a USB-A supply.
2. **Check the remaining photo sizes**, marked `[P]` at the top of `cad/enclosure.py`. The one that matters is the devkit width, `DEV_W`. Change the numbers and run `python3 cad/enclosure.py`; it stops with an error if anything collides.
3. Print `test_pigtail_cover` and `test_pigtail_shell`, and check that the pigtail fits and the socket face is flush.
4. Print `test_wall_coupon` and `diffuser`. Place the coupon over the lit ring, first without and then with the diffuser on the ring (its feet go between the LEDs). The coupon's quarters are 3 / 4 / 5 / 6 layers of 0.16 mm (0.48 to 0.96 mm), marked by 1 to 4 notches on the rim. The case uses 4. If dots still show, raise `GAP` or `FRONT` in `cad/enclosure.py`.

## 2. Wiring

Power only from the USB-C pigtail **or** micro-USB, never both.

![Schematic](docs/schematic/statuslight.png)

The full schematic is [docs/schematic/statuslight.pdf](docs/schematic/statuslight.pdf); the KiCad source is in [docs/schematic/](docs/schematic/README.md). Below is the same circuit as a wiring sketch.

```
pigtail red ───┬── devkit V5
   (+5 V)      ├── shifter HV
               └── ring 5V ──┐
                          [470 µF, + to 5V]
pigtail black ─┬── ring GND ─┘
   (GND)       ├── shifter GND (both sides)
               └── devkit GND

devkit 3V3 ───── shifter LV
devkit G16 ──[330 Ω]── shifter LV1 │ HV1 ── ring DI        ring DO: not used
```

Devkit pins, parts side up, USB end towards you (see also [cad/out/layout.png](cad/out/layout.png)):

- **Left row:** `V5` is the pin nearest the USB end. `GND` is the 6th from that end, `3V3` is the far end.
- **Right row:** `G16` is the 8th pin from the USB end.
- Use the printed names as the final word, and **don't use `CMD`** (next to `V5`). Some boards print it as GND, but it isn't ground.

Using a 74AHCT125 instead: VCC to 5 V, GND to GND, 1OE to GND, 1A from G16, 1Y through the 330 Ω to DI. Tie the unused inputs to GND and the unused OE pins to 5 V.

## 3. Bench test

Wire it loosely, flash over micro-USB (`firmware/README.md`), then run it from the pigtail. Check the colours, look for flicker, and let it run for an evening **before** anything goes in the case.

## 4. Prepare the parts

1. Ring: snap or file off the leftover break-off tabs, outside and inside, so the ring sits flat between the carrier's arcs. Wipe off the dust.
2. Devkit: cut the header pins off just below the black or yellow plastic. Plastic plus stubs must stay under **4 mm** below the board. Wear eye protection. Solder wires to the solder blobs on top, or to the stubs.
3. Press the three M2.5 inserts into the three posts inside the front shell, flush or slightly below.
4. Pigtail: cut the lead to about 8 cm. Strip the outer jacket to about 10 mm past the ribbed strain relief.

## 5. Put it together

1. Solder three 8 cm wires to the ring pads (DI, 5V, GND), and the capacitor across 5V and GND. Mind its polarity.
2. Tape the ring to the carrier, between the four arcs, with the pads over the rectangular window. Lay the capacitor in the open middle and fix it with a dab of hot glue.
3. Lay the diffuser in the front of the shell, flat side towards the front, against the six small pads. Then drop the carrier into the shell, LEDs towards the front, window towards the flat side. Turn the ring so the diffuser's feet land between the LEDs. The carrier rests on the cone and fits only one way round, between the three posts. No screws: the cover's three pins hold it.
4. Press the pigtail into its channel in the back cover: the groove in the overmold clicks over the small ribs, and the strain relief sits against the gate. Put the **cable tie** tightly around the jacket on the far side of the gate, and trim it.
5. Devkit: parts up, USB end on the same side as the pigtail socket. Tuck the edge beside the pigtail under its hooks, then press the other edge down until the clips snap.
6. Insulate the shifter with Kapton and tape it on the metal ESP32 can. Keep it and all wires off the black antenna area at the end of the board.
7. Finish the soldering and check 5 V to GND for a short **before** plugging in.
8. Power up once while open. Then push the cover straight on and fit the three M2.5 screws.

To open: remove the three screws and lift the cover.

## 6. Final checks

- Full white for 10 minutes: no flicker or reboots, case only warm.
- Plug and unplug the USB-C cable 10 times: the socket doesn't move.
- Update the firmware over WiFi once with the case closed.
- Unplug and replug: the last state comes back.
