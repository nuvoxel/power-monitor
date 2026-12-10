# Monitor V1.5: V1 parts on the concept-v2 floorplan

`build_v15.py` generates `monitor-v1.5.kicad_pcb` (placement only so far; close the PCB editor first):

    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3 build_v15.py "$PWD"

Goal: same board (162 x 118 mm), mounting holes and edge ports as concept-v2 so both share one
enclosure, built from the V1 parts: 2x PZEM-004T-100A, socketed ESP32-S3-DevKitC-1 (N8R2),
GY-BME280 breakout, SparkFun LIS3DH breakout. Milled double-sided, THT wherever possible.

## Same as concept-v2
- Outline, H1-H4, mains zone x < 47 with isolation slots.
- Left edge: MAINS (L1 N L2), RELAY (COM NO NC), COIL SUPPLY (L1F N L2).
- Bottom edge: IR1, IR2 (3.5 mm), ENV1, ENV2 (JST-SH, Qwiic pinout; probe cables through glands).
- Right edge: QWIIC, AUX1, AUX2; sensor island + vent (GY-BME280 here).
- Top: USB at x 95, antenna top-right.

## Different, and why
| Item | concept-v2 | V1.5 | Why |
|---|---|---|---|
| Metering | ATM90E32 + 2 ZMPT | 2 PZEMs across the boundary, P4 pins at x 43 | V1 parts |
| CT inputs | CT1-3 3.5 mm jacks on the bottom edge | J10/J11 screw terminals in the mains zone; bottom CT holes become cable entries | PZEM CT inputs are mains-referenced: never on a touchable jack or in SELV |
| CT3 (neutral) | yes | no | two PZEMs |
| USB | USB-C on the board edge | panel-mount USB-C extension to the devkit's own port | devkit USB is at its bottom end |
| MCU | WROOM module | devkit sockets J5/J6, antenna at the top edge | V1 parts |
| PSU | HLK-5M05 | HLK-5M05 (V1 used HLK-10M05) | 10M is 5 mm too tall for the top band |
| AUX3-14 | 6-way + 12-way inboard at y 78 | three 6-way blocks bottom-left (AUX3-6, 7-10, 11-14) | PZEMs cover the old spot |
| LED1 STATUS | WS2812-2020 at (98, 40) | the devkit's own RGB LED | already on the devkit |
| LED2 AUX LED | WS2812-2020 at (98, 45) | PL9823 5 mm at (106, 22), not populated by default | under PZEM 1 now; light-pipe spot moves |
| Mic, ETH header, BOOT/RESET | yes | no | no GPIO left / devkit has buttons |

## Draft GPIO map (devkit, N8R2)
| Function | GPIO |
|---|---|
| PZEM1 TX / RX | 9 / 10 |
| PZEM2 TX / RX | 11 / 12 |
| I2C bus 1 SDA / SCL (BME280 0x77, LIS3DH 0x19, QWIIC, ENV1) | 13 / 14 |
| I2C bus 2 SDA / SCL (ENV2) | 15 / 16 |
| LIS3DH INT1 / INT2 | 18 / 8 |
| Relay | 47 |
| IR1 / IR2 (pull-downs: strapping pins) | 45 / 46 |
| LED1 STATUS: devkit RGB LED | 48 (DevKitC-1 v1.0) or 38 (v1.1) |
| LED2 AUX LED (if fitted) | 21 |
| AUX1, AUX2 (ADC1) | 1, 2 |
| AUX3-6 (ADC1) | 4, 5, 6, 7 |
| AUX7-14 | 3, 35, 36, 37, 39, 40, 41, 42 |
Spare: 17 (was 1-Wire on the RJ12 ENV jacks; ENV ports are I2C-only JST-SH now).
Not used: 0 (BOOT), 19/20 (USB), 43/44 (UART0 log), and whichever of 38/48 is not
the devkit LED (left free so either devkit revision works).
35-37 are free only on quad-PSRAM devkits (N8R2), not N8R8.

## Fab
Needs a double-sided blank of at least ~170 x 125 mm (the 100 x 150 blanks are too small).
