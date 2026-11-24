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
W, H = 45.0, 35.0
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
# Layout (y down):
#   left strip  : GND_MB domain. J1-J5 in one column, photorelay/photocoupler MB pins
#   right part  : GND domain. XIAO on pin sockets with USB-C at the right edge.
#                 Low parts (horizontal resistors, TO-92 <= 5 mm) sit under the XIAO;
#                 the socketed XIAO (8.5 mm) is unplugged to reach them.
PITCH = 2.54
HCX = 8.75                   # header column x (clear of the M3 screw heads)
HY0 = 4.0                    # J1 pin 1 y
OUTX, INX = 15.3, 22.92      # opto MB-side pin column / USB-side pin column
CX, CY = W - 10.5, 16.5      # XIAO centre
RA, RB = CX - 9.0, CX + 1.38 # under-XIAO resistor columns (pad 1 x)
place = {
    # MB connectors: one column on the left, pin 1 on top (pin 2 below)
    "J1": (HCX, HY0 + 0 * 2 * PITCH, 0),
    "J2": (HCX, HY0 + 1 * 2 * PITCH, 0),
    "J3": (HCX, HY0 + 2 * 2 * PITCH, 0),
    "J4": (HCX, HY0 + 3 * 2 * PITCH, 0),
    "J5": (HCX, HY0 + 4 * 2 * PITCH, 0),
    # XIAO, USB-C toward +X (right board edge)
    "U1": (CX, CY, 0),
    # photorelays: pin 1/2 (LED) on the right = USB side, pin 3/4 (MOSFET) on the left = MB side
    "U2": (INX, 10.0, 180),
    "U3": (INX, 17.0, 180),
    # PS817: pin 1/2 (LED) on the left = MB side, pin 3/4 (transistor) on the right
    "U4": (OUTX, 21.0, 0),
    # PLED series resistor (MB side), standing
    "R7": (12.8, 27.0, 270),
    # drivers above the XIAO
    "Q1": (24.0, 3.6, 0),
    "Q2": (30.5, 3.6, 0),
    # under the XIAO (between the socket rows)
    "R3": (RA, 12.0, 0),
    "R6": (RA, 15.0, 0),
    "R2": (RA, 18.0, 0),
    "R5": (RA, 21.0, 0),
    "R1": (RB + 7.62, 12.0, 180),
    "R4": (RB + 7.62, 15.0, 180),
    "R9": (RB, 18.0, 0),
    "R10": (RB, 21.0, 0),
    # below the XIAO
    "R8": (21.3, 27.0, 0),
    "R11": (21.3, 30.4, 0),
    # on-board RGB LED (lights through the white 3D-printed case)
    "D1": (27.5, 29.6, 0),
}
HOLES = [(HOLE_INSET, HOLE_INSET), (W - HOLE_INSET, HOLE_INSET),
         (HOLE_INSET, H - HOLE_INSET), (W - HOLE_INSET, H - HOLE_INSET)]

# Isolation boundary between GND (USB/XIAO side) and GND_MB (motherboard side):
# MB domain = x < XB (full height)
XB = (OUTX + INX) / 2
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

    if ref == "D1":
        # the cathode pad sits between two other pads, so thermal spokes cannot reach
        # the pour on both layers: connect it solid
        for pad in fp.Pads():
            if pad.GetNumber() == "3":
                pad.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        fp.Reference().SetPosition(fp.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(10.0), 0))
        fp.Reference().SetTextAngleDegrees(0)
    if ref[0] == "Q":
        dx = -2.6 if ref == "Q1" else 5.4
        fp.Reference().SetPosition(fp.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(dx), 0))
    if ref in ("U2", "U3", "U4"):
        fp.Reference().SetPosition(fp.GetBoundingBox(False).GetCenter())
        fp.Reference().SetTextAngleDegrees(0)
    if ref in ("R7", "R8", "R11"):  # standing resistors: reference beside the body
        d = (2.6, 1.3) if ref == "R7" else (-2.9, 0)
        fp.Reference().SetPosition(fp.GetPosition() + pcbnew.VECTOR2I(pcbnew.FromMM(d[0]), pcbnew.FromMM(d[1])))
        fp.Reference().SetTextAngleDegrees(0)
    elif ref[0] == "R":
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
gnd_pts = [(XB + g, 0), (W, 0), (W, H), (XB + g, H)]
mb_pts = [(0, 0), (XB - g, 0), (XB - g, H), (0, H)]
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
add_outline(k, [(XB - g, 0), (XB + g, 0), (XB + g, H), (XB - g, H)])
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


# right of the column: group name (POWER / RESET / PLED) and MB / SW per header
groups = {"POWER": ("J1", "J2"), "RESET": ("J3", "J4"), "PLED": ("J5", "J5")}
for name, (ja, jb) in groups.items():
    ya, yb = place[ja][1], place[jb][1] + PITCH
    text(name, HCX + 2.2, (ya + yb) / 2, 0.8, rot=90)
for ref, lab in {"J1": "MB", "J2": "SW", "J3": "MB", "J4": "SW"}.items():
    x, y, _ = place[ref]
    text(lab, x + 3.5, y + PITCH / 2, 0.8, rot=90)
# left of the column: pin function
for ref in ("J1", "J2", "J3", "J4", "J5"):
    x, y, _ = place[ref]
    a, b = ("+", "-") if ref == "J5" else ("S", "G")
    text(a, x - 2.0, y, 0.8)
    text(b, x - 2.0, y + PITCH, 0.8)
# D1 lead functions (OptoSupply OSTA5131A datasheet: 1 G, 2 B, 3 K, 4 R)
dx, dy, _ = place["D1"]
for k, lab in enumerate("GBKR"):
    text(lab, dx + k * 2.54, dy + 3.7, 0.8)
text("remotebutton v0.5", W / 2 + 3, 1.3, 0.9, pcbnew.B_SilkS)

pcbnew.SaveBoard(OUT, board)

# report pad coordinates for sanity
for fp in board.GetFootprints():
    if fp.GetReference() in ("U2", "U4", "J1", "D1", "Q1", "R7", "R3"):
        print(fp.GetReference(), [(p.GetNumber(), round(pcbnew.ToMM(p.GetPosition().x) - OX, 2),
                                   round(pcbnew.ToMM(p.GetPosition().y) - OY, 2)) for p in fp.Pads()])
print("saved", OUT, len(comps), "parts")
