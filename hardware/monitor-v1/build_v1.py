"""Build monitor-v1 PCB with KiCad's pcbnew API (KiCad 10). Close the PCB editor first.
Usage: <kicad python3> build_v1.py <project_dir> <netlist.xml>
  netlist: kicad-cli sch export netlist --format kicadxml -o net.xml monitor-v1.kicad_sch

V1.2 compact layout, 140 x 94.7 mm (fits a 100 x 150 blank):
- PZEMs piggyback components-up; their TTL header (3V3 RX TX GND) at the left end and,
  with the mains screw terminal replaced by pins, their P4 row (L N CT CT, top to bottom)
  at the right end plug straight into the board (J14 / J15).
- Mains column right of the PZEM ends: J9 (L1 N L2 from the WAGO taps), F1 (L1 -> PZEM1),
  F2 (L2 -> PZEM2 + HLK + RV1), J16 / J17 CT terminals beside each PZEM's CT pins.
  N reaches both PZEMs through a bus behind their P4 pins (under the PZEM bodies).
- HLK-10M05 bottom right; 5 V -> D1 -> devkit 5V (J1.21).
- Sensor row along the bottom: LIS3DH breakout sockets J13/J12 (plugs in component side up),
  BME280 headers J5 (duct, 0x76) and J7 (room, 0x77) sharing rows with the LIS3DH,
  1-Wire J6/J8 + R9. GND is the pour.
>= 8 mm mains-to-SELV copper; no pour in the mains zone. Single-sided (B.Cu), THT on top.
Note: BOARD.Remove() corrupts SWIG wrappers in KiCad 10; use Delete /
RemoveAllItemsOnLayer instead."""
import sys, xml.etree.ElementTree as E
import pcbnew

PRJ, NETXML = sys.argv[1], sys.argv[2]
PCB = f"{PRJ}/monitor-v1.kicad_pcb"
mm = pcbnew.FromMM
V = lambda x, y: pcbnew.VECTOR2I(mm(x), mm(y))
SYS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
# Milled-board pads/holes (remake after the first cut, 2026-12-09): holes are DRILLED with two bits,
# so every plated hole is one of these two sizes; pads are enlarged so a drilled hole leaves a
# usable copper ring.
DRILL_S = 1.0    # headers, sockets, axial leads, fuse holders, MOV   (bit 1)
DRILL_L = 1.3    # HLK, screw terminals, PZEM P4 pins                 (bit 2)
PAD_S = 2.0      # 2.54 mm pitch rows: 0.54 mm between pads, enough for the 0.2 mm isolation bit
PAD_L = 3.0      # 5.08 mm pitch and the HLK
PAD_P4 = 2.8     # PZEM P4 pins: 3.0 would crowd the PZEM standoff-hole keep-out

b = pcbnew.LoadBoard(PCB)

# ---------- custom footprint: PZEM P4 row as pins (L N CT CT, 5.08 mm) ----------
CARRIER = f"{PRJ}/carrier.pretty"
P4 = "PZEM_P4_Pins_1x04_P5.08mm"
fp = pcbnew.FOOTPRINT(b)
fp.SetFPID(pcbnew.LIB_ID("carrier", P4))
fp.SetLibDescription("PZEM-004T-100A mains/CT terminal P4 replaced by pins (or -D-P variant), "
                     "1.9 mm inboard of the mains-end mounting holes; pin 1 = L")
for k in range(4):
    pad = pcbnew.PAD(fp); pad.SetNumber(str(k + 1))
    pad.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
    pad.SetShape(pcbnew.PAD_SHAPE_RECTANGLE if k == 0 else pcbnew.PAD_SHAPE_CIRCLE)
    pad.SetSize(pcbnew.VECTOR2I(mm(PAD_P4), mm(PAD_P4))); pad.SetDrillSize(pcbnew.VECTOR2I(mm(DRILL_L), mm(DRILL_L)))
    pad.SetLayerSet(pad.PTHMask()); pad.SetPosition(V(0, k * 5.08)); fp.Add(pad)
for layer, w, (x0, y0, x1, y1) in ((pcbnew.F_SilkS, 0.12, (-1.8, -1.8, 1.8, 17.04)),
                                  (pcbnew.F_CrtYd, 0.05, (-1.9, -1.9, 1.9, 17.14))):
    r = pcbnew.PCB_SHAPE(fp); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(layer); r.SetWidth(mm(w))
    r.SetStart(V(x0, y0)); r.SetEnd(V(x1, y1)); fp.Add(r)
fp.Reference().SetText("REF**"); fp.Value().SetText(P4)
pcbnew.FootprintSave(CARRIER, fp)

# ---------- clean slate ----------
b.RemoveAllItemsOnLayer(pcbnew.B_Cu)  # tracks + zone
for ref in ("H1", "H2", "H3", "H4", "H5", "J3", "J4", "J5", "J7", "J8", "R10", "R11", "R12", "J12", "J13",
            "PS1", "F1", "F2", "RV1", "D1", "J9", "J10", "J11", "J14", "J15", "J16", "J17",
            "R1", "R2", "R3", "R4", "R5", "R6", "R7", "R8", "D2", "Q1", "Q2", "C1"):
    f = b.FindFootprintByReference(ref)
    if f: b.Delete(f)
b.RemoveAllItemsOnLayer(pcbnew.Edge_Cuts)
for d in list(b.GetDrawings()):                     # board-level text / logo from earlier runs
    if isinstance(d, (pcbnew.PCB_TEXT, pcbnew.PCB_SHAPE)) and d.GetLayer() in (pcbnew.F_SilkS, pcbnew.B_SilkS, pcbnew.B_Cu, pcbnew.B_Mask): b.Delete(d)

def add_fp(lib, name, ref, value):
    fp = pcbnew.FootprintLoad(lib, name)
    fp.SetReference(ref); fp.SetValue(value); b.Add(fp); return fp

PH, PS = f"{SYS}/Connector_PinHeader_2.54mm.pretty", f"{SYS}/Connector_PinSocket_2.54mm.pretty"
TB = f"{SYS}/TerminalBlock_Phoenix.pretty"
add_fp(CARRIER, "PZEM004T_v3_Piggyback", "J3", "PZEM_L1")
add_fp(CARRIER, "PZEM004T_v3_Piggyback", "J4", "PZEM_L2")
add_fp(CARRIER, P4, "J14", "PZEM1_P4")
add_fp(CARRIER, P4, "J15", "PZEM2_P4")
add_fp(PH, "PinHeader_1x06_P2.54mm_Vertical", "J5", "BME280_DUCT_0x76")
add_fp(PH, "PinHeader_1x06_P2.54mm_Vertical", "J7", "BME280_ROOM_0x77")
add_fp(PS, "PinSocket_1x06_P2.54mm_Vertical", "J12", "LIS3DH_J1")
add_fp(PS, "PinSocket_1x06_P2.54mm_Vertical", "J13", "LIS3DH_J2")
add_fp(PH, "PinHeader_1x03_P2.54mm_Vertical", "J8", "1Wire_2")
for ref_ in ("R10", "R11", "R12"):                   # GND wire links: same-number pads are jumpered,
    lk = add_fp(f"{SYS}/Resistor_THT.pretty", "R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", ref_, "0R_link")
    for p_ in lk.Pads(): p_.SetNumber("1")          # so DRC treats both ends as one connection
    lk.SetDuplicatePadNumbersAreJumpers(True)
add_fp(f"{SYS}/Converter_ACDC.pretty", "Converter_ACDC_Hi-Link_HLK-10Mxx", "PS1", "HLK-10M05")
add_fp(f"{SYS}/Fuse.pretty", "Fuseholder_TR5_Littelfuse_No560_No460", "F1", "500mA T")
add_fp(f"{SYS}/Fuse.pretty", "Fuseholder_TR5_Littelfuse_No560_No460", "F2", "1A T")
add_fp(f"{SYS}/Varistor.pretty", "RV_Disc_D12mm_W4.2mm_P7.5mm", "RV1", "10D471K")
add_fp(f"{SYS}/Diode_THT.pretty", "D_DO-41_SOD81_P10.16mm_Horizontal", "D1", "1N5819")
add_fp(TB, "TerminalBlock_Phoenix_MKDS-1,5-3-5.08_1x03_P5.08mm_Horizontal", "J9", "MAINS_IN")
add_fp(TB, "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J16", "CT1")
add_fp(TB, "TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal", "J17", "CT2")
HOLES = [(119, 108), (105.7, 176), (170, 147), (231.5, 140), (181, 183)]   # H4 in the mains zone: nylon
for i, (x, y) in enumerate(HOLES, 1):
    h = add_fp(f"{SYS}/MountingHole.pretty", "MountingHole_3.2mm_M3", f"H{i}", "M3")
    h.SetPosition(V(x, y)); h.SetBoardOnly(True); h.SetExcludedFromBOM(True)

# ---------- nets from schematic netlist ----------
pin2net = {}
for n in E.parse(NETXML).iter("net"):
    for node in n.iter("node"):
        pin2net[(node.get("ref"), node.get("pin"))] = n.get("name")
def net(name):
    ni = b.FindNet(name)
    if ni is None:
        ni = pcbnew.NETINFO_ITEM(b, name); b.Add(ni)
    return ni
for f in b.GetFootprints():
    for p in f.Pads():
        k = (f.GetReference(), p.GetNumber())
        if k in pin2net: p.SetNet(net(pin2net[k]))
        elif p.GetNumber(): p.SetNet(b.FindNet(""))

# ---------- placement: ref -> (x, y, rot); origin = pad 1 ----------
R0 = 169.5            # top row of the sensor headers (LIS3DH / BME280 pin rows share y)
PLACE = {
    # devkit components UP, antenna over the top edge, USB at the bottom: seen from above its J1
    # (3V3 ... 5V GND) is the LEFT row and J3 (GND TX RX 1 2 42 ... 19 GND GND) the RIGHT row
    "J1": (103.46, 101, 0), "J2": (128.86, 101, 0),
    "J3": (140, 111.19, 0), "J4": (140, 143.19, 0),      # PZEM L1 / L2, TTL pin 1 = VCC at top
    "R10": (131.6, 108.0, 270),                            # GND wire link over the L1 pair: PZEM L1 GND pocket
    "J14": (202.72, 107.38, 0), "J15": (202.72, 139.38, 0),   # PZEM P4 pins: L N CT CT (top->bottom)
    # mains column
    "J9":  (233, 117.54, 90),        # pad1 L2_IN (117.54), pad2 N (112.46), pad3 L1_IN (107.38); wires enter +X
    "F1":  (215.92, 107.38, 0),      # pad1 L1F, pad2 L1_IN (221, 107.38)
    "F2":  (224, 123.5, 270),        # pad1 L2_IN (224, 123.5), pad2 L2F (224, 128.58)
    "J16": (213.2, 122.62, 90),      # CT1: pad1 CT1_B (122.62), pad2 CT1_A (117.54)
    "J17": (213.2, 154.62, 90),      # CT2: pad1 CT2_B (154.62), pad2 CT2_A (149.54)
    "RV1": (226.5, 150, 0),          # pad1 L2F, pad2 N (234, 151.63)
    "PS1": (233, 182, 180),          # pad1 AC N (233,182), pad2 AC L2F (233,174.2); +Vout (190.5,166.8), -Vout (190.5,189.4)
    "D1":  (184.5, 176.0, 90),       # pad1 K (+5V) bottom, pad2 A (HLK_5V) at (184.5, 165.84)
    # sensors: LIS3DH breakout (component side up) = J13 column (INT2..GND) left, J12 (CS..GND) right
    "J13": (133, R0 + 12.7, 180), "J12": (143.16, R0 + 12.7, 180),
    "J5":  (150.78, R0, 0), "J7": (158.4, R0, 0),        # BME280: VCC GND SCL SDA CSB(3V3) SDO
    "J6":  (166, 174, 0), "J8": (170, 174, 0),           # 1-Wire: GND 3V3 DATA (top->bottom)
    "R9":  (176, 176.54, 270),                           # pad1 3V3, pad2 DATA (176, 186.7)
    "R12": (154.59, R0 + 2.54, 90),                      # GND wire link: BME GND pocket (J5.2/J7.2, J13.1)
                                                         # up over the BME VCC row and the 3V3 feed
    "R11": (163.2, 185, 0),                              # GND wire link over the 1-Wire stubs: joins the
                                                         # pour pocket under the sensor row to the main pour
}
def pads(ref, size, drill):
    for p_ in b.FindFootprintByReference(ref).Pads():
        if p_.GetAttribute() != pcbnew.PAD_ATTRIB_PTH: continue           # PZEM standoff holes stay NPTH
        p_.SetSize(pcbnew.F_Cu, pcbnew.VECTOR2I(mm(size), mm(size)))     # normal padstack: all layers
        p_.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
for ref_ in ("J1", "J2", "J3", "J4", "J5", "J6", "J7", "J8", "J12", "J13",   # 2.54 mm rows (J3/J4 = PZEM TTL)
             "R9", "R10", "R11", "R12", "RV1", "F1", "F2"):
    pads(ref_, PAD_S, DRILL_S)
pads("D1", 2.2, DRILL_S)
for ref_ in ("PS1", "J9", "J16", "J17"): pads(ref_, PAD_L, DRILL_L)
for ref_ in ("J14", "J15"): pads(ref_, PAD_P4, DRILL_L)
for ref, (x, y, r) in PLACE.items():
    f = b.FindFootprintByReference(ref)
    f.SetOrientationDegrees(r); f.SetPosition(V(x, y))

# ---------- routing (bottom copper) ----------
def path(netname, pts, w=0.8):
    ni = b.FindNet(netname)
    assert ni is not None, netname
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(b); t.SetStart(V(x1, y1)); t.SetEnd(V(x2, y2))
        t.SetWidth(mm(w)); t.SetLayer(pcbnew.B_Cu); t.SetNet(ni); b.Add(t)

N = lambda s: "/" + s
r = lambda k: R0 + 2.54 * k      # sensor header row k (0 = top)
# 3V3: devkit J1.1 (top of the left row) -> lane x125.6 just inside the right row -> under the
# USB end at y164 -> sensor row; branch up x144 (right of the PZEM TTL headers) to both PZEM VCCs
path(N("+3V3"), [(103.46, 103.54), (103.46, 101), (125.6, 101), (125.6, 164), (161, 164), (161, r(0))])  # x125.6 keeps a pour channel beside J2
path(N("+3V3"), [(144, 164), (144, 111.19), (140, 111.19)], 1.0)
path(N("+3V3"), [(144, 143.19), (140, 143.19)], 1.0)
# PZEM UARTs straight off the devkit's right row (J3)
path(N("PZ1_TX_DRV"), [(128.86, 113.7), (140, 113.73)])                               # J3.6 GPIO42
path(N("PZ1_RX"), [(128.86, 116.24), (140, 116.27)])                                  # J3.7 GPIO41
path(N("PZ2_TX_DRV"), [(128.86, 141.64), (135, 141.64), (135, 145.73), (140, 145.73)])  # J3.17 GPIO47
path(N("PZ2_RX"), [(128.86, 144.18), (133, 144.18), (133, 148.27), (140, 148.27)])      # J3.18 GPIO21
path(N("GND"), [(128.86, 154.34), (140, 154.34), (140, 150.81)])                      # PZEM L2 GND
# sensor bus + 1-Wire: off the left row's inner side, down between the devkit rows, under the USB
# end, right along the bottom. INT2/INT1 land on J13 from the left; SCL/SDA pass under J13,
# up between the LIS3DH rows into J12 and straight on through the BME280 headers.
path(N("ACC_INT2"), [(103.46, 136.56), (122.5, 136.56), (122.5, r(0)), (133, r(0))])  # J1.15 GPIO9
path(N("ACC_INT1"), [(103.46, 139.1), (120, 139.1), (120, r(1)), (133, r(1))])        # J1.16 GPIO10
path(N("SCL"), [(103.46, 141.64), (117.5, 141.64), (117.5, 184.25), (136.4, 184.25), (136.4, r(2)),
                (143.16, r(2)), (150.78, r(2)), (158.4, r(2))])                         # J1.17 GPIO11
path(N("SDA"), [(103.46, 144.18), (115, 144.18), (115, 185.85), (138, 185.85), (138, r(3)),
                (143.16, r(3)), (150.78, r(3)), (158.4, r(3))])                         # J1.18 GPIO12
path(N("ONEWIRE"), [(103.46, 146.72), (112.5, 146.72), (112.5, 187.45), (176, 187.45)])  # J1.19 GPIO13
for x, y in ((166, 179.08), (170, 179.08), (176, 186.7)):
    path(N("ONEWIRE"), [(x, y), (x, 187.45)])
path(N("+3V3"), [(143.16, r(4)), (150.78, r(4)), (158.4, r(4))])                       # J12 VCC, BME CSB
path(N("+3V3"), [(150.78, r(0)), (158.4, r(0)), (161, r(0)), (161, r(4)), (158.4, r(4))])  # BME VCC loop
path(N("+3V3"), [(158.4, r(5)), (158.4, r(4))])
path(N("GND"), [(150.78, r(1)), (154.59, r(1)), (158.4, r(1))])                                          # BME GNDs                                            # J7 SDO -> 0x77
path(N("+3V3"), [(161, 176.54), (166, 176.54), (170, 176.54), (176, 176.54)])              # 1-Wire VCC, R9
# 5 V: HLK +Vout -> D1 -> along the bottom and up the left edge -> devkit J1.21
path(N("HLK_5V"), [(184.5, 165.84), (190.5, 165.84), (190.5, 166.8)], 1.0)
path(N("+5V"), [(184.5, 176.0), (184.5, 190.6), (101.4, 190.6), (101.4, 151.8), (103.46, 151.8)], 1.0)

# mains (1.5 mm, >= 3 mm between conductors); CT leads 1.0 mm
MW = 1.5
path(N("L1F"), [(202.72, 107.38), (215.92, 107.38)], MW)
path(N("L1_IN"), [(221, 107.38), (233, 107.38)], MW)
path(N("MAINS_N"), [(202.72, 112.46), (233, 112.46), (238.2, 112.46), (238.2, 182), (233, 182)], MW)
path(N("MAINS_N"), [(202.72, 112.46), (197.6, 112.46), (197.6, 144.46), (202.72, 144.46)], MW)  # bus behind P4
path(N("MAINS_N"), [(234, 151.63), (238.2, 151.63)], MW)
path(N("L2_IN"), [(233, 117.54), (224, 117.54), (224, 123.5)], MW)
path(N("L2F"), [(224, 128.58), (224, 174.2), (233, 174.2)], MW)
path(N("L2F"), [(224, 139.38), (202.72, 139.38)], MW)
path(N("L2F"), [(224, 150), (226.5, 150)], MW)
path(N("CT1_A"), [(202.72, 117.54), (213.2, 117.54)], 1.0)
path(N("CT1_B"), [(202.72, 122.62), (213.2, 122.62)], 1.0)
path(N("CT2_A"), [(202.72, 149.54), (213.2, 149.54)], 1.0)
path(N("CT2_B"), [(202.72, 154.62), (213.2, 154.62)], 1.0)

# ---------- outline ----------
X1, Y1, X2, Y2 = 100.0, 99.5, 240.5, 194.2
OUTLINE = [(X1, Y1), (X2, Y1), (X2, Y2), (X1, Y2)]
for (xa, ya), (xb, yb) in zip(OUTLINE, OUTLINE[1:] + OUTLINE[:1]):
    sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
    sh.SetStart(V(xa, ya)); sh.SetEnd(V(xb, yb)); sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(mm(0.1)); b.Add(sh)

# ---------- markings ----------
# B.Cu   : NuVoxel logo + name / version / date / copyright, milled in copper (mirrored, read from below)
# F.SilkS: assembly labels, laser-etched into the bare FR4 on the component side
# B.SilkS: labels laser-etched into the solder mask on the copper side (mirrored); kept off mains copper
# Nothing is duplicated between copper and silk. Footprint ref/value texts are hidden; the labels below
# replace them so every label sits clear of pads, holes and other text.
import json
for f in b.GetFootprints():
    f.Reference().SetVisible(False); f.Value().SetVisible(False)
    for it in f.GraphicalItems():                    # stale "MAINS SIDE - no parts under" note in the PZEM footprint
        if isinstance(it, pcbnew.PCB_TEXT) and "MAINS SIDE" in it.GetText(): it.SetLayer(pcbnew.Cmts_User)
        if f.GetReference() in ("R10", "R11", "R12") and it.GetLayer() == pcbnew.F_SilkS:
            it.SetLayer(pcbnew.F_Fab)                # bare wire links: no body outline to etch

C = pcbnew.GR_TEXT_H_ALIGN_CENTER
def text(s_, x, y, layer, h=1.0, th=0.15, rot=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s_); t.SetLayer(layer); t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(h), mm(h))); t.SetTextThickness(mm(th))
    t.SetMirrored(layer in (pcbnew.B_Cu, pcbnew.B_SilkS, pcbnew.B_Mask)); t.SetHorizJustify(C)
    if rot: t.SetTextAngleDegrees(rot)
    b.Add(t); return t

# copper: logo + title block under PZEM 1 (inside the GND pour, which keeps clear of it)
LOGO = json.load(open(f"{PRJ}/art/nuvoxel-logo.json"))
LW, LX, LY = 40.0, 166.5, 106.0                     # logo width, centre
k = LW / LOGO["width"]
for pg in LOGO["polys"]:
    ps = pcbnew.SHAPE_POLY_SET(); ps.NewOutline()
    for x, y in pg["outer"]: ps.Append(mm(LX - x * k), mm(LY + y * k))      # x mirrored for the bottom
    for hole in pg["holes"]:
        hi = ps.NewHole()
        for x, y in hole: ps.Append(mm(LX - x * k), mm(LY + y * k), 0, hi)
    sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_POLY); sh.SetPolyShape(ps)
    sh.SetFilled(True); sh.SetWidth(0); sh.SetLayer(pcbnew.B_Cu); b.Add(sh)
    mk = sh.Duplicate(); mk.SetLayer(pcbnew.B_Mask); b.Add(mk)     # mask opening: logo copper shows through
tb = None
for i, line in enumerate(["DRYER POWER MONITOR", "V1.3  2026-12-09", "© 2026 NuVoxel LLC"]):
    bb = text(line, LX, 112.6 + i * 3.4, pcbnew.B_Cu, 2.0, 0.4).GetBoundingBox()
    if tb is None: tb = bb
    else: tb.Merge(bb)
# the title block's mask opening follows the pour cut-out around the text (added after the zone fill below)

F, B_ = pcbnew.F_SilkS, pcbnew.B_SilkS
TOP = [  # (text, x, y, h, rot)
    ("J1", 103.46, 157.4, 1.0, 0), ("J2", 128.86, 157.4, 1.0, 0),
    ("ESP32-S3 DEVKIT", 115.5, 128, 1.5, 90), ("USB", 116.16, 160.5, 1.2, 0),
    ("J3  PZEM 1 (L1)", 168, 104.6, 1.5, 0), ("J4  PZEM 2 (L2)", 168, 136.6, 1.5, 0),
    ("RX", 142.9, 113.73, 1.0, 0), ("TX", 142.9, 116.27, 1.0, 0),
    ("RX", 142.9, 145.73, 1.0, 0), ("TX", 142.9, 148.27, 1.0, 0),
    ("R10 LINK", 137.2, 113.1, 1.0, 90),
    ("J9 MAINS IN", 233, 102.2, 1.0, 0), ("F1 500mA T", 218.5, 101.0, 1.0, 0), ("F2 1A T", 224, 132.2, 1.0, 0),
    ("L1", 225.4, 107.38, 1.0, 0), ("N", 225.4, 112.46, 1.0, 0), ("L2", 225.4, 117.54, 1.0, 0),
    ("J16 CT1", 213.2, 127.4, 1.0, 0), ("J17 CT2", 213.2, 159.5, 1.0, 0),
    ("RV1 10D471K", 230.25, 146.6, 1.0, 0), ("H4 NYLON", 231.5, 136.5, 1.0, 0),
    ("!! 240V MAINS !!", 230, 157.0, 1.0, 0),
    ("PS1 HLK-10M05", 211, 178, 1.5, 0),
    ("D1 1N5819", 181.7, 170.9, 1.0, 90),
    ("LIS3DH  parts up", 138.08, 166.6, 1.0, 0), ("J13", 133, 185.6, 1.0, 0), ("J12", 143.16, 185.6, 1.0, 0),
    ("VCC", 150.78, 167.0, 0.9, 0), ("VCC", 158.4, 167.0, 0.9, 0),
    ("J5 DUCT", 150.78, 185.6, 1.0, 0), ("J7 ROOM", 158.4, 187.2, 1.0, 0),
    ("1-WIRE", 168, 171.6, 1.0, 0), ("G", 172.2, 174, 0.9, 0), ("V", 172.2, 176.54, 0.9, 0), ("D", 172.2, 179.08, 0.9, 0),
    ("4k7", 173.6, 181.6, 0.9, 90), ("R11 LINK", 168.3, 182.6, 1.0, 0), ("R12", 156.9, 163.9, 0.9, 0),
]
for i, x in enumerate((199.2,)):
    for y0, names in ((107.38, ("L", "N", "CT", "CT")), (139.38, ("L", "N", "CT", "CT"))):
        for j, nm in enumerate(names): TOP.append((nm, x, y0 + 5.08 * j, 1.0, 0))
BOT = [  # copper side; all clear of mains copper
    ("J1", 103.46, 157.4, 1.0, 0), ("J2", 128.86, 157.4, 1.0, 0),
    ("J3 PZEM1", 143.5, 123.5, 1.0, 0), ("J4 PZEM2", 143.5, 155.5, 1.0, 0),
    ("R10", 134.2, 113.1, 1.0, 90),
    ("J9 MAINS IN", 229.5, 104.5, 1.0, 0), ("F1 0.5A", 218.46, 104.5, 1.0, 0), ("F2 1A", 229, 126, 1.0, 0),
    ("L1", 229.5, 109.92, 1.0, 0), ("N", 229.5, 115.0, 1.0, 0), ("L2", 229.5, 120.3, 1.0, 0),
    ("CT1 J16", 218.9, 120.08, 1.0, 0), ("CT2 J17", 218.9, 152.08, 1.0, 0),
    ("RV1", 230.25, 146.9, 1.0, 0), ("NYLON", 231.5, 136.6, 1.0, 0), ("240V MAINS", 230.9, 157.0, 1.0, 0),
    ("AC", 229, 178.1, 1.0, 0), ("PS1 HLK-10M05", 203, 178, 1.2, 0),
    ("+5V", 194.5, 166.8, 1.0, 0), ("GND", 194.5, 189.4, 1.0, 0),
    ("D1", 181.7, 170.9, 1.0, 90),
    ("LIS3DH", 138.08, 166.4, 1.0, 0), ("J13", 133, 185.6, 1.0, 0), ("J12", 143.16, 185.6, 1.0, 0),
    ("J5 DUCT", 150.78, 166.4, 1.0, 0), ("J7 ROOM", 158.4, 187.2, 1.0, 0),
    ("1-WIRE", 168, 171.6, 1.0, 0), ("R9", 178.6, 181.6, 1.0, 90), ("R11", 168.3, 182.6, 1.0, 0), ("R12", 156.5, 166.9, 0.9, 90),
]
for x in (193.0,):
    for y0, names in ((107.38, ("L1", "N", "CT", "CT")), (139.38, ("L2", "N", "CT", "CT"))):
        for j, nm in enumerate(names): BOT.append((nm, x, y0 + 5.08 * j, 1.0, 0))
# LIS3DH socket pin names (SparkFun SEN-13963 rows; pin 1 at the bottom, 2.54 mm up)
for nm_list, x in ((("GND", "ADC1", "ADC2", "ADC3", "INT1", "INT2"), 136.45),
                   (("GND", "VCC", "SDA", "SCL", "SA0", "CS"), 140.15)):
    for j, nm in enumerate(nm_list):
        for lst in (TOP, BOT): lst.append((nm, x, R0 + 12.7 - 2.54 * j, 0.9, 0))
for layer, items in ((F, TOP), (B_, BOT)):
    for t_, x, y, h, r_ in items: text(t_, x, y, layer, h, 0.15 if h < 1.2 else 0.2, r_)

# ---------- GND pour: SELV area only, >= 8 mm from mains copper ----------
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(b.FindNet(N("GND")))
z.SetLocalClearance(mm(0.5)); z.SetMinThickness(mm(0.5))
z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(mm(0.5)); z.SetThermalReliefSpokeWidth(mm(0.8))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_AREA)   # keep pockets joined by the wire links,
z.SetMinIslandArea(int(mm(4) * mm(4)))                    # drop slivers between the bus lanes
ol = z.Outline(); ol.NewOutline()
MX1 = 197.6 - 0.75 - 8.5         # N bus behind the PZEM P4 pins
MY = 154.62 + 1.3 + 8.5          # lowest CT2 pad
MX2 = 224 - 0.75 - 8.5           # L2F run down to the HLK
for x, y in [(X1, Y1), (MX1, Y1), (MX1, MY), (MX2, MY), (MX2, Y2), (X1, Y2)]:
    ol.Append(mm(x), mm(y))
b.Add(z)

# ---------- rules ----------
ds = b.GetDesignSettings()
ds.m_MinClearance = mm(0.4); ds.m_TrackMinWidth = mm(0.6); ds.m_HoleToHoleMin = mm(0.5)
nc = ds.m_NetSettings.GetDefaultNetclass(); nc.SetClearance(mm(0.4)); nc.SetTrackWidth(mm(0.8))

# drill/place file origin at the board's bottom-left corner, so Gerbers + drills (exported with
# --use-drill-file-origin / --drill-origin plot) share a 0,0 that CAM (MakeraCAM) can register to
ds.SetAuxOrigin(V(X1, Y2))
b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
# title block mask opening = the copper-free cut-out the pour leaves around the title text, shrunk
# 0.1 mm so the mask edge stays on FR4 (whole letters + gaps open, no pour copper exposed)
fill = pcbnew.SHAPE_POLY_SET(b.Zones()[0].GetFilledPolysList(pcbnew.B_Cu)); fill.Unfracture()   # filled polys come fractured (no holes)
for i in range(fill.OutlineCount()):
    for h in range(fill.HoleCount(i)):
        hole = fill.Hole(i, h); hb = hole.BBox()
        if not tb.Intersects(hb) or hb.GetArea() > 4 * tb.GetArea(): continue
        ps = pcbnew.SHAPE_POLY_SET(); ps.AddOutline(hole)
        ps.Deflate(mm(0.1), pcbnew.CORNER_STRATEGY_ROUND_ALL_CORNERS, mm(0.01))
        sh = pcbnew.PCB_SHAPE(b); sh.SetShape(pcbnew.SHAPE_T_POLY); sh.SetPolyShape(ps)
        sh.SetFilled(True); sh.SetWidth(0); sh.SetLayer(pcbnew.B_Mask); b.Add(sh)
        print("title opening %.1f x %.1f mm" % (hb.GetWidth() / 1e6, hb.GetHeight() / 1e6))
pcbnew.SaveBoard(PCB, b)
print("saved", len(b.GetTracks()), "tracks", len(b.GetFootprints()), "footprints")
