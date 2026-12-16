"""Routing for monitor-v2.1. Run after build_v21.py, PCB editor closed.
Default: lay the finished routing in routes.json (an autoroute cleaned up by hand for the fewest rivets),
then pour GND. With --auto: ignore routes.json, hand-route the mains and 5V below and give the rest to
Freerouting; use it after moving parts or pins, and expect more rivets.
Usage: <kicad python3> route_staged.py <project_dir> [--auto]"""
import sys, os, re, json, subprocess, time, pcbnew
AUTO = "--auto" in sys.argv
PRJ = sys.argv[1]
PCB = f"{PRJ}/monitor-v2.1.kicad_pcb"
WORK = os.environ.get("ROUTE_TMP", "/tmp")
JAR = os.environ.get("FR_JAR", os.path.expanduser("~/.kicad-mcp/fr26/freerouting-2.6.0.jar"))   # 2.2.4 hangs on this board
JAVA = os.environ.get("FR_JAVA", "/opt/homebrew/opt/openjdk/bin/java")   # 2.2.x needs Java 25+; Homebrew keg, not linked
mm = pcbnew.FromMM
X0, Y0, W, H = 100.0, 50.0, 162.0, 118.0
GROUPS = [   # most constrained first: mains and wide relay copper, then power, then signals
 ("relay", ["RLY_DRV", "RLY_B", "RELAY", "5V_HLK"]),
 ("power", ["5V", "3V3"]),
 ("mic", ["I2S_BCLK", "I2S_WS", "I2S_SD"]),
 ("meter", ["MTR_A", "MTR_B", "MTR_C", "MTR_D"]),
 ("i2c", ["SDA", "SCL"]),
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
    pr = subprocess.Popen([JAVA, "-jar", JAR, "-de", dsn, "-do", ses, "-mp", "60", "--gui.enabled=false"] + os.environ.get("FR_ARGS", "").split(), stdout=lg, stderr=subprocess.STDOUT)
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


# ---- mains, routed by hand, all on the bottom except one N hop over L1F (two rivets, or one insulated
# mains-rated wire link). Coordinates are board mm (origin = board top-left).
MAINS_W = 1.5
POUR_X = 52.5    # GND pour starts here: >= 8 mm from the PZEM mains pads (x 44.4) and the L1F trace, as V1
MAINS = [  # (net, layer, [points])
 ("L1",  "B", [(5.5, 11.0), (10.5, 6.0), (18.0, 6.0)]),
 ("L1F", "B", [(23.08, 6.0), (23.2, 6.12), (23.2, 47.0), (26.35, 50.15), (43.0, 50.15)]),     # -> PZEM 1
 ("L1F", "B", [(23.08, 6.0), (26.5, 6.0), (30.0, 9.5), (37.0, 9.5), (38.0, 10.5)]),              # -> RV1, PSU
 ("L2",  "B", [(5.5, 21.16), (5.5, 29.0), (5.3, 30.0)]),
 ("L2F", "B", [(10.38, 30.0), (16.2, 35.62), (16.2, 68.35), (30.0, 82.15), (43.0, 82.15)]),  # -> PZEM 2
 ("N",   "B", [(5.5, 16.08), (16.0, 16.08), (19.2, 19.28), (19.2, 26.0), (19.7, 26.5), (19.7, 66.9), (29.87, 77.07), (43.0, 77.07)]),
 ("N",   "F", [(19.2, 26.0), (27.2, 26.0)]),                                              # the one crossing (over L1F)
 ("N",   "B", [(38.0, 16.5), (28.37, 17.0), (27.2, 18.2), (27.2, 26.0), (26.7, 26.5), (26.7, 42.2), (29.57, 45.07), (43.0, 45.07)]),
 # relay contacts (3 mm, bottom only): J3 = NC / NO / COM top to bottom; K1 (JW1) NC (38,106) NO (31,106) COM (34.5,113.6)
 ("RLY_NC",  "B", [(5.5, 74.0), (15.5, 74.0), (38.0, 96.5), (38.0, 106.0)]),
 ("RLY_NO",  "B", [(5.5, 79.08), (13.0, 79.08), (31.0, 97.08), (31.0, 106.0)]),
 ("RLY_COM", "B", [(5.5, 84.16), (8.5, 87.16), (8.5, 104.0), (18.1, 113.6), (34.5, 113.6)]),
 ("CT1A", "B", [(31.0, 34.91), (43.0, 34.91)]), ("CT1B", "B", [(31.0, 39.99), (43.0, 39.99)]),
 ("CT2A", "B", [(31.0, 66.91), (43.0, 66.91)]), ("CT2B", "B", [(31.0, 71.99), (43.0, 71.99)]),
]
MAINS_VIAS = [("N", 19.2, 26.0), ("N", 27.2, 26.0)]

PWR_W = 1.0
POWER = [   # 5V from D1 along the top edge, above H2 and the headers, to the devkit 5V pin
 ("5V", "B", [(79.0, 9.5), (79.0, 5.5), (83.4, 1.1), (137.5, 1.1), (139.2, 2.8), (139.2, 5.2), (140.54, 6.54), (141.9, 6.54)]),
]

def add_mains(board):
    P = lambda x, y: pcbnew.VECTOR2I(mm(X0 + x), mm(Y0 + y))
    for w, net, L, pts in [(3.0 if m[0].startswith("RLY_") else MAINS_W, *m) for m in MAINS] + [(PWR_W, *m) for m in POWER]:
        for a, c in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(board); t.SetStart(P(*a)); t.SetEnd(P(*c)); t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu if L == "F" else pcbnew.B_Cu); t.SetNet(board.FindNet(net)); t.SetLocked(True); board.Add(t)
    for net, x, y in MAINS_VIAS:
        v = pcbnew.PCB_VIA(board); v.SetPosition(P(x, y)); v.SetWidth(mm(2.0)); v.SetDrill(mm(1.0))
        v.SetNet(board.FindNet(net)); v.SetLocked(True); board.Add(v)

def add_finished(board):
    """routes.json: [net, "B"/"F"/"V"ia, width, [x1, y1], [x2, y2]] in board mm."""
    P = lambda p: pcbnew.VECTOR2I(mm(X0 + p[0]), mm(Y0 + p[1]))
    for net, L, w, p1, p2 in json.load(open(f"{PRJ}/routes.json")):
        if L == "V":
            t = pcbnew.PCB_VIA(board); t.SetPosition(P(p1)); t.SetWidth(mm(2.0)); t.SetDrill(mm(1.0))
        else:
            t = pcbnew.PCB_TRACK(board); t.SetStart(P(p1)); t.SetEnd(P(p2)); t.SetWidth(mm(w))
            t.SetLayer(pcbnew.F_Cu if L == "F" else pcbnew.B_Cu)
        t.SetNet(board.FindNet(net)); t.SetLocked(True); board.Add(t)

def unconnected(board):
    c = board.GetConnectivity(); c.RecalculateRatsnest(); return c.GetUnconnectedCount(False)

b = pcbnew.LoadBoard(PCB)
npads = {}
for f in b.GetFootprints():
    for pd in f.Pads():
        if pd.GetNetname(): npads[pd.GetNetname()] = npads.get(pd.GetNetname(), 0) + 1
for t in list(b.GetTracks()): b.Remove(t)
for z in [z for z in b.Zones() if not z.GetIsRuleArea()]: b.Remove(z)
if not AUTO:
    add_finished(b); print("finished routing laid from routes.json", flush=True)
else:
    add_mains(b); print("mains hand-routed; unconnected now", unconnected(b), flush=True)
    if os.environ.get("STAGED"):
        for tag, names in GROUPS: route(b, [n for n in names if b.FindNet(n)], tag, 240)
    else:                                       # one pass: the router can rip up and rearrange everything
        route(b, [n for _, g in GROUPS for n in g if b.FindNet(n)] + ["GND"], "all", int(os.environ.get("ROUTE_TIMEOUT", "600")))

# GND pour on the bottom, SELV side only; then route only what the pour leaves unconnected
z = pcbnew.ZONE(b); z.SetLayer(pcbnew.B_Cu); z.SetNet(b.FindNet("GND"))
ol = z.Outline(); ol.NewOutline()
# notch at the right edge: the milling fixture's dowel pin stands 2.75 mm outside it 61 mm from the top, and the bit's shank must clear it
for x, y in ((POUR_X, 0), (W, 0), (W, 55), (160.4, 55), (160.4, 67), (W, 67), (W, H), (POUR_X, H)): ol.Append(mm(X0 + x), mm(Y0 + y))
z.SetLocalClearance(mm(0.5)); z.SetMinThickness(mm(0.5)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
z.SetThermalReliefGap(mm(0.5)); z.SetThermalReliefSpokeWidth(mm(0.8))
z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS); b.Add(z)
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
for k in range(4 if AUTO else 0):
    route(b, ["GND"], f"gnd{k}", 240)
    pcbnew.ZONE_FILLER(b).Fill(b.Zones())
    if not unconnected(b): break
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
# router leftovers: drop track stubs with a free end (nothing of the same net there), repeat until none
def free_end(t, pt):
    L = t.GetLayer()
    for o in b.GetTracks():
        if o is t or o.GetNetCode() != t.GetNetCode(): continue
        if o.Type() == pcbnew.PCB_VIA_T and o.HitTest(pt, 0): return False
        if o.Type() == pcbnew.PCB_TRACE_T and o.GetLayer() == L and o.HitTest(pt, 0): return False
    for p in allpads:
        if p.GetNetCode() == t.GetNetCode() and p.IsOnLayer(L) and p.HitTest(pt, 0): return False
    for zn in b.Zones():
        if not zn.GetIsRuleArea() and zn.GetNetCode() == t.GetNetCode() and zn.HitTestFilledArea(L, pt): return False
    return True
while True:
    stubs = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T and (free_end(t, t.GetStart()) or free_end(t, t.GetEnd()))]
    if not stubs: break
    for t in stubs: print(f"  removed dangling {t.GetNetname()} stub, {pcbnew.ToMM(t.GetLength()):.1f} mm"); b.Remove(t)
tr = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_TRACE_T]
vias = [t for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T]
top = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.F_Cu)
bot = sum(pcbnew.ToMM(t.GetLength()) for t in tr if t.GetLayer() == pcbnew.B_Cu)
for v in vias:      # rivets get soldered on both sides: open the mask over them
    v.SetFrontTentingMode(pcbnew.TENTING_MODE_NOT_TENTED); v.SetBackTentingMode(pcbnew.TENTING_MODE_NOT_TENTED)
pcbnew.SaveBoard(PCB, b)
print(f"saved: bottom {bot:.0f} mm, top {top:.0f} mm, {len(vias)} vias; unconnected: {unconnected(b)}")
