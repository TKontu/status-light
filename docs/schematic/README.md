# Schematic

![Schematic](statuslight.png)

| File | What |
|---|---|
| `statuslight.pdf`, `statuslight.svg`, `statuslight.png` | The schematic to read or print |
| `statuslight.kicad_sch` + `.kicad_pro`, `statuslight.kicad_sym`, `sym-lib-table` | KiCad 9 project, with its own symbol library |
| `build.py` | Generates all of the above, and checks them |

```
python3 docs/schematic/build.py
```

`build.py` holds the intended wiring as a list of nets. It writes the schematic, then checks it with KiCad:

1. **Electrical rules check (ERC):** it must report nothing. Every unused pin carries a no-connect flag, so a pin left open by mistake shows up.
2. **Netlist:** it exports KiCad's netlist and compares every net, pin by pin, with the intended list. Any missing, extra or misplaced connection fails the build.

Change the wiring in `build.py`, not in KiCad: the schematic is regenerated each time.

## Nets

| Net | Connects |
|---|---|
| +5V | J1 VBUS (red), U1 V5 (L1), U2 HV, LED1 5V, C1 + |
| GND | J1 GND (black), U1 GND (L6), U2 GND (both sides), LED1 GND, C1 − |
| +3V3 | U1 3V3 (L19) → U2 LV (U1's 3.3 V output powers the shifter's low side) |
| DATA_3V3 | U1 G16 (R8) → R1 |
| DATA_R | R1 → U2 LV1 |
| DATA_5V | U2 HV1 → LED1 DI |

U1's pins are numbered by row and position from the USB end: `L` is the row with V5, `R` the row with G16, matching the printing on the AZ-Delivery board. U2's pin numbers follow the common BSS138 board layout (LV1 LV2 LV GND LV3 LV4 / HV1 HV2 HV GND HV3 HV4). Go by the names printed on your board.
