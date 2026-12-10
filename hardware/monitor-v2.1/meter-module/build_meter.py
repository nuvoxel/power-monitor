"""V2.1 meter module: ATM90E32 + 2x ZMPT101B on a board that plugs into the carrier's PZEM slot.
PLACEMENT ONLY. Drawn in CARRIER coordinates (same X0/Y0 offset as build_v21.py), so every
pin sits exactly over its carrier hole; the module outline covers both PZEM slots.
Usage: <kicad python3> build_meter.py <module_dir>

Connections (all through holes the carrier already has for PZEMs):
- P1 = slot 1 TTL (3V3, MTR_A, MTR_B, GND), P2 = slot 2 TTL (3V3, MTR_C, MTR_D, GND):
  the carrier wires MTR_A..D to four GPIOs; here they are SCLK, MISO, MOSI, CS.
- P3 = slot 1 P4 pins 1-2 (L1F, N), P4 = slot 2 P4 pins 1-2 (L2F, N). The P4 CT pins (3-4,
  mains-referenced in the PZEM build) get NO pad on the module.
- P5 = carrier J18 (CT1+ CT1- CT2+ CT2- CT3+ CT3-), from the CT jacks.
- Four M2.5 holes on PZEM standoff positions (2.7 mm; nylon standoffs, 11 mm as the PZEMs).
Mains zone (P3/P4, ZMPT primaries + their series resistors) left of the module slot at x 60;
ZMPT secondaries, burdens, ATM90E32 and everything else SELV."""
import sys, pcbnew
PRJ = sys.argv[1]
PCB = f"{PRJ}/meter-module.kicad_pcb"
SYS = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
mm = pcbnew.FromMM
X0, Y0 = 100.0, 50.0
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
def slot(x, y0, y1, width=2.0):
    r = width / 2
    seg(pcbnew.Edge_Cuts, x - r, y0, x - r, y1); seg(pcbnew.Edge_Cuts, x + r, y0, x + r, y1)
    arc180(pcbnew.Edge_Cuts, x, y0, (x - r, y0)); arc180(pcbnew.Edge_Cuts, x, y1, (x + r, y1))
def text(s, x, y, size=1.2, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(b); t.SetText(s); t.SetLayer(layer); t.SetPosition(V(x, y))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size))); t.SetTextThickness(mm(size * 0.15))
    t.SetTextAngleDegrees(rot); b.Add(t)

def custom(name, pads, body, drill=1.0, size=2.0):
    """pads: [(num, x, y)], body: (x0, y0, x1, y1) silk/courtyard, all relative."""
    f = pcbnew.FOOTPRINT(b); f.SetFPID(pcbnew.LIB_ID("meter", name))
    for i, (n, x, y) in enumerate(pads):
        p = pcbnew.PAD(f); p.SetNumber(n); p.SetAttribute(pcbnew.PAD_ATTRIB_PTH)
        p.SetShape(pcbnew.PAD_SHAPE_RECTANGLE if i == 0 else pcbnew.PAD_SHAPE_CIRCLE)
        p.SetSize(pcbnew.VECTOR2I(mm(size), mm(size))); p.SetDrillSize(pcbnew.VECTOR2I(mm(drill), mm(drill)))
        p.SetLayerSet(p.PTHMask()); p.SetPosition(pcbnew.VECTOR2I(mm(x), mm(y))); f.Add(p)
    x0, y0, x1, y1 = body
    for layer, w, g in ((pcbnew.F_SilkS, 0.12, 0), (pcbnew.F_CrtYd, 0.05, 0.25), (pcbnew.F_Fab, 0.1, 0)):
        r = pcbnew.PCB_SHAPE(f); r.SetShape(pcbnew.SHAPE_T_RECT); r.SetLayer(layer); r.SetWidth(mm(w))
        r.SetStart(pcbnew.VECTOR2I(mm(x0 - g), mm(y0 - g))); r.SetEnd(pcbnew.VECTOR2I(mm(x1 + g), mm(y1 + g))); f.Add(r)
    f.Reference().SetText("REF**"); f.Value().SetText(name)
    return f
def zmpt():   # ZMPT101B PLACEHOLDER (same as concept-v2): primaries left, secondaries right, 19 x 16 body
    return custom("ZMPT101B_PLACEHOLDER", [("P1", -7.5, -2.5), ("P2", -7.5, 2.5), ("S1", 7.5, -2.5), ("S2", 7.5, 2.5)],
                  (-9.5, -8, 9.5, 8))
def mains_pins():   # 2 pins at 5.08, mates with the carrier P4 pins 1-2 (pins point DOWN into the carrier)
    return custom("Mains_Pins_1x02_P5.08mm", [("1", 0, 0), ("2", 0, -5.08)], (-1.6, -6.7, 1.6, 1.6), 1.3, 2.8)

# ---------- geometry from the carrier ----------
P4DX, P4DY = 62.72, -3.81
TTLX = 43.0 + P4DX
PZ1_Y, PZ2_Y = 46.34, 78.34
MX0, MY0, MX1, MY1 = 38.0, 27.0, 113.0, 90.0          # module outline = both PZEM slots
MSLOT = 60.0                                          # module mains | SELV slot

rect(pcbnew.Edge_Cuts, MX0, MY0, MX1, MY1)
slot(MSLOT, 30, 50); slot(MSLOT, 62, 84)
seg(pcbnew.Dwgs_User, MSLOT, MY0, MSLOT, MY1, 0.3)
text("MAINS", 47, 29.5, 1.0, pcbnew.Dwgs_User); text("SELV", 66, 29.5, 1.0, pcbnew.Dwgs_User)

P = [
 # ref, footprint (lib, name) or callable, x, y, rot, value
 ("P1", ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"), TTLX, PZ1_Y, 180, "slot 1 TTL: 3V3 SCLK MISO GND (male, pins down)"),
 ("P2", ("Connector_PinHeader_2.54mm", "PinHeader_1x04_P2.54mm_Vertical"), TTLX, PZ2_Y, 180, "slot 2 TTL: 3V3 MOSI CS GND (male, pins down)"),
 ("P3", mains_pins, TTLX - P4DX, PZ1_Y - P4DY, 0, "L1F / N (slot 1 P4 pins 1-2)"),
 ("P4", mains_pins, TTLX - P4DX, PZ2_Y - P4DY, 0, "L2F / N (slot 2 P4 pins 1-2)"),
 ("P5", ("Connector_PinHeader_2.54mm", "PinHeader_1x06_P2.54mm_Vertical"), 75, 86, 90, "CT1+ CT1- CT2+ CT2- CT3+ CT3- (male, pins down)"),
 ("T1", zmpt, MSLOT, 40, 0, "ZMPT101B (L1-N)"),
 ("T2", zmpt, MSLOT, 72, 0, "ZMPT101B (L2-N)"),
 ("U1", ("Package_QFP", "TQFP-48_7x7mm_P0.5mm"), 86, 58, 0, "ATM90E32AS"),
 ("Y1", ("Crystal", "Crystal_HC49-4H_Vertical"), 86, 47, 0, "16.384 MHz"),
 ("H1", ("MountingHole", "MountingHole_2.7mm_M2.5"), 41.1, 30.03, 0, "M2.5 nylon"),
 ("H2", ("MountingHole", "MountingHole_2.7mm_M2.5"), 109.72, 30.03, 0, "M2.5"),
 ("H3", ("MountingHole", "MountingHole_2.7mm_M2.5"), 41.1, 87.03, 0, "M2.5 nylon"),
 ("H4", ("MountingHole", "MountingHole_2.7mm_M2.5"), 109.72, 87.03, 0, "M2.5"),
]
for ref, fp, x, y, rot, val in P:
    f = fp() if callable(fp) else pcbnew.FootprintLoad(f"{SYS}/{fp[0]}.pretty", fp[1])
    if not callable(fp): f.SetFPID(pcbnew.LIB_ID(*fp))
    f.SetReference(ref); f.SetValue(val); f.Value().SetVisible(False)
    f.SetPosition(V(x, y)); f.SetOrientationDegrees(rot)
    if ref.startswith("H"): f.Reference().SetLayer(pcbnew.F_Fab)
    if ref.startswith("H"): f.SetBoardOnly(True); f.SetExcludedFromBOM(True)
    b.Add(f)

text("V2.1 METER MODULE", 86, 34, 1.5); text("ATM90E32 + 2x ZMPT101B", 86, 37, 1.0)
text("L1F", 46.5, 50.2, 0.9); text("N", 46.5, 45.1, 0.9); text("L2F", 46.5, 82.2, 0.9); text("N", 46.5, 77.1, 0.9)
text("CT1+ -  CT2+ -  CT3+ -", 81.4, 89.0, 0.8)
text("burdens + RC filters", 74, 70, 0.9, pcbnew.Dwgs_User)
text("ZMPT primary resistors (mains)", 49, 58, 0.8, pcbnew.Dwgs_User, rot=90)
ds = b.GetDesignSettings(); ds.SetAuxOrigin(V(MX0, MY1)); b.GetPlotOptions().SetUseAuxOrigin(True)
pcbnew.SaveBoard(PCB, b)
print("saved", PCB, "footprints:", len(b.GetFootprints()))
