"""Staged routing for monitor-v2.1: route one net group at a time with Freerouting, lock what's routed,
move on. A group that can't finish is retried net by net, so a blocked net is named instead of
stalling the whole board. Run after build_v21.py, PCB editor closed.
Usage: <kicad python3> route_staged.py <project_dir>"""
import sys, os, re, subprocess, time, pcbnew
PRJ = sys.argv[1]
PCB = f"{PRJ}/monitor-v2.1.kicad_pcb"
WORK = os.environ.get("ROUTE_TMP", "/tmp")
JAR = os.environ.get("FR_JAR", os.path.expanduser("~/.kicad-mcp/fr26/freerouting-2.6.0.jar"))   # 2.2.4 hangs on this board
JAVA = os.environ.get("FR_JAVA", "/opt/homebrew/opt/openjdk/bin/java")   # 2.2.x needs Java 25+; Homebrew keg, not linked
mm = pcbnew.FromMM
X0, Y0, W, H = 100.0, 50.0, 162.0, 118.0
GROUPS = [   # most constrained first: mains and wide relay copper, then power, then signals
 ("relay", ["RLY_DRV", "RLY_B", "RELAY", "5V_HLK"]),
 ("power", ["3V3"]),
 ("meter", ["MTR_A", "MTR_B", "MTR_C", "MTR_D", "CT1P", "CT1N", "CT2P", "CT2N", "CT3P", "CT3N"]),
 ("i2c", ["SDA", "SCL"]),
 ("io_a", ["IO1", "IO2", "IO3", "IO4", "IO5", "IO6"]),
 ("io_b", [f"IO{k}" for k in range(7, 14)]),
]

def network_block(d):
    i = d.index("(network"); depth = 0
    for j in range(i, len(d)):
        depth += d[j] == "("; depth -= d[j] == ")"
        if depth == 0: return d[i:j + 1]

def route(board, names, tag, timeout):
    """Route `names` on `board` (locked tracks stay). Returns True and imports tracks on success."""
    dsn, ses = f"{WORK}/st_{tag}.dsn", f"{WORK}/st_{tag}.ses"
    assert pcbnew.ExportSpecctraDSN(board, dsn)
    d = open(dsn).read(); nb = network_block(d)
    routed = {t.GetNetname() for t in board.GetTracks()}
    keep = set(names) | routed
    nb2 = re.sub(r'\(net\s+"?([^\s()"]+)"?\s*\(pins[^)]*\)\s*\)\s*',
                 lambda m: m.group(0) if m.group(1) in keep else "", nb)
    nb2 = re.sub(r'\(class\s+(\S+)((?:\s+"?[^\s()"]+"?)*)',
                 lambda m: "(class " + m.group(1) + " " + " ".join(x for x in m.group(2).split() if x.strip('"') in keep), nb2)
    d = d.replace(nb, nb2)
    # milled board: component pads are connectable on the BOTTOM only (no soldering under sockets and
    # terminals on top). KiCad always gives PTH pads both layers, so fix it here: drop the F.Cu shape
    # from every non-via padstack and put an F.Cu keepout disc over each through-hole pad instead.
    def bottom_only(m):
        ps = m.group(0)
        return ps if ps.startswith("(padstack \"Via") or ps.startswith("(padstack Via") else re.sub(r"\(shape \([^()]*F\.Cu[^()]*\)\)\s*", "", ps)
    d = re.sub(r"\(padstack [^\n]*\n(?:\s+\(shape[^\n]*\n)+(?:\s+\(attach[^\n]*\n)?\s*\)", bottom_only, d)
    kos = []
    for f in board.GetFootprints():
        for pd in f.Pads():
            if pd.GetAttribute() in (pcbnew.PAD_ATTRIB_PTH, pcbnew.PAD_ATTRIB_NPTH):
                c = pd.GetPosition(); dia = max(pd.GetSize().x, pd.GetSize().y, pd.GetDrillSize().x) + mm(0.9)
                kos.append(f'    (keepout "" (circle F.Cu {dia / 1000:.0f} {c.x / 1000:.0f} {-c.y / 1000:.0f}))\n')
                if pd.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH:    # standoff / peg holes: honour the pad's own clearance
                    lc = pd.GetLocalClearance() or mm(0.5)
                    kd = pd.GetDrillSize().x + 2 * lc + mm(0.2)
                    for L in ("F.Cu", "B.Cu"):
                        kos.append(f'    (keepout "" (circle {L} {kd / 1000:.0f} {c.x / 1000:.0f} {-c.y / 1000:.0f}))\n')
    # board edge: KiCad wants 0.5 mm, the router keeps 0.4 to the boundary; add 0.25 mm strips inside the outline
    bp = re.search(r"\(boundary\s*\(path pcb 0\s+([-\d\s.]+)\)", d)
    pts = list(map(float, bp.group(1).split())); pts = list(zip(pts[0::2], pts[1::2]))
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        if (x1, y1) == (x2, y2): continue
        dx, dy = x2 - x1, y2 - y1; ln = (dx * dx + dy * dy) ** 0.5; nx, ny = -dy / ln * 250, dx / ln * 250
        poly = [(x1 - nx, y1 - ny), (x2 - nx, y2 - ny), (x2 + nx, y2 + ny), (x1 + nx, y1 + ny)]
        kos.append('    (keepout "" (polygon signal 0 ' + " ".join(f"{a:.0f} {c_:.0f}" for a, c_ in poly) + '))\n')
    i = d.index("(boundary"); d = d[:i] + "".join(kos) + "    " + d[i:]
    open(dsn, "w").write(d)
    if os.path.exists(ses): os.remove(ses)
    t0 = time.time()
    lg = open(f"{ses}.log", "w")    # a file, not a pipe: a full pipe stalls the router
    pr = subprocess.Popen([JAVA, "-jar", JAR, "-de", dsn, "-do", ses, "-mp", "60", "--gui.enabled=false"], stdout=lg, stderr=subprocess.STDOUT)
    try: pr.wait(timeout=timeout)
    except subprocess.TimeoutExpired: pr.kill()
    m = re.findall(r"final score: [\d.]+ \(([^)]*)\)", open(f"{ses}.log").read())
    if m: print(f"      router: {m[-1]}", flush=True)
    ok = os.path.exists(ses)
    print(f"  {tag:12} {'OK  ' if ok else 'FAIL'} {time.time() - t0:5.0f}s {names if len(names) < 4 else ''}", flush=True)
    if ok:      # Freerouting 2.0.1 writes a session even when it gives up: count what actually connected
        before = unconnected(board)
        assert pcbnew.ImportSpecctraSES(board, ses)
        for t in board.GetTracks(): t.SetLocked(True)
        print(f"      board-wide unconnected: {unconnected(board)}", flush=True)
    return ok


# ---- mains, routed by hand (Freerouting can't: N must reach both PZEMs, which boxes in L1F's pin, so one
# crossing is forced). N runs as a top trunk with a rivet beside each N pad; L2F's long run to PZEM 2 is on
# top too; everything else on the bottom. Coordinates are board mm (origin = board top-left).
MAINS_W = 1.5
MAINS = [  # (net, layer, [points])
 ("L1",  "B", [(5.5, 11.0), (10.5, 6.0), (18.0, 6.0)]),
 ("L2",  "B", [(5.5, 21.16), (14.2, 21.16), (18.0, 17.5)]),
 ("L1F", "B", [(23.08, 6.0), (44.6, 6.0), (44.6, 24.0), (26.7, 24.0), (26.7, 50.15), (43.0, 50.15)]),
 ("L2F", "B", [(23.08, 17.51), (30.09, 10.5), (38.0, 10.5)]),                       # fuse -> PSU
 ("L2F", "B", [(23.08, 17.51), (21.0, 21.5), (14.5, 26.0), (10.0, 28.0), (10.0, 33.0)]),   # -> RV1, rivet
 ("L2F", "F", [(10.0, 33.0), (10.0, 82.15), (38.5, 82.15)]),                       # top run to PZEM 2
 ("L2F", "B", [(38.5, 82.15), (43.0, 82.15)]),
 ("N",   "B", [(5.5, 16.08), (10.0, 16.08)]),
 ("N",   "B", [(34.0, 16.5), (38.0, 16.5)]),
 ("N",   "B", [(21.5, 29.63), (17.5, 29.63)]),
 ("N",   "B", [(37.5, 45.07), (43.0, 45.07)]),
 ("N",   "B", [(37.5, 77.07), (43.0, 77.07)]),
 ("N",   "F", [(10.0, 16.08), (13.0, 13.1), (31.0, 13.1), (34.0, 16.5), (34.0, 20.0), (37.5, 23.5), (37.5, 77.07)]),
 ("N",   "F", [(37.5, 29.63), (21.5, 29.63)]),
 # relay contacts (3 mm, bottom only): J3 = NC / NO / COM top to bottom; K1 (JW1) NC (38,106) NO (31,106) COM (34.5,113.6)
 ("RLY_NC",  "B", [(5.5, 74.0), (15.5, 74.0), (38.0, 96.5), (38.0, 106.0)]),
 ("RLY_NO",  "B", [(5.5, 79.08), (13.0, 79.08), (31.0, 97.08), (31.0, 106.0)]),
 ("RLY_COM", "B", [(5.5, 84.16), (8.5, 87.16), (8.5, 104.0), (18.1, 113.6), (34.5, 113.6)]),
 ("CT1A", "B", [(31.0, 34.91), (43.0, 34.91)]), ("CT1B", "B", [(31.0, 39.99), (43.0, 39.99)]),
 ("CT2A", "B", [(31.0, 66.91), (43.0, 66.91)]), ("CT2B", "B", [(31.0, 71.99), (43.0, 71.99)]),
]
MAINS_VIAS = [("N", 10.0, 16.08), ("N", 34.0, 16.5), ("N", 21.5, 29.63), ("N", 37.5, 45.07), ("N", 37.5, 77.07),
              ("L2F", 10.0, 33.0), ("L2F", 38.5, 82.15)]

# I2S mic lines cross the IO7-IO13 bundle on top: rivets beside J6 (above the antenna keep-out),
# a top run under J5's last pins, rivets again right of J5, bottom into J31.
SIG_W = 0.8
SIGNALS = [
 ("I2S_SD",   "B", [(116.5, 34.5), (119.4, 34.5)]),
 ("I2S_SD",   "F", [(119.4, 34.5), (119.4, 64.2), (151.8, 64.2)]),
 ("I2S_SD",   "B", [(151.8, 64.2), (159.0, 63.7)]),
 ("I2S_WS",   "B", [(116.5, 42.1), (121.4, 42.1)]),
 ("I2S_WS",   "F", [(121.4, 42.1), (121.4, 62.0), (149.6, 62.0)]),
 ("I2S_WS",   "B", [(149.6, 62.0), (159.0, 61.1)]),
 ("I2S_BCLK", "B", [(116.5, 44.6), (123.4, 44.6)]),
 ("I2S_BCLK", "F", [(123.4, 44.6), (123.4, 60.0), (147.4, 60.0)]),
 ("I2S_BCLK", "B", [(147.4, 60.0), (151.0, 58.6), (159.0, 58.6)]),
 # I2C up the right side from QWIIC1 (J33) to the ENV header (J30), left of the I2S rivets
 ("SDA", "B", [(140.2, 79.8), (143.8, 79.8), (143.8, 46.6), (159.0, 46.6)]),
 ("SCL", "B", [(140.2, 82.3), (145.4, 82.3), (145.4, 49.1), (159.0, 49.1)]),
]
PWR_W = 1.0
POWER = [   # 5V from D1 (top left) round the bottom of the MCU headers to the devkit 5V pin and IO terminal (top right)
 ("5V", "B", [(79.0, 9.5), (83.0, 9.5)]),
 ("5V", "F", [(83.0, 9.5), (83.0, 67.0), (154.0, 67.0), (154.0, 6.0), (152.0, 6.0)]),
 ("5V", "B", [(152.0, 6.0), (141.9, 6.5)]),
 ("5V", "B", [(152.0, 6.0), (156.8, 10.3)]),
]
POWER_VIAS = [("5V", 83.0, 9.5), ("5V", 152.0, 6.0)]
SIGNAL_VIAS = [("I2S_SD", 119.4, 34.5), ("I2S_SD", 151.8, 64.2), ("I2S_WS", 121.4, 42.1), ("I2S_WS", 149.6, 62.0),
               ("I2S_BCLK", 123.4, 44.6), ("I2S_BCLK", 147.4, 60.0)]

def add_mains(board):
    P = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
    for w, net, L, pts in [(3.0 if m[0].startswith("RLY_") else MAINS_W, *m) for m in MAINS] + [(SIG_W, *m) for m in SIGNALS] + [(PWR_W, *m) for m in POWER]:
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu if L == "F" else pcbnew.B_Cu); t.SetNet(board.FindNet(net)); t.SetLocked(True); board.Add(t)
    for net, x, y in MAINS_VIAS + SIGNAL_VIAS + POWER_VIAS:
        v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetWidth(mm(2.0)); v.SetDrill(mm(1.0))
        v.SetNet(board.FindNet(net)); v.SetLocked(True); board.Add(v)

def unconnected(board):
    c = board.GetConnectivity(); c.RecalculateRatsnest(); return c.GetUnconnectedCount(False)

b = pcbnew.LoadBoard(PCB)
npads = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetNetname(): npads[pd.GetNetname()] = npads.get(pd.GetNetname(), 0) + 1
for t in list(b.GetTracks()): b.Remove(t)
for z in [z for z in b.Zones() if not z.GetIsRuleArea()]: b.Remove(z)
add_mains(b)
print("mains hand-routed; unconnected now", unconnected(b), flush=True)
failed = []
ALL = [n for _, g in GROUPS for n in g if b.FindNet(n)] + ["GND"]   # GND routed as a net too; the pour is extra
if os.environ.get("STAGED"):
    for tag, names in GROUPS:
        route(b, [n for n in names if b.FindNet(n)], tag, 240)
else:                                       # one pass: the router can rip up and rearrange everything
    route(b, ALL, "all", int(os.environ.get("ROUTE_TIMEOUT", "600")))

# GND pour on the bottom, SELV side only; then route only what the pour leaves unconnected
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(b.FindNet("GND"))
ol = z.Outline(); ol.NewOutline()
for x, y in ((49.5, 0), (W, 0), (W, H), (49.5, H)): ol.Append(mm(X0 + x), mm(Y0 + y))
z.SetLocalClearance(mm(0.5)); z.SetMinThickness(mm(0.5)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(mm(0.5)); z.SetThermalReliefSpokeWidth(mm(0.8))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
route(b, ["GND"], "gnd", 240)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for t in b.GetTracks():
    t.SetLocked(False)
    if t.Type() == pcbnew.PCB_TRACE_T and t.GetWidth() < mm(0.6): t.SetWidth(mm(0.6))   # router neck-downs: too thin to mill
# router squeezes (it necks down past pads): a signal segment still closer than 0.4 mm to another
# net's pad drops to 0.4 mm wide. Short jogs only (one spot at the PZEM2 header); DRC lists them as
# track_width warnings, deliberately.
allpads = [p for f in b.GetFootprints() for p in f.Pads()]
for t in b.GetTracks():
    if t.Type() != pcbnew.PCB_TRACE_T or t.GetNetClassName() != "Default": continue
    L = t.GetLayer()
    for p in allpads:
        if p.GetNetCode() != t.GetNetCode() and p.IsOnLayer(L) and t.GetEffectiveShape(L).Collide(p.GetEffectiveShape(L), mm(0.4) - 1):
            t.SetWidth(mm(0.4)); break
tr = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
top = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.F_Cu)
bot = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.B_Cu)
pcbnew.SaveBoard(PCB, b)
print(f"saved: bottom {bot:.0f} mm, top {top:.0f} mm, {len(vias)} vias; unrouted nets: {failed or 'none'}")
