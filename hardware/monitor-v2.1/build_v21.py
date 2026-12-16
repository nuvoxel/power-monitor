"""Monitor V2.1 carrier for the ESP32-S3-DevKitC-1. Default = the milled first board (devkit + 2 PZEMs + breakouts,
no SMD parts); --jlc adds the SMD sensor chips and QWIIC ports.
KiCad 10 pcbnew API; close the PCB editor first.
Usage: <kicad python3> build_v21.py <project_dir>

Folds V1.5 and concept-v2 together (see README.md):
- METERING: two PZEM-004T-100A, one UART each. CTs land on J10 / J11, inside the box.
- MCU: ESP32-S3-DevKitC-1 on sockets (2x22, rows 25.4 mm), USB up.
- Same outline, mounting holes and edge ports as concept-v2 / V1.5.
- No spare IO terminals; expansion is the three QWIIC ports on the shared I2C bus.
- JLC 2-layer carrier; sockets, terminals, fuses, HLK and relay through-hole."""
import sys, pcbnew
PRJ = sys.argv[1]
MILLED = "--jlc" not in sys.argv        # default: the CNC-milled, hand-soldered build
CHIPS = {"U6", "U7", "U8", "MK1", "J16", "J17", "J21"}   # fine-pitch parts: JLC build only (adapters / breakouts on the milled one)
# The milled build (first board) carries only what gets populated: devkit, 2 PZEMs, breakout headers, THT parts.
SKIP = CHIPS if MILLED else set()
PCB = f"{PRJ}/monitor-v2.1.kicad_pcb"
SYS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
CARRIER = f"{PRJ}/carrier.pretty"
mm = pcbnew.FromMM
X0, Y0 = 100.0, 50.0            # board top-left on the sheet
W, H = 162.0, 118.0
BOUND = 47.0                    # mains | SELV boundary (board x)
V = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))

b = pcbnew.BOARD()

def seg(layer, x0, y0, x1, y1, w=0.1):
    s = pcbnew.PCB_SHAPE(b); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(layer)
    s.SetStart(V(x0, y0)); s.SetEnd(V(x1, y1)); s.SetWidth(mm(w)); b.Add(s)
def poly(layer, pts, w=0.1):
    for a, c in zip(pts, pts[1:] + pts[:1]): seg(layer, *a, *c, w=w)
def rect(layer, x0, y0, x1, y1, w=0.1): poly(layer, [(x0, y0), (x1, y0), (x1, y1), (x0, y1)], w)
def arc180(layer, xc, yc, start):
    a = pcbnew.PCB_SHAPE(b); a.SetShape(pcbnew.SHAPE_T_ARC); a.SetLayer(layer); a.SetWidth(mm(0.1))
    a.SetCenter(V(xc, yc)); a.SetStart(V(*start))
    a.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T), True); b.Add(a)
def slot(x, y0, y1, width=2.0):         # vertical routed slot (obround) on Edge.Cuts
    r = width / 2
    seg(pcbnew.Edge_Cuts, x - r, y0, x - r, y1); seg(pcbnew.Edge_Cuts, x + r, y0, x + r, y1)
    arc180(pcbnew.Edge_Cuts, x, y0, (x - r, y0)); arc180(pcbnew.Edge_Cuts, x, y1, (x + r, y1))
def slot_h(y, x0, x1, width=1.6):       # horizontal routed slot
    r = width / 2
    seg(pcbnew.Edge_Cuts, x0, y - r, x1, y - r); seg(pcbnew.Edge_Cuts, x0, y + r, x1, y + r)
    arc180(pcbnew.Edge_Cuts, x0, y, (x0, y + r)); arc180(pcbnew.Edge_Cuts, x1, y, (x1, y - r))
def text(s, x, y, size=1.5, layer=pcbnew.F_SilkS, rot=0, bold=True):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
    t.SetBold(bold); t.SetTextAngleDegrees(rot); b.Add(t)

# ---------- MCU geometry ----------
DKX, DKY = 116.5, 4.0                   # DevKitC-1: rows 25.4 apart. Mounted USB UP / antenna DOWN:
                                        # pin 22 at y 4, pin 1 (3V3, antenna end) at y 57.34
DKP1 = DKY + 21 * 2.54
MCX = DKX + 12.7                        # centre line
KOX = (MCX - 8.89 - 1.6, MCX + 8.89 + 1.6)       # antenna keep-out, x range

# ---------- outline (concept-v2 rectangle), boundary, slots ----------
poly(pcbnew.Edge_Cuts, [(0, 0), (W, 0), (W, H), (0, H)])
for y0, y1 in ((4, 26), (30, 57), (62, 88), (93, 115)):   # under HLK, PZEM1, PZEM2, relay
    slot(BOUND, y0, y1)
seg(pcbnew.Dwgs_User, BOUND, 0, BOUND, H, 0.3)
text("MAINS (hazardous)", BOUND / 2, 2.0, 1.2, pcbnew.Dwgs_User)
text("SELV", BOUND + 5, 2.0, 1.2, pcbnew.Dwgs_User)
# enclosure / keep-out notes on the user layer
text("TOP OPENING: devkit USB-C", MCX, 1.5, 0.7, pcbnew.Dwgs_User)
rect(pcbnew.Dwgs_User, KOX[0], 55, KOX[1], 74, 0.15)
text("ANTENNA KEEP-OUT (devkit): no pour, no vias", MCX, 75.2, 0.7, pcbnew.Dwgs_User)
text("METERING: 2x PZEM-004T-100A", 76, 25.2, 1.0, pcbnew.Dwgs_User)
text("PZEM 1 (L1)", 76, 31, 1.0, pcbnew.Dwgs_User); text("PZEM 2 (L2)", 76, 63, 1.0, pcbnew.Dwgs_User)

# ---------- PZEM geometry (as V1.5: rotated 180, mains end LEFT) ----------
P4DX, P4DY = 62.72, -3.81
TTLX = 43.0 + P4DX
PZ1_Y, PZ2_Y = 46.34, 78.34
PZ_HOLE = 2.7                           # M2.5 clearance (PZEM-004T holes are 3.0 mm)

# ---------- QWIIC / adapter geometry ----------
QY = (78.5, 89.8, 101.1)                 # port centres on the right edge
ADP_L, ADP_W = 23.4, 8.2                # Adafruit 4527 adapter (product page dims)
QHX = W - ADP_L + 1.6                   # its header row ~1.6 mm in from its inboard end (VERIFY on the part)

# ---------- placement table: ref, lib, footprint, x, y, rot, value ----------
TB = "TerminalBlock_Phoenix"
MKDS3 = "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
MKDS2 = "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
JSH = ("Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal")
SOCK = "Connector_PinSocket_2.54mm"
P = [
 # mains zone
 ("J1", TB, MKDS3, 5.5, 11, 270, "MAINS L1/N/L2"),
 ("F1", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 6, 0, "1A T (L1 -> PZEM 1, HLK)"),
 ("F2", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 5.3, 30, 0, "1A T (L2 -> PZEM 2)"),
 ("RV1", "Varistor", "RV_Disc_D12mm_W4.2mm_P7.5mm", 30, 9.5, 270, "10D471K"),   # L1F / N, beside the PSU
 ("PS1", "Converter_ACDC", "Converter_ACDC_Hi-Link_HLK-5Mxx", 38, 10.5, 0, "HLK-5M05"),
 ("J10", TB, MKDS2, 31, PZ1_Y + 3.81 - 15.24, 270, "CT1 wired (PZEM build only, mains-referenced)"),
 ("J11", TB, MKDS2, 31, PZ2_Y + 3.81 - 15.24, 270, "CT2 wired (PZEM build only, mains-referenced)"),
 ("J3", TB, MKDS3, 5.5, 74, 270, "RELAY COM/NO/NC, dry contacts, 10A 250VAC resistive max"),
 ("K1", "Relay_THT", "Relay_SPDT_Panasonic_JW1_FormC", 54.5, 106.0, 180, "Panasonic JW1FSN-DC5V (AJW4219): 1,8 coil  2 NC  4 NO  6 COM"),
 # metering
 ("A1", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ1_Y, 180, "PZEM 1 (L1)"),
 ("J12", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ1_Y - P4DY, 180, "PZEM 1 P4 (L1F N CT CT)"),
 ("A2", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ2_Y, 180, "PZEM 2 (L2)"),
 ("J13", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ2_Y - P4DY, 180, "PZEM 2 P4 (L2F N CT CT)"),
 # MCU sockets
 ("J5", SOCK, "PinSocket_1x22_P2.54mm_Vertical", DKX + 25.4, DKP1, 180, "DevKitC-1 J1 (3V3..5V GND), devkit antenna-down"),
 ("J6", SOCK, "PinSocket_1x22_P2.54mm_Vertical", DKX, DKP1, 180, "DevKitC-1 J3 (GND..GND), devkit antenna-down"),
 # SELV support ICs
 ("D1", "Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", 79, 9.5, 270, "1N5819 (HLK 5V -> MCU 5V / VSYS)"),
 ("U6", "Package_LGA", "LGA-12_2x2mm_P0.5mm", 90, 14, 0, "SC7A20H accelerometer (later; DNP now)"),
 # SparkFun LIS3DH breakout SEN-13963 (component side up): rows 10.16 apart, board x 90.2-112.9, y 11.7-24.4
 ("J32", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", 94, 23.16, 90, "LIS3DH breakout row 1: GND 3V3 SDA SCL SA0 CS (CS->3V3 = I2C)"),
 ("J36", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", 94, 13, 90, "LIS3DH breakout row 2: GND ADC1 ADC2 ADC3 INT1 INT2 (ADC NC)"),
 # sensor island (concept-v2)
 ("U7", "Sensor_Humidity", "Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad", 151, 44, 0, "SHT40 (later; DNP now)"),
 ("U8", "Package_LGA", "ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y", 151, 48.5, 0, "BMP580 (later; DNP now, PLACEHOLDER fp)"),
 ("MK1", "Sensor_Audio", "InvenSense_ICS-43434-6_3.5x2.65mm", 151, 59, 0, "I2S MEMS mic (later; DNP now, PLACEHOLDER fp)"),
 ("J30", "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", 159, 41.5, 0, "ENV breakout: GND 3V3 SDA SCL (Qwiic order)"),
 ("J31", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", 159, 53.5, 0, "MIC module (THT I2S): 3V3 GND BCLK WS SD L/R (VERIFY vs module)"),
  # QWIIC1-3 on the right edge. Each port: JST-SH at the edge (later) OR an Adafruit 4527 Qwiic
 # breadboard adapter (23.4 x 8.2 mm) on a 1x4 header 22 mm inboard, its JST at the edge (now).
 *[(j, *JSH, 157.5, yc, 270, f"QWIIC{k + 1} (I2C 3V3, shared bus; DNP when adapter used)")
   for k, (j, yc) in enumerate((("J16", QY[0]), ("J17", QY[1]), ("J21", QY[2])))],
 *[(j, "Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical", QHX, yc - 3.81, 0, f"QWIIC{k + 1} adapter: GND 3V3 SDA SCL")
   for k, (j, yc) in enumerate((("J33", QY[0]), ("J34", QY[1]), ("J35", QY[2])))],
 # mounting holes: 4 corners + top-middle + mid-low (supports the terminal edges and the PZEM span)
 ("H1", "MountingHole", "MountingHole_3.2mm_M3", 4, 113, 0, "M3 (mains zone: nylon, or keep 6.4 mm from mains copper)"),
 ("H2", "MountingHole", "MountingHole_3.2mm_M3", 106, 4.5, 0, "M3"),
 ("H3", "MountingHole", "MountingHole_3.2mm_M3", 157, 113, 0, "M3"),
 ("H4", "MountingHole", "MountingHole_3.2mm_M3", 4, 4, 0, "M3 NYLON (mains zone, next to J1)"),
 ("H5", "MountingHole", "MountingHole_3.2mm_M3", 158, 4, 0, "M3"),
 ("H6", "MountingHole", "MountingHole_3.2mm_M3", 100, 95, 0, "M3"),
]
DNP = set()
MVAL = {   # milled build values: must match monitor-v2.1.kicad_sch (KiCad parity check)
 "J1": "MAINS L1/N/L2", "F1": "1A T", "F2": "1A T", "J3": "RELAY NC/NO/COM", "K1": "JW1FSN-DC5V",
 "J10": "CT1", "J11": "CT2", "A1": "PZEM-004T-100A L1 (VCC RX TX GND)", "A2": "PZEM-004T-100A L2 (VCC RX TX GND)", "J12": "PZEM1 P4 (L N CT CT)", "J13": "PZEM2 P4 (L N CT CT)",
 "J5": "DevKitC-1 J1", "J6": "DevKitC-1 J3", "D1": "1N5819", "J32": "LIS3DH row 1 (GND 3V3 SDA SCL SA0 CS)", "J36": "LIS3DH row 2 (GND ADC1-3 INT1 INT2)",
 "J30": "ENV breakout (GND 3V3 SDA SCL)", "J31": "MIC (3V3 GND BCLK WS SD L/R)", "J33": "QWIIC1 adapter (GND 3V3 SDA SCL)", "J34": "QWIIC2 adapter (GND 3V3 SDA SCL)", "J35": "QWIIC3 adapter (GND 3V3 SDA SCL)",
 "Q1": "PN2222A", "R1": "1k", "R2": "10k", "D2": "1N4148",
 "R5": "4k7", "R6": "4k7",
}
# support parts: all through-hole (hand soldered). R5 / R6 sit low under the MCU board, between its sockets.
RAX, TO92, DO35 = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"), ("Package_TO_SOT_THT", "TO-92_Inline_Wide"), ("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal")
BOT = [
 ("Q1", *TO92, 83.5, 111.0, 180, "PN2222A relay driver (pins E B C)"),
 ("R1", *RAX, 67.12, 92.0, 180, "1k (relay base)"),
 ("R2", *RAX, 74.0, 116.0, 0, "10k (relay base pull-down)"),
 ("D2", *DO35, 59.5, 98.0, 0, "1N4148 (relay flyback)"),
 ("R5", *RAX, 125.4, 34.0, 0, "4k7 SDA pull-up (DNP if breakouts have them)"),
 ("R6", *RAX, 125.4, 37.0, 0, "4k7 SCL pull-up (DNP if breakouts have them)"),
]
P += [(r, lib, n, x, y, rot, v) for r, lib, n, x, y, rot, v in BOT]
# module header positions (x, y, rot), chosen with the pin map for the fewest rivets; the LIS3DH's second row follows its first
POS = dict(LIS=(136, 111.5, 180), ENV=(156.7, 43.5), MIC=(156.7, 17.5))
def lis(dx, dy):     # offset in the breakout's own frame (rot 90: pins to +x, second row above)
    x, y, rot = POS["LIS"]
    return {90: (x + dx, y + dy), 0: (x - dy, y + dx), 270: (x - dx, y - dy), 180: (x + dy, y - dx)}[rot]
def box(a, c): return (min(a[0], c[0]), min(a[1], c[1]), max(a[0], c[0]), max(a[1], c[1]))
LISBOX = box(lis(-3.81, -11.43), lis(18.9, 1.27))
MOVE = dict(J32=POS["LIS"], J36=(*lis(0, -10.16), POS["LIS"][2]), J30=(*POS["ENV"], 0), J31=(*POS["MIC"], 0))
for chips, (x0, y0), (x1, y1) in ((("U7", "U8"), (159, 41.5), POS["ENV"]), (("MK1",), (159, 53.5), POS["MIC"])):   # SMD chips keep their place beside the header
    for a, l, n, x, y, t, v in P:
        if a in chips: MOVE[a] = (x + x1 - x0, y + y1 - y0, t)
MOVE["U6"] = (*lis(6.35, -5.08), 0)
P = [(a, l, n, *MOVE.get(a, (x, y, t)), v) for a, l, n, x, y, t, v in P]
for ref, lib, name, x, y, rot, val in P:
    if ref in SKIP: continue
    if MILLED: val = MVAL.get(ref, val)
    path = CARRIER if lib == "carrier" else f"{SYS}/{lib}.pretty"
    f = pcbnew.FootprintLoad(path, name)
    if f is None: raise SystemExit(f"missing footprint {lib}:{name}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref); f.SetValue(val)
    f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    f.Value().SetVisible(False)
    if ref.startswith("H"): f.SetBoardOnly(True); f.SetExcludedFromBOM(True)
    if ref in DNP: f.SetDNP(True)
    for it in f.GraphicalItems():           # V1-era note inside the PZEM footprint
        if isinstance(it, pcbnew.PCB_TEXT) and "MAINS SIDE" in it.GetText():
            it.SetLayer(pcbnew.Cmts_User)
            it.SetText("PZEM mains side: no parts under")
    if ref in ("A1", "A2"):                 # PZEM board holes are 3.0 mm -> M2.5 standoffs, 2.7 mm clearance
        for pd in f.Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pd.SetDrillSize(pcbnew.VECTOR2I(mm(PZ_HOLE), mm(PZ_HOLE))); pd.SetSize(pcbnew.VECTOR2I(mm(PZ_HOLE), mm(PZ_HOLE)))
                pd.SetLocalClearance(mm(1.2))   # M2.5 head (4.5 mm) + margin; the library's 1.8 was for M3
    if ref == "K1":                         # JW1 pins renamed to IEC relay numbers so the generic Relay:Relay_SPDT symbol
        for pd in f.Pads():                 # fits: Panasonic 1/8 coil -> A1/A2, 6 COM -> 11, 2 NC -> 12, 4 NO -> 14
            pd.SetNumber({"1": "A1", "8": "A2", "6": "11", "2": "12", "4": "14"}[pd.GetNumber()])
    for g in list(f.GraphicalItems()):      # some footprints (THT jacks) carry Edge.Cuts lines: they break the outline
        if g.GetLayer() == pcbnew.Edge_Cuts: f.Remove(g)
    f.Reference().SetLayer(pcbnew.F_Fab)    # refs on fab; silk carries the function labels
    b.Add(f)

# ---------- silkscreen labels ----------
text("MAINS IN", 5.5, 24.9, 1.0)
for s, x, y in (("L1", 13.0, 11), ("N", 13.0, 16.1), ("L2", 13.0, 21.2),
                ("NC", 13.5, 74), ("NO", 13.5, 79.1), ("COM", 13.5, 84.2)):
    text(s, x, y, 1.0, bold=False)
text("RELAY", 3, 68.5, 1.2)
for k, line in enumerate(("RELAY CONTACTS", "250VAC MAX", "10A RESISTIVE", "2A MOTOR/INDUCTIVE",
                          "LARGER LOADS OR", "240V 2-POLE: DRIVE", "A CONTACTOR COIL", "FUSE COM <=10A")):
    text(line, 10, 92 + 2.0 * k, 0.9, bold=k in (0, 4))
text("CT1", 21, PZ1_Y - 14, 1.0); text("CT2", 21, PZ2_Y - 14, 1.0)
for k, yc in enumerate(QY):
    text(f"QWIIC{k + 1}", QHX - 3.0, yc, 0.9, rot=90)
text("ENV", POS["ENV"][0] - 2.8, POS["ENV"][1] + 3.8, 0.8, rot=90); text("MIC", POS["MIC"][0] - 2.8, POS["MIC"][1] + 6.3, 0.8, rot=90)
text("LIS3DH", *lis(6.35, -5.08), 0.9, rot=90); rect(pcbnew.F_Fab, *LISBOX)
text("ESP32-S3-DEVKITC-1", MCX, 53.5, 0.9, rot=90)
text("USB UP", MCX, 21.5, 0.9)

# ---------- in-use envelopes (User.1): mated plugs, breakouts, wire entry, boards on sockets ----------
ENV = [  # name, x0, y0, x1, y1, refs allowed inside (parts it is meant to sit over / belong to)
 ("devkit board", DKX - 1.3, DKY - 3.5, DKX + 25.4 + 1.3, DKP1 + 6.2, {"J5", "J6", "R5", "R6"}),
 ("LIS3DH breakout", *LISBOX, {"J32", "J36", "U6"}),
 ("ENV breakout (<=15x11)", POS["ENV"][0] - 12.4, POS["ENV"][1] - 2, POS["ENV"][0] + 2.8, POS["ENV"][1] + 9.4, {"J30", "U7", "U8"}),
 ("MIC module (<=15x16)", POS["MIC"][0] - 12.4, POS["MIC"][1] - 2, POS["MIC"][0] + 2.8, POS["MIC"][1] + 15, {"J31", "MK1"}),
 ("CT1 wires", 13.0, 31.8, 25.9, 43.1, {"J10"}),
 ("CT2 wires", 13.0, 63.8, 25.9, 75.1, {"J11"}),
 *[(f"QWIIC{k + 1} adapter", W - ADP_L, yc - ADP_W / 2, W, yc + ADP_W / 2, {("J16", "J17", "J21")[k], ("J33", "J34", "J35")[k]})
   for k, yc in enumerate(QY)],
]
for name, x0, y0, x1, y1, _ in ENV:
    rect(pcbnew.User_1, x0, y0, x1, y1, 0.15)
crt = {}
for f in b.GetFootprints():
    c = f.GetCourtyard(pcbnew.F_CrtYd)
    if not c.IsEmpty():
        bb = c.BBox(); crt[f.GetReference()] = (pcbnew.ToMM(bb.GetLeft()) - X0, pcbnew.ToMM(bb.GetTop()) - Y0,
                                                 pcbnew.ToMM(bb.GetRight()) - X0, pcbnew.ToMM(bb.GetBottom()) - Y0)
hit = lambda a, c: a[0] < c[2] and c[0] < a[2] and a[1] < c[3] and c[1] < a[3]
bad = 0
for i, (n, *r, ok) in enumerate(ENV):
    for ref, c in crt.items():
        if ref not in ok and hit(r, c): print("ENVELOPE CLASH:", n, "x", ref); bad += 1
    for n2, *r2, ok2 in ENV[i + 1:]:
        if hit(r, r2): print("ENVELOPE CLASH:", n, "x", n2); bad += 1
okc = {frozenset(x) for x in (("A1", "J12"), ("A2", "J13"), ("A1", "J10"), ("A2", "J11"))}
rs = sorted(crt)
for i, a in enumerate(rs):
    for c in rs[i + 1:]:
        if frozenset((a, c)) not in okc and hit([v + o for v, o in zip(crt[a], (.3, .3, -.3, -.3))], [v + o for v, o in zip(crt[c], (.3, .3, -.3, -.3))]): print("COURTYARD CLASH:", a, "x", c); bad += 1
for n_, x0, y0, x1, y1, _ in ENV:
    if min(x0, y0) < 0 or x1 > W + 0.01 or y1 > H: print("OUTSIDE CLASH:", n_); bad += 1
print("envelope clashes:", bad)

# ---------- milled pads: two drill bits, pads big enough to survive drilling ----------
DRILL_S, DRILL_L = 1.0, 1.3
def lset(*ls):
    x = pcbnew.LSET()
    for l in ls: x.AddLayer(l)
    return x
fp_of = lambda r: next(f for f in b.GetFootprints() if f.GetReference() == r)
def padsz(ref, size, drill):
    f = next((f for f in b.GetFootprints() if f.GetReference() == ref), None)
    if f is None: return
    for pd in f.Pads():
        if pd.GetAttribute() != pcbnew.PAD_ATTRIB_PTH: continue
        pd.SetSize(pcbnew.VECTOR2I(mm(size), mm(size))); pd.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
        pd.SetDrillShape(pcbnew.PAD_DRILL_SHAPE_CIRCLE)
        if pd.GetShape() == pcbnew.PAD_SHAPE_OVAL: pd.SetShape(pcbnew.PAD_SHAPE_CIRCLE)
        if MILLED:      # through-hole pads only on the bottom copper: every top trace must reach them via a rivet
            pd.SetLayerSet(lset(pcbnew.B_Cu, pcbnew.B_Mask, pcbnew.F_Mask))
if MILLED:
    for r in ("J5", "J6", "J30", "J31", "J32", "J33", "J34", "J35", "J36", "A1", "A2", "F1", "F2",
              "Q1", "R1", "R2", "D2", "R5", "R6"):
        padsz(r, 2.0, DRILL_S)
    padsz("RV1", 2.2, DRILL_S)
    padsz("D1", 2.6, DRILL_L)   # DO-41 leads
    for r in ("J1", "J3", "J10", "J11", "PS1", "K1"): padsz(r, 3.0, DRILL_L)
    for r in ("J12", "J13"): padsz(r, 2.8, DRILL_L)

# ---------- netlist (see README pin map) ----------
fp = {f.GetReference(): f for f in b.GetFootprints()}
J5 = lambda k: ("J5", k)                 # devkit J1 header (3V3 ... 5V GND)
J6 = lambda k: ("J6", k)                 # devkit J3 header (GND ... GND)
# signal -> devkit header pin (L = J3 / carrier J6, left; R = J1 / carrier J5, right). Boot straps (0, 3, 45, 46), USB (19, 20) and
# UART0 (43, 44) stay unused.
PIN = dict(MTR_B="L7", MTR_A="L6", MTR_D="R18", MTR_C="L4", RELAY="L8",                   # GPIO41, 42, 12, 1, 40
           SDA="R10", SCL="R9", I2S_BCLK="R15", I2S_WS="R12", I2S_SD="R11")               # GPIO17, 16, 9, 8, 18
MCU = lambda n: (J6 if PIN[n][0] == "L" else J5)(int(PIN[n][1:]))
NETS = {
 # mains zone
 "L1": [("J1", 1), ("F1", 1)], "L2": [("J1", 3), ("F2", 1)],
 "L1F": [("F1", 2), ("J12", 1), ("PS1", 1), ("RV1", 1)], "L2F": [("F2", 2), ("J13", 1)],
 "N": [("J1", 2), ("J12", 2), ("J13", 2), ("PS1", 2), ("RV1", 2)],
 # straight-through to the PZEM CT pins (no crossover); PZEM reads |P| so CT polarity is free
 "CT1A": [("J12", 4), ("J10", 1)], "CT1B": [("J12", 3), ("J10", 2)],
 "CT2A": [("J13", 4), ("J11", 1)], "CT2B": [("J13", 3), ("J11", 2)],
 # Panasonic JW1 1 Form C: pins 1/8 coil, 2 NC, 4 NO, 6 COM (confirmed against
 # Panasonic ASCTB190E). J3 top -> bottom = NC, NO, COM, the order of K1's pins as placed, so the
 # 10 A traces run side by side with no rivets.
 "RLY_NC": [("K1", 12), ("J3", 1)], "RLY_NO": [("K1", 14), ("J3", 2)], "RLY_COM": [("K1", 11), ("J3", 3)],
 # power
 "5V_HLK": [("PS1", 4), ("D1", 2), ("K1", "A1"), ("D2", 1)],
 "5V": [("D1", 1), J5(21)],
 "3V3": [J5(1), J5(2), ("A1", 1), ("A2", 1), ("J30", 2), ("J31", 1), ("J32", 2), ("J32", 5), ("J32", 6),
         ("J33", 2), ("J34", 2), ("J35", 2), ("R5", 1), ("R6", 1)],
 "GND": [("PS1", 3), J5(22), J6(1), J6(21), J6(22),
         ("A1", 4), ("A2", 4), ("J30", 1), ("J31", 2), ("J31", 6), ("J32", 1), ("J36", 1),
         ("J33", 1), ("J34", 1), ("J35", 1), ("Q1", 1), ("R2", 2)],
 # relay driver
 "RLY_DRV": [("K1", "A2"), ("D2", 2), ("Q1", 3)], "RLY_B": [("Q1", 2), ("R1", 2), ("R2", 1)],
 "RELAY": [MCU("RELAY"), ("R1", 1)],
 # PZEM UART lines. Never GPIO45: that strap must be low at boot (high = 1.8 V flash) and the PZEM's RX opto
 # pulls its line up, which a 10 k pull-down can't beat.
 "MTR_A": [MCU("MTR_A"), ("A1", 2)], "MTR_B": [MCU("MTR_B"), ("A1", 3)],
 "MTR_C": [MCU("MTR_C"), ("A2", 2)], "MTR_D": [MCU("MTR_D"), ("A2", 3)],
 # I2C, sensors, QWIIC adapters
 "SDA": [MCU("SDA"), ("J30", 3), ("J32", 3), ("J33", 3), ("J34", 3), ("J35", 3), ("R5", 2)],
 "SCL": [MCU("SCL"), ("J30", 4), ("J32", 4), ("J33", 4), ("J34", 4), ("J35", 4), ("R6", 2)],
 # I2S mic (J31: 3V3 GND BCLK WS SD L/R)
 "I2S_BCLK": [MCU("I2S_BCLK"), ("J31", 3)], "I2S_WS": [MCU("I2S_WS"), ("J31", 4)], "I2S_SD": [MCU("I2S_SD"), ("J31", 5)],
}
for name, pins in NETS.items():
    if sum(ref in fp for ref, _ in pins) < 2: continue     # net has no copper in this build
    ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
    for ref, num in pins:
        if ref not in fp: continue
        pd = fp[ref].FindPadByNumber(str(num))
        if pd is None: raise SystemExit(f"no pad {ref}.{num}")
        if pd.GetNetname(): raise SystemExit(f"{ref}.{num} already on {pd.GetNetname()}")
        pd.SetNet(ni)

# ---------- design rules: V1 milling rules + mains / power classes ----------
ds = b.GetDesignSettings()
ds.m_MinClearance = mm(0.4); ds.m_TrackMinWidth = mm(0.6); ds.m_HoleToHoleMin = mm(0.5)
ds.m_CopperEdgeClearance = mm(0.5); ds.m_ViasMinSize = mm(2.0); ds.m_MinThroughDrill = mm(1.0)
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass(); dflt.SetClearance(mm(0.4)); dflt.SetTrackWidth(mm(0.8))
dflt.SetViaDiameter(mm(2.0)); dflt.SetViaDrill(mm(1.0))     # rivet vias: 1.0 mm drill, 2.0 mm pad
CLASSES = {
 "MAINS": (1.5, 2.0, ["L1", "L2", "L1F", "L2F", "N", "CT1A", "CT1B", "CT2A", "CT2B"]),
 "RELAY_CONTACT": (3.0, 2.0, ["RLY_COM", "RLY_NO", "RLY_NC"]),
 "POWER": (1.0, 0.4, ["5V_HLK", "5V", "3V3", "GND"]),
}
for cname, (w, clr, nets) in CLASSES.items():
    nc = pcbnew.NETCLASS(cname); nc.SetTrackWidth(mm(w)); nc.SetClearance(mm(clr))
    nc.SetViaDiameter(mm(2.0)); nc.SetViaDrill(mm(1.0))
    ns.SetNetclass(cname, nc)
    for n in nets: ns.SetNetclassPatternAssignment(n, cname)
# antenna keep-out: no pour (tracks allowed, they only reach the socket pins)
ka = pcbnew.ZONE(b); ka.SetIsRuleArea(True); ka.SetDoNotAllowZoneFills(True); ka.SetDoNotAllowTracks(False)
ka.SetDoNotAllowVias(True); ka.SetDoNotAllowPads(False); ka.SetDoNotAllowFootprints(False)
ka.SetLayerSet(lset(pcbnew.F_Cu, pcbnew.B_Cu)); ka.SetZoneName("ANTENNA")
ol = ka.Outline(); ol.NewOutline()
for x, y in ((KOX[0], 55), (KOX[1], 55), (KOX[1], 74), (KOX[0], 74)): ol.Append(mm(X0 + x), mm(Y0 + y))
b.Add(ka)
ds.SetAuxOrigin(V(0, H))
b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.SaveBoard(PCB, b)
print("saved", PCB, "footprints:", len(b.GetFootprints()))
