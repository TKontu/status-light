# Architecture

Items marked **(estimate)** are guesses that must be checked on the real parts. Items marked **(decision)** are recommendations that can still be changed.

## 1. System overview

```
 Node-RED ──MQTT──> broker <──WiFi/MQTT──> Status light (ESP32 + WS2812 ring)
 (schedules,           (Mosquitto)          shows colour / brightness / effect,
  chore state,                              reports state and online/offline
  dashboard)
```

- **Node-RED owns the logic.** It decides what each light should show and when (sleep/wake schedule, chore toggles).
- **The device is a dumb, reliable display.** It applies light commands, publishes its state, and announces online/offline.
- **One firmware for all devices.** Each device differs only by its name (`nightlight`, `chores`, ...), which sets its MQTT topics.

## 2. Hardware

### 2.1 Block diagram

```
USB-C pigtail red ─5V─┬───────────────> ESP32 devkit  V5 (5V) pin
                      │                   │ 3V3 out
                      │                   ├──> level shifter LV
                      ├──> level shifter HV
                      ├──[cap 470µF]──┐
                      └──> ring 5V     │
USB-C pigtail black ── GND, common to all ┘

ESP32 GPIO16 ──[330Ω]──> shifter LV1 ── HV1 ──> ring DI
ring DO: unused (could chain a second ring later)
```

### 2.2 Wiring table

The schematic is in [docs/schematic/](docs/schematic/README.md).

| From | To | Notes |
|---|---|---|
| USB-C pigtail red wire (VBUS) | 5 V rail | Check the colours with a meter before soldering. |
| USB-C pigtail black wire (GND) | GND rail | |
| 5 V rail | ESP32 `V5` pin | Powers the devkit through its regulator. |
| 5 V rail | Ring `5V` pad | Keep this wire short and reasonably thick (e.g. 24 AWG or heavier). |
| 5 V rail | Shifter `HV` | |
| ESP32 `3V3` | Shifter `LV` | |
| GND rail | ESP32 GND, ring GND, shifter GND (both sides) | One common ground. |
| ESP32 `GPIO16` | 330 Ω resistor, then shifter `LV1` | Resistor damps ringing on the data line. |
| Shifter `HV1` | Ring `DI` | |
| Capacitor 220 to 1000 µF | Across ring 5V / GND, at the ring | Protects the first LED from inrush. Mind polarity. |

**GPIO choice (decision):** GPIO16. Any plain output works; avoid the ESP32 strapping pins (GPIO0, 2, 5, 12, 15) and input-only pins (GPIO34 to 39).

### 2.3 Power

- 12 × WS2812 at full white draw up to about 60 mA each, so about **0.72 A worst case**, plus about 0.1 to 0.25 A for the ESP32 with WiFi. Total about 1 A peak.
- Status use is far below this. The firmware also limits the ring to an estimated 500 mA (`power_estimation`), so a weak USB supply doesn't brown out.
- **USB-C CC resistors (power input is a USB-C female pigtail):** a USB-C charger with a C-to-C cable only switches on 5 V if the socket has 5.1 kΩ pull-downs from CC1 and CC2 to GND. The pigtail has only two wires out (red, black), so the CC pins can't be reached from outside: either the resistors are inside the overmold, or they are missing.
  - Power-only pigtails sold for "5 V DC" usually have them, but cheap ones sometimes don't (estimate, not confirmed for yours).
  - **Test before building:** plug the pigtail into a USB-C charger with a C-to-C cable and measure red to black. About 5 V means the resistors are there. 0 V means they're missing.
  - If they're missing: use only a USB-A charger with an A-to-C cable (these always supply 5 V), or swap to a pigtail or breakout board that has them. Cutting into the overmold to add resistors isn't practical.
  - Note: with C-to-C you also get no more than 5 V. No charger will raise the voltage without a PD controller, so the ring and ESP32 are safe.
- **Do not plug in micro-USB and USB-C at the same time** unless you have confirmed the devkit has a diode between USB 5V and the `V5` pin (estimate: many devkits do, not confirmed for this board). Flash before closing the enclosure, then use OTA.
- Optional: a 1 A polyfuse on VBUS.

### 2.4 Level shifting

WS2812 data runs at 800 kHz. At 5 V supply the LED wants a logic high of at least about 0.7 × 5 V = 3.5 V, and the ESP32 outputs 3.3 V. Options, in order of preference:

1. **74AHCT125 (or 74HCT245 / SN74AHCT1G125) buffer, powered at 5 V.** Fast, cheap, the standard fix. Recommended if you're buying anything. (decision)
2. **The BSS138 bidirectional shifter you already have.** These use 10 kΩ pull-ups on the high side, which gives slow rising edges. At 800 kHz this often works with short wires but can glitch (flicker, wrong colours, first LED stuck). Fine to try first; replace if you see glitches.
3. **Diode trick, no shifter.** Feed the ring through a silicon diode (e.g. 1N4001, about 0.7 V drop) so it runs at about 4.3 V; the threshold drops to about 3.0 V and 3.3 V data is accepted. Costs a little brightness, which doesn't matter here.
4. **Direct 3.3 V data.** Out of spec but often works with a short (< 10 cm) wire. OK for bench tests only.

Wire lengths inside the enclosure are a few centimetres, so options 2 to 4 have a good chance of working. Test on the bench before deciding.

### 2.5 Part sizes

Caliper-measured unless marked "photo". Photo sizes are scaled with the caliper and the 2.54 mm pin pitch, about ±0.5 mm. All are set at the top of `cad/enclosure.py`.

| Part | Size | Consequence |
|---|---|---|
| Ring | 50 mm outside, 34.6 mm inside (measured) | LEDs reach the rim, so it is held from behind. Leftover break-off tabs must be filed off. |
| Devkit | 55 mm long (measured), 27.5 to 28 mm wide (photo), micro-USB sticks out 1 mm, board 1.6 mm, metal can 3.2 mm | Sets the case length |
| Devkit headers | **already soldered on**, plastic about 3.2 mm | Trim the pins to under 4 mm below the board; 4 mm is reserved |
| USB-C pigtail | 13.0 wide × 7.6 thick, 39 long to the plain cable, ribbed strain relief from 31 mm, 8.0 wide (measured). Groove about 9 mm behind the face (photo). | Sets the channel and the case width |
| Level shifter | about 13 × 15.5 mm (photo) | Sits on the ESP32's metal can |

Optional future change: an ESP32-C3 "SuperMini" style board (about 22 × 18 mm) would allow a much smaller round case.

## 3. Firmware

### 3.1 Choice: ESPHome over plain MQTT (decision)

| Option | Pros | Cons |
|---|---|---|
| **ESPHome** (recommended) | YAML config, one file per device, kept in version control. Native MQTT without Home Assistant. JSON light commands with brightness, colour, transitions, effects. Gamma and current limiting built in. OTA updates. Can run a local fallback (e.g. a time-based schedule via SNTP) if the broker is down. | Needs an ESPHome install (pip or Docker) to compile. MQTT topic names follow ESPHome's pattern. |
| WLED | Flash from a browser, no compiling. Lots of effects, web UI, presets, nightlight timer, MQTT built in. | Fixed MQTT topics and payloads. Many features you won't use. Less suited to per-device custom fallback logic. A good quick-start if you want something working today. |
| Custom Arduino / PlatformIO (FastLED or NeoPixelBus + PubSubClient) | Full control of topics and behaviour. | Most work: you write WiFi reconnect, MQTT, OTA, persistence and gamma yourself. |

ESPHome wins because the logic stays in Node-RED, the device config is small and repeatable, and the night light can keep working sensibly if WiFi or the broker goes down at 3 AM.

### 3.2 Configuration

The real configuration is in [firmware/](firmware/README.md): `common.yaml` for all lights, plus one small file per device. Choices worth knowing:

- `reboot_timeout: 0s` for WiFi and MQTT. ESPHome otherwise reboots every 15 minutes while the network is down.
- `power_estimation` with `max_current_ma: 500` as the current limit.
- Effects `one`, `three` and `six` light only some LEDs, through the same command topic as everything else.

### 3.3 Faint light at night

- WS2812s have 8-bit channels, so the lowest step (1/255) is still visible in a dark room. To go dimmer, **light fewer LEDs** with the effects `one`, `three` or `six`.
- Gamma is 2.0 instead of the default 2.8. Even so, a low brightness loses the weaker colour channels: the whole ring at brightness 20 shows amber as red. Fewer LEDs at a higher brightness keep the colour.
- Warm colours (red / amber) at night are commonly recommended for sleep. Light through the PETG wall dims and softens it further.

## 4. MQTT

### 4.1 Topic layout

Base: `statuslight/<device>/` where `<device>` is `nightlight`, `chores`, and so on.

| Topic | Direction | Payload | Retain |
|---|---|---|---|
| `statuslight/<device>/status` | device → | `online` / `offline` (birth / last will) | yes |
| `statuslight/<device>/light/ring/command` | → device | JSON light command, see below | **yes** (decision) |
| `statuslight/<device>/light/ring/state` | device → | JSON current state | yes |
| `statuslight/<device>/sensor/wifi_signal/state` | device → | dBm | no |
| `statuslight/<device>/debug` | device → | logs | no |

These follow ESPHome's MQTT naming, so they need no custom code.

**Retained commands (decision):** Node-RED publishes commands with `retain: true`. After a power cut or reboot the device reconnects, receives the last command, and shows the right state without Node-RED doing anything.

### 4.2 Command payload

```json
{
  "state": "ON",
  "brightness": 80,
  "color": { "r": 255, "g": 90, "b": 0 },
  "transition": 3,
  "effect": "None"
}
```

- `effect`: `None`, `one`, `three`, `six` or `pulse`. `transition` only works with `None`.
- `brightness` is 0 to 255. Omit any field you don't want to change.
- `{"state":"OFF"}` turns it off.

### 4.3 Meanings (start values, tune by eye)

| Device | Meaning | Colour | Brightness | Effect |
|---|---|---|---|---|
| nightlight | Keep sleeping | deep amber `255,60,0` | 70 | `three` |
| nightlight | OK to get up | green `0,255,40` | 80 | `None` |
| nightlight | Daytime | off | | |
| chores | Chore pending | blue `0,80,255` | 140 | `None` (or `pulse`) |
| chores | No chores | off | | |

They live in the **Palette** node in Node-RED. The night light's fallback has its own copy in `nightlight.yaml`.

## 5. Node-RED

The flow is in [node-red/](node-red/README.md): palette, night-light schedule with manual override, chores and health alerts, using built-in nodes only.

- **Schedule:** worked out from the clock every minute instead of fired at fixed times, so it is right after a restart too.
- **Chores:** each chore is a retained topic, `home/chores/<chore>` = `pending` or `done`. The light is on while any is pending.

### 5.1 On-device fallback (night light only)

After 10 minutes without the broker, the night light follows a built-in schedule using SNTP time. When the broker returns, its retained command takes over again.

## 6. Enclosure

FDM printed in translucent PETG, as small as the parts allow.

### 6.1 Layout

Round and tapered, modelled in [cad/enclosure.py](cad/README.md):

- **Front:** 52 mm across, just over the 50 mm ring.
- **Cone:** widens at 42° to the back diameter, then a short straight section at the back.
- **Back:** 77.7 mm across, set by the devkit and pigtail side by side (the smallest circle around them).
- **Flat at the bottom:** 49 mm wide. Both USB ports come out here, and the light can stand on it.
- **Depth:** 25.0 mm.

From front to back:

| Layer | Depth |
|---|---|
| Front wall | 0.64 mm (4 layers of 0.16), the same for every light |
| LEDs to front wall | 3.4 mm, with a 0.64 mm diffuser ring 1.2 mm in front of the LEDs |
| LEDs and ring board | 3.2 mm |
| Ring carrier plate | 2 mm |
| Wiring and level shifter | 5 mm |
| Devkit: parts, board, trimmed headers | 3.2 + 1.6 + 4 mm |
| Back cover | 2 mm |

- The ring is taped to a carrier plate. Its edge follows the cone, so the cone holds it, the screw posts key its rotation, and three pins on the cover hold it in place. Nothing stands between the LEDs and the front.
- The devkit clips onto the back cover, and the pigtail lies beside it.
- The cover pushes straight on and is held by three M2.5 screws into heat-set inserts.
- The micro-USB opening is for emergency flashing. Like the pigtail's, it is a notch open to the back edge, so the shell has no overhang to print there; a tab on the back cover closes its top. Set `USB_SLOT = False` to leave it out.
- Option: putting the pigtail **under** the devkit, between its header rows, would shrink the back to about 70 mm across, but make the case about 5 mm deeper.

### 6.2 Light output: openings vs through the wall

| | A. Openings for each LED | B. Light through the wall |
|---|---|---|
| Look | 12 bright dots, crisp | Soft even glow or a soft ring |
| Brightness | Brightest, good in daylight | Dimmer, depends on wall thickness |
| Night-light use | Can be too pointy and glaring | Gentle, naturally dimmer, good for a child |
| Print | Needs alignment between holes and LEDs | Simplest, no alignment |
| Robustness | Dust gets in, LEDs exposed to fingers | Closed, cleanable, child-safe |

**Recommendation (decision): B, light through the wall.**

- Front wall 0.64 mm (4 layers of 0.16), printed flat on the bed as solid layers, the same for every light. Brightness is set in software, so the chore light can be bright and the night light faint. The test coupon compares 3 to 6 layers (0.48 to 0.96 mm).
- To keep the case flat, the LEDs are only 3.4 mm from the front wall. A separate 0.64 mm printed diffuser ring sits in that space with air on both sides, so the light is spread twice. Two thin layers with air between diffuse better than one wall at the same distance. If dots still show, raise `GAP` in `cad/enclosure.py`: each mm makes the case 1 mm deeper. Try the diffuser in the wall coupon first.
- Natural / "clear" PETG diffuses well when printed; slower and hotter printing makes it clearer, faster and cooler makes it more milky. A textured build plate gives the front a frosted, more diffusing face.
- Optional: print the body in opaque PETG and only the front in translucent PETG, so light only leaves at the front and the back doesn't glow.

### 6.3 USB-C pigtail mounting

- The whole overmold passes through the wall and sits flush with the outside. If only the metal shell did, the cable's plug would hit the wall and not seat fully.
- **Pushing in** is taken by a gate behind the ribbed strain relief.
- **Pulling out** is taken by a cable tie around the jacket behind the same gate, helped by two small ribs in the overmold's groove.
- The edge of the wall notch squeezes the soft overmold by 0.25 mm when the cover closes.
- The flanged USB-C port is no longer needed. Keep it as a spare.

## 7. Open points

- Devkit width (27.9 mm, photo estimate).
- Whether the pigtail has CC resistors (charger test, section 2.3).
- Whether the BSS138 shifter is reliable on the bench.
- Broker address and login, and the child's real sleep and wake times.
