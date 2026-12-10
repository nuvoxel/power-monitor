# Concept BOM: split-phase load monitor, JLC-assembled single board — rev 5

A general 120/240 V split-phase appliance monitor (no PZEMs, no devkit). The dryer is the
first application; board names and labels are generic, and dryer-specific use is called
out as an example.

Status: concept only, not designed. Prices are JLC/LCSC at qty 10, from the JLC parts
list (via jlcsearch.tscircuit.com) on 2026-12-09, unless marked *est.* (not found in the
JLC library search; typical LCSC price, confirm at order).

JLC fee rule that drives the choices below: **Basic** parts are pre-loaded (no fee);
**Preferred** extended parts also have no loading fee on Economic PCBA; every other unique
**extended** part costs ~$3 per order. ICs are almost never basic, so the savings are in
passives, diodes, the LDO and switches.

## Architecture (changes from rev 1 in bold)

- Metering: **ATM90E32AS** (SPI): both leg voltages, L1/L2/N currents. No budget variant.
  Voltage via 2 x ZMPT101B, current via CTs, so everything shares one SELV ground.
- MCU: **ESP32-S3-WROOM-1-N8R2** (8 MB flash, 2 MB PSRAM, dual core 240 MHz, Wi-Fi + BLE).
  Chosen over the C6 for on-device sound classification (PSRAM), ESPHome's
  better-tested I2S microphone support, and GPIO headroom (36 vs 22). **No Thread or Zigbee**:
  Wi-Fi only. 3 UARTs; the metering chip is on SPI.
- **Antenna: build option, same footprint.** WROOM-1-N8R2 (PCB antenna, internal) or
  WROOM-1U-N8R2 (U.FL connector) with a U.FL-to-RP-SMA bulkhead pigtail through the box wall
  and an external antenna, for metal panels, outdoor boxes or long range.
- **AUX7–AUX14**: every remaining safe GPIO as a digital input, on one pluggable terminal
  block. See the GPIO map.
- **IR1, IR2 outputs** (3.5 mm mono jacks) for standard stick-on IR emitters, on GPIO45 / 46
  with MOSFET drivers. See the IR note.
- **ETH header** for an optional Ethernet (and PoE) add-on board; see "Ethernet / PoE
  add-on" below.
- **QWIIC port** (JST-SH 4-pin I2C) on the I2C mux's third channel, for any Qwiic / STEMMA QT
  sensor or display without soldering.
- **Two addressable RGB LEDs, STATUS and AUX LED**, daisy-chained on one GPIO (WS2812B-2020, ESPHome
  `esp32_rmt_led_strip` with `num_leds: 2`, split into two lights with the `partition`
  platform). STATUS is firmware-owned; AUX LED is the user's to set from HA or automations.
  Each sits behind its own light pipe or window in the enclosure lid. Same part twice, no
  extra fee (≈ +$0.10).
- **On-board temperature / humidity / pressure: SHT40 + BMP580**, on a thermally isolated
  corner of the board (routed slot around it, vent hole in the box next to it, away from
  the HLK, LDO and ESP). Gives box temperature (safety / self-heating), approximate
  ambient temperature and humidity, and the **ambient pressure reference** for a pressure
  probe on ENV1/ENV2.
- **On-board I2S MEMS microphone** for appliance beeps and other known sounds,
  processed on the device only (no audio leaves the board). See the microphone note.
- **Two probe jacks, "Env Sensor 1" and "Env Sensor 2"** (silkscreen ENV1 / ENV2), not tied
  to a location. Each is on its own channel of an I2C mux, so both can take the same probe.
  Probes are whatever the application needs: air T/H/P, a DS18B20 for water or pipe
  temperature, an ambient probe on a lead (more accurate than the on-board sensor
  inside the box). Dryer example: ENV1 = exhaust duct, ENV2 = optional room probe.
- **CTs: 3.5 mm jack AND an internal 2-pos terminal block per channel, in parallel**, one
  shared burden resistor. Use one or the other per channel, not both.
- **Burden jumper per CT channel:** closed (default) = on-board burden for current-output
  CTs such as the SCT-013-000; open = 333 mV voltage-output CTs of any rating (50–400 A), for
  using the board on larger split-phase loads. See the CT range note.
- **Third CT channel, CT3 (N / AUX)**, on the ATM90E32's spare phase-C current input.
  On neutral it measures the 120 V part of the load (motors, controls, lights) separately
  from the 240 V part. On loads with no neutral it's free as an auxiliary channel (e.g. a
  120 V branch on L1). See the CT3 note.

- **Relay output for a contactor or control circuit** (RELAY: COM / NO / NC dry contact),
  for load shedding, interlocks or protection cutoffs. See the relay note.

- **Six AUX inputs**, one GPIO each, using every spare pin. AUX1 / AUX2 are full
  5V / SIG / GND inputs that are also ADC-capable (0–5 V analog via the divider pads):
  flow meter, pressure transducer, DS18B20, float. AUX3–AUX6 are digital inputs on a shared
  5V / GND block: floats, contacts, meter pulses. See the AUX note and GPIO map.
- **COIL SUPPLY terminal (L1F / N / L2)**: a separately fused L1 tap plus N and L2, so a
  120 V or 240 V contactor coil can be powered through the relay without a second feed.

## Board names and labels (silkscreen / firmware entity names)

| Label | What |
|---|---|
| MAINS: L1 / N / L2 | Supply terminal (N may be left unconnected, see Target loads) |
| CT1 (L1), CT2 (L2), CT3 (N / AUX) | CT inputs: jack + terminal each, with burden jumpers JP1–JP3 |
| ENV1, ENV2 | Env Sensor 1 / 2 probe jacks |
| USB | USB-C, power + flashing |
| AUX7–AUX14: 5V / 5V / AUX7 … AUX14 / GND / GND | Pluggable 12-position block, digital inputs |
| ETH | 2x5 header for the Ethernet / PoE add-on (5V, 3V3, GND x2, SCK, MOSI, MISO, ETH_CS, ETH_INT, POE_SENSE = AUX14) |
| ANT | U.FL (1U build only) |
| IR1, IR2 | 3.5 mm IR emitter outputs (tip = emitter +, sleeve = driven low) |
| QWIIC | JST-SH 4-pin I2C port (GND / 3V3 / SDA / SCL), SparkFun Qwiic / Adafruit STEMMA QT |
| BOOT, RESET | Buttons |
| STATUS | RGB status LED (firmware) |
| AUX LED | RGB LED for the user, chained after STATUS |
| MIC | Microphone port (keep clear) |
| RELAY: COM / NO / NC | Dry-contact relay output |
| AUX1, AUX2: 5V / SIG / GND | General inputs, analog-capable (flow, float, pulse, contact, 1-Wire, 0–5 V) |
| AUX3–AUX6: 5V / AUX3 / AUX4 + AUX5 / AUX6 / GND | Digital inputs (float, contact, pulse) |
| COIL SUPPLY: L1F / N / L2 | Fused L1 tap (F3) for a contactor coil, with N and L2 returns |

Firmware defaults use the same generic names (`CT1 current`, `ENV1 temperature`, …);
the application config renames them (e.g. `Dryer L1 current`, `Dryer exhaust
temperature`).

## Target loads

120/240 V split-phase only; no 3-phase, no 480 V. The same board should cover:

| Load | Typical feed | Neutral? | Notes |
|---|---|---|---|
| Dryer | 30 A, 240 V | yes | Heater on L1–L2, motor/controls on L1–N. |
| Hot tub / spa | 40–50 A, 240 V GFCI | yes | Heaters 240 V; pumps, blower, lights often 120 V. |
| Heat pump, AC condenser | 20–60 A, 240 V | **usually no** | Inverter units draw distorted current; LRA inrush 5–6x on fixed-speed. |
| Well pump | 15–30 A, 240 V | **usually no** | Short-cycling and dry-run show as run-time / power changes. |
| Pool pump | 15–20 A, 240 V (some 120 V) | varies | Variable-speed pumps have a VFD front end. |
| EV charger | 40–60 A, 240 V | usually no | |

What that requires of the board:

- **Run with no neutral.** Most 240 V-only loads bring just L1, L2 (+ ground). With N left
  unconnected, the two ZMPT primaries sit in series across L1–L2 and each reads about half;
  the total (V1·I1 + V2·I2 = V(L1–L2)·I for a 240 V-only load) still comes out right, so no
  firmware mode is needed. The HLK and the MOV must then be across **L1–L2**, not L–N, so the
  board powers up without neutral. HLK-5M05 is rated 90–264 V AC, fine at 240 V nominal.
  A 120 V-only load (L1 + N) would then need the HLK return moved to N: leave a second
  footprint for the HLK-return fuse (populate L2 or N, assembly option).
- **ZMPT primary resistors sized for 240 V** (≈ 120 kΩ per transformer, ~2 mA at 240 V), so
  a miswired L1–L2 connection on either channel can't overdrive one.
- **CT per load size** via the burden jumpers (below): SCT-013-000 up to ~60 A, 333 mV CTs
  above that.
- **Harmonics / inrush:** the ATM90E32 measures active power correctly on distorted
  (inverter, VFD) current; inrush simply clips for a few cycles, which only affects the
  peak-current reading.
- **Outdoor installs** (condenser, pool, spa, well): the enclosure needs an outdoor
  rating (UV-stable material, gasket, drip-down glands) and the radio needs range to the
  house; mount at the disconnect or the panel.
- **Env Sensor 1 / 2 jacks** carry over: a DS18B20 on a jack gives water temperature for a spa or
  pool, supply/return air for a heat pump.

## Metering chip options (ATM90E32 chosen; the rest kept for reference)

| Chip | LCSC | JLC | $ @10 | Stock | Channels | ESPHome | Notes |
|---|---|---|---|---|---|---|---|
| **ATM90E32AS-AU-R** | C177153 | ext | 5.22 | 1,021 | 3 V + 3 I | native `atm90e32` | Measures both leg voltages. Proven for split-phase (CircuitSetup). **Chosen.** Needs 16.384 MHz crystal. Phase-C current input = neutral CT. |
| 2 x BL0942 | C2837510 | ext | 0.68 ea (1.36) | 21,996 | 1 V + 1 I each | native `bl0942` (UART) | Measures both legs, one chip per leg, one UART each, no crystal. **No room for neutral:** a third chip would need a third UART, and the C3/C6 have two. |
| BL0939 + BL0942 | C2841044 + C2837510 | ext | 0.80 + 0.68 (1.48) | 5,730 / 21,996 | 1 V + 2 I, 1 V + 1 I | native `bl0939` + `bl0942` (UART) | Was the budget pick (dropped). BL0939 on L1 measures L1 voltage, L1 current and neutral current; BL0942 on L2. Still two UARTs, no crystal. |
| ADE7953ACPZ-RL | C515890 | ext | 2.61 | 3,274 | 1 V + 2 I | native `ade7953` | Shelly's chip. L2 voltage inferred (~1–2 % error if legs unbalanced). LFCSP. |
| STPM34TR | C129475 | ext | 2.76 | 231 | 2 V + 2 I | none (custom component) | Ideal topology, but firmware work + thin stock. |
| ATM90E26-YU-R | C616398 | ext | 1.97 | 532 | 1 V + 2 I | native `atm90e26` | 2nd current channel is meant for neutral; one voltage. |
| BL0939 | C2841044 | ext | 0.80 | 5,730 | 1 V + 2 I | native `bl0939` | Cheapest single chip; L2 voltage inferred. |
| ATM90E36A-AU-R | C481363 | ext | 7.37 | 88 | 3 V + 4 I | partial | Pricier sibling, low stock. |
| HLW8112 / RN8209C | C970140 / C80223 | ext | 0.60 / 0.62 | 8,947 / 3,139 | 1 V + 2 I | none | Cheap, no ESPHome support. |

## Rest of the board: chosen part vs cheaper / basic alternative

| Block | Function | Chosen | JLC | $ @10 | Cheaper or basic alternative |
|---|---|---|---|---|---|
| MCU | Module (internal antenna build) | **ESP32-S3-WROOM-1-N8R2 (C2913204)** | ext | 4.01 | – |
| MCU | Module (external antenna build) | **ESP32-S3-WROOM-1U-N8R2 (C3013944)** | ext | 4.02 | Same footprint; choose per build. Keep-out under the antenna end only matters for the -1. |
| MCU | External antenna kit (1U build, off-board) | U.FL-to-RP-SMA bulkhead pigtail + 2.4 GHz dipole | – | 3–6 *est.* | Bought separately, not JLC-assembled. |
| MCU | (alternative) | ESP32-C6-MINI-1-N4 (C5736265) | ext | 3.47 | ESP32-C6-MINI-1-N4 (C5736265) $3.47 if Thread matters more than sound classification. |
| MCU | BOOT / RESET | TS-1187A (C318884) x2 | **BASIC** | 0.02 | – |
| USB | USB-C 16-pin | USB-TYPE-C-017 (C2927037) | ext | 0.14 | – |
| USB | ESD | **SRV05-4 (C7420376), Preferred = no fee** | PREF | ~0.04 | Same part as SRV05-4-ES (C5180248, ext). Also used for all AUX / ENV / QWIIC ESD (4 channels each), so one no-fee part covers every ESD spot. |
| USB | CC pull-downs | 5.1 kΩ 0402 x2 | **BASIC** | 0.00 | – |
| Power | AC/DC 5 V isolated | **HLK-5M05 (C209907)**, Hi-Link, 85–264 VAC in, 5 V 1 A | ext (wave-soldered) | ~1.50–2.70 | JLC stocks it (~5k); my earlier "not in library" was a search-tool miss. Check the manufacturer at order: the same MPN also appears as C917669 under another brand. HLK-10M05 (C403745) if 10 W is ever needed. HLK-5M05 is only "designed to meet" UL; no UL file found. **UL options:** Mornsun LS05-13B05R3 (C784062, ~$1.83 @10 at LCSC, SIP, 85–305 VAC; datasheet claims UL62368, not confirmed in JLC's assembly library) or MEAN WELL IRM-05-5 (C48603696, $4.94 at JLC, UL62368-1, 45.7×25.4 mm). Confirm either in UL Product iQ before relying on it. |
| Power | 3.3 V LDO | AMS1117-3.3 (C6186) | **BASIC** | 0.21 | An ext AMS1117 is $0.05 but adds the $3 fee: basic is cheaper below ~60 boards. |
| Power | HLK / USB OR | SS34 (C8678) x2 | **BASIC** | 0.04 | B5819W (C8598) basic, $0.03. |
| Power | Bulk / decoupling | MLCCs | **BASIC** | ~0.10 | – |
| Mains | Fuses (L1 500 mA, L2 1 A, time-lag) | 2010T-series 250 V radial 5.08 mm | ext | 0.04 *est.* | Same series is in stock at 2 A / 3.15 A for $0.03; Littelfuse TR5 372 is ~$1. |
| Mains | MOV (L1–L2, works with or without neutral) | 10D471K equivalent RM10D471KD1IE100 (C2761661) | ext | 0.06 | Same size/rating as C8760 ($0.08) with 67 J vs 42 J. 07D471K (C49072860) $0.03 but 20 J. |
| Mains | MAINS L1 / N / L2 | 3-pos 5.08 mm screw terminal | ext | 0.10 *est.* | – |
| Metering | Crystal | 16.384 MHz HC-49S (C11247) | ext | 0.09 | SMD 3225 oscillators are $1.26. |
| Metering | Anti-alias RC | 1 kΩ + 33 nF | **BASIC** | ~0.15 | – |
| V sense | Voltage transformer x2 | ZMPT101B (C111858) | ext | 0.80 ea | – |
| V sense | Primary series R (3 x 1206 each, sized for 240 V) | ~39 kΩ 1206 x6 | **BASIC** | 0.06 | – |
| V/I sense | Burden resistors x5 (0.1 %; 2 V + 3 CT) | 0.1 % 0805 | ext | 0.05 ea *est.* | 1 % basic works if each board is calibrated in ESPHome anyway. |
| CT | Plug-in CT input x3 (CT1–CT3) | 3.5 mm jack, e.g. PJ-342D (C2689707) | ext | 0.59 | PJ-320/PJ-313 class ~$0.10 *est.* |
| CT | Wired CT input x3 (CT1–CT3) | 2-pos screw terminal, inside the box | ext | 0.08 *est.* | – |
| CT | Burden jumper JP1–JP3 (in series with each CT burden) | 0 Ω 0805 | **BASIC** | 0.00 | Or a cuttable solder jumper in copper (no part at all). The 0 Ω is easier to put back. |
| Env sensors | 2 x port: Env Sensor 1, Env Sensor 2 | JST-SH 4-pin, same part as QWIIC (SM04B-SRSS-TB, C160404 *confirm*), x2 | ext (shared fee) | 0.10–0.40 ea *est.* | Qwiic / STEMMA QT pinout. See note below. |
| AUX | AUX7–AUX14 terminal | 3.81 mm pluggable, 2x6 (KF2EDGRH-3.81-2*6P, C577688) + mating plug | ext | 0.77 + ~0.50 plug *est.* | New part (one fee). Low-voltage only, on the SELV edge. |
| AUX | Input conditioning x8 (pull-up, series R, 1 nF) + 4-ch ESD arrays x2 | passives + ESD | **BASIC** (ESD *est.*) | 0.35 | – |
| Expansion | ETH header (2x5, 2.54 mm): 5V, 3V3, GND x2, SCK, MOSI, MISO, ETH_CS, ETH_INT, POE_SENSE (shared with AUX14) | pin header | **BASIC** *est.* | 0.05 | Populate only when the add-on is fitted, or leave as pads. |
| Expansion | QWIIC port (JST-SH 1.0 mm 4-pin, SMD right-angle) | JST SM04B-SRSS-TB (C160404 *confirm*) or an SH1.0 clone | ext | 0.10–0.40 *est.* | On the mux's 3rd channel (below). 3V3 through the shared PTC. |
| Env sensors | I2C mux, one channel per jack (ENV1, ENV2, QWIIC; 4th spare) | PCA9546APW,118 (C149507) | ext | 0.56 | TCA9546APWR (C201653) $0.87. Lets both jacks take identical probes (same I2C address) and keeps a shorted or hot-plugged cable off the on-board bus. ESPHome `tca9548a` component. |
| Environment | Temp + humidity (on board) | **SHT40-AD1B (C2848306)** | ext | 1.58 | SHT45 (C5221601) $5.28 for ±0.1 °C; not worth it inside a box that runs warm. Skip the $0.78 "SHT40-N-NF" listing (unclear origin). |
| Environment | Barometric pressure (on board) | **BMP580 (C22391138)** | ext | 1.01 | BME280 (C92489) does T/H/P in one part but is $7.34, with ±3 % RH and ~4x worse relative pressure. BMP388 is $7.02 (Bosch) or $1.30 (Tokmas clone, avoid). |
| Audio | I2S MEMS microphone, bottom port over a board hole | MSM261S4030H0R class; LinkMems LMD4030T261 is the JLC-stocked lookalike (C7496898 / C7587900) | ext | 0.50–1.00 *est.* | *Confirm it's I2S (not PDM or analog) and the pinout before layout.* ICS-43434 (TDK) is the known-good ESPHome part, consign it if the JLC one is doubtful. |
| Relay | SPDT power relay, 5 V coil, ≥ 4 kV coil–contact (reinforced) | **HF115F/005-1ZS3 (C9225)** | ext | 2.60 | Stock is thin (~400); confirm at order. SRD-05VDC-SL-C (C35449, $0.35, 64k stock) is SPDT too, but only ~1.5 kV coil–contact: OK only if the contacts never see mains (24 VAC class 2 circuits). |
| Relay | Coil driver + flyback + gate pull-down | AO3400A (C20917) + 1N4148W (C81598) + 10 kΩ / 100 Ω | **BASIC** | 0.11 | – |
| Relay | RELAY COM / NO / NC | 3-pos 5.08 mm screw terminal, same series as MAINS | ext | 0.10 *est.* | Same part as MAINS, so no extra fee. |
| Relay | COIL SUPPLY L1F / N / L2 | Same 3-pos 5.08 mm terminal | ext | 0.10 *est.* | Same part, no fee. |
| Relay | F3 coil-supply fuse, 2 A time-lag, on the L1 tap | 2010T-series 250 V radial | ext | 0.03 | Same series as the other fuses (2 A is in stock at $0.03). Sized for contactor coil inrush. |
| Relay | Contact snubber (optional, DNP) | RC or MOV pads across COM–NO | – | – | Populate for inductive contactor coils if contacts pit. |
| AUX | AUX1 / AUX2 terminals | 3-pos 5.08 mm screw terminal x2, same series as MAINS / RELAY | ext | 0.10 ea *est.* | Same part, no extra fee. Place them on the SELV side, away from MAINS/RELAY, so identical terminals can't be confused. |
| AUX | Input conditioning x2: 10 kΩ pull-up to 3V3, 1 kΩ series, 1 nF (τ ≈ 1 µs, passes IR-receiver and fast pulse signals; debounce is in firmware), ESD diode, DNP divider pads for 5 V push-pull outputs | passives + ESD | **BASIC** (ESD *est.*) | 0.06 ea | – |
| AUX | AUX3–AUX6 terminal block | 2 x the same 3-pos 5.08 mm terminal, butted as a 6-way: 5V / AUX3 / AUX4 + AUX5 / AUX6 / GND | ext | 0.20 *est.* | Same part again, no fee. |
| IR | IR1 / IR2 jacks | Same 3.5 mm jack as the CT inputs (PJ-342D, C2689707), ring unused | ext | 0.59 ea | Same part, no fee. Label clearly and keep apart from CT1–CT3. |
| IR | Drivers x2: AO3400A low-side + 10 kΩ gate pull-down + emitter resistor (≈ 47–100 Ω from 5 V, sets intensity) | AO3400A (C20917) + resistors | **BASIC** | 0.10 ea | – |
| AUX | Input conditioning x4 more (same as AUX1/2, no divider pads) | passives + ESD | **BASIC** (ESD *est.*) | 0.05 ea | – |
| AUX | 5 V feed protection (shared) | 0805/1206 PTC, ~200 mA | ext *est.* | 0.05 | Shares the ENV jacks' PTC if it's the same value. |
| Accelerometer | 3-axis | **SC7A20HTR (C19274408)** — see accelerometer note | ext | 0.29 | ESPHome-native options stocked at JLC: only MPU-6050 (C24112, Preferred = no fee) at $11. MSA301/MSA311, MPU6886, BMI160 are native but not in the JLC library. |
| Misc | I2C pull-ups | | **BASIC** | 0.03 | – |
| Status | RGB LEDs x2, STATUS + AUX LED (addressable, chained, 1 GPIO) | **WS2812B-2020-V6 (C52917434)** x2 | ext | 0.09 ea | SK6812MINI-E (C5149201) $0.08, reverse-mount so it can shine through a hole in the board into a light pipe. A plain common-anode RGB (XL-1615RGBC-YG, $0.03) needs 3 GPIOs and is dim on blue/green at 3.3 V. |
| Status | LED supply drop + decoupling + data resistor + 10 kΩ data pull-down | B5819W (C8598) + 100 nF + 33 Ω + 10 kΩ | **BASIC** | 0.04 | Powers the LED from 5 V through the diode (~4.4 V) so the 3.3 V data line meets its logic threshold. |

## MCU platform option: ESP32-P4 + C6 (as on mmkeypad), not chosen yet

Same split as the mmkeypad ws43: the P4 does the work, a C6 is the radio over
`esp_hosted` (SDIO). Chip-down here, not a Waveshare board.

| | S3 (chosen) | P4 + C6 |
|---|---|---|
| MCU parts | S3-WROOM-1-N8R2 $4.01 | ESP32-P4NRW32 (32 MB in-package PSRAM; LCSC C22387510, JLC C54540373, ~$4.70) + C6-MINI-1 $3.47 + 16 MB QSPI flash (W25Q128JVSIQ, C97521, basic, $2.24) + 40 MHz crystal + P4 power passives ≈ $11 |
| Ethernet | W5500 add-on over SPI (~$4–5) | Native EMAC: IP101GRI PHY (C703537, $0.96) + magjack + 50 MHz ref, on the main board (RMII doesn't go over a header well) ≈ $2 |
| PCB | 2-layer | 4-layer (QFN-104, 0.35 mm pitch, high-speed PSRAM/SDIO): ≈ +$1.5–3 a board at qty 10 *est.* |
| Compute | 2 x 240 MHz, 2 MB PSRAM | 2 x 400 MHz with AI/SIMD extensions, 32 MB PSRAM: far more room for sound classification |
| Radio | Wi-Fi 4 + BLE 5 on-chip | Wi-Fi 6 + BLE 5 via the C6; the C6's Thread radio isn't usable through ESPHome's hosted mode *as far as known; confirm* |
| Firmware | one image | two images (P4 app + C6 esp_hosted slave), ESPHome P4 + `esp32_hosted` support is newer; mmkeypad found the hosted link isn't brought up on wired-only boot without an explicit connect |
| Board delta | – | ≈ +$7–9 parts a board with Ethernet built in (vs S3 + Ethernet add-on ≈ +$4–5 for wired units only), plus 4-layer and a much harder layout and bring-up |

When P4 + C6 is worth it: Ethernet standard on every unit, or audio classification
beyond what the S3 can hold. For a monitor whose wired builds are a minority, the S3 +
optional W5500 add-on is cheaper and lower-risk; keep P4 + C6 as a later "Pro" variant.

## Ethernet / PoE add-on (separate small board, optional)

The S3 has no Ethernet MAC, so Ethernet goes over SPI with a W5500 (ESPHome `ethernet:`
`type: W5500`, ESP-IDF). It plugs onto the ETH header and shares the metering SPI bus.

| Function | Part | JLC | $ @10 | Note |
|---|---|---|---|---|
| Ethernet controller | W5500 (C32843) | ext | 2.47 | DM9051NP (C113756) $2.83 is the alternative, thin stock. |
| Crystal | 25 MHz 3225 | basic *est.* | 0.10 | |
| RJ45 with magnetics | **PoE-rated** magjack: HBJ-6117ANL, or the SMD `RJ45-SMD_8P-P1.27_RC02015` already in the backbox-poe `jlclib` | ext *est.* | 0.60–1.00 | HR911105A is **not** PoE-rated; only for the Ethernet-only build. |
| PoE PD (PoE build only) | **DP9900M-5V (C5380106)**, SDAPO, Ag9900M-compatible footprint: isolated 1.5 kV, 802.3af, 5 V, 6 W @ 85 °C | ext | ~4.46 | Same module as the mmkeypad backbox-poe carrier (settled there 2026-07-23 against discrete PDs and other modules); reuse its `jlclib:Ag9900M` footprint and symbol. Feeds the main board's 5 V rail through the same OR-diodes as USB and the HLK. |
| PoE bridges (PoE build only) | 2x **MB10S (C2488), BASIC** | **BASIC** | 0.02 ea | The DP9900 has no internal bridges; one per pair set (Mode A and Mode B). Same 1 kV / 1 A rating as MB10F (C108823, ext) in the MBS package; backbox-poe used MB10F. |
| Header + passives | 2x5 socket, decoupling, LEDs | basic | 0.30 | |

- Ethernet-only add-on ≈ $4–5 parts; Ethernet + PoE ≈ $9.
- Lessons carried over from backbox-poe:
  - Magjack must be PoE-rated (power flows through its centre taps).
  - Add a PoE-present sense (divider from the PoE 5 V to a GPIO, via the ETH header's
    spare pin, sharing AUX14) so firmware can report PoE dropouts; backbox-poe couldn't.
  - Every LED-strip / buffer data line gets a pull-down, so nothing runs uncapped while
    the MCU is in reset (the uncapped halo cooked backbox-poe's PoE module). Here that's
    the STATUS LED data line.
  - Power budget is easy: this board draws ~1.5–2 W (S3 on Ethernet, relay coil, LED)
    against the module's 6 W.
- ESPHome builds are either Wi-Fi or Ethernet, not both at once, so the wired variant is a
  separate firmware build; BLE still works on Ethernet builds.
- **Why PoE when mains is already there:** the HLK runs off the monitored circuit, so a
  tripped breaker or open disconnect takes the monitor down with it. With PoE (or USB) also
  feeding the 5 V rail, the monitor stays up and reports "supply lost", which matters most
  for well pumps, sump-adjacent loads and HVAC. Without that, Ethernet alone is enough.
- Isolation: the magjack gives the Ethernet side its 1.5 kV isolation; the add-on sits
  entirely in the SELV area, away from MAINS / RELAY / COIL SUPPLY.

## Assembly cost-down (JLC Economic PCBA, qty 10)

At qty 10 the biggest assembly cost is the **extended-part fee** (~$3 per unique extended
part per order): about 29 unique extended parts today ≈ $87 an order ≈ **$8.70 a board**.
Through-hole joints are the next lever (hand/wave soldered, charged per joint; *confirm the
current rate in the quote*): ~80 THT joints today.

### A. Exact equivalents / Basic-Preferred swaps (applied above, no design change)

| Change | Saves per order | Notes |
|---|---|---|
| SRV05-4-ES → **SRV05-4 (C7420376, Preferred)**, and use it for every ESD spot (USB, AUX, ENV, QWIIC) | 2 fees ($6) | Same part; Preferred = no fee on Economic. Replaces the separate "ESD *est.*" part. |
| MB10F → **MB10S (C2488, Basic)** on the PoE add-on | 1 fee ($3) on add-on orders | Same rating, MBS footprint. |
| 10D471K C8760 → C2761661 | ~$0.02 a board | Same size, more energy rating; still extended. |
| Already basic: AMS1117 (C6186), SS34 (C8678), B5819W, 1N4148W (C81598), AO3400A (C20917), TS-1187A (C318884), all R/C | – | Keep every passive at a Basic value: 10 k, 1 k, 100 nF, 1 nF, 5.1 k, 33 Ω, 0 Ω. |

### B. Consolidations (small design changes, same function)

| Change | Saves per order | Trade-off |
|---|---|---|
| Fuses 500 mA / 1 A / 2 A → **one 1 A time-lag** for L1, L2 and the coil tap | 2 fees ($6) | 1 A T still covers a contactor coil's inrush; metering-side fault current is tiny either way. |
| Burden resistors 0.1 % → **1 % Basic** | 2–3 fees ($6–9) | Each board is calibrated in ESPHome anyway; pick burden values from the Basic list. |
| CT 2-pos terminals → **the same 3-pos 5.08 part** (two of them = CT1± CT2± CT3±) | 1 fee ($3) | Six positions in two blocks; label clearly. |
| AUX7–AUX14 pluggable 2x6 + plug → **4 x the same 3-pos 5.08 part** | 2 fees ($6) + ~$0.85 a board | Fixed screw terminals instead of pluggable; more board edge. |
| *(applied, rev 6)* ENV1 / ENV2 RJ11 → **JST-SH 4-pin, same part as QWIIC** (Qwiic-compatible probes) | 1 fee ($3) + ~$0.30 a board + ~12 THT joints | SH is SMD and fine inside the box with the cable through a gland; less rugged than RJ11 for long or often-replugged runs. Bonus: any off-the-shelf Qwiic sensor works on ENV1/ENV2. |
| ETH header → **unpopulated pads** (fit only on wired builds) | 1 fee ($3) + 10 THT joints | Header soldered by hand when the add-on is used. |

### C. Leave unpopulated by default (one PCB, per-SKU BOMs)

JLC only charges for what's placed. Footprints stay; each build's BOM populates what it needs.

| DNP by default | Saves | Build that fits it |
|---|---|---|
| CT terminal blocks (jacks stay; SCT-013 CTs come with 3.5 mm plugs) | ~$0.20 + 12 THT joints | "Wired CT" build, or hand-solder |
| IR1 / IR2 jacks + drivers | ~$1.40 | IR build |
| AUX7–AUX14 terminals + conditioning | ~$0.75 + 12 joints | "Expansion" build |
| Relay, COIL SUPPLY, F3 | ~$2.80 + 1 fee + ~15 joints | "Control" build (hot tub / EV shedding, pump protection) |
| Contact snubber, divider pads | – | already DNP |

A **dryer build** with jacks-only CTs, no relay, no IR and no AUX7–14 drops ~5 fees and
~$5 of parts.

### D. Things to do yourself after delivery (not JLC-stocked anyway)

- **HLK-5M05:** JLC stocks it (C209907) and wave-solders it, so no consignment is needed.
- External-antenna pigtail, PoE module if out of stock at JLC.

### E. Not worth changing

- **Relay HF115F ($2.60):** the cheap SPDT relays at JLC (SRD-05VDC $0.35, HK4100F $0.53)
  don't have reinforced coil–contact isolation, which is needed if the contacts carry
  mains. Only drop it if the relay is limited to 24 VAC control circuits.
- **USB-C:** no Basic USB-C exists; removing it (pogo-pad flashing only) saves one fee but
  loses USB bench power and easy recovery.
- **Crystal:** the HC-49S THT ($0.09 + 2 joints) beats the SMD 3225 ($1.26).
- **ICs, sensors, mic, WS2812B, mux:** no Basic equivalents; each is one unavoidable fee.
- Keep **every SMD part on the top side**: a second assembled side adds setup and stencil
  cost (the mic is top-mounted over a board hole, so it doesn't need the bottom).

### Net effect (all of A + B, full-feature build, qty 10)

About 12 fewer extended parts (≈ $36 an order ≈ **$3.60 a board**), ≈ $1.20 a board less in
parts, and ~35 fewer THT joints: **≈ $41.50 → ≈ $36** assembled, and ≈ $35 with the HLK at its
real JLC price (~$1.50–2.70, not the $3.50 estimate). The dryer build with C on
top lands nearer **$30**. At qty 50 the fees mostly disappear (≈ $0.70 a board in total).

## Totals (parts only, per board, qty 10)

| Board | Parts |
|---|---|
| S3-WROOM-1-N8R2, ATM90E32, SHT40 + BMP580, I2S mic, SC7A20H, RGB LED, relay output + coil supply, AUX1–AUX6 inputs, CT1–CT3 with burden jumpers, ENV1/ENV2 jacks + QWIIC + mux, AUX7–AUX14 block, IR1/IR2, ETH header | **≈ $30** |

The neutral channel accounts for ≈ $0.75 of that (jack, terminal, burden, RC filter).

**Order overhead (qty 10):** ~15 unique extended parts x $3 ≈ $45, plus setup/stencil
~$10, PCB ~$5–10, THT soldering ~$5–15, shipping ~$20–30 → about $9–11 per board. Swapping
to Basic/Preferred where shown, and combining identical terminal blocks / resistor values,
is how that fee count comes down. At qty 50 the overhead is ~$2–3 per board.

**Assembled board, qty 10: ≈ $41.50.** External-antenna build: same board price plus a $3–6
antenna kit. (IR1/IR2 add ≈ $1.40, no new fee; AUX7–AUX14 + ETH header add ≈ $1.60 and one fee; the on-board SHT40 + BMP580 add ≈ $2.65 in parts and two
extended-part fees, ≈ $0.60 a board; the mic ≈ $0.75 plus one fee, ≈ $0.30 a board; the
relay output ≈ $2.80 plus one fee, ≈ $0.30 a board.)

Off-board per unit: 3 x SCT-013-000 split-core CT for CT1–CT3 ($18–24), plus probes for the
application. Dryer example: an ENV1 duct probe with temperature, humidity and pressure (SHT4x + BMP580 on a small
probe board, or an off-the-shelf BME280 probe, ~$5–10); optionally an ENV2 room
probe (~$5–10).

## Notes

- **Env Sensor 1 / 2 ports:** JST-SH 4-pin with the Qwiic / STEMMA QT pinout (GND, 3V3, SDA, SCL),
  the same part as the QWIIC port, so any off-the-shelf Qwiic sensor or cable works. Inside the box
  with the probe cable through a gland at the ENV1 / ENV2 positions on the bottom edge. Less rugged
  than RJ11 for long or often-replugged runs; I2C only (no 1-Wire DS18B20 option). Was RJ11 until rev 6.
- **CT jack + terminal:** they share one burden resistor. With the burden jumper closed
  only current-output CTs (e.g. SCT-013-000, 50 mA) can go on either; voltage-output CTs
  (SCT-013-030, 333 mV CTs) need the jumper open. A
  switched jack (PJ-313 style) could disconnect the terminal when a plug is in, if we
  want to make double-connection impossible.
- **CT3 (N / AUX):** on neutral, I_N is the sum of the 120 V loads, while 240 V loads
  (L1–L2) show only in CT1/CT2. That splits motors/controls from heaters, and gives a
  cross-check (more than standby draw on neutral with the load idle points at a fault).
  Dryer example: drum motor on neutral vs heater on the legs makes "tumbling, heat off"
  (cool-down, wrinkle guard) unambiguous. Neutral never
  carries more than the 120 V load (~5–10 A), so its burden can be larger than the legs'
  for better resolution at low current; ESPHome calibrates each channel's gain separately.
  On the ATM90E32, tie the phase-C voltage input to L1 (or ignore phase-C power) and read
  only phase-C current.
- **CT range / larger loads:** the burden value, not the CT, sets each channel's full scale.
  Default build (dryer-class loads): CT1/CT2 burdens for ~40 A peak and CT3 for ~10 A with
  the SCT-013-000. For a 100–400 A load (EV charger, heat pump, 200 A main), remove the
  channel's 0 Ω and use a 333 mV CT of the needed rating; set its gain in ESPHome. 333 mV
  CTs are the meter-industry standard and are safe to unplug while the conductor is live;
  a large current-output CT with no burden can develop a dangerous voltage. ATM90E32: a
  333 mV CT drives the current input directly (as on CircuitSetup's meters), so no
  divider is needed.
  The voltage side stays 120/240 V split-phase only (2 x ZMPT101B, HLK ≤ 264 V AC);
  3-phase or 480 V would need a board revision.
- **Microphone:**
  - Hardware: I2S needs 3 GPIOs (BCLK, WS, DATA). Bottom-port mic over a hole in the board,
    a matching hole in the box wall with a gasket, and a dust mesh or acoustic membrane so
    lint doesn't get in. Keep it away from the HLK.
  - ESPHome: `i2s_audio` microphone + `sound_level` sensor give relative loudness (dBFS,
    peak and RMS), enough for "a loud sound happened". The S3 is the platform ESPHome's
    audio components are mainly built and tested on.
  - Beep detection: appliance beeps are pure tones (typically 2–4 kHz) in short
    repeated bursts. A Goertzel filter at the beep frequency plus a burst-count rule is
    a small custom component (not in ESPHome) and is cheap on the S3. Learn the
    frequency once from a recording of the appliance's beep.
  - What it adds over power sensing: the appliance's own alert beeps, and any other
    appliance in earshot (dryer example: the **washer's** end-of-cycle beep, a washer
    monitor for free). Other "known noises" (belt squeal, bearing whine, a pump running
    dry, something metal tumbling in a dryer, a smoke/CO alarm) can use a small trained
    classifier (TFLite Micro / ESP-DL in a custom component, model in PSRAM), trained on
    recordings of the actual sounds. Start with tone rules; add the classifier later.
  - Privacy: the firmware processes audio locally and exposes only levels and detected
    events; leave out `voice_assistant` and any streaming. Worth stating on a product page.
- **Accelerometer:** ESPHome's native accelerometers are MPU6050, MPU6886, BMI160 and
  MSA301/MSA311. Of those, JLC stocks only the MPU-6050 ($11, end-of-life, includes an
  unneeded gyro). Options, in order:
  1. SC7A20H ($0.29) or LIS2DH12 ($0.84) with a small I2C external component (the LIS2DH
     register set; the current firmware doesn't read the accelerometer yet, so this is
     new code either way).
  2. MSA311 consigned to JLC from LCSC/Mouser stock (native `msa3xx`, includes activity
     and tap detection), if it can be sourced.
  3. MPU-6050 ($11) for zero firmware work.
  Power already shows when the load runs, so the accelerometer only adds vibration /
  imbalance data.
- **Firmware:** SHT40/SHT45 are native in ESPHome (`sht4x`), as is BME280 (`bme280`). The
  BMP580 should run on ESPHome's `bmp581` component (same register map; *confirm the chip
  ID check accepts the 580*). I2C addresses on the main bus don't collide: SHT40 0x44,
  BMP580 0x46/0x47, SC7A20H 0x18/0x19, PCA9546 0x70; the ENV1/ENV2 probes and QWIIC devices sit behind the mux, so their addresses can repeat.
- **Probe pressure vs ambient pressure** (on-board BMP580 as the reference). Dryer
  example, blocked-vent detection: duct static pressure on a
  clear dryer vent is roughly 50–150 Pa above the room, and lint build-up or a crushed
  duct pushes it up. Subtract the on-board reading from the duct probe's (ENV1), zeroing the
  offset each time the dryer is idle, and trend it run over run.
  - Two BMP580s are good to about ±6 Pa relative and drift ~0.5 Pa/K. The duct heats
    ~30–40 K during a run, so expect ~15–20 Pa of temperature drift, partly correctable
    from the probe's own temperature. Good enough to see a vent going from 80 to 200 Pa.
  - A BME280 duct probe is ~±12 Pa and ~1.5 Pa/K (~50–60 Pa of drift over a run), too
    coarse to trust beyond "badly blocked".
  - For real accuracy, a differential sensor (Sensirion SDP810 / SDP3x, ESPHome `sdp3x`,
    ~$15–25, not at JLC) with a tube into the duct and the other port open to the room.
  - The box must breathe for the on-board pressure to be ambient: the glands aren't
    airtight, but add a vent or ePTFE breather (also needed outdoors for condensation).
- **AUX inputs:**
  - Flow meter: hall-effect pulse meters (YF-S201 type, 5–24 V) run from the 5 V pin;
    open-collector output works with the on-board pull-up. ESPHome `pulse_meter` /
    `pulse_counter` (the S3 has hardware pulse counters), calibrated in pulses per litre.
  - Float switch: dry contact between SIG and GND, ESPHome `gpio` binary sensor with
    `delayed_on` / `delayed_off` to ignore sloshing. Use a normally-closed float so a cut
    wire reads as an alarm, not as "OK".
  - Example pairings: pool/spa or well pump: flow on AUX1 (no flow while the pump draws
    power = dry run / blocked), float on AUX2 (low water); HVAC: condensate pan float;
    any load: leak float under the appliance. Either can trip the RELAY in firmware.
  - A firmware float trip is an automation, not a safety device: where code requires an
    overflow cutoff (e.g. AC condensate), keep the listed float switch wired in series
    with the 24 VAC call as well.
- **GPIO map (ESP32-S3-WROOM-1-N8R2).** The module brings out GPIO0–21 and 35–48 (36 pins).
  The N8R2 has quad PSRAM, so GPIO35–37 stay free (octal-PSRAM R8 parts lose them).
  *Verify against the S3-WROOM-1 datasheet before layout.*

  | GPIO | Use | Note |
  |---|---|---|
  | 19, 20 | USB D− / D+ | fixed (native USB: flashing, logs, JTAG) |
  | 0 | BOOT button | strapping (low = download) |
  | 12, 11, 13, 10 | SPI to ATM90E32: CLK, MOSI, MISO, CS | the FSPI IOMUX pins |
  | 8, 9 | I2C SDA, SCL | |
  | 14, 21 | Accelerometer INT1, INT2 | |
  | 15, 16, 17 | I2S mic BCLK, WS, DATA | |
  | 48 | RGB LED chain: STATUS, then AUX LED | 10 kΩ pull-down on the data line |
  | 47 | Relay | 10 kΩ pull-down, off at boot |
  | 1, 2 | AUX1, AUX2 | ADC1 (analog-capable) |
  | 4, 5, 6, 7 | AUX3–AUX6 | ADC1 too, so every AUX input can read analog |
  | 43, 44 | UART0 TX / RX | test pads for debug |
  | 3, 18 | ETH_CS, ETH_INT (add-on header) | Both may be pulled up. GPIO3 straps only the JTAG source (eFuse-dependent), harmless. W5500 reset is handled on the add-on (RC) or by SPI soft reset, so no reset pin. |
  | 35–42 | AUX7–AUX14 | digital only (no ADC). 39–42 are the JTAG pins; USB JTAG is used instead |
  | 45, 46 | IR1, IR2 outputs | Strapping pins that must be **low** at reset (GPIO45 high selects 1.8 V flash and the module won't boot; GPIO46 high blocks BOOT-button download mode). The IR drivers' 10 kΩ gate pull-downs hold them low, which is exactly the safe level, so outputs here are ideal. Nothing with a pull-up may go on these. |

  All 36 GPIOs are assigned; the ETH header shares the ATM90E32's SPI bus (own chip select).
- **IR outputs (IR1, IR2):**
  - ESPHome `remote_transmitter` on the S3's RMT peripheral (carrier 38 kHz, or whatever
    the device uses), one instance per jack; the status LED uses another RMT channel, the
    S3 has four for transmit.
  - Works with standard 3.5 mm mono stick-on emitters (the Xantech / Control4 style).
    Emitter current is set by the series resistor (~20–50 mA pulsed); a blaster-style
    high-power emitter can take a lower value.
  - Uses: control the equipment from the monitor (mini-split / window AC / heater remote
    codes, a TV or receiver in the same room), driven by HA automations or by local rules
    (e.g. turn the mini-split off when the power reading says it's short-cycling).
  - Learning codes: an IR receiver module (TSOP38238-type, 3–5 V, demodulated output) on any
    AUX input works with ESPHome `remote_receiver`; the 1 nF AUX filter is fast enough.
- **AUX as outputs:** AUX pins can be set as logic-level outputs (3.3 V, ~3 mA through the
  1 kΩ series resistor): fine for an external SSR or relay module's logic input, not for an
  LED or an IR emitter directly. That's what IR1/IR2 are for.
- **Relay output:**
  - Dry contact (COM / NO / NC), rated 16 A / 250 VAC, so it can drive a contactor coil of
    any voltage (24 VAC from an HVAC transformer, 120 or 240 VAC) or break a low-voltage
    control signal. It is not meant to switch the load itself; the contactor does that.
  - Fail-safe: the relay is off at power-up, reset and watchdog reboot (gate pull-down, a
    non-strapping GPIO, ESPHome `restore_mode: ALWAYS_OFF`). Wire the contactor so the
    *safe* state is the de-energized one: for load shedding, use NC so a dead monitor
    leaves the load running; for a protection cutoff, use NO so the load runs only while
    the monitor says it's OK.
  - Uses: shed a hot tub heater, EV charger or water heater during TOU peak or when the
    house is near its service limit; cut a well or pool pump on dry-run (power drops
    while running) or short-cycling. For heat pumps / AC, break the thermostat's 24 VAC
    call (Y) rather than the compressor contactor, so the unit's own protections and
    delays stay in charge.
  - Isolation: when the contacts carry mains, they're a hazardous zone like the MAINS
    terminal, so the relay sits on the mains/SELV boundary with the same ≥ 6.4 mm
    reinforced spacing and slot, and its wiring leaves through its own gland or knockout.
  - Coil is ~80 mA from 5 V; the HLK-5M05 (1 A) and USB both cover it.
  - **Powering the contactor coil (COIL SUPPLY):**
    - 120 V coil: jumper L1F → COM, NO → coil A1, coil A2 → N.
    - 240 V coil (works without neutral): L1F → COM, NO → coil A1, coil A2 → L2.
    - 24 VAC coil: no on-board 24 V; take R from the equipment's own 24 VAC transformer to
      COM and wire the coil return to its C, or use a 240 V-coil contactor and COIL SUPPLY.
    - Dry-contact use (switching someone else's circuit): leave COIL SUPPLY unused.
    - F3 (2 A time-lag) fuses the tap separately from the metering/HLK fuses, so a shorted
      coil wire blows F3 without taking the monitor down. Coil current goes through the
      board only via this tap and the relay contacts, not through any CT or metering path.
  - A board that switches loads falls under control standards (UL 60730) on top of the
    metering, if this is ever sold.
- **Mains on the PCB:** HLK and ZMPT primaries keep mains on the board, so the layout needs
  ≥ 6.4 mm reinforced spacing to SELV with slots, and a sold product would want UL/ETL review.
