# 240 V Appliance Monitor v1: kit spec

An inline energy monitor and switch for one 240 V split-phase appliance on a
**circuit up to 50 A** (40 A continuous): dryers, ranges, water heaters, EVSEs,
with sensor ports. ESPHome-native, local-only. Sold as an assembled, tested
board plus enclosure, a kit for Home Assistant users.

First target: electric dryer (the 702 Whirlpool GEW9200LL1). Same hardware,
different firmware profile: range, water heater, EVSE, mini-split, hot tub,
well pump.

Supersedes `board-plan.md` (PZEM carrier). `firmware/dryer-power.yaml` (S3 +
PZEM) stays as a bench rig.

## Scope

| In v1 | Not in v1 |
|---|---|
| 240 V split-phase, ≤ 50 A circuit / 40 A continuous | 60 A+ circuits (48 A EVSEs) |
| **4-wire (L1 L2 N G) and 3-wire no-neutral (L1 L2 G)** loads | Old 3-wire with N, no G (10-30/10-50): not allowed |
| Per-leg V, I, P, PF, energy, frequency | 120 V appliances: use an ESPHome smart plug + our profile packages |
| 2-pole switching (both hot legs) | Overcurrent/ground-fault *protection*: the breaker does that, and we never claim to |
| On-board mic, accelerometer, terminal temps | Matter (ESPHome has none; maybe a separate firmware later) |
| Qwiic port, leak/1-Wire port, optional dryer-bus port | |

## Install (dryer)
The box mounts on the dryer's back panel (magnets or VHB), next to the
terminal-block cover. The dryer's existing cord lands on the box's IN studs. A
supplied 4-lead jumper harness (10 AWG, ring lugs both ends) runs OUT → dryer
terminal block (L1 N L2) + cabinet ground screw. The cord's strain relief moves
to the box. Neutral-ground strap stays removed (4-wire).

**Piggyback variant (under evaluation):** the box replaces the dryer's terminal
access cover, and the OUT side bolts straight onto the dryer's terminal-block
screws through rigid tinned-copper bus tabs soldered to the PCB (never bare
PCB copper under a screw, because FR4 creeps and the joint loosens). No harness.
Needs a per-brand tab pitch and cover adapter. The OUT footprint accepts either
tabs (piggyback) or ring lugs (harness), so one PCB serves both.

Other appliances: the box sits in or beside the appliance's junction box, with
the same IN/OUT studs.

## 50 A mechanics

At 50 A the mains current does **not** flow in PCB copper. Each leg is a
copper **busbar assembly**: IN stud → shunt → relay → OUT stud, like a utility
meter. The PCB sits above it and only carries the sensing leads (shunt Kelvin
taps, divider taps), the relay coil pins and N/G sense.

- Studs: #10-32 brass (range and dryer cords use #10 ring lugs, including 6 AWG).
  Hardwired 6 AWG installs: #10 ring lugs or a supplied lug adapter.
- Shunt: **0.25 mΩ manganin** (0.6 W @ 50 A; ±70 A peak → ±17.7 mV, AMC131M03
  PGA gain 32 = ±37.5 mV FS). Low end: 0.2 A → 50 µV, fine for 24-bit.
- Heat budget at 50 A: 2× shunt 0.6 W + 2× relay contacts ~1.2 W ≈ 3.6 W.
  Vented or metal-backed box. NTCs on the studs/busbars watch it.
- Wire: kit harness 10 AWG for 30 A dryers; 6 AWG harness option for 50 A.

## Voltage sensing: 4-wire and 3-wire

Many water heaters and EVSEs have **no neutral**. So:
- U1 ch1 = **L1–N**, U1 ch2 = **L1–L2** (240 V), U2 ch1 = **L2–N**.
- Firmware detects a missing N (V_L1N + V_L2N ≠ V_L1L2, or N floating) →
  **3-wire mode**: P = V_L1L2 × I (pure 240 V load). I_L1 vs I_L2 mismatch
  is reported as a leakage/fault flag.
- 4-wire: per-leg P from L–N; neutral-health check active.
- PSU fed **L1–L2** (IRM accepts 85–264 VAC), so it works without a neutral.
- Hot-terminal temps move to SELV-side NTCs thermally coupled to the busbars
  through an insulating pad (U2 ch2 stays free for one hot-side NTC).

## Block diagram: one "power cell" per hot leg

```
 IN L1 ─[0.25 mΩ manganin shunt]─[latching relay K1]─────────────► OUT L1
              │      │                       ▲ coil (relay's own isolation)
        ┌─────┴──────┴──────┐                │
        │  AMC131M03 (U1)   │ ch0 shunt → I_L1
        │  isolated 24-bit  │ ch1 divider L1–N → V_L1N
        │  ADC + DC/DC      │ ch2 divider L1–L2 → V_L1L2
        └─────────┬─────────┘                │
 IN L2 ─ … identical cell (U2, K2) … ────────┼───────────────────► OUT L2
 IN N  ──────────────────────────────────────┼───────────────────► OUT N
 IN G  ──────────────────────────────────────┼───────────────────► OUT G (+ lug)
 fuse ─► isolated AC/DC 5 V (L1–L2)           │
 ═══════════ barrier: crossed only by U1/U2, K1/K2 coils, PSU ═══════════
   ESP32-C6 ◄─SPI─ U1, U2 (shared bus, 2 CS, common CLKIN)
            ─► coil drivers K1/K2 (H-bridge or dual-coil pulse)
            ◄─ N-terminal NTC, mic (I2S), accel (I2C)
            ◄► Qwiic, aux/leak/1-Wire, dryer-bus port (DNP)
            ─► RGB LED, buzzer · ◄─ button · USB-C (safe while live)
```

The voltage divider is on the IN side of the relay, so line voltage is still
reported with the relay open. With latching relays, if the controller dies the
appliance keeps its last state (normally ON).

## Electrical

| Block | Choice | Notes |
|---|---|---|
| MCU | ESP32-C6-MINI-1 | Pre-certified module. Wi-Fi 6, BLE 5 (proxy), 802.15.4 (Thread) |
| V + I + isolation | **2× TI AMC131M03** (one per leg) | 3 simultaneous 24-bit ΔΣ channels, reinforced isolation, **integrated isolated DC/DC**. No dropper, optos or island supply. Up to 64 kSPS gives full waveforms. ~$7 @10, ~$6 @100 |
| Current | 0.25 mΩ manganin shunt per leg, on the busbar | 0.6 W at 50 A. Or the shunt welded to the relay, if a meter-relay + shunt part is sourced |
| Voltage | Resistor divider L–N into ch1 | Series 1206 string for voltage rating |
| Temps | NTCs on busbars/studs (SELV side, through an insulating pad) + U2 ch2 hot-side NTC | Loose-lug detection |
| Switching | **2× single-pole 60 A latching meter relays** (Hongfa HFE9 / TE EW60 class), busbar-terminal type | One per leg. Zero hold power; 60 A gives margin at 40 A continuous. 30 A 2-pole parts rejected (not enough for 50 A loads) |
| Coil drive | Dual-coil: 2 low-side FETs per relay. Single-coil: H-bridge (DRV8212-class) | 12 V pulse coils need a small 5 → 12 V boost, or pick 5 V coils |
| Supply | Mean Well IRM-05-5 (UL), fed L1–L2 | Relays latch, so 5 W is plenty. Works without N |
| 3.3 V | Small buck or LDO | Also powers the AMC131M03 low side, which makes the hot-side supply |
| Mains I/O | 8× #10-32 brass studs on the busbars | Cord lugs bolt straight on. Lock washers / nylon nuts |
| 50 A paths | Copper busbars, not PCB | IN → shunt → relay → OUT straight per leg |
| Protection | 500 mA T fuses on V taps and PSU, 150 VAC MOVs | |

Firmware note: the AMC131M03 is a raw ADC, so the C6 computes Vrms, Irms, P, PF,
energy and frequency. That needs a **custom ESPHome external component**
(SPI, DRDY interrupt, ~4–8 kSPS per channel, RMS/power over whole cycles,
waveform snapshots on events).

## Sensors and I/O (SELV side)

| Item | Part | Use |
|---|---|---|
| Accelerometer | LIS2DH12 | Drum rotation, imbalance, bearing trend (box is on the appliance) |
| Microphone | I2S MEMS (ICS-43434 / MSM261 class) + membrane port | Chime/error-beep tone detect, smoke-alarm T3 pattern, noise trend. On-device only, no audio leaves the box |
| Qwiic (JST-SH 4p) | I2C 3.3 V | Exhaust probe kit, any I2C sensor |
| Aux port (JST-XH 3p) | GPIO + 3.3 V + GND | Leak probe, DS18B20 1-Wire, dry contact |
| Dryer-bus port (DNP) | 2× opto, JST/RJ45 footprint | GE GEA later. Unused on Whirlpool |
| UI | Button, WS2812 LED, piezo | Local toggle, status, "done" chime |
| USB-C | C6 native USB | Flash/logs. Safe to plug in live (isolated side) |

## Exhaust probe kit (dryer accessory)
3D-printed 4" collar between the dryer outlet and the duct, holding:
- SHT41/45 with PTFE filter cap in a removable probe tube (exhaust T/RH)
- Flush static-pressure port → silicone tube → XGZP6897D differential sensor
  (±500 Pa) on a small Qwiic board in the box. Sensor stays cool and clean.
- Second SHT4x on a flying lead for intake/room air.
Cable: high-temp silicone Qwiic lead.

## Firmware (ESPHome)

`base.yaml` (metering, relay, safety, sensors, BLE proxy) + profile packages.

Base:
- Per-leg V/I/P/PF, total power, energy (kWh, per cycle), frequency
- Relay: switch entity, boot-state option, cut on terminal over-temperature, optional cut on sustained overcurrent
- Neutral health: L1-N vs L2-N imbalance with L1-L2 steady
- Power quality: sags/swells, outage log
- Hot terminal warning, then trip
- Sound level + tone detector, accel RMS + band energy
- Thread build option, BLE proxy on Wi-Fi builds

`dryer.yaml` profile:
- States: idle / tumble / heating / cooldown / done / unloaded
- No-heat, half-element, element cycling stats
- With the exhaust kit: dryness detect, over-dry minutes ($/kWh), airflow
  (P_heat / cp·ΔT), lint-screen vs. vent blockage (flow × pressure), duct
  disconnect, overheat, water removed per load
- Without the exhaust kit: duty-cycle-based clog trend

Later profiles: `water_heater.yaml` (TOU scheduling via the relay, element
health, leak probe), `minisplit.yaml` (short-cycle), `well_pump.yaml`
(short-cycle → waterlogged tank).

## BOM (qty 10, estimates, to be priced from LCSC)

| | ~$ |
|---|---|
| C6 module | 2.7 |
| 2× AMC131M03 | 14 |
| 2× shunt + dividers + NTCs | 2 |
| Latching relays (2× 60 A SP, or 1× 2-pole) + drivers | 5–9 |
| IRM-05-5 + 3.3 V | 8–9 |
| Studs/inserts | 3–6 |
| Fuses, MOVs | 1 |
| Accel, mic, LED, buzzer, button, connectors | 3 |
| PCB (1 oz, sensing only) + JLC assembly | 8–10 |
| 2× busbar sets (stamped/cut Cu, tinned) | 4–8 |
| Enclosure, magnets, harness | 8–12 |
| **Unit** | **≈ 59–77** |
| Exhaust probe kit (2× SHT4x, XGZP6897D, collar, cable) | +8–12 |

Cost levers: BL0942 islands instead of AMC131M03 (−$8, but more parts and no
waveforms), volume (AMC131M03 ~$5.6 in reels), HLK supply (−$5, own use only).

## Open
- Busbar fabrication: laser-cut copper (SendCutSend etc.) vs. relays with integral terminals + shunt
- Gap between dryer back and wall → max box depth (target ≤ 50 mm)
- GEW9200LL1 terminal block: screw pitch (L1-N-L2), screw size, access-opening
  size, distance to the 4" exhaust outlet (photo + ruler)
- Relay part: exact 60 A latching SKU (coil voltage, single vs. dual coil, busbar terminals). Meter relay with integrated shunt?
- AMC131M03 custom ESPHome component (write + validate against a reference meter)
- Liability/FCC approach before selling (insurance, Part 15B)
- Enclosure: printed vs. stock PC box
