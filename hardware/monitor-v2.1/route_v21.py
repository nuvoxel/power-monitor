"""Route monitor-v2.1.kicad_pcb with Freerouting, then pour GND. Run after build_v21.py, PCB editor closed.
Usage: <kicad python3> route_v21.py <project_dir> [max_passes]

Milled two-layer board: through-hole pads exist only on B.Cu (build_v21.py), so anything the router
puts on F.Cu ends in a rivet via (1.0 mm drill / 2.0 mm pad) or a top SMD pad (the CT jacks).
Vias are made expensive so the bottom carries as much as possible."""
import sys, os, subprocess, re, pcbnew
PRJ = sys.argv[1]
PASSES = sys.argv[2] if len(sys.argv) > 2 else "60"
PCB = f"{PRJ}/monitor-v2.1.kicad_pcb"
WORK = os.environ.get("ROUTE_TMP", "/tmp")
JAR = os.path.expanduser("~/.kicad-mcp/freerouting.jar")   # v2.0.1 (2.2.x needs Java 25)
DSN, SES = f"{WORK}/v21.dsn", f"{WORK}/v21.ses"
mm = pcbnew.FromMM
X0, Y0, W, H = 100.0, 50.0, 162.0, 118.0

b = pcbnew.LoadBoard(PCB)
for t in list(b.GetTracks()): b.Remove(t)
for z in [z for z in b.Zones() if not z.GetIsRuleArea()]: b.Remove(z)
assert pcbnew.ExportSpecctraDSN(b, DSN), "DSN export failed"


cmd = ["java", "-jar", JAR, "-de", DSN, "-do", SES, "-mp", PASSES, "--gui.enabled=false",
       "--router.via_costs=120", "--router.optimizer.enabled=false"]
print(" ".join(cmd))
try:
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=int(os.environ.get("ROUTE_TIMEOUT", "1200")))
except subprocess.TimeoutExpired as e:      # Freerouting writes the session as it goes; keep what it has
    class R: stdout = (e.stdout or b"").decode() if isinstance(e.stdout, bytes) else (e.stdout or ""); stderr = ""
    r = R(); print("router timed out; using its last session file")
print("\n".join(l for l in (r.stdout + r.stderr).splitlines() if re.search(r"(?i)pass|unrouted|complet|error|incomplete|score", l))[-3000:])
assert os.path.exists(SES), "no session file"

b = pcbnew.LoadBoard(PCB)
for t in list(b.GetTracks()): b.Remove(t)
assert pcbnew.ImportSpecctraSES(b, SES), "SES import failed"

# GND pour on the bottom, SELV side only (mains zone and its slot stay clear)
def zone(layer, x0, y0, x1, y1):
    z = pcbnew.ZONE(b); z.SetLayer(layer); z.SetNet(b.FindNet("GND"))
    ol = z.Outline(); ol.NewOutline()
    for x, y in ((x0, y0), (x1, y0), (x1, y1), (x0, y1)): ol.Append(mm(X0 + x), mm(Y0 + y))
    z.SetLocalClearance(mm(0.5)); z.SetMinThickness(mm(0.5))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.5)); z.SetThermalReliefSpokeWidth(mm(0.8))
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z); return z
zone(pcbnew.B_Cu, 49.5, 0, W, H)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())

tr = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
top = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.F_Cu)
bot = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.B_Cu)
pcbnew.SaveBoard(PCB, b)
print(f"saved: {len(tr)} segments, bottom {bot:.0f} mm, top {top:.0f} mm, {len(vias)} vias")
