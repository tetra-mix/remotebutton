#!/usr/bin/env python3
"""Generate remotebutton.kicad_pcb from the schematic netlist (KiCad 9 pcbnew API).

Usage (inside KiCad 9, e.g. docker kicad/kicad:9.0):
    kicad-cli sch export netlist -o rb.net remotebutton.kicad_sch
    python3 scripts/build_pcb.py rb.net remotebutton.kicad_pcb

Placement, outline, mounting holes, net classes, keepout and ground pours are
created here. Routing is done afterwards (Freerouting via Specctra DSN/SES).
"""
import re
import sys
import pcbnew

NET_FILE, OUT = sys.argv[1], sys.argv[2]
KICAD_FP = "/usr/share/kicad/footprints"
PROJ_FP = {"remotebutton": "remotebutton.pretty"}

# ---- board geometry (mm). Origin = top-left corner of the board, y down ----
W, H = 60.0, 45.0
HOLE_INSET = 3.5
OX, OY = 100.0, 100.0  # place the board away from the sheet origin


def P(x, y):
    return pcbnew.VECTOR2I(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


# ---- parse netlist ----
s = open(NET_FILE, encoding="utf-8").read()
comps = {}
for m in re.finditer(r'\(comp \(ref "([^"]+)"\)\s*\(value "([^"]*)"\)\s*\(footprint "([^"]*)"\)(.*?)\(tstamps "([^"]+)"\)\)', s, re.S):
    ref, val, fp, _, uuid = m.groups()
    comps[ref] = dict(value=val, fp=fp, uuid=uuid)
pad_net = {}
nets = []
for m in re.finditer(r'\(net \(code "\d+"\) \(name "([^"]+)"\)(.*?)(?=\(net \(code|\Z)', s, re.S):
    name = m.group(1)
    nets.append(name)
    for ref, pin in re.findall(r'\(ref "([^"]+)"\) \(pin "([^"]+)"\)', m.group(2)):
        pad_net[(ref, pin)] = name

# ---- placement: ref -> (x, y, rotation_deg) ----
HY = H - HOLE_INSET          # header row y
HX0 = 9.0                    # first header pin x
PITCH = 2.54
HSTEP = 2 * PITCH + 1.27   # 2-pin housings with a 1.27 mm gap
J6X = HX0 + 4 * HSTEP + PITCH + 5.06  # isolation gap before J6
place = {
    # connectors along the bottom edge, pin 1 on the left
    "J1": (HX0 + 0 * HSTEP, HY, 90),
    "J2": (HX0 + 1 * HSTEP, HY, 90),
    "J3": (HX0 + 2 * HSTEP, HY, 90),
    "J4": (HX0 + 3 * HSTEP, HY, 90),
    "J5": (HX0 + 4 * HSTEP, HY, 90),
    "J6": (J6X, HY, 90),
    # XIAO on the right edge, USB-C toward +X (board edge)
    "U1": (W - 10.55, 20.0, 0),
    # photorelays: LED pins (1,2) on top / GND side, MOSFET pins (3,4) toward the MB side
    "U2": (11.0, 22.0, 270),
    "U3": (22.0, 22.0, 270),
    # PS817: LED pins (1,2) at the bottom / MB side, transistor (3,4) on top
    "U4": (31.0, 29.62, 90),
    # power channel driver
    "R3": (8.0, 6.5, 0),
    "R1": (8.0, 10.0, 0),
    "R2": (8.0, 13.5, 0),
    "Q1": (9.5, 18.0, 0),
    # reset channel driver
    "R6": (19.5, 6.5, 0),
    "R4": (19.5, 10.0, 0),
    "R5": (19.5, 13.5, 0),
    "Q2": (21.0, 18.0, 0),
    # PLED sense pull-up
    "R8": (30.0, 13.5, 0),
    # PLED series resistor (MB side)
    "R7": (19.0, 34.5, 0),
    # RGB resistors, below the XIAO
    "R9": (41.5, 31.0, 0),
    "R10": (41.5, 34.0, 0),
    "R11": (41.5, 37.0, 0),
}
HOLES = [(HOLE_INSET, HOLE_INSET), (W - HOLE_INSET, HOLE_INSET),
         (HOLE_INSET, H - HOLE_INSET), (W - HOLE_INSET, H - HOLE_INSET)]

# Isolation boundary between GND (USB/XIAO side) and GND_MB (motherboard side).
# MB domain = rectangle x[0, XB] y[YB, H]
XB = (HX0 + 4 * HSTEP + PITCH + J6X) / 2  # between J5 pin 2 and J6 pin 1
YB = 25.81
GAP = 2.0              # copper-free gap between the two domains

board = pcbnew.BOARD()
board.SetCopperLayerCount(2)
ds = board.GetDesignSettings()
ds.SetBoardThickness(pcbnew.FromMM(1.6))
# drill/place origin at the bottom-left board corner (useful for CAD / Fusion)
ds.SetAuxOrigin(P(0, H))
ds.SetGridOrigin(P(0, H))

# ---- nets ----
netinfo = {}
for n in nets:
    ni = pcbnew.NETINFO_ITEM(board, n)
    board.Add(ni)
    netinfo[n] = ni

# ---- net classes ----
ns = ds.m_NetSettings
dflt = ns.GetDefaultNetclass()
dflt.SetClearance(pcbnew.FromMM(0.2))
dflt.SetTrackWidth(pcbnew.FromMM(0.3))
dflt.SetViaDiameter(pcbnew.FromMM(0.8))
dflt.SetViaDrill(pcbnew.FromMM(0.4))
pwr = pcbnew.NETCLASS("Power")
pwr.SetClearance(pcbnew.FromMM(0.2))
pwr.SetTrackWidth(pcbnew.FromMM(0.5))
pwr.SetViaDiameter(pcbnew.FromMM(0.8))
pwr.SetViaDrill(pcbnew.FromMM(0.4))
ns.SetNetclass("Power", pwr)
POWER_NETS = ["+5V", "+3V3", "GND", "GND_MB", "/MB_PWRBTN_N", "/MB_RESET_N",
              "/MB_PLED_P", "/MB_PLED_N", "Net-(R7-Pad2)", "Net-(U2-A)", "Net-(U3-A)"]
for n in POWER_NETS:
    if n in netinfo:
        ns.SetNetclassPatternAssignment(n, "Power")


def load_fp(libid):
    lib, name = libid.split(":")
    path = PROJ_FP.get(lib, f"{KICAD_FP}/{lib}.pretty")
    fp = pcbnew.FootprintLoad(path, name)
    if fp is None:
        raise RuntimeError(f"footprint not found: {libid}")
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    return fp


for ref, c in comps.items():
    fp = load_fp(c["fp"])
    fp.SetReference(ref)
    fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
    fp.SetSheetname("/")
    fp.SetSheetfile("remotebutton.kicad_sch")
    x, y, rot = place[ref]
    fp.SetPosition(P(x, y))
    fp.SetOrientationDegrees(rot)
    for pad in fp.Pads():
        n = pad_net.get((ref, pad.GetNumber()))
        if n:
            pad.SetNet(netinfo[n])
    if ref[0] == "J":
        fp.Reference().SetVisible(False)
    if ref[0] == "Q":
        fp.Reference().SetPosition(fp.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(-3.6), 0))
    if ref[0] == "R":
        fp.Reference().SetPosition(fp.GetBoundingBox(False).GetCenter())
        fp.Reference().SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(0.8), pcbnew.FromMM(0.8)))
        fp.Reference().SetTextThickness(pcbnew.FromMM(0.12))
        fp.Reference().SetTextAngleDegrees(0)
    board.Add(fp)

for i, (x, y) in enumerate(HOLES):
    fp = load_fp("MountingHole:MountingHole_3.2mm_M3")
    fp.SetReference(f"H{i + 1}")
    fp.SetBoardOnly(True)
    fp.Reference().SetVisible(False)
    fp.SetPosition(P(x, y))
    board.Add(fp)


# ---- outline with 2 mm corner radius ----
def seg(a, b, layer=pcbnew.Edge_Cuts, w=0.1):
    sh = pcbnew.PCB_SHAPE(board)
    sh.SetShape(pcbnew.SHAPE_T_SEGMENT)
    sh.SetStart(P(*a)); sh.SetEnd(P(*b))
    sh.SetLayer(layer); sh.SetWidth(pcbnew.FromMM(w))
    board.Add(sh)


def arc(c, start, angle):
    sh = pcbnew.PCB_SHAPE(board)
    sh.SetShape(pcbnew.SHAPE_T_ARC)
    sh.SetCenter(P(*c)); sh.SetStart(P(*start))
    sh.SetArcAngleAndEnd(pcbnew.EDA_ANGLE(angle, pcbnew.DEGREES_T))
    sh.SetLayer(pcbnew.Edge_Cuts); sh.SetWidth(pcbnew.FromMM(0.1))
    board.Add(sh)


r = 2.0
seg((r, 0), (W - r, 0)); seg((W, r), (W, H - r)); seg((W - r, H), (r, H)); seg((0, H - r), (0, r))
arc((W - r, r), (W - r, 0), 90)
arc((W - r, H - r), (W, H - r), 90)
arc((r, H - r), (r, H), 90)
arc((r, r), (0, r), 90)


def poly(pts):
    sps = pcbnew.SHAPE_POLY_SET()
    sps.NewOutline()
    for x, y in pts:
        sps.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))
    return sps


def add_outline(z, pts):
    o = z.Outline()
    o.NewOutline()
    for x, y in pts:
        o.Append(pcbnew.FromMM(OX + x), pcbnew.FromMM(OY + y))


def zone(netname, pts, layer, prio=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(netinfo[netname])
    add_outline(z, pts)
    z.SetLocalClearance(pcbnew.FromMM(0.3))
    z.SetMinThickness(pcbnew.FromMM(0.25))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(pcbnew.FromMM(0.4))
    z.SetThermalReliefSpokeWidth(pcbnew.FromMM(0.5))
    z.SetAssignedPriority(prio)
    board.Add(z)
    return z


g = GAP / 2
gnd_pts = [(0, 0), (W, 0), (W, H), (XB + g, H), (XB + g, YB - g), (0, YB - g)]
mb_pts = [(0, YB + g), (XB - g, YB + g), (XB - g, H), (0, H)]
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    zone("GND", gnd_pts, layer)
    zone("GND_MB", mb_pts, layer)

# keepout strip on the isolation boundary: no tracks or vias may cross it
k = pcbnew.ZONE(board)
k.SetIsRuleArea(True)
k.SetDoNotAllowTracks(True)
k.SetDoNotAllowVias(True)
k.SetDoNotAllowCopperPour(True)
k.SetDoNotAllowPads(False)
k.SetDoNotAllowFootprints(False)
k.SetLayerSet(pcbnew.LSET.AllCuMask())
k.SetZoneName("ISOLATION_GAP")
kp = [(0, YB - g), (XB + g, YB - g), (XB + g, H), (XB - g, H), (XB - g, YB + g), (0, YB + g)]
add_outline(k, kp)
board.Add(k)


# ---- silkscreen labels ----
def text(t, x, y, size=0.8, layer=pcbnew.F_SilkS, rot=0, just=None):
    tx = pcbnew.PCB_TEXT(board)
    tx.SetText(t)
    tx.SetPosition(P(x, y))
    tx.SetLayer(layer)
    tx.SetTextSize(pcbnew.VECTOR2I(pcbnew.FromMM(size), pcbnew.FromMM(size)))
    tx.SetTextThickness(pcbnew.FromMM(size * 0.15))
    tx.SetTextAngleDegrees(rot)
    if layer == pcbnew.B_SilkS:
        tx.SetMirrored(True)
    board.Add(tx)


labels = {"J1": "MB PWR", "J2": "SW PWR", "J3": "MB RST", "J4": "SW RST", "J5": "PLED"}
for ref, lab in labels.items():
    x, y, _ = place[ref]
    text(lab, x + PITCH / 2, y - 2.3, 0.8)
    text("+  -" if ref == "J5" else "S  G", x + PITCH / 2, HY + 2.0, 0.8)
text("R  G  B  K", place["J6"][0] + 1.5 * PITCH, HY + 2.0, 0.8)
text("RGB", place["J6"][0] + 1.5 * PITCH + 6.0, HY + 2.0, 0.8)
text("GND_MB", 3.2, YB + 2.5, 0.8)
text("ISOLATED", 3.2, YB + 3.5, 0.5) if False else None
text("remotebutton v0.1", 30.0, 2.2, 0.9, pcbnew.B_SilkS)

pcbnew.SaveBoard(OUT, board)

# report pad coordinates for sanity
for fp in board.GetFootprints():
    if fp.GetReference() in ("U2", "U4", "J1", "J6", "Q1"):
        print(fp.GetReference(), [(p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x) - OX, 2),
                                   round(pcbnew.ToMM(p.GetPosition().y) - OY, 2)) for p in fp.Pads()])
print("saved", OUT, len(comps), "parts")
