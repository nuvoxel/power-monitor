# monitor-v1.2 BOM estimate (2026-12-09)

Prices are rough single-unit US estimates from typical distributor / marketplace
pricing, not quoted live. Refs match `hardware/monitor-v1/monitor-v1.kicad_sch`.

## Board (monitor-v1.2)

| Ref | Qty | Part | Est. each | Est. total |
|---|---|---|---|---|
| (U) | 1 | ESP32-S3-DevKitC-1 N8R2 (or YD-ESP32-S3 clone) | $12 | $12 |
| J3/J4 | 2 | Peacefair PZEM-004T-100A v3.0, incl. solid-core CT | $13 | $26 |
| PS1 | 1 | Hi-Link HLK-10M05 (isolated 5 V 2 A) | $5 | $5 |
| F1 | 1 | TR5 fuse 500 mA time-lag (Littelfuse 372 series) | $1.00 | $1.00 |
| F2 | 1 | TR5 fuse 1 A time-lag (Littelfuse 372 series) | $1.00 | $1.00 |
| F1/F2 | 2 | TR5 fuse socket (Littelfuse 560), optional: fuses can solder in | $0.60 | $1.20 |
| RV1 | 1 | MOV 10D471K | $0.25 | $0.25 |
| D1 | 1 | 1N5819 Schottky | $0.15 | $0.15 |
| R9 | 1 | 4.7 kΩ 1/4 W axial (1-Wire pull-up) | $0.05 | $0.05 |
| R10–R12 | 3 | Bare-wire GND links (resistor-lead offcuts) | – | – |
| J9 | 1 | 3-pos 5.08 mm screw terminal (Phoenix MKDS 1,5/3-5.08 or equiv.) | $1.20 | $1.20 |
| J16/J17 | 2 | 2-pos 5.08 mm screw terminal (CT leads) | $0.90 | $1.80 |
| J1/J2 | 2 | 1x22 2.54 mm female header (devkit) | $0.80 | $1.60 |
| J3/J4 | 2 | 1x4 2.54 mm female header (PZEM TTL) | $0.20 | $0.40 |
| J12/J13 | 2 | 1x6 2.54 mm female header (LIS3DH) | $0.25 | $0.50 |
| J5/J7, J6/J8 | 2+2 | 1x6 / 1x3 male headers (BME280, 1-Wire), cut from strip | – | $0.30 |
| J14/J15 | 8 | 18 AWG solid copper legs (PZEM mains/CT pins) | – | $0.20 |
| – | 1 | Single-sided FR4 copper clad, 100 x 150 mm | $2 | $2 |
| – | 8 | M3 x 11 mm nylon standoffs + nylon screws (PZEMs) | $0.20 | $1.60 |
| | | **Board subtotal** | | **≈ $56** |

## Sensors (plug into the board)

| Ref | Qty | Part | Est. each | Est. total |
|---|---|---|---|---|
| J12/J13 | 1 | SparkFun LIS3DH breakout SEN-13963 | $10 | $10 |
| J5/J7 | 2 | GY-BME280 3.3 V module (genuine BME280, not BMP280) | $4 | $8 |
| J6/J8 | 2 | DS18B20 waterproof probe (optional) | $3 | $6 |
| | | **Sensors subtotal** | | **≈ $24** |

## Enclosure and mains wiring

| Qty | Part | Est. each | Est. total |
|---|---|---|---|
| 1 | Printed base + lid, ~200 g (use a flame-retardant filament, e.g. PC-FR / ASA-FR, for a mains enclosure) | – | $5–15 |
| 4 | WAGO 221-613 (L1, L2, N, G) | $1.75 | $7 |
| 2 | M25 cable gland / cord grip (13–18 mm), size to measured cord OD | $1.50 | $3 |
| 9 | M3 heat-set inserts (5 board, 4 lid) | $0.10 | $0.90 |
| 9 | M3 screws (1 nylon for H4, mains zone) | $0.10 | $0.90 |
| ~1 m | 18 AWG stranded, 600 V (WAGO taps to J9, CT leads), + ferrules | – | $2 |
| 1 | Dryer cord in, 30 A 10 AWG with NEMA 14-30P (4-wire) | $20 | $20 |
| 1 | Cord out to dryer: second 10 AWG cord to the dryer's terminal block, or a 14-30R cord connector + short lead | $20–40 | $20–40 |
| | **Enclosure + wiring subtotal** | | **≈ $60–90** |

## Total

| | Est. |
|---|---|
| Board | ≈ $56 |
| Sensors | ≈ $24 |
| Enclosure + wiring | ≈ $60–90 |
| **Per unit** | **≈ $140–170** |

The two cords are $40–60 of that; reusing the dryer's existing cord as the
cord-out leg drops the total to roughly $120–130. Without the sensors and cords,
the monitor alone (board + enclosure hardware) is about $75–85.
