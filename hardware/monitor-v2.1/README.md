# Monitor V2.1: ESP32-S3-DevKitC-1 carrier

V2.1 carries a devkit, two PZEMs and on-board sensors on one board, from V1.5 and concept-v2. Nets live in
`build_v21.py` (`NETS`); the milled build is routed (`route_staged.py`) and has a schematic
(`monitor-v2.1.kicad_sch`, PDF alongside).

Removed 2026-12-15 to keep it simple: the Waveshare S3-ETH socket, the plug-in ATM90E32 meter module
its 3.5 mm CT jacks, and the spare-IO terminals (J24 / J25).

**First board = the milled build** (`build_v21.py` with no flag): DevKitC-1 + 2 PZEMs + breakouts on
headers, all through-hole. It leaves out the SMD chips and JST-SH QWIIC ports (U6-U8, MK1, J16/J17/J21); `--jlc` adds them.

| File | What |
|---|---|
| `build_v21.py` → `monitor-v2.1.kicad_pcb` | carrier, 162 x 118 mm, JLC 2-layer |
| `monitor-v2.1.kicad_sch`, `monitor-v2.1-schematic.pdf` | schematic of the milled build |
| `route_staged.py`, `routes.json`, `routed-2d.png`, `fab/milled/` | routing script, finished tracks, render, milling files |
| `placement-2d.png` | render of the `--jlc` placement |

Regenerate (PCB editor closed):

    PY=/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/3.9/bin/python3
    $PY build_v21.py "$PWD" && $PY route_staged.py "$PWD"

## Parts

**Metering:** 2x PZEM-004T-100A (L1, L2) on 11 mm standoffs, one UART each (MTR_A-D), with the 100 A CTs that
come with them. The CT leads land on screw terminals J10 / J11 in the mains zone, inside the box: PZEM CT
inputs are mains-referenced. There are no CT connectors on the enclosure.

**MCU:** ESP32-S3-DevKitC-1 (N8R2) on sockets J5 + J6 (1x22, rows 25.4 mm), mounted USB-up with its USB-C
ports at the top opening. Wi-Fi only. Its antenna is at the bottom end (y 55-64); keep-out y 55-74. Its RGB LED
(GPIO48 on v1.0, GPIO38 on v1.1) is free for status use; neither pin is wired on the carrier.

## Pin map

Chosen with the header positions for the fewest rivets. Boot straps (0, 3, 45, 46), USB (19, 20) and
UART0 (43, 44) are unused.

| Function | GPIO | DevKitC-1 pin |
|---|---|---|
| MTR_A: PZEM1 RX line (ESP TX) | 42 | J3.6 |
| MTR_B: PZEM1 TX line (ESP RX) | 41 | J3.7 |
| MTR_C: PZEM2 RX line (ESP TX) | 1 | J3.4 |
| MTR_D: PZEM2 TX line (ESP RX) | 12 | J1.18 |
| I2C SDA / SCL | 17 / 16 | J1.10 / J1.9 |
| I2S BCLK / WS (mic) | 9 / 8 | J1.15 / J1.12 |
| I2S SD (mic data) | 18 | J1.11 |
| Relay coil (K1 via transistor) | 40 | J3.8 |
| 5 V in (HLK via 1N5819) | – | J1.21 (5V) |
| 3V3 out to the carrier | – | J1.1 / J1.2 |

Don't move a PZEM line to GPIO45: it selects the flash voltage at reset and must be low. The PZEM's RX input
is an optocoupler LED pulled up to its supply (~1 k, typical circuit, not measured), which a 10 k pull-down
can't hold low, so the devkit could fail to boot.

**On the I2C bus (one bus, no switch):** SHT40 0x44, BMP580 0x47, SC7A20H 0x19 (polled; no
interrupt pins), plus whatever is on QWIIC1-3 (J16, J17, J21; 3V3). Two probes with the same
address can't share the bus: pick address variants (e.g. SHT40-AD1B 0x44 / SHT40-BD1B 0x45,
BME280 0x76 / 0x77).

**Firmware:** `firmware/dryer-power-v2.1.yaml`. Metering is `pzemac` on UART tx 42 / rx 41 (PZEM1) and tx 1 / rx 12
(PZEM2).

## Changes from V1.5 and concept-v2
- Two PZEMs (as V1.5) replace V2's on-board ATM90E32 / ZMPTs.
- Devkit sockets (as V1.5) replace V2's WROOM module, USB-C, LDO, buttons and
  ETH header. Carrier 3V3 comes from the devkit.
- No CT jacks; the mains-zone CT terminals stay.
- AUX1-14, IR1/IR2, ENV1/ENV2 and the AUX LED are gone, with no spare-IO terminals in their place: expansion
  is by I2C on the three QWIIC ports. No MCP23017, no PCA9546A. The old AUX1/AUX2 right-edge and IR1/IR2
  bottom-edge enclosure holes are unused.
- Sensors as concept-v2 (SHT40, BMP580, I2S mic on the island).
- Fuses F1 / F2 are both 1 A T (cost-down). The HLK supply and the MOV are on L1 (F1), so L2 / F2 feeds only PZEM 2.

## Breakouts now, chips later
Every sensor position has a through-hole header for a breakout, next to the chip footprint (DNP
for now). I2C headers are all Qwiic order: GND, 3V3, SDA, SCL.
- QWIIC1-3 (J16/J17/J21 JST-SH at the right edge, later) or an Adafruit 4527 Qwiic breadboard
  adapter per port (now): 23.4 x 8.2 mm, lying flat with its JST at the edge and its pins in a 1x4
  header (J33-J35) ~22 mm inboard. Ports 11.3 mm apart. Header pin order and the header's distance
  from the adapter's end are assumed (GND 3V3 SDA SCL; 1.6 mm): check against the part.
- Sensor island: J30 ENV (I2C breakout, e.g. SHT40 / BMP580 / BME280) and J31 MIC (1x6 for a THT
  I2S mic module; pin order is a placeholder until the module is chosen). They sit along the
  right edge beside the devkit (J31 above J30), away from the PSU and relay.
- Accelerometer: SparkFun LIS3DH breakout (SEN-13963) on two 1x6 rows 10.16 mm apart, bottom right,
  pin 1 at the bottom, component side up (from SparkFun's Eagle board file). J32 = GND, 3V3, SDA, SCL, SA0, CS: CS tied
  to 3V3 for I2C, SA0 sets 0x18 / 0x19. J36 = GND, ADC1-3 (not connected), INT1, INT2: polled. U6 (SC7A20H) stays as the later chip, under the breakout.

## Relay
K1 is a **Panasonic JW1FSN-DC5V (AJW4219)**: 1 Form C, 10 A 250 VAC, sealed, 5 V DC coil
(~106 mA, driven by Q1 PN2222A / R1 1 k, flyback D2 1N4148). Pins: 1 and 8 coil, 2 NC, 4 NO, 6 COM.
Confirmed against Panasonic's datasheet (ASCTB190E, 1 Form C bottom view): NC is the contact nearest the coil,
NO the far one, COM opposite, and the pad spacing matches. Rated life of the sealed type at 250 VAC resistive:
NO 100k operations at 10 A; NC 100k at 6 A, 20k at 10 A. Put the load that matters on NO.
K1 contacts (J3, top to bottom NC / NO / COM, the order of K1's pins as placed) are dry contacts in the mains zone: the user brings their own
mains (or any other supply) to COM. There is no on-board coil-supply terminal or fuse any more.
Silk rating next to J3: 250 VAC max, 10 A resistive, 2 A motor / inductive; larger loads, or
240 V loads that need both legs switched, drive a contactor coil instead. Fuse COM at 10 A or less.
The silk numbers are conservative for the JW1's 10 A contacts. Routing: 3 mm bottom-layer traces, no vias, 2 mm
clearance.

## Clearances (in-use envelopes)
`build_v21.py` draws what each part needs in use on User.1 and fails loudly if any of it
collides: the devkit on its sockets, the LIS3DH breakout, ENV breakout
(max ~15 x 11 mm) and mic module (max ~15 x 16 mm) on the island, the three Qwiic adapters, and
the wire-entry space of the mains-zone CT terminals. All edge terminals (J1, J3)
and the QWIIC ports take their wires or plugs through the enclosure wall. Heights
(relay ~16 mm) still need the lid check.

## Mounting
- PZEM standoffs: the PZEM-004T's holes are 3.0 mm, so M2.5 hardware: 2.7 mm
  holes on the carrier (A1 / A2), 11 mm M2.5 standoffs (nylon on the mains end).
- Carrier: six M3 holes: four corners (H4 top-left, H5 top-right, H1, H3), top-middle (H2) and
  mid-low (H6, below PZEM 2), so every edge with terminals has a
  standoff near it. H4 and H1 are in the mains zone: nylon screws / standoffs (or keep 6.4 mm from
  mains copper when routing). J1 moved down 3 mm to clear the top-left corner.
  The bosses in `enclosure/monitor-v2.1-enclosure.scad` match, with ten plain posts between them.

## Routing (milled build)
`route_staged.py` (after `build_v21.py`, PCB editor closed) lays the finished tracks in `routes.json` and pours
GND. Two layers, through-hole parts, pads on the bottom only: every top run starts and ends at a rivet via
(1.0 mm drill, 2.0 mm pad). It was autorouted (Freerouting) over a search of header positions and pins, then
cleaned up by hand. After moving a part or pin, `--auto` reroutes from scratch (Freerouting 2.6.0 jar in
`~/.kicad-mcp/fr26/`, Homebrew openjdk) with more rivets; `routes.json` then no longer fits.
- **9 rivets in 4 top runs:** N (2, over L1F), GND to the Qwiic headers (2), 3V3 to the ENV / mic headers (2),
  SCL from the ENV header to the Qwiic headers (3).
- **No rivets at all is an option:** replace each top run with an insulated wire link through the same holes,
  soldered on the bottom (5 links, SCL being two). Then only the bottom needs milling. The N link carries
  mains: use 300 V+ rated wire, >= 0.5 mm2, and keep it clear of L1F, which it crosses.
- Mains and relay contacts are otherwise all on the bottom (1.5 mm / 3 mm, 2 mm clearance).
- The GND pour starts at x 52.5 and every mains net is >= 8 mm from SELV copper.
- Result: 0 unconnected, no clearance violations.
- The pour is notched at the right edge (x > 160.4, 55-67 mm from the top) so the bit clears the dowel pin there.
- Some router traces cross the antenna keep-out (tracks were allowed there; no pour).
- Outputs: `fab/milled/` = F_Cu, B_Cu, Edge_Cuts Gerbers + PTH / NPTH Excellon, origin = board
  bottom-left. Drills: 1.0 (pads + vias), 1.3 (big pads), 2.7 (PZEM standoffs), 3.2.

## Milling
Project: `monitor-v2.1-board.stpnc` (NuVoxel Machines, project format 15). Uses v1's dowel holes in the bed.
- Work origin X -5.75, Y -5.35 from Anchor 1; pins at board (-2.75, 57) and (164.75, 57); flip axis X 81.
  Centering the board on the pins in Y would run the outline into the vacuum bed's rim.
- Plate 1 Front: dowel holes, height map, front copper, clear mains copper.
- Plate 2 Back (flipped left-to-right, pins in): height map, back copper, clear mains copper, **stop: apply and
  cure solder mask**, laser the mask off the pads, holes, isolation slots.
- Plate 3 Outline: **pull the dowel pins first**; the cutter passes through where they stand.
- Isolation milling leaves unused copper standing between its 0.2 mm cuts, which would bridge the 8 mm mains
  gap. `milling/clear-front.nc` and `clear-back.nc` remove it for x < 52.4 with the 2 mm bit. Do not skip them.

### Single-sided blank
Copper side up, no flip. First `monitor-v2.1-single-sided.stpnc` (copper, mask, holes, slots), then pull the
pins and run `monitor-v2.1-single-sided-outline.stpnc` (two files: the app will not run plates sharing a bed spot). Set the blank's real size in both first. Push the blank into the MDF's front-left corner (-14.9, -9.9 from
Anchor 1), not the vacuum bed's. Both use the wired Z probe (T0). In place of rivets, fit 5 insulated wires
on the bare side, soldered on the copper side (mm from the board's top-left, seen from the component side):
N (19.2, 26) to (27.2, 26), **mains, 300 V+ rated**; GND (141.1, 70.5) to (154.5, 84);
3V3 (151, 57.2) to (159, 46); SCL (154.1, 51.3) to (137.5, 83.4) to (137.6, 95.1).

#### As built (2026-12-15)
The first board is this single-sided version, milled and lasered on a Makera Z1 from 1.43 mm FR4. Files, in order:

| File | Step |
|---|---|
| `monitor-v2.1-single-sided.stpnc` | height map, isolation, mains copper clearing (its mask, hole and slot steps were replaced by the files below) |
| `monitor-v2.1-mask-laser.stpnc` | solder mask burnt off the pads: 3 passes at 20 %, about 1.5 h |
| `monitor-v2.1-holes.stpnc` | 141 solder holes with a 0.6 mm corn bit (two more were cut as a test) |
| `monitor-v2.1-mounting-slots.stpnc` | 14 mounting holes and the 4 isolation slots |
| `monitor-v2.1-single-sided-outline.stpnc` | outline with 4 tabs; pins out |
| `monitor-v2.1-silkscreen.stpnc` | labels burnt into the bare side: 35 %, 800 mm/min, 1 pass, about 45 min (`silkscreen-preview.png`) |

- Hole sizes: 0.8 mm for R1 R2 R5 R6 D2 Q1, 1.0 mm for headers, 1.3 mm for terminals and mains pins.
- The laser burns 0.15 mm right of and 0.27 mm in front of the spindle's position on this machine, so both laser
  files are shifted X -0.15, Y +0.27. Test two pads before using them on another machine.
- The silkscreen file is for a sheet flipped **front to back** on the dowel pins (axis Y 57), still held by its tabs.
  Pull the pins before any laser step: they stand taller than the module's lowest point.
- The logo, revision, date and wire link guides exist only in the silkscreen file, not in the KiCad board.
- Scrub the soot off with alcohol, above all on the mains side: charred FR4 can conduct.

## Schematic (milled build)
`monitor-v2.1.kicad_sch`, one A4 sheet, net-label style (no drawn wires), grouped as mains, PZEM
headers, relay driver, devkit sockets and breakout headers, with the GPIO map as a note. Built
with Konnect from KiCad's stock symbols (generic connectors for the devkit, PZEM and breakout
headers; `Relay:Relay_SPDT` for K1, whose footprint pads the generator renumbers to A1/A2/11/12/14).
Checked: ERC 0 violations, and its netlist matches the board pin for pin (28 nets; re-checked 2026-12-15). KiCad's
`drc --schematic-parity` only reports naming: schematic nets carry a "/" prefix (`/GND` vs `GND`)
and the no-connect pins get `unconnected-...` names. The schematic is not regenerated by
the scripts: change a net in `NETS` and the schematic must change too (re-run the comparison).

## To verify before ordering / milling
- DevKitC-1 row spacing 25.4 mm (V1 measured ~26).
- Placeholder footprints: BMP580, mic.
- Enclosure lid height over the relay (~16 mm) and the PZEMs on their standoffs.
