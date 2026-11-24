#!/usr/bin/env python3
"""Add ground stitching vias so the F.Cu and B.Cu pours of GND and GND_MB are
tied together everywhere (no pour region hanging on a single thermal spoke).

Usage (KiCad 9 python): python3 scripts/stitch.py remotebutton.kicad_pcb
"""
import math
import sys
import pcbnew

PCB = sys.argv[1]
PITCH = 4.0      # mm, grid for candidate via positions
MIN_SEP = 3.5    # mm, minimum distance between stitching vias / to same-net pads
VIA_D, VIA_DRILL = 0.8, 0.4
MARGIN = VIA_D / 2 + 0.25  # via must sit this far inside both pours

b = pcbnew.LoadBoard(PCB)
# remove stitching vias from a previous run (they carry no tracks)
for t in list(b.GetTracks()):
    if t.Type() == pcbnew.PCB_VIA_T and t.GetNetname() in ("GND", "GND_MB"):
        b.Delete(t)
filler = pcbnew.ZONE_FILLER(b)
filler.Fill(b.Zones())

mm = pcbnew.FromMM


def filled(poly, q):
    for i in range(poly.OutlineCount()):
        if poly.Outline(i).PointInside(q) and not any(poly.Hole(i, h).PointInside(q) for h in range(poly.HoleCount(i))):
            return True
    return False


added = {}
for net in ("GND", "GND_MB"):
    zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net]
    fills = {}
    for z in zones:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(layer):
                fills[layer] = z.GetFilledPolysList(layer)
    netcode = zones[0].GetNetCode()
    taken = [p.GetPosition() for p in b.GetPads() if p.GetNetCode() == netcode]
    bbox = b.GetBoardEdgesBoundingBox()
    n = 0
    y = bbox.GetTop() + mm(1.5)
    while y < bbox.GetBottom():
        x = bbox.GetLeft() + mm(1.5)
        while x < bbox.GetRight():
            pt = pcbnew.VECTOR2I(int(x), int(y))
            ok = True
            ring = [pt] + [pt + pcbnew.VECTOR2I(int(mm(MARGIN) * math.cos(a)), int(mm(MARGIN) * math.sin(a)))
                           for a in [k * math.pi / 8 for k in range(16)]]
            for layer, poly in fills.items():
                if not all(filled(poly, q) for q in ring):
                    ok = False
                    break
            if ok and all((pt - q).EuclideanNorm() >= mm(MIN_SEP) for q in taken):
                v = pcbnew.PCB_VIA(b)
                v.SetPosition(pt)
                v.SetWidth(mm(VIA_D))
                v.SetDrill(mm(VIA_DRILL))
                v.SetNetCode(netcode)
                b.Add(v)
                taken.append(pt)
                n += 1
            x += mm(PITCH)
        y += mm(PITCH)
    added[net] = n

filler.Fill(b.Zones())

# second pass: every pour island that still has no stitching via gets one,
# searched on a fine grid, wherever both layers are filled
FINE = 0.4
for net in ("GND", "GND_MB"):
    zones = [z for z in b.Zones() if not z.GetIsRuleArea() and z.GetNetname() == net]
    netcode = zones[0].GetNetCode()
    fills = {}
    for z in zones:
        for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
            if z.IsOnLayer(layer):
                fills[layer] = z.GetFilledPolysList(layer)
    vias = [t.GetPosition() for t in b.GetTracks() if t.Type() == pcbnew.PCB_VIA_T and t.GetNetCode() == netcode]
    for layer, poly in fills.items():
        other = fills[pcbnew.B_Cu if layer == pcbnew.F_Cu else pcbnew.F_Cu]
        for i in range(poly.OutlineCount()):
            isl = pcbnew.SHAPE_POLY_SET(); isl.AddOutline(poly.Outline(i))
            if any(filled(isl, v) for v in vias):
                continue
            bb = poly.Outline(i).BBox()
            placed = False
            y = bb.GetTop()
            while y < bb.GetBottom() and not placed:
                x = bb.GetLeft()
                while x < bb.GetRight():
                    pt = pcbnew.VECTOR2I(int(x), int(y))
                    ring = [pt] + [pt + pcbnew.VECTOR2I(int(mm(MARGIN) * math.cos(a)), int(mm(MARGIN) * math.sin(a)))
                                   for a in [k * math.pi / 8 for k in range(16)]]
                    if all(filled(poly, q) and filled(other, q) for q in ring) and filled(isl, pt):
                        v = pcbnew.PCB_VIA(b)
                        v.SetPosition(pt); v.SetWidth(mm(VIA_D)); v.SetDrill(mm(VIA_DRILL)); v.SetNetCode(netcode)
                        b.Add(v); vias.append(pt); added[net] += 1; placed = True
                        break
                    x += mm(FINE)
                y += mm(FINE)

filler.Fill(b.Zones())
pcbnew.SaveBoard(PCB, b)
print("stitching vias:", added)
