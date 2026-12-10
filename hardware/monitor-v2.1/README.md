# Monitor V2.1: one carrier, two slots

V2.1 folds V1.5 (PZEMs + socketed devkit) and concept-v2 (ATM90E32, on-board sensors, JLC)
into one carrier board with two slots. Placement only so far: no schematic, nets or routing.

| File | What |
|---|---|
| `build_v21.py` → `monitor-v2.1.kicad_pcb` | carrier, 162 x 118 mm, JLC 2-layer |
| `meter-module/build_meter.py` → `meter-module.kicad_pcb` | plug-in meter module, 75 x 63 mm |
| `placement-2d.png`, `meter-module/placement-2d.png` | renders |

Regenerate (PCB editor closed):

    PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
    $PY build_v21.py "$PWD"; (cd meter-module && $PY build_meter.py "$PWD")

The module is drawn in carrier coordinates, so every module pin sits over a carrier hole
(checked: P1-P5 and the four M3 holes all land on carrier pads).

## Slots and builds

**Metering slot** (fit one):

| | PZEM build | Module build |
|---|---|---|
| Parts | 2x PZEM-004T-100A on 11 mm standoffs | V2.1 meter module (ATM90E32 + 2x ZMPT101B) on the same standoffs |
| Channels | L1, L2 (100 A CTs that come with the PZEMs) | L1, L2, N (CT size by burden jumpers, 100-400 A) |
| CT inputs | J10 / J11 screw terminals in the mains zone (PZEM CT inputs are mains-referenced) | J27-J29 3.5 mm jacks on the bottom edge (SELV, via J18) |
| Data | 2 UARTs on MTR_A..D | SPI on MTR_A..D |
| Fit on the carrier | J10, J11; no J18 socket, no CT jacks | J27-J29, J18 socket; no J10 / J11 |

A CT plugged into the wrong input reads nothing; nothing becomes live. The module has no pads on
the PZEM P4 CT pins, so the mains-zone CT terminals stay disconnected in the module build.

**MCU slot** (fit one pair of sockets):

| | ESP32-S3-DevKitC-1 (N8R2) | Waveshare ESP32-S3-ETH |
|---|---|---|
| Sockets | J5 + J6 (1x22, rows 25.4 mm) | J7 + J8 (1x20, rows 17.78 mm, 3.81 mm inside the devkit rows) |
| Network | Wi-Fi | Wi-Fi + Ethernet (W5500 on board), optional PoE module (B) stacked on top |
| USB | devkit mounted USB-up: its USB-C ports at the top opening | its own USB-C at the top opening, next to the RJ45 |
| STATUS LED | devkit RGB: GPIO48 (v1.0) / GPIO38 (v1.1) now carry PZEM2 TX / mic data, so it flickers; not used | on-board WS2812 (GPIO21) |
| Antenna | devkit antenna at the bottom end of the slot (y 55-64) | ceramic, far end (y 64-73, **verify**); one shared no-copper keep-out y 55-74 |

The Waveshare's USB/RJ45 end sits at the top edge over a 19 x 18.3 mm notch, because its RJ45
hangs under its board. Notch size and antenna position are from Waveshare's drawing and product
photo: **verify on a real board** before ordering.

## Pin map (same GPIO on both boards)

Carrier J7 socket pin k = Waveshare pin 41-k; J8 socket pin k = Waveshare pin k. Assigned by side
(routing, Dec 2026): GPIOs on the devkit's left header (J3, carrier J6) serve the left of the board
(PZEMs, relay, LIS3DH); its right header (J1, carrier J5) serves the right edge IO terminal and the
bottom IO terminal. Only I2C, I2S, 5V and 3V3 cross under the headers.

| Function | GPIO | DevKitC-1 pin | Waveshare pin |
|---|---|---|---|
| MTR_A: PZEM1 RX line (ESP TX) / module SCLK | 1 | J3.4 | 25 |
| MTR_B: PZEM1 TX line (ESP RX) / module MISO | 2 | J3.5 | 26 |
| MTR_C: PZEM2 RX line (ESP TX) / module MOSI | 45 (strap: output only, 10 k pull-down R3) | J3.15 | 7 |
| MTR_D: PZEM2 TX line (ESP RX) / module CS | 48 | J3.16 | 4 |
| I2C SDA / SCL | 40 / 39 | J3.8 / J3.9 | 11 / 12 |
| I2S BCLK / WS (mic) | 42 / 41 | J3.6 / J3.7 | 9 / 10 |
| I2S SD (mic data) | 38 | J3.10 | 14 |
| Relay coil (K1 via transistor) | 47 | J3.17 | 5 |
| IO1 (GPIO46: matters only in download mode, internal pull-down) | 46 | J1.14 | 6 |
| IO2 (ADC1) | 3 | J1.13 | 27 |
| IO3-IO6 (ADC2: analog only without Wi-Fi) | 18, 17, 16, 15 | J1.11, J1.10, J1.9, J1.8 | 31, 34, 32, 29 |
| IO7-IO13 (ADC1), bottom terminal left to right | 10, 9, 8, 7, 6, 5, 4 | J1.16, J1.15, J1.12, J1.7-J1.4 | – (not connected) |
| 5 V in (HLK via 1N5819) | – | J1.21 (5V) | 39 (VSYS) |
| 3V3 out to the carrier | – | J1.1 / J1.2 | 36 |

The Waveshare's 16 free header GPIOs are all used: 1, 2, 3, 15-18, 38-42, 45-48. Dropping the mic
would free GPIO38, 41 and 42. The devkit's GPIO11-14 and 21 are free but not brought out (GPIO11-14
sit beside the USB notch, where only one trace fits past the header pins). GPIO35-37 are its octal
PSRAM on N8R8 / N16R8 modules, so they're left off.

**IO pool**, two 3.5 mm edge screw terminals (Phoenix PT 1,5, wire entry through the wall like
J1 / J3): J24 (8-way) on the right edge, top to bottom 5V, IO1-IO6, GND (both MCU boards); J25
(9-way) on the bottom edge, left to right IO7-IO13, 3V3, GND (devkit only: on the Waveshare
GPIO4-13 are its SD card and W5500 and aren't on its header, so those terminals are dead in a
Waveshare build). The milled (through-hole) build has no series resistors or ESD clamps on the IO:
direct GPIO, 3.3 V only. Use them for flow / float / dry-contact inputs, an IR emitter module
(ESPHome `remote_transmitter`), an IR receiver, a WS2812 strip, etc.

**Raspberry Pi Pico in the Waveshare socket.** The Waveshare board uses the Pico header layout,
so a Pico / Pico W / Pico 2 W fits J7 / J8 as is: VSYS (39), 3V3 out (36, 300 mA) and every GND
line up, a Pico W's antenna lands in the keep-out, and its USB sits just below the top opening.
SDA / SCL and BCLK / WS were assigned so the Pico gets hardware I2C0 (GP8 SDA, GP9 SCL) and a
PIO-ready I2S pair (BCLK GP6, WS GP7 = BCLK + 1); the ESP doesn't care which pin is which.

| Function | Pico GP | | Function | Pico GP |
|---|---|---|---|---|
| MTR_A / B / C / D | 22 / 27 / 28 / 26 | | Relay | 3 |
| I2C SDA / SCL | 8 / 9 | | IO1 / IO2 / IO3 | 19 / 20 / 21 (digital) |
| I2S BCLK / WS / SD | 6 / 7 / 10 | | IO4 / IO5 / IO6 | 5 / 4 / 2 |

Limits with a Pico:
- Metering: the RP2040 / RP2350 hardware UART and SPI pins are fixed and MTR_A-D don't line up
  (only MTR_A = SPI0 SCK). Both builds work with PIO (SPI or UART on any pins) in C / Arduino /
  MicroPython; ESPHome's RP2040 support has no PIO UART / SPI. Fixing it in hardware would move
  the ESP's IO1 / IO2 off its analog pins, so not done.
- IO1-IO3 are digital only on the Pico (its ADC pins GP26-28 carry metering); no Ethernet.
- IO4 / IO5 keep their boot pull-downs (harmless on a Pico).

**On the I2C bus (one bus, no switch):** SHT40 0x44, BMP580 0x47, SC7A20H 0x19 (polled; no
interrupt pins), plus whatever is on QWIIC1-3 (J16, J17, J21; 3V3). Two probes with the same
address can't share the bus: pick address variants (e.g. SHT40-AD1B 0x44 / SHT40-BD1B 0x45,
BME280 0x76 / 0x77).

**Firmware:** one ESPHome config; the GPIOs are the same on both boards, only Ethernet and the
STATUS LED differ. Two metering packages: `pzemac` on UART tx 1 / rx 2 (PZEM1) and tx 45 / rx 48
(PZEM2), or `atm90e32` on SPI clk 1, miso 2, mosi 45, cs 48.

## Changes from V1.5 and concept-v2
- Metering slot replaces both V1.5's fixed PZEMs and V2's on-board ATM90E32 / ZMPTs.
- MCU slot replaces V1.5's devkit-only sockets and V2's WROOM module, USB-C, LDO, buttons and
  ETH header. Carrier 3V3 comes from the MCU board.
- CT jacks CT1-3 come back (module build); mains-zone CT terminals stay (PZEM build).
- AUX1-14, IR1/IR2, ENV1/ENV2 and the AUX LED are gone: one pool of native GPIOs (IO1-IO6 on J24 for
  both MCUs, IO7-IO13 on J25 devkit only), and three QWIIC ports together on the right edge. No MCP23017, no PCA9546A. The old AUX1/AUX2 right-edge and IR1/IR2 bottom-edge
  enclosure holes are unused.
- Sensors as concept-v2 (SHT40, BMP580, I2S mic on the island).
- Fuses F1 / F2 are both 1 A T (cost-down; covers PZEMs or ZMPTs).
- New top-edge RJ45 / USB-C opening for the Waveshare build.

## Breakouts now, chips later
Every sensor position has a through-hole header for a breakout, next to the chip footprint (DNP
for now). I2C headers are all Qwiic order: GND, 3V3, SDA, SCL.
- QWIIC1-3 (J16/J17/J21 JST-SH at the right edge, later) or an Adafruit 4527 Qwiic breadboard
  adapter per port (now): 23.4 x 8.2 mm, lying flat with its JST at the edge and its pins in a 1x4
  header (J33-J35) ~22 mm inboard. Ports 11.3 mm apart. Header pin order and the header's distance
  from the adapter's end are assumed (GND 3V3 SDA SCL; 1.6 mm): check against the part.
- Sensor island: J30 ENV (I2C breakout, e.g. SHT40 / BMP580 / BME280) and J31 MIC (1x6 for a THT
  I2S mic module; pin order is a placeholder until the module is chosen). Island enlarged to
  y 38.5-69.5 for the headers.
- Accelerometer: SparkFun LIS3DH breakout (SEN-13963) on two 1x6 rows 10.16 mm apart, pin 1 left,
  component side up (from SparkFun's Eagle board file). J32 = GND, 3V3, SDA, SCL, SA0, CS: CS tied
  to 3V3 for I2C, SA0 sets 0x18 / 0x19. J36 = GND, ADC1-3 (not connected), INT1, INT2: polled for
  now, or jumper an INT to a spare IO pin. U6 (SC7A20H) stays as the later chip, under the breakout.

## Relay
K1 is a **Panasonic JW1FSN-DC5V (AJW4219)**: 1 Form C, 10 A 250 VAC, sealed, 5 V DC coil
(~106 mA, driven by Q1 PN2222A / R1 1 k, flyback D2 1N4148). Pins: 1 and 8 coil, 2 NC, 4 NO, 6 COM.
That mapping is inferred from KiCad's JW1 Form A / Form C and JW2 footprints (Panasonic's PDF wouldn't
download): check with a meter before soldering (COM-NC closed with the coil off, ~47 ohm across 1-8).
Check the datasheet's N.C. rating too and put the load that matters on NO.
K1 contacts (J3, top to bottom NC / NO / COM, the order of K1's pins as placed) are dry contacts in the mains zone: the user brings their own
mains (or any other supply) to COM. There is no on-board coil-supply terminal or fuse any more.
Silk rating next to J3: 250 VAC max, 10 A resistive, 2 A motor / inductive; larger loads, or
240 V loads that need both legs switched, drive a contactor coil instead. Fuse COM at 10 A or less.
The silk numbers are conservative for the JW1's 10 A contacts. Routing: 3 mm bottom-layer traces, no vias, 2 mm
clearance.

## Clearances (in-use envelopes)
`build_v21.py` draws what each part needs in use on User.1 and fails loudly if any of it
collides: devkit and Waveshare boards on their sockets, the LIS3DH breakout, ENV breakout
(max ~15 x 11 mm) and mic module (max ~15 x 16 mm) on the island, the three Qwiic adapters, and
the wire-entry space of the mains-zone CT terminals. All edge terminals (J1, J3, J24, J25), the
CT jacks and the QWIIC ports take their wires or plugs through the enclosure wall. Heights
(module ZMPTs ~20 mm, PoE module, relay ~16 mm) still need the lid check.
Fit only ONE MCU socket pair: the devkit sits on J7 / J8 if both are fitted.

## Mounting
- PZEM / meter-module standoffs: the PZEM-004T's holes are 3.0 mm, so M2.5 hardware: 2.7 mm
  holes on the carrier (A1 / A2) and the module, 11 mm M2.5 standoffs (nylon on the mains end).
- Carrier: six M3 holes: four corners (H4 top-left, H5 top-right, H1, H3), top-middle (H2) and
  mid-low (H6, between PZEM 2 and the IO block), so every edge with terminals or jacks has a
  standoff near it. H4 and H1 are in the mains zone: nylon screws / standoffs (or keep 6.4 mm from
  mains copper when routing). J1 moved down 3 mm and J24 down 5 mm to clear the top corners.
  The enclosure bosses change to match.

## Routing (milled build)
`route_staged.py` (after `build_v21.py`, PCB editor closed; Freerouting 2.6.0 jar in
`~/.kicad-mcp/fr26/`, Homebrew openjdk). Two layers, through-hole parts, pads on the bottom only:
top traces always change layer through a rivet via (1.0 mm drill, 2.0 mm pad).
- Hand-routed and locked first: all mains and CT nets (N as a top trunk with a rivet beside each N
  pad, L2F's run to PZEM 2 on top: 7 rivets); relay contacts (bottom only); 5V from D1 round the
  bottom of the MCU headers (2 rivets); the mic I2S lines across the IO7-IO13 bundle (6 rivets);
  I2C from QWIIC1 up to the ENV header.
- Everything else by Freerouting, then a GND pour on the bottom (SELV side only).
- Result: 0 unconnected, no clearance violations, 48 vias (none on the relay contacts; on mains
  only the 7 hand-placed N / L2F rivets). The script narrows any router squeeze past a pad to
  0.4 mm; the current route has none.
- Several router traces cross the antenna keep-out (tracks were allowed there; no pour, no vias).
- Outputs: `fab/milled/` = F_Cu, B_Cu, Edge_Cuts Gerbers + PTH / NPTH Excellon, origin = board
  bottom-left. Drills: 1.0 (pads + vias), 1.3 (big pads, jack pegs), 2.7 (PZEM standoffs), 3.2.

## To verify before ordering / milling
- Waveshare: RJ45 size and position under the board, antenna position, VSYS input behaviour
  (diode-OR with PoE), PoE module (B) height.
- DevKitC-1 row spacing 25.4 mm (V1 measured ~26).
- Placeholder footprints: ZMPT101B, BMP580, mic. K1 = Panasonic JW1 Form C (pin functions to meter-check).
- Module mains pins: solder in like the V1 PZEMs, or a 300 V-rated pluggable 5.08 mm terminal.
- Enclosure height over the module's ZMPTs (~20 mm) and the PoE module.
