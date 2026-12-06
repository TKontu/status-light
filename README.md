# Status light

A small WiFi RGB LED status ring in a 3D printed translucent enclosure, powered over USB-C and controlled over MQTT from Node-RED.

One design, several devices, each given a job by Node-RED:

- **Sleep / wake night light** for a child. A faint, dimmable glow that shows whether it is still time to sleep (for example dim amber) or OK to get up (for example soft green).
- **Pending-chore indicator.** A light that is toggled on when a chore is waiting and off when it is done.
- Anything else that fits "a colour and a brightness means something".

The device itself stays simple: it shows the colour, brightness and effect it is told to show. The logic (schedules, chore state) lives in Node-RED.

## Hardware

Parts already on hand:

| Part | Notes |
|---|---|
| AZ-Delivery ESP32-WROOM-32 devkit (38-pin, micro-USB) | WiFi microcontroller. Micro-USB used only for the first flash. Headers already soldered on. |
| WS2812 12-LED ring ("WS2812-12") | 50 mm outside, 34.6 mm inside. Pads DI, 5V, GND, DO on the back. |
| 4-channel bidirectional logic level shifter (BSS138 type) | 3.3 V to 5 V for the LED data line. May be marginal at WS2812 speed, see [ARCHITECTURE.md](ARCHITECTURE.md#24-level-shifting). |
| USB-C female pigtail cable (overmolded socket, 2-wire red/black lead) | 5 V power input, comes out through the flat at the bottom of the case. |
| 5 V power supplies | USB power source. |
| Pin headers, solder, wire | |

The full list, including what to buy, is in [BOM.md](BOM.md).

## Build it

![Exploded view](cad/out/exploded.png)

A round case, 52 mm across at the front and 77.7 mm at the back, 25 mm deep. It has a flat at the bottom where both USB ports come out. Component layout: [cad/out/layout.png](cad/out/layout.png).

1. Test the pigtail, measure the parts and print the small test pieces ([ASSEMBLY.md](ASSEMBLY.md), section 1).
2. Wire it on the bench and flash it ([firmware/](firmware/README.md)).
3. Import the flow ([node-red/](node-red/README.md)).
4. Print the case ([cad/](cad/README.md)) and assemble.

## Contents

| Path | What |
|---|---|
| [BOM.md](BOM.md) | Parts, hardware, printed parts |
| [ASSEMBLY.md](ASSEMBLY.md) | Wiring and step-by-step build |
| [docs/schematic/](docs/schematic/README.md) | Schematic: KiCad, PDF, PNG |
| [firmware/](firmware/README.md) | ESPHome configuration |
| [node-red/](node-red/README.md) | Node-RED flow |
| [cad/](cad/README.md) | Parametric enclosure, STL and STEP |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Design and reasons |
| [TODO.md](TODO.md) | What is left to do |

## Tools

| For | Install | Checked with |
|---|---|---|
| Firmware | `pip install esphome` | ESPHome 2026.11.2, both lights compile |
| Case | `pip install cadquery pillow matplotlib` | CadQuery 2.8 |
| Flow test | Node.js, then `cd node-red && npm install && npm test` | Node-RED 5.0.10, Node.js 22 |
| Schematic | KiCad 9 (`kicad-cli`), optional `pip install pymupdf` for the PNG | KiCad 9.0.9 |

## Status

Designed, not built. Everything has been checked in software only:

- **Firmware:** both lights compile.
- **Node-RED flow:** 18 end-to-end checks pass against a real Node-RED with a local test broker.
- **Schematic:** KiCad's electrical rules check finds no problems, and its netlist matches the intended wiring, connection by connection.
- **Case:** the script checks that every part is a single valid solid and that nothing collides, including while closing.

All sizes are caliper-measured except the devkit width (27.9 mm), the pigtail's groove position and cable diameter, and the level shifter, which come from photos. Print the test pieces before the full case.
