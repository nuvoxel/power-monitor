"""Monitor V1.5: the V1 parts (2x PZEM-004T-100A, socketed ESP32-S3 devkit, GY-BME280 breakout,
LIS3DH breakout) on the concept-v2 floorplan, so both boards share one enclosure.
PLACEMENT ONLY for now (no nets, no routing). KiCad 10 pcbnew API; close the PCB editor first.
Usage: <kicad python3> build_v15.py <project_dir>

Same as concept-v2 (enclosure-facing): board 162 x 118, outline, the four M3 holes, every edge
port (MAINS / RELAY / COIL SUPPLY on the left edge, IR1-2 + ENV1-2 on the bottom edge, QWIIC +
AUX1-2 on the right edge, USB at x 95 on the top edge, antenna top-right, sensor-island vent).
Mains zone on the left (x < 47) with isolation slots along the boundary.

Differences forced by the V1 parts (see README):
- PZEMs replace the ATM90E32 + ZMPTs: both lie across the boundary, P4 mains/CT pins on the
  mains side, TTL header on the SELV side, 32 mm apart (as V1).
- The PZEM CT inputs are mains-referenced, so CT leads land on screw terminals J10/J11 in the
  mains zone. The CT1-3 jack spots on the bottom edge carry no jack: the enclosure holes there
  become cable entries for the CT leads.
- Devkit sits where the WROOM module was (antenna at the top edge). Its USB is at its bottom end,
  so the top-edge USB port is a panel-mount USB-C extension plugged into the devkit (no PCB part).
- HLK-5M05 (as concept-v2) instead of V1's HLK-10M05: the 10M is 5 mm too tall for the top band.
- AUX3-14 terminals move to the bottom-left SELV corner (the PZEMs cover their V2 spots) as three
  6-way blocks. LED1 (status) is the devkit's own RGB LED; LED2 (AUX LED, PL9823) moves to the
  top band and is left unpopulated unless wanted.
- Board is milled double-sided: THT wherever there is a choice."""
import sys, pcbnew
PRJ = sys.argv[1]
PCB = f"{PRJ}/monitor-v1.5.kicad_pcb"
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
def rect(layer, x0, y0, x1, y1, w=0.1):
    for a in ((x0, y0, x1, y0), (x1, y0, x1, y1), (x1, y1, x0, y1), (x0, y1, x0, y0)): seg(layer, *a, w=w)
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

# ---------- outline, boundary, slots (same outline as concept-v2) ----------
rect(pcbnew.Edge_Cuts, 0, 0, W, H)
for y0, y1 in ((4, 26), (30, 57), (62, 88), (93, 115)):   # under HLK, PZEM1, PZEM2, relay
    slot(BOUND, y0, y1)
seg(pcbnew.Dwgs_User, BOUND, 0, BOUND, H, 0.3)
text("MAINS (hazardous)", BOUND / 2, 2.0, 1.2, pcbnew.Dwgs_User)
text("SELV", BOUND + 5, 2.0, 1.2, pcbnew.Dwgs_User)
# sensor island (as concept-v2): peninsula at the right edge behind the vent
slot_h(46, 147, 158.5); slot_h(61, 147, 158.5); slot(144.5, 48, 59, 1.6)
text("SENSOR ISLAND (vent)", 152, 63.5, 0.9, pcbnew.Dwgs_User)
# enclosure-facing notes on the user layer
text("USB: panel USB-C extension -> devkit", 95, 6.5, 0.9, pcbnew.Dwgs_User)
text("CT lead entries (no jacks): CT1 CT2 CT3", 77, 116.5, 0.9, pcbnew.Dwgs_User)
text("PZEM 1 (L1)  components up, 11 mm standoffs", 76, 31, 1.0, pcbnew.Dwgs_User)
text("PZEM 2 (L2)", 76, 63, 1.0, pcbnew.Dwgs_User)
text("devkit antenna", 129, 2.5, 0.9, pcbnew.Dwgs_User)

# ---------- PZEM geometry (V1 offsets, rotated 180: mains end LEFT) ----------
# V1: TTL pin 1 at (140, 111.19), P4 pin 1 at (202.72, 107.38) -> P4 = TTL + (62.72, -3.81) unrotated
P4DX, P4DY = 62.72, -3.81
TTLX = 43.0 + P4DX               # P4 pins at x 43 (mains side of the x 47 slot)
PZ1_Y, PZ2_Y = 46.34, 78.34      # TTL pin 1 rows; PZEM boards 32 mm apart as on V1
# rotated 180, pins run upward: P4 pin 1 (L) at (TTLX - 62.72, TTL_Y + 3.81), then N, CT, CT above

# devkit sockets: antenna at the top edge, seen from above J1 (3V3..5V GND) on the LEFT,
# J3 (GND TX RX 1 2 42 .. 19 GND GND) on the RIGHT, pin 1 at the antenna end; rows 25.4 apart
DKX, DKY = 116.5, 10.0

# ---------- placement table ----------
# ref, lib, footprint, x, y, rot, value, silk label
P = [
 # mains zone
 ("J1", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 8, 270, "MAINS L1/N/L2", None),
 ("F1", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 6, 0, "500mA T (L1 -> PZEM1)", None),
 ("F2", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 17.5, 0, "1A T (L2 -> PZEM2, HLK)", None),
 ("RV1", "Varistor", "RV_Disc_D12mm_W4.2mm_P7.5mm", 16, 28, 0, "10D471K", None),
 ("PS1", "Converter_ACDC", "Converter_ACDC_Hi-Link_HLK-5Mxx", 38, 10.5, 0, "HLK-5M05", None),
 ("J10", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 31, PZ1_Y + 3.81 - 15.24, 270, "CT1 (PZEM1 CT)", None),
 ("J11", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 31, PZ2_Y + 3.81 - 15.24, 270, "CT2 (PZEM2 CT)", None),
 ("J3", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 74, 270, "RELAY COM/NO/NC", None),
 ("J2", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 96, 270, "COIL SUPPLY L1F/N/L2", None),
 ("F3", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 90, 90, "1A T (coil tap)", None),
 ("K1", "Relay_THT", "Relay_SPDT_Finder_40.11", 54.5, 113.6, 180, "Finder 40.11 5V (or HF115F)", None),
 # PZEMs across the boundary
 ("A1", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ1_Y, 180, "PZEM-004T-100A (L1)", None),
 ("J12", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ1_Y - P4DY, 180, "PZEM1 P4 (L N CT CT)", None),
 ("A2", "carrier", "PZEM004T_v3_Piggyback", TTLX, PZ2_Y, 180, "PZEM-004T-100A (L2)", None),
 ("J13", "carrier", "PZEM_P4_Pins_1x04_P5.08mm", TTLX - P4DX, PZ2_Y - P4DY, 180, "PZEM2 P4 (L N CT CT)", None),
 # SELV: devkit, power, LIS3DH, LEDs
 ("J5", "Connector_PinSocket_2.54mm", "PinSocket_1x22_P2.54mm_Vertical", DKX, DKY, 0, "DEVKIT J1 (3V3..5V)", None),
 ("J6", "Connector_PinSocket_2.54mm", "PinSocket_1x22_P2.54mm_Vertical", DKX + 25.4, DKY, 0, "DEVKIT J3 (GND..GND)", None),
 ("D1", "Diode_THT", "D_DO-41_SOD81_P10.16mm_Horizontal", 79, 15, 90, "1N5819 (HLK -> devkit 5V)", None),
 ("J8", "Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical", 84, 9, 0, "LIS3DH J2 (INT2..GND)", None),
 ("J9", "Connector_PinSocket_2.54mm", "PinSocket_1x06_P2.54mm_Vertical", 94.16, 9, 0, "LIS3DH J1 (CS..GND)", None),
 ("LED2", "LED_THT", "LED_D5.0mm-4_RGB", 106, 22, 0, "PL9823-F5 AUX LED (DNP)", None),
 # sensor island: GY-BME280 (on-board ENV), board hangs down into the island
 ("J7", "Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical", 147.5, 49, 90, "GY-BME280 (0x77)", None),
 # bottom edge: IR + ENV jacks (concept-v2 positions)
 ("J14", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 103, 109, 180, "IR1 3.5mm", None),
 ("J15", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 115, 109, 180, "IR2 3.5mm", None),
 ("J16", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 128, 113, 180, "ENV1 JST-SH Qwiic (I2C bus 1)", None),
 ("J17", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 143, 113, 180, "ENV2 JST-SH Qwiic (I2C bus 2)", None),
 # right edge: QWIIC, AUX1, AUX2 (concept-v2 positions)
 ("J21", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 157.5, 68, 270, "QWIIC", None),
 ("J22", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 156.5, 86, 90, "AUX1 5V/SIG/GND", None),
 ("J23", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 156.5, 103, 90, "AUX2 5V/SIG/GND", None),
 # AUX3-14: vertical-entry blocks in the bottom SELV corner (behind the CT cable entries)
 ("J24", "Connector_Phoenix_MC", "PhoenixContact_MCV_1,5_6-G-3.81_1x06_P3.81mm_Vertical", 66, 96.5, 0, "AUX3-6 5V/3/4/5/6/GND", None),
 ("J25", "Connector_Phoenix_MC", "PhoenixContact_MCV_1,5_6-G-3.81_1x06_P3.81mm_Vertical", 66, 105.5, 0, "AUX7-10 5V/7/8/9/10/GND", None),
 ("J26", "Connector_Phoenix_MC", "PhoenixContact_MCV_1,5_6-G-3.81_1x06_P3.81mm_Vertical", 66, 114.0, 0, "AUX11-14 5V/11/12/13/14/GND", None),
 # mounting holes (concept-v2 positions)
 ("H1", "MountingHole", "MountingHole_3.2mm_M3", 4, 113, 0, "M3", None),
 ("H2", "MountingHole", "MountingHole_3.2mm_M3", 106, 4.5, 0, "M3", None),
 ("H3", "MountingHole", "MountingHole_3.2mm_M3", 157, 113, 0, "M3", None),
 ("H4", "MountingHole", "MountingHole_3.2mm_M3", 25, 113, 0, "M3 (nylon, mains zone)", None),
]
for ref, lib, name, x, y, rot, val, label in P:
    path = CARRIER if lib == "carrier" else f"{SYS}/{lib}.pretty"
    f = pcbnew.FootprintLoad(path, name)
    if f is None: raise SystemExit(f"missing footprint {lib}:{name}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref); f.SetValue(val)
    f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    f.Value().SetVisible(False)
    if ref.startswith("H"): f.SetBoardOnly(True); f.SetExcludedFromBOM(True)
    if ref == "LED2": f.SetDNP(True)
    for it in f.GraphicalItems():           # V1-era note inside the PZEM footprint; wrong side here
        if isinstance(it, pcbnew.PCB_TEXT) and "MAINS SIDE" in it.GetText(): it.SetLayer(pcbnew.Cmts_User)
    b.Add(f)

# ---------- silkscreen labels ----------
text("MAINS", 2.5, 2.0, 1.2)
for s, x, y in (("L1", 10.5, 8), ("N", 10.5, 13.1), ("L2", 10.5, 18.2),
                ("COM", 11.5, 74), ("NO", 11.5, 79.1), ("NC", 11.5, 84.2),
                ("L1F", 11.5, 96), ("N", 11.5, 101.1), ("L2", 11.5, 106.2)):
    text(s, x, y, 1.0, bold=False)
text("RELAY", 3, 68.5, 1.2); text("COIL SUPPLY", 6.5, 91, 1.2)
text("CT1", 24, PZ1_Y - 14, 1.2); text("CT2", 24, PZ2_Y - 14, 1.2)
text("ENV1", 128, 107.5, 1.2); text("ENV2", 143, 107.5, 1.2)
text("IR1", 103, 98.5, 1.2); text("IR2", 115, 98.5, 1.2)
text("AUX3-6", 59, 92, 1.0); text("AUX7-10", 59, 101, 1.0); text("AUX11-14", 59, 109.6, 1.0)
text("AUX1", 149, 80, 1.0, rot=90); text("AUX2", 149, 97, 1.0, rot=90); text("QWIIC", 152, 68, 1.0, rot=90)
text("AUX LED", 108, 27, 0.9)
text("ESP32-S3 DEVKIT", DKX + 12.7, 40, 1.4, rot=90)
text("LIS3DH", 89, 4.5, 1.0); text("BME280", 153, 45, 0.9)

ds = b.GetDesignSettings()
ds.SetAuxOrigin(V(0, H))
b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.SaveBoard(PCB, b)
print("saved", PCB, "footprints:", len(b.GetFootprints()))
