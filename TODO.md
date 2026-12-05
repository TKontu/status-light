# TODO

Details are in [ASSEMBLY.md](ASSEMBLY.md).

## Done (design)

- [x] Firmware: shared config, night light, chore light, offline fallback
- [x] Node-RED flow: palette, schedule, chores, health
- [x] Enclosure: parametric model, STL and STEP, test pieces
- [x] BOM, wiring and assembly guide
- [x] Git repository

## 1. Check the parts

- [ ] Pigtail: 5 V from a USB-C charger with a C-to-C cable? Red is +?
- [x] Measure the pigtail: 13.0 × 7.6, 39 long, strain relief from 31 mm, 8.0 wide
- [ ] Pigtail groove position and cable jacket diameter (optional, the test print shows it)
- [x] Measure the devkit: 55 long, USB +1, board 1.6, can 3.2, trimmed headers under 4
- [x] Ring inside diameter: 34.6
- [x] Ring board 1.6, LEDs 1.6
- [ ] Measure the devkit width; if it is not about 27.9 mm, update `DEV_W` in `cad/enclosure.py` and run it
- [ ] Check [BOM.md](BOM.md): still to get are 3 M2.5 heat-set inserts and 3 M2.5 × 6 countersunk screws, and optionally a 74AHCT125

## 2. Bench

- [ ] Fill in `firmware/secrets.yaml`, flash, check `online` / `offline`
- [ ] Look for LED glitches with the BSS138 shifter; if there are any, use a 74AHCT125
- [ ] Run from the pigtail at full white
- [ ] Import the Node-RED flow, set the broker and the real sleep / wake times (also in `nightlight.yaml`)
- [ ] Unplug test: the last state comes back
- [ ] Broker-off test: the fallback starts after about 10 minutes

## 3. Print and build

- [ ] Pigtail test pieces, wall coupon; adjust the model
- [ ] Tune colours and brightness behind the coupon in a dark room
- [ ] Print the case, assemble, do the final checks
- [ ] Second light (chores): needs a second set of electronics

## Later

- [ ] Button on the chore light to mark a chore done
- [ ] Smaller version with an ESP32-C3 SuperMini
