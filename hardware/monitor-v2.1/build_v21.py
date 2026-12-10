"""Monitor V2.1 carrier: one board, two slots. PLACEMENT ONLY (no nets, no routing yet).
KiCad 10 pcbnew API; close the PCB editor first.
Usage: <kicad python3> build_v21.py <project_dir>

Folds V1.5 and concept-v2 together (see README.md):
- METERING SLOT: two PZEM-004T-100A, or the V2.1 meter module (ATM90E32 + 2x ZMPT101B,
  meter-module/), which plugs into the same PZEM holes. The four PZEM data lines double as the
  module's SPI bus; the module takes 3V3/GND from the PZEM TTL headers, L1/N/L2 from the PZEM
  mains pins and CT1-3 from J18 (fed by the CT jacks on the bottom edge).
- MCU SLOT: ESP32-S3-DevKitC-1 (2x22, rows 25.4 mm) or Waveshare ESP32-S3-ETH (2x20, rows
  17.78 mm, Ethernet + optional PoE), nested in one spot. The Waveshare's USB/RJ45 end sits at
  the top edge over a notch for the RJ45, which hangs under its board.
- Same outline, mounting holes and edge ports as concept-v2 / V1.5, plus the RJ45 notch.
- User I/O is one pool of native GPIOs on screw blocks: IO1-IO6 work on both MCU boards, IO7-IO16
  are devkit GPIO4-13 (not on the Waveshare header, so unconnected in a Waveshare build); plus three
  QWIIC ports on the shared I2C bus: no I/O expander, no I2C switch, no IR / ENV jacks.
- JLC 2-layer carrier; sockets, terminals, fuses, HLK and relay through-hole."""
import sys, pcbnew
PRJ = sys.argv[1]
MILLED = "--jlc" not in sys.argv        # default: the CNC-milled, hand-soldered build
CHIPS = {"U6", "U7", "U8", "MK1", "J16", "J17", "J21"}   # fine-pitch parts: JLC build only (adapters / breakouts on the milled one)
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

# ---------- MCU slot geometry ----------
DKX, DKY = 116.5, 4.0                   # DevKitC-1: rows 25.4 apart. Mounted USB UP / antenna DOWN:
                                        # pin 22 at y 4, pin 1 (3V3, antenna end) at y 57.34
DKP1 = DKY + 21 * 2.54
MCX = DKX + 12.7                        # slot centre line
WSX = (MCX - 8.89, MCX + 8.89)          # Waveshare rows 17.78 apart, 3.81 inside the devkit rows
WSY = 20.0                              # its first pins (VBUS / GPIO20) ~20 mm in from the USB end
NOTCH = (MCX - 9.5, MCX + 9.5, 18.3)    # RJ45 under the Waveshare's USB end: x0, x1, depth (VERIFY)

# ---------- outline (concept-v2 rectangle + RJ45 notch), boundary, slots ----------
nx0, nx1, nd = NOTCH
poly(pcbnew.Edge_Cuts, [(0, 0), (nx0, 0), (nx0, nd), (nx1, nd), (nx1, 0), (W, 0), (W, H), (0, H)])
for y0, y1 in ((4, 26), (30, 57), (62, 88), (93, 115)):   # under HLK, PZEM1, PZEM2, relay
    slot(BOUND, y0, y1)
seg(pcbnew.Dwgs_User, BOUND, 0, BOUND, H, 0.3)
text("MAINS (hazardous)", BOUND / 2, 2.0, 1.2, pcbnew.Dwgs_User)
text("SELV", BOUND + 5, 2.0, 1.2, pcbnew.Dwgs_User)
if not MILLED:   # sensor island slots: JLC build only (chips on the board). Milled build uses breakouts on headers,
                 # already thermally separate, and the slots would wall off the top-right corner for routing.
    slot_h(38.5, 147, 158.5); slot_h(69.5, 147, 158.5); slot(144.5, 45.5, 62.5, 1.6)   # sensor island (sized for breakout headers)
text("SENSOR ISLAND (vent)", 152, 72, 0.9, pcbnew.Dwgs_User)
# enclosure / keep-out notes on the user layer
text("TOP OPENING: MCU USB-C (both) + RJ45 (Waveshare)", MCX, 1.5, 0.7, pcbnew.Dwgs_User)
rect(pcbnew.Dwgs_User, WSX[0] - 1.6, 55, WSX[1] + 1.6, 74, 0.15)
text("ANTENNA KEEP-OUT (devkit + Waveshare): no copper", MCX, 75.2, 0.7, pcbnew.Dwgs_User)
text("METERING SLOT: 2x PZEM-004T-100A  or  V2.1 meter module", 76, 25.2, 1.0, pcbnew.Dwgs_User)
text("PZEM 1 (L1)", 76, 31, 1.0, pcbnew.Dwgs_User); text("PZEM 2 (L2)", 76, 63, 1.0, pcbnew.Dwgs_User)

# ---------- PZEM slot geometry (as V1.5: rotated 180, mains end LEFT) ----------
P4DX, P4DY = 62.72, -3.81
TTLX = 43.0 + P4DX
PZ1_Y, PZ2_Y = 46.34, 78.34
PZ_HOLE = 2.7                           # M2.5 clearance (PZEM-004T holes are 3.0 mm)

# ---------- QWIIC / adapter geometry ----------
QY = (78.5, 89.8, 101.1)                 # port centres on the right edge
ADP_L, ADP_W = 23.4, 8.2                # Adafruit 4527 adapter (product page dims)
QHX = W - ADP_L + 1.6                   # its header row ~1.6 mm in from its inboard end (VERIFY on the part)
EDGE = {"J24": ("right", 8.0), "J25": ("bottom", 104.0)}   # edge blocks: which edge, start (top y / left x)

# ---------- placement table: ref, lib, footprint, x, y, rot, value ----------
TB = "TerminalBlock_Phoenix"
MKDS3 = "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal"
MKDS2 = "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal"
JACK = ("Connector_Audio", "Jack_3.5mm_CUI_SJ1-3523N_Horizontal")   # through-hole; plug nose at +y
JSH = ("Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal")
SOCK = "Connector_PinSocket_2.54mm"
P = [
 # mains zone
 ("J1", TB, MKDS3, 5.5, 11, 270, "MAINS L1/N/L2"),
 ("F1", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 6, 0, "1A T (L1 -> slot 1)"),
 ("F2", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 17.5, 0, "1A T (L2 -> slot 2, HLK)"),
 ("RV1", "Varistor", "RV_Disc_D12mm_W4.2mm_P7.5mm", 10, 28, 0, "10D471K"),   # left of the L1F trunk (x 26.7)
 ("PS1", "Converter_ACDC", "Converter_ACDC_Hi-Link_HLK-5Mxx", 38, 10.5, 0, "HLK-5M05"),
 ("J10", TB, MKDS2, 31, PZ1_Y + 3.81 - 15.24, 270, "CT1 wired (PZEM build only, mains-referenced)"),
 ("J11", TB, MKDS2, 31, PZ2_Y + 3.81 - 15.24, 270, "CT2 wired (PZEM build only, mains-referenced)"),
 ("J3", TB, MKDS3, 5.5, 74, 270, "RELAY COM/NO/NC, dry contacts, 10A 250VAC resistive max"),
 ("K1", "Relay_THT", "Relay_SPDT_Panasonic_JW1_FormC", 54.5, 106.0, 180, "Panasonic JW1FSN-DC5V (AJW4219): 1,8 coil  2 NC  4 NO  6 COM"),
 # metering slot
 ("A1", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ1_Y, 180, "slot 1: PZEM-004T (L1) / module TTL-A"),
 ("J12", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ1_Y - P4DY, 180, "slot 1 P4 (L1F N CT CT)"),
 ("A2", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ2_Y, 180, "slot 2: PZEM-004T (L2) / module TTL-B"),
 ("J13", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ2_Y - P4DY, 180, "slot 2 P4 (L2F N CT CT)"),
 ("J18", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", 75, 86, 90, "MODULE CT (CT1+ CT1- CT2+ CT2- CT3+ CT3-), socket DNP in PZEM build"),
 ("J27", *JACK, 64, 112.2, 0, "CT1 3.5mm (module build)"),
 ("J28", *JACK, 77, 112.2, 0, "CT2 3.5mm (module build)"),
 ("J29", *JACK, 90, 112.2, 0, "CT3 / N 3.5mm (module build)"),
 # MCU slot (fit ONE pair of sockets)
 ("J5", SOCK, "PinSocket_1x22_P2.54mm_Vertical", DKX + 25.4, DKP1, 180, "DevKitC-1 J1 (3V3..5V GND), devkit antenna-down"),
 ("J6", SOCK, "PinSocket_1x22_P2.54mm_Vertical", DKX, DKP1, 180, "DevKitC-1 J3 (GND..GND), devkit antenna-down"),
 ("J7", SOCK, "PinSocket_1x20_P2.54mm_Vertical", WSX[0], WSY, 0, "Waveshare S3-ETH pins 40..21 (VBUS..GPIO43)"),
 ("J8", SOCK, "PinSocket_1x20_P2.54mm_Vertical", WSX[1], WSY, 0, "Waveshare S3-ETH pins 1..20 (GPIO20..GPIO33)"),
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
 # IO pool: edge screw terminals (3.5 mm), wire entry through the wall like J1 / J3
 ("J24", TB, "TerminalBlock_Phoenix_PT-1,5-8-3.5-H_1x08_P3.50mm_Horizontal", 0, 0, 90, "IO pool A (both MCUs): 5V IO1-IO6 GND"),
 ("J25", TB, "TerminalBlock_Phoenix_PT-1,5-9-3.5-H_1x09_P3.50mm_Horizontal", 0, 0, 0, "IO pool B (devkit only): IO7-IO13 3V3 GND"),
 # mounting holes: 4 corners + top-middle + mid-low (supports the terminal edges and the PZEM span)
 ("H1", "MountingHole", "MountingHole_3.2mm_M3", 4, 113, 0, "M3 (mains zone: nylon, or keep 6.4 mm from mains copper)"),
 ("H2", "MountingHole", "MountingHole_3.2mm_M3", 106, 4.5, 0, "M3"),
 ("H3", "MountingHole", "MountingHole_3.2mm_M3", 157, 113, 0, "M3"),
 ("H4", "MountingHole", "MountingHole_3.2mm_M3", 4, 4, 0, "M3 NYLON (mains zone, next to J1)"),
 ("H5", "MountingHole", "MountingHole_3.2mm_M3", 158, 4, 0, "M3"),
 ("H6", "MountingHole", "MountingHole_3.2mm_M3", 100, 95, 0, "M3"),
]
DNP = set()
# support parts: all through-hole (hand soldered). R3-R6 sit low under the MCU board, between its sockets.
RAX, TO92, DO35 = ("Resistor_THT", "R_Axial_DIN0207_L6.3mm_D2.5mm_P7.62mm_Horizontal"), ("Package_TO_SOT_THT", "TO-92_Inline_Wide"), ("Diode_THT", "D_DO-35_SOD27_P7.62mm_Horizontal")
BOT = [
 ("Q1", *TO92, 70.5, 92.5, 0, "PN2222A relay driver (pins E B C)"),
 ("R1", *RAX, 59.5, 92.0, 0, "1k (relay base)"),
 ("R2", *RAX, 59.5, 95.0, 0, "10k (relay base pull-down)"),
 ("D2", *DO35, 59.5, 98.0, 0, "1N4148 (relay flyback)"),
 ("R3", *RAX, 125.4, 28.0, 0, "10k IO4 boot pull-down (GPIO45)"),
 ("R5", *RAX, 125.4, 34.0, 0, "4k7 SDA pull-up (DNP if breakouts have them)"),
 ("R6", *RAX, 125.4, 37.0, 0, "4k7 SCL pull-up (DNP if breakouts have them)"),
]
P += [(r, lib, n, x, y, rot, v) for r, lib, n, x, y, rot, v in BOT]
for ref, lib, name, x, y, rot, val in P:
    if MILLED and ref in CHIPS | {"J7", "J8"}: continue   # milled build: devkit sockets only (nested rows can't be routed single-sided-ish)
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
            it.SetText("PZEM mains side: no parts under" + ("  (J18 = bare pads in a PZEM build)" if ref == "A2" else ""))
    if ref in ("A1", "A2"):                 # PZEM board holes are 3.0 mm -> M2.5 standoffs, 2.7 mm clearance
        for pd in f.Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:
                pd.SetDrillSize(pcbnew.VECTOR2I(mm(PZ_HOLE), mm(PZ_HOLE))); pd.SetSize(pcbnew.VECTOR2I(mm(PZ_HOLE), mm(PZ_HOLE)))
                pd.SetLocalClearance(mm(1.2))   # M2.5 head (4.5 mm) + margin; the library's 1.8 was for M3
    for g in list(f.GraphicalItems()):      # some footprints (THT jacks) carry Edge.Cuts lines: they break the outline
        if g.GetLayer() == pcbnew.Edge_Cuts: f.Remove(g)
    f.Reference().SetLayer(pcbnew.F_Fab)    # refs on fab; silk carries the function labels
    b.Add(f)
    if ref in EDGE:                         # push the block flush to its edge, wire entry outward
        side, start = EDGE[ref]
        bb = f.GetCourtyard(pcbnew.F_CrtYd).BBox()
        if side == "bottom":
            f.Move(pcbnew.VECTOR2I(mm(X0 + start) - bb.GetLeft(), mm(Y0 + H - 0.2) - bb.GetBottom()))
        else:
            f.Move(pcbnew.VECTOR2I(mm(X0 + W - 0.2) - bb.GetRight(), mm(Y0 + start) - bb.GetTop()))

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
text("PZEM only", 21, PZ1_Y - 12.4, 0.7, bold=False); text("PZEM only", 21, PZ2_Y - 12.4, 0.7, bold=False)
for s_, x in (("CT1", 64), ("CT2", 77), ("CT3", 90)):
    text(s_, x, 101.0, 1.2)
text("CT JACKS: MODULE BUILD ONLY", 77, 102.9, 0.7, bold=False)
text("MODULE CT", 81.4, 89.6, 0.8)
for k, yc in enumerate(QY):
    text(f"QWIIC{k + 1}", QHX - 3.0, yc, 0.9, rot=90)
text("ENV", 156.2, 45.3, 0.8, rot=90); text("MIC", 156.2, 59.8, 0.8, rot=90); text("LIS3DH", 100.4, 18.1, 0.9); rect(pcbnew.F_Fab, 90.19, 11.73, 112.9, 24.43)
def pins_of(ref):
    f = next(f for f in b.GetFootprints() if f.GetReference() == ref)
    return sorted(((int(p.GetNumber()), pcbnew.ToMM(p.GetPosition().x) - X0, pcbnew.ToMM(p.GetPosition().y) - Y0) for p in f.Pads()))
pa = pins_of("J24")
jl = pcbnew.ToMM(next(f for f in b.GetFootprints() if f.GetReference() == "J24").GetCourtyard(pcbnew.F_CrtYd).BBox().GetLeft()) - X0
text("IO", jl - 5.6, (pa[0][2] + pa[-1][2]) / 2, 1.1, rot=90)
text("BOTH MCUs", jl - 4.1, (pa[0][2] + pa[-1][2]) / 2, 0.7, rot=90, bold=False)
for (n, x, y), s_ in zip(pa, ("GND", "IO6", "IO5", "IO4", "IO3", "IO2", "IO1", "5V")):   # pin 1 is the bottom one
    text(s_, jl - 1.7, y, 0.7, bold=False)
pb = pins_of("J25")
text("IO  (DEVKIT ONLY)", (pb[0][1] + pb[-1][1]) / 2, pb[0][2] - 7.6, 1.0)
for (n, x, y), s_ in zip(pb, ("IO7", "IO8", "IO9", "IO10", "IO11", "IO12", "IO13", "3V3", "GND")):
    text(s_, x, y - 5.6, 0.65, rot=90, bold=False)
text("DEVKITC-1 or WAVESHARE S3-ETH", MCX, 53.5, 0.9, rot=90)
text("USB UP", MCX, 21.5, 0.9)

# ---------- in-use envelopes (User.1): mated plugs, breakouts, wire entry, boards on sockets ----------
ENV = [  # name, x0, y0, x1, y1, refs allowed inside (parts it is meant to sit over / belong to)
 ("devkit board", DKX - 1.3, DKY - 3.5, DKX + 25.4 + 1.3, DKP1 + 6.2, {"J5", "J6", "J7", "J8", "R3", "R5", "R6"}),
 ("Waveshare board", MCX - 10.5, 0, MCX + 10.5, 72.8, {"J5", "J6", "J7", "J8", "R3", "R5", "R6"}),
 ("LIS3DH breakout", 90.19, 11.73, 112.9, 24.43, {"J32", "J36", "U6"}),
 ("ENV breakout (<=15x11)", 146.0, 39.5, 161.8, 50.9, {"J30", "U7", "U8"}),
 ("MIC module (<=15x16)", 146.0, 51.5, 161.8, 68.5, {"J31", "MK1"}),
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
        if {n, n2} != {"devkit board", "Waveshare board"} and hit(r, r2): print("ENVELOPE CLASH:", n, "x", n2); bad += 1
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
    for r in ("J5", "J6", "J7", "J8", "J18", "J30", "J31", "J32", "J33", "J34", "J35", "J36", "A1", "A2", "F1", "F2",
              "Q1", "R1", "R2", "D2", "R3", "R5", "R6"):
        padsz(r, 2.0, DRILL_S)
    padsz("RV1", 2.2, DRILL_S)
    for r in ("D1", "J27", "J28", "J29"): padsz(r, 2.6, DRILL_L)   # DO-41 leads; jack tabs (slots drilled round)
    for r in ("J27", "J28", "J29"):                                  # jack locating pegs: drill with the 1.3 bit
        for pd in fp_of(r).Pads():
            if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: pd.SetDrillSize(pcbnew.VECTOR2I(mm(DRILL_L), mm(DRILL_L))); pd.SetSize(pcbnew.VECTOR2I(mm(DRILL_L), mm(DRILL_L)))
    for r in ("J1", "J3", "J10", "J11", "PS1", "K1"): padsz(r, 3.0, DRILL_L)
    for r in ("J12", "J13"): padsz(r, 2.8, DRILL_L)
    for r in ("J24", "J25"): padsz(r, 2.6, DRILL_L)

# ---------- netlist (see README pin map) ----------
fp = {f.GetReference(): f for f in b.GetFootprints()}
J5 = lambda k: ("J5", k)                 # devkit J1 header (3V3 ... 5V GND)
J6 = lambda k: ("J6", k)                 # devkit J3 header (GND ... GND)
WS = lambda n: ("J7", 41 - n) if n >= 21 else ("J8", n)   # Waveshare header pin n
NETS = {
 # mains zone
 "L1": [("J1", 1), ("F1", 1)], "L2": [("J1", 3), ("F2", 1)],
 "L1F": [("F1", 2), ("J12", 1)], "L2F": [("F2", 2), ("J13", 1), ("PS1", 1), ("RV1", 1)],
 "N": [("J1", 2), ("J12", 2), ("J13", 2), ("PS1", 2), ("RV1", 2)],
 # straight-through to the PZEM CT pins (no crossover); PZEM reads |P| so CT polarity is free
 "CT1A": [("J12", 4), ("J10", 1)], "CT1B": [("J12", 3), ("J10", 2)],
 "CT2A": [("J13", 4), ("J11", 1)], "CT2B": [("J13", 3), ("J11", 2)],
 # Panasonic JW1 1 Form C: pins 1/8 coil, 2 NC, 4 NO, 6 COM (inferred from KiCad's JW1 Form A / Form C / JW2
 # footprints: Form A drops pin 2). J3 top -> bottom = NC, NO, COM, the order of K1's pins as placed, so the
 # 10 A traces run side by side with no rivets.
 "RLY_NC": [("K1", 2), ("J3", 1)], "RLY_NO": [("K1", 4), ("J3", 2)], "RLY_COM": [("K1", 6), ("J3", 3)],
 # power
 "5V_HLK": [("PS1", 4), ("D1", 2), ("K1", 1), ("D2", 1)],
 "5V": [("D1", 1), J5(21), WS(39), ("J24", 8)],
 "3V3": [J5(1), J5(2), WS(36), ("A1", 1), ("A2", 1), ("J30", 2), ("J31", 1), ("J32", 2), ("J32", 5), ("J32", 6),
         ("J33", 2), ("J34", 2), ("J35", 2), ("J25", 8), ("R5", 1), ("R6", 1)],
 "GND": [("PS1", 3), J5(22), J6(1), J6(21), J6(22), WS(3), WS(8), WS(13), WS(18), WS(23), WS(28), WS(33), WS(38),
         ("A1", 4), ("A2", 4), ("J24", 1), ("J25", 9), ("J30", 1), ("J31", 2), ("J31", 6), ("J32", 1), ("J36", 1),
         ("J33", 1), ("J34", 1), ("J35", 1), ("Q1", 1), ("R2", 2), ("R3", 2)],
 # relay driver
 "RLY_DRV": [("K1", 8), ("D2", 2), ("Q1", 3)], "RLY_B": [("Q1", 2), ("R1", 2), ("R2", 1)],
 "RELAY": [J6(17), WS(5), ("R1", 1)],
 # metering slot (PZEM UART lines / module SPI) and module CT. GPIOs on the LEFT header (devkit J3), the
 # PZEM side, so the lines don't cross the IO pool. GPIO45 is a strap (must be low at boot): it carries
 # an ESP *output* (PZEM2 RX line / module MOSI) and keeps its 10 k pull-down R3.
 "MTR_A": [J6(4), WS(25), ("A1", 2)], "MTR_B": [J6(5), WS(26), ("A1", 3)],            # GPIO1 / GPIO2
 "MTR_C": [J6(15), WS(7), ("A2", 2), ("R3", 1)], "MTR_D": [J6(16), WS(4), ("A2", 3)],  # GPIO45 / GPIO48
 "CT1P": [("J27", "T"), ("J18", 1)], "CT1N": [("J27", "S"), ("J18", 2)],
 "CT2P": [("J28", "T"), ("J18", 3)], "CT2N": [("J28", "S"), ("J18", 4)],
 "CT3P": [("J29", "T"), ("J18", 5)], "CT3N": [("J29", "S"), ("J18", 6)],
 # I2C (ESP 40 / 39 = Pico GP8 / GP9), sensors, QWIIC adapters
 "SDA": [J6(8), WS(11), ("J30", 3), ("J32", 3), ("J33", 3), ("J34", 3), ("J35", 3), ("R5", 2)],
 "SCL": [J6(9), WS(12), ("J30", 4), ("J32", 4), ("J33", 4), ("J34", 4), ("J35", 4), ("R6", 2)],
 # I2S mic (J31: 3V3 GND BCLK WS SD L/R)
 "I2S_BCLK": [J6(6), WS(9), ("J31", 3)], "I2S_WS": [J6(7), WS(10), ("J31", 4)], "I2S_SD": [J6(10), WS(14), ("J31", 5)],   # GPIO38 on both boards
 # IO pool
 # IO pool A on the right edge, from RIGHT-header (devkit J1) GPIOs in pin order (top -> bottom):
 # IO1 = GPIO46, IO2 = 3, IO3 = 18, IO4 = 17, IO5 = 16, IO6 = 15. GPIO46 only matters in download
 # mode (with GPIO0 low) and has an internal pull-down, so no external one (R4 is gone).
 "IO1": [J5(14), WS(6), ("J24", 7)], "IO2": [J5(13), WS(27), ("J24", 6)],
 "IO3": [J5(11), WS(31), ("J24", 5)], "IO4": [J5(10), WS(34), ("J24", 4)],
 "IO5": [J5(9), WS(32), ("J24", 3)], "IO6": [J5(8), WS(29), ("J24", 2)],
 # IO pool B (devkit only), left -> right IO7..IO13 = GPIO10, 9, 8, 7, 6, 5, 4 (all ADC1). GPIO11-14 sit beside
 # the USB notch where only one trace fits past the pins, so they're left off.
 **{f"IO{7 + i}": [J5(k), ("J25", 1 + i)] for i, k in enumerate((16, 15, 12, 7, 6, 5, 4))},
}
for name, pins in NETS.items():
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
for x, y in ((WSX[0] - 1.6, 55), (WSX[1] + 1.6, 55), (WSX[1] + 1.6, 74), (WSX[0] - 1.6, 74)): ol.Append(mm(X0 + x), mm(Y0 + y))
b.Add(ka)
ds.SetAuxOrigin(V(0, H))
b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.SaveBoard(PCB, b)
print("saved", PCB, "footprints:", len(b.GetFootprints()))
