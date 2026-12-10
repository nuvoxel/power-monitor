# Carrier board plan (v0.1)

Inline, pass-through monitor on the dryer's 30 A / 240 V branch circuit.
The feeder lands on the board's IN terminal block and the dryer leaves from
the OUT block. Each hot leg is broken on the PCB and closed by a short
internal 10 AWG jumper that passes through that leg's solid-core CT, so the
CTs never go on field wiring and can be installed/replaced without touching
the feeder.

```
 feeder ─► J1 IN                                    J2 OUT ─► dryer
           L1 ═══► J3 LOOP-L1 [a]──wire─(CT1)─[b] ═══► L1
           L2 ═══► J4 LOOP-L2 [a]──wire─(CT2)─[b] ═══► L2
           N  ═════════════ 30 A pour ═════════════════► N
           G  ═════════════ 30 A pour ═════════════════► G  (+ enclosure lug)
                 │ L1,L2,N taps (fused, from IN side)
     PZEM1 (L1-N)   PZEM2 (L2-N)   PSU 5 V (L1-N)
     ───────────── isolation barrier / slot ─────────────
              BSS138 shifters ── ESP32-S3 dev kit
```

## Blocks

### 1. Mains pass-through (30 A)
- J1 IN, J2 OUT: 4-position PCB terminal blocks (L1 L2 N G), ≥ 40 A,
  10 AWG Cu, ~10 mm pitch, rising-cage clamp (Phoenix MKDSP 10 /
  Würth WR-TBL 10 AWG class).
- J3, J4 LOOP: 2-position blocks of the same series, one per hot leg.
  Position a is poured to IN, position b to OUT; a and b are **not**
  connected on the PCB. A 10 AWG THHN jumper from a → through the CT → b
  closes the circuit. CT sits on the board beside its loop block in a
  printed clip / zip-tie slots, so the jumper is a ~60 mm U.
- N and G: IN→OUT straight across on pours. G also bonds to a
  mounting-hole pad for the enclosure ground lug.
- Pours: both layers, 2 oz Cu, via-stitched, ≥ 13 mm wide (IPC 30 A,
  20 °C rise is ~11 mm on one 2 oz layer). Keep runs short by placing
  IN / LOOP / OUT in a row.
- L1–L2 (240 V) and line–N ≥ 3 mm creepage, routed slots between pours.
- Failure mode to note: a jumper left out = dryer dead, not unsafe.

### 2. Taps and protection
- F1 (L1), F2 (L2): 500 mA time-lag, 250 VAC, 5×20 mm clip holders.
- RV1 (L1–N), RV2 (L2–N): 150 VAC MOV (14 mm) after the fuses.
- Tap outputs: 2-pos 5.08 mm terminal per PZEM (L–N) for its voltage input.
  CT leads go straight to each PZEM's own screw terminal, not via this PCB.

### 3. 5 V supply
- Isolated PCB-mount AC/DC from F1 L1–N: Mean Well IRM-05-5 (5 V 1 A, UL)
  or Hi-Link HLK-5M05 (footprint-compatible alternatives checked at layout).
- Output: bulk 100 µF + 0.1 µF, polyfuse 750 mA, feeds dev kit `5Vin` and
  both PZEM `5V` pins.

### 4. Isolation barrier
- Everything above (mains) vs. below (SELV): ≥ 8 mm creepage/clearance,
  routed slot under the PSU's isolation gap, no copper in the keep-out on
  any layer. The only crossings are the PSU and the PZEMs' own optocouplers.

### 5. Low-voltage side
- ESP32-S3 dev kit on 2× 1×22 female headers (row spacing measured from the
  actual board before layout), USB-C ports at the board edge.
- 4× BSS138 bidirectional shifters (10 k pull-ups to 3V3 and 5V):
  GPIO17→PZEM1 RX, GPIO18←PZEM1 TX, GPIO15→PZEM2 RX, GPIO16←PZEM2 TX.
- 2× JST-XH 4-pin (5V RX TX GND) to the PZEMs' P2 headers.
- Status LED + 2-pin header for an optional 1-Wire temp probe (exhaust/vent
  temp is a cheap clog indicator later).

### 6. PZEM mounting
- Both PZEM-004T-100A boards stand off the carrier on M3 standoffs using
  their four corner holes, mains-terminal end toward the mains zone.

## Enclosure
Use a listed polycarbonate junction box (≈ 200×150×100 mm, IP65, metal-free
or with ground lug) with cable glands sized for the dryer cable, rather than a
fully 3D-printed box: this is a 30 A branch circuit. 3D-print only the inner
mounting plate and the CT holders.

## Open items
- Hardwired between breaker and receptacle, or a cord pigtail?
- CT inner diameter vs. 10 AWG THHN (~5.3 mm OD); else 12 AWG is NOT ok at 30 A.
- PZEM board outline and hole spacing (measure with calipers).
- Dev kit header row spacing.
- Feeder conductor size and cable type (10/3 w/ ground NM, SER, or cord).
- Fusing is 500 mA on the taps; verify against PZEM + PSU inrush.
