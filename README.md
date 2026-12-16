# Dryer Power Monitor

ESPHome split-phase power monitor for a 240 V electric dryer:
ESP32-S3-WROOM-1 (N8R2) dev kit + 2x Peacefair PZEM-004T-100A v3.0.

Replaces the old `esp8266-dryer` (NodeMCU + ADS1115 + bare CTs), which had
no input bias (half-wave sampling), ~20 samples/s on a 60 Hz signal, and a
dead L2 channel that hid the heating element entirely.

## Why two PZEMs

The dryer motor is 120 V (L1–N); the heating element is 240 V (L1–L2).
One PZEM per leg, each measuring that leg-to-neutral voltage and current,
gives correct real power for both loads. One PZEM on 240 V with a single CT
would double-count the motor.

## Boards

| Board | Firmware | Enclosure |
|---|---|---|
| **V2.1** (current): `hardware/monitor-v2.1/`, with relay and I2C ports | `firmware/dryer-power-v2.1.yaml` | `enclosure/fusion/monitor-v2.1-final-*` |
| V1.2: `hardware/monitor-v1/` | `firmware/dryer-power.yaml` | `enclosure/monitor-v1-*` |

The rest of this page describes V1.2 unless it says otherwise; V2.1's pins, parts and milling notes are in
[its own README](hardware/monitor-v2.1/README.md).

## Wiring

| Signal | GPIO (monitor-v1) | GPIO (pzem-carrier) | PZEM |
|---|---|---|---|
| L1 TX → PZEM RX | 42 | 14 | L1 `RX` |
| L1 RX ← PZEM TX | 41 | 7 | L1 `TX` |
| L2 TX → PZEM RX | 47 | 13 | L2 `RX` |
| L2 RX ← PZEM TX | 21 | 15 | L2 `TX` |
| I2C SDA / SCL | 12 / 11 | 4 / 5 | (BME280s, LIS3DH) |
| LIS3DH INT1 / INT2 | 10 / 9 | – | |
| 1-Wire | 13 | 6 | (DS18B20s) |
| PZEM VCC | 3V3 | 5Vin | both `5V` pins |
| GND | GND | GND | both `GND` |

Pins are `substitutions` at the top of `firmware/dryer-power.yaml`
(defaults = monitor-v1). monitor-v1 takes the devkit components up, antenna over the
top edge: seen from above the devkit's J1 row (3V3 … 5V GND) is on the left and its J3
row (GND TX RX 1 2 42 …) on the right. The PZEM UARTs come off J3, the sensor bus and
1-Wire off J1 (pins 15–19). Before 2026-12-07 the board had the two rows swapped
(mirrored); the interim pzem-carrier has the same mirror, so check it before use.

Each PZEM on its own UART, so both stay at the factory Modbus address.
Avoided: GPIO0/3/45/46 (strapping), 19/20 (native USB), 43/44 (UART0 → CH343).

**Level shifting.** The PZEM's TTL side is a pair of PC817 optocouplers
referenced to its `5V` (VCC) pin; the metering chip itself runs off mains.
monitor-v1 powers that pin from the devkit's **3V3**, so both lines swing
0–3.3 V and wire straight to GPIOs, no shifting (below Peacefair's 5 V spec;
common practice, verify on the bench). The interim pzem-carrier keeps 5 V and
uses a 2N3904 low-side driver (TX, `tx_inverted: "true"`) and a BAT85 + 10k
pull-up to 3V3 (RX).

Mains side: each PZEM's 4-pin screw terminal P4 (L, N, CT, CT top to bottom with the
mains end to the right; Peacefair diagram en.peacefair.cn/product/769.html) is
replaced by four short solid 18 AWG legs soldered through monitor-v1.2 (J14 / J15,
1.3 mm holes; the PZEM sits on 11 mm nylon standoffs, TTL end on its header/socket),
or use the PZEM-004T-100A-D-P, which ships with pins.
- Voltage: L1–N on PZEM 1 (F1 500 mA T), L2–N on PZEM 2 (F2 1 A T, also feeds the HLK).
- CT: L1 conductor through PZEM 1's CT (leads to J16), L2 through PZEM 2's (J17).
  The CT inputs are mains-referenced, not isolated: treat J16/J17 as mains.
  The supplied CTs are **solid-core**: the conductor must be threaded through,
  so the dryer circuit has to be de-energized and a conductor disconnected.

## Power for the ESP

The PZEM cannot power the ESP: its supply is a capacitive dropper (the
0.47 µF X2 cap) on the live side, non-isolated and good for a few mA.

The AC/DC buck module on hand (bridge rectifier → 50 V cap → LM2596-style buck,
terminals `AC AC` / `Vo- Vo+`) is a **low-voltage** input module (≈ 8–28 VAC
or ≤ 35 VDC). **Do not connect it to 120 VAC.** It is also not isolated.

monitor-v1.2 does option 1 on the board: HLK-10M05 (isolated 5 V 2 A) from
fused L2–N, then a 1N5819 (next to the HLK) into the devkit `5V` pin (keeps USB from back-feeding
the HLK). Mains wiring is WAGO 221-613 (3-port, 6 mm²/10 AWG, 41 A) per leg in
the enclosure: cord in / cord out / one tap. The L1, L2 and N taps land on board
J9; the board fuses them (F1 500 mA T on L1, F2 1 A T on L2, TR5) and routes them
straight to the PZEMs' pins (N via a bus behind the pins, under the PZEMs) and the
HLK (+ RV1 MOV). Mains copper is >= 8 mm from the SELV copper/pour; use nylon PZEM
standoffs and a nylon screw in H4 (mains zone). Three bare-wire GND links (the
single-sided board needs them to join ground pockets): R10 (over the PZEM 1 UART pair),
R11 (over the 1-Wire stubs) and R12 (between the BME280 headers, over their VCC row).

Options considered, in order of preference:
1. Isolated PCB-mount AC/DC on the piggyback fed from L1–N:
   Mean Well IRM-05-5 (5 V 1 A, UL) or Hi-Link HLK-5M05 / HLK-10M05.
2. A USB-C 5 V adapter into the dev kit from a nearby 120 V outlet
   (no mains on the custom PCB beyond the PZEM taps).
3. The on-hand buck module behind a 24 VAC class 2 transformer
   (extra part, no advantage over 1).

## Layout

- `firmware/` — ESPHome configs, one per board, on a shared `common.yaml`; copy
  `secrets.yaml.example` to `secrets.yaml`.
- `hardware/monitor-v1/` — single milled PCB, 140.5 x 94.7 mm (100 x 150 blank):
  dev kit and both PZEMs plug straight into it (PZEMs: TTL 1x4 header + P4 mains/CT
  pins + 4 standoffs). Sensor row on the bottom edge: J13/J12 sockets for the
  SparkFun LIS3DH breakout (component side up, 0x19), J5 BME280 duct (0x76),
  J7 BME280 room (0x77) in GY-BME280 order VCC GND SCL SDA CSB SDO, J6/J8 1-Wire
  (GND 3V3 DATA). Built by `build_v1.py`; Gerbers + drills in `fab/`.
  The drill/place origin is the board's bottom-left corner; export with
  `kicad-cli pcb export gerbers --use-drill-file-origin` and `pcb export drill --drill-origin plot`
  so the Gerbers and drills share 0,0 in MakeraCAM.
  Markings: NuVoxel logo + name/version/date/copyright milled in B.Cu (mirrored; logo
  polygons from `art/nuvoxel-logo.json`, regenerate with `art/svg2poly.py`). Assembly
  labels are laser-etched, not milled: `fab/laser/top-silk_FR4.svg` into the bare FR4
  on the component side, `fab/laser/bottom-silk_mask_MIRRORED.svg` into the solder mask
  on the copper side (`bottom-mask-openings_MIRRORED.svg` = pad openings). Footprint
  ref/value text is hidden; labels are board text placed clear of pads and holes.
  H3 sits under PZEM 2 (fit its screw before the PZEM). Milling: every gap between
  nets is >= 0.4 mm (a 0.2-0.3 mm V-bit reaches all of them); two drill sizes, 1.0 mm
  (headers, fuses, D1, RV1, links) and 1.3 mm (mains pins, terminals, HLK), plus 3.2 /
  4.0 mm holes to mill. Annular rings are >= 0.35 mm (headers) and 0.65 mm on mains.
- `hardware/pzem-carrier/` — interim carrier, PZEMs on JST-XH cables.
- `enclosure/` — 3D-printed enclosure for monitor-v1.2 (`monitor-v1-enclosure.scad`,
  parametric OpenSCAD; base/lid STLs). Mains bay: 2 cord glands, 4 WAGO
  221-613 holders, both CT cradles.
  `fusion/monitor-v2.1-final` is the current V2.1 box (Fusion design, base and lid STLs): one-piece base
  224 x 150 x 35 mm with its ears, and a screw-down lid.
  `monitor-v2.1-enclosure.scad` is the earlier V2.1 box, which warped when printed: mains bay on the left, 259 x 159 x 48 mm with its ears, so
  it needs a bed larger than 256 mm. M16 relay knockout (cut it out only if used), USB, three QWIIC openings and
  air slots by the ENV / MIC breakouts. M3 inserts; nylon screws in H1 and H4 (mains zone). Its
  `check_*` parts test for collisions with stand-in shapes of the parts, not measured ones: check the
  "measure" block against your parts before printing.

## Flashing

```sh
python3 -m venv .venv && .venv/bin/pip install esphome
cd firmware && ../.venv/bin/esphome run dryer-power-v2.1.yaml   # V1.2: dryer-power.yaml
```

## Cutover in Home Assistant

New entity IDs (`sensor.dryer_power_*`) differ from the old
`sensor.esp8266_dryer_*`. Repoint WashData's power source and any
automations to `sensor.dryer_power_power`, then remove the old device.

## License

Apache-2.0, © 2026 NuVoxel LLC. See [LICENSE](LICENSE).
