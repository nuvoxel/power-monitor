"""Concept-v2 board: PLACEMENT ONLY (no routing, no netlist yet). KiCad 10 pcbnew API.
Usage: <kicad python3> build_concept.py <project_dir>
Regenerates concept-v2.kicad_pcb from scratch every run (close the PCB editor first).

Floorplan follows docs/bom-jlc-concept.md rev 5 (ESP32-S3, ATM90E32, generic split-phase monitor):
- MAINS zone on the left (x < 47 mm): MAINS / RELAY / COIL SUPPLY terminals on the left edge,
  fuses, MOV; HLK, both ZMPT101Bs and the relay straddle the boundary with their primary /
  contact pins on the mains side. Routed isolation slots run along the boundary under them.
- SELV zone on the right: ESP32-S3 top-right with its antenna at the board edge, ATM90E32
  next to the ZMPT secondaries, plug-in jacks (CT1-3, IR1-2, ENV1-2) along the bottom edge,
  AUX1/AUX2 + QWIIC on the right edge, AUX3-6 / AUX7-14 vertical-entry blocks inboard,
  sensor island (SHT40, BMP580, mic) in a slotted corner on the right edge.
Passives are not placed yet (no schematic); their groups get space next to each IC.
Footprints marked PLACEHOLDER stand in for the real part until its land pattern is drawn."""
import sys, pcbnew
PRJ = sys.argv[1]
PCB = f"{PRJ}/concept-v2.kicad_pcb"
SYS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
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
def slot(x, y0, y1, width=2.0):     # routed slot as an obround outline on Edge.Cuts
    r = width / 2
    seg(pcbnew.Edge_Cuts, x - r, y0, x - r, y1); seg(pcbnew.Edge_Cuts, x + r, y0, x + r, y1)
    for yc, a0 in ((y0, 180), (y1, 0)):
        arc = pcbnew.PCB_SHAPE(b); arc.SetShape(pcbnew.SHAPE_T_ARC); arc.SetLayer(pcbnew.Edge_Cuts)
        arc.SetWidth(mm(0.1)); arc.SetCenter(V(x, yc))
        arc.SetStart(V(x - r, yc) if a0 == 180 else V(x + r, yc))
        arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T), True); b.Add(arc)
def text(s, x, y, size=1.5, layer=pcbnew.F_SilkS, rot=0, bold=True):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
    t.SetBold(bold); t.SetTextAngleDegrees(rot); b.Add(t)

# ---------- local placeholder footprints ----------
def make_zmpt():
    """ZMPT101B voltage transformer, PLACEHOLDER: 4 pins, primary pair one side, secondary the other.
    Body ~19 x 16 mm. Verify pin pitch / spacing against the real part before layout."""
    f = pcbnew.FOOTPRINT(b); f.SetFPID(pcbnew.LIB_ID("concept", "ZMPT101B_PLACEHOLDER"))
    for n, (x, y) in {"P1": (-7.5, -2.5), "P2": (-7.5, 2.5), "S1": (7.5, -2.5), "S2": (7.5, 2.5)}.items():
        p = pcbnew.PAD(f); p.SetNumber(n); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_CIRCLE); p.SetSize(pcbnew.VECTOR2I(mm(2.0), mm(2.0)))
        p.SetDrillSize(pcbnew.VECTOR2I(mm(1.0), mm(1.0))); p.SetLayerSet(p.PTHMask())
        p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); f.Add(p)
    for layer, w, (x0, y0, x1, y1) in ((pcbnew.F_SilkS, 0.12, (-9.5, -8, 9.5, 8)), (pcbnew.F_CrtYd, 0.05, (-9.75, -8.25, 9.75, 8.25)),
                                      (pcbnew.F_Fab, 0.1, (-9.5, -8, 9.5, 8))):
        r = pcbnew.PCB_SHAPE(f); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(layer); r.SetWidth(mm(w))
        r.SetStart(pcbnew.VECTOR2I(mm(x0), mm(y0))); r.SetEnd(pcbnew.VECTOR2I(mm(x1), mm(y1))); f.Add(r)
    f.Reference().SetText("REF**"); f.Value().SetText("ZMPT101B_PLACEHOLDER")
    return f

# ---------- outline, boundary, slots ----------
rect(pcbnew.Edge_Cuts, 0, 0, W, H)
for y0, y1 in ((5, 30), (35, 72), (79, 113)):           # isolation slots under HLK, ZMPTs, relay
    slot(BOUND, y0, y1)
seg(pcbnew.Dwgs_User, BOUND, 0, BOUND, H, 0.3)
text("MAINS (hazardous)", BOUND / 2, H - 2.5, 1.4, pcbnew.Dwgs_User)
text("SELV", BOUND + 8, H - 2.5, 1.4, pcbnew.Dwgs_User)
# sensor island: three separate routed slots (top, bottom, inner side) around a right-edge
# pocket, so the sensors sit on a peninsula thermally cut off from the rest of the board
def slot_h(y, x0, x1, width=1.6):
    r = width / 2
    seg(pcbnew.Edge_Cuts, x0, y - r, x1, y - r); seg(pcbnew.Edge_Cuts, x0, y + r, x1, y + r)
    for xc, start in ((x0, (x0, y + r)), (x1, (x1, y - r))):
        arc = pcbnew.PCB_SHAPE(b); arc.SetShape(pcbnew.SHAPE_T_ARC); arc.SetLayer(pcbnew.Edge_Cuts)
        arc.SetWidth(mm(0.1)); arc.SetCenter(V(xc, y)); arc.SetStart(V(*start))
        arc.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(180, pcbnew.DEGREES_T), True); b.Add(arc)
slot_h(46, 147, 158.5); slot_h(61, 147, 158.5); slot(144.5, 48, 59, 1.6)
text("SENSOR ISLAND (vent here)", 152, 63.5, 0.9, pcbnew.Dwgs_User)

# ---------- placement table ----------
# ref, lib, footprint, x, y, rot, value, silk label (None = none)
P = [
 # mains
 ("J1", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 8, 270, "MAINS L1/N/L2", "MAINS  L1 N L2"),
 ("F1", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 6, 0, "1A T 250V (L1)", None),
 ("F2", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 17.5, 0, "1A T 250V (L2)", None),
 ("RV1", "Varistor", "RV_Disc_D12mm_W4.2mm_P7.5mm", 18, 28, 0, "10D471K L1-L2", None),
 ("PS1", "Converter_ACDC", "Converter_ACDC_Hi-Link_HLK-5Mxx", 38, 12, 0, "HLK-5M05", None),
 ("T1", "concept", "ZMPT101B_PLACEHOLDER", BOUND, 43, 0, "ZMPT101B (L1)", None),
 ("T2", "concept", "ZMPT101B_PLACEHOLDER", BOUND, 63, 0, "ZMPT101B (L2)", None),
 ("J3", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 74, 270, "RELAY COM/NO/NC", "RELAY  COM NO NC"),
 ("J2", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 5.5, 96, 270, "COIL SUPPLY L1F/N/L2", "COIL  L1F N L2"),
 ("F3", "Fuse", "Fuseholder_TR5_Littelfuse_No560_No460", 18, 90, 90, "1A T 250V (coil tap)", None),
 ("K1", "Relay_THT", "Relay_SPDT_Finder_40.11", 54, 108, 180, "HF115F/005-1ZS3 (PLACEHOLDER fp)", None),
 # SELV: MCU, power, metering
 ("U1", "RF_Module", "ESP32-S3-WROOM-1", 136, 28, 0, "ESP32-S3-WROOM-1(U)-N8R2", None),
 ("J4", "Connector_USB", "USB_C_Receptacle_HRO_TYPE-C-31-M-12", 95, 4.5, 180, "USB-C", "USB"),
 ("SW1", "Button_Switch_SMD", "SW_SPST_TL3342", 108, 47, 0, "BOOT", "BOOT"),
 ("SW2", "Button_Switch_SMD", "SW_SPST_TL3342", 118, 47, 0, "RESET", "RESET"),
 ("U3", "Package_TO_SOT_SMD", "SOT-223-3_TabPin2", 86, 30, 0, "AMS1117-3.3", None),
 ("D1", "Diode_SMD", "D_SMA", 80, 21, 0, "SS34 (HLK OR)", None),
 ("D2", "Diode_SMD", "D_SMA", 92, 14, 0, "SS34 (USB OR)", None),
 ("U5", "Package_TO_SOT_SMD", "SOT-23-6", 102, 13, 0, "SRV05-4 (USB ESD)", None),
 ("U2", "Package_QFP", "TQFP-48_7x7mm_P0.5mm", 68, 52, 0, "ATM90E32AS", None),
 ("Y1", "Crystal", "Crystal_HC49-4H_Vertical", 62, 40, 0, "16.384 MHz", None),
 # status LEDs, accel, mux, ETH
 ("LED1", "LED_SMD", "LED_WS2812B-2020_PLCC4_2.0x2.0mm", 98, 40, 0, "WS2812B-2020 STATUS", "STATUS"),
 ("LED2", "LED_SMD", "LED_WS2812B-2020_PLCC4_2.0x2.0mm", 98, 45, 0, "WS2812B-2020 AUX LED", "AUX LED"),
 ("U6", "Package_LGA", "LGA-12_2x2mm_P0.5mm", 95, 62, 0, "SC7A20H", None),
 ("U4", "Package_SO", "TSSOP-16_4.4x5mm_P0.65mm", 128, 88, 0, "PCA9546A (ENV/QWIIC mux)", None),
 ("J10", "Connector_PinHeader_2.54mm", "PinHeader_2x05_P2.54mm_Vertical", 103, 56, 0, "ETH (DNP pads)", "ETH"),
 # sensor island
 ("U7", "Sensor_Humidity", "Sensirion_DFN-4_1.5x1.5mm_P0.8mm_SHT4x_NoCentralPad", 155, 50, 0, "SHT40", None),
 ("U8", "Package_LGA", "ST_HLGA-10_2x2mm_P0.5mm_LayoutBorder3x2y", 155, 55.5, 0, "BMP580 (PLACEHOLDER fp)", None),
 ("MK1", "Sensor_Audio", "InvenSense_ICS-43434-6_3.5x2.65mm", 149.5, 53.5, 0, "I2S MEMS mic (PLACEHOLDER fp)", "MIC"),
 # bottom-edge jacks (opening at the bottom edge)
 ("J11", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 64, 109, 180, "CT1 (L1) 3.5mm", "CT1"),
 ("J12", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 77, 109, 180, "CT2 (L2) 3.5mm", "CT2"),
 ("J13", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 90, 109, 180, "CT3 (N/AUX) 3.5mm", "CT3"),
 ("J14", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 103, 109, 180, "IR1 3.5mm", "IR1"),
 ("J15", "Connector_Audio", "Jack_3.5mm_CUI_SJ-3523-SMT_Horizontal", 115, 109, 180, "IR2 3.5mm", "IR2"),
 ("J16", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 128, 113, 180, "ENV1 JST-SH (Qwiic)", "ENV1"),
 ("J17", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 143, 113, 180, "ENV2 JST-SH (Qwiic)", "ENV2"),
 # CT wired terminals, inboard above the CT jacks
 ("J18", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 61.5, 90, 0, "CT1 wired", "CT1"),
 ("J19", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 74.5, 90, 0, "CT2 wired", "CT2"),
 ("J20", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", 87.5, 90, 0, "CT3 wired", "CT3"),
 # right edge: QWIIC, AUX1, AUX2
 ("J21", "Connector_JST", "JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", 157.5, 68, 270, "QWIIC", "QWIIC"),
 ("J22", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 156.5, 86, 90, "AUX1 5V/SIG/GND", "AUX1"),
 ("J23", "TerminalBlock_Phoenix", "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", 156.5, 103, 90, "AUX2 5V/SIG/GND", "AUX2"),
 # inboard vertical-entry blocks
 ("J24", "Connector_Phoenix_MC", "PhoenixContact_MCV_1,5_6-G-3.81_1x06_P3.81mm_Vertical", 60, 78, 0, "AUX3-6 5V/3/4/5/6/GND", "AUX3-6"),
 ("J25", "Connector_Phoenix_MC", "PhoenixContact_MCV_1,5_12-G-3.81_1x12_P3.81mm_Vertical", 90, 78, 0, "AUX7-14 5V/5V/7..14/GND/GND", "AUX7-14"),
 # mounting holes
 ("H1", "MountingHole", "MountingHole_3.2mm_M3", 4, 113, 0, "M3", None),
 ("H2", "MountingHole", "MountingHole_3.2mm_M3", 106, 4.5, 0, "M3", None),
 ("H3", "MountingHole", "MountingHole_3.2mm_M3", 157, 113, 0, "M3", None),
 ("H4", "MountingHole", "MountingHole_3.2mm_M3", 25, 113, 0, "M3", None),
]
for ref, lib, name, x, y, rot, val, label in P:
    f = make_zmpt() if lib == "concept" else pcbnew.FootprintLoad(f"{SYS}/{lib}.pretty", name)
    if f is None: raise SystemExit(f"missing footprint {lib}:{name}")
    f.SetFPID(pcbnew.LIB_ID(lib, name))
    f.SetReference(ref); f.SetValue(val)
    f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    f.Value().SetVisible(False)
    b.Add(f)

# ---------- silkscreen labels ----------
text("MAINS", 2.5, 2.5, 1.2, rot=0)
for s, x, y in (("L1", 10.5, 8), ("N", 10.5, 13.1), ("L2", 10.5, 18.2),
                ("COM", 11.5, 74), ("NO", 11.5, 79.1), ("NC", 11.5, 84.2),
                ("L1F", 11.5, 96), ("N", 11.5, 101.1), ("L2", 11.5, 106.2)):
    text(s, x, y, 1.0, bold=False)
text("RELAY", 3, 68.5, 1.2); text("COIL SUPPLY", 6.5, 91, 1.2)
text("!  MAINS  !", 24, 58, 2.0)
text("ENV1", 128, 107.5, 1.2); text("ENV2", 143, 107.5, 1.2)
for s_, x in (("CT1", 64), ("CT2", 77), ("CT3", 90), ("IR1", 103), ("IR2", 115)):
    text(s_, x, 98.5, 1.2)
text("AUX3-6", 70, 71, 1.2); text("AUX7-14", 111, 71, 1.2)
text("AUX1", 149, 80, 1.0, rot=90); text("AUX2", 149, 97, 1.0, rot=90); text("QWIIC", 152, 68, 1.0, rot=90)

ds = b.GetDesignSettings()
ds.SetAuxOrigin(V(0, H))
b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.SaveBoard(PCB, b)
print("saved", PCB, "footprints:", len(b.GetFootprints()))
