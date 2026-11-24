import pcbnew, sys
b = pcbnew.LoadBoard(sys.argv[1])
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
OX=OY=100
for z in b.Zones():
    if z.GetIsRuleArea(): continue
    for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
        if not z.IsOnLayer(layer): continue
        fp = z.GetFilledPolysList(layer)
        for i in range(fp.OutlineCount()):
            bb = fp.Outline(i).BBox()
            # count same-net pads whose pad shape touches this island
            hit=0
            for p in b.GetPads():
                if p.GetNetCode()!=z.GetNetCode() or not p.IsOnLayer(layer): continue
                d=fp.Outline(i).SquaredDistance(p.GetPosition())
                if d**0.5/1e6 < 1.8: hit+=1
            vias=sum(1 for t in b.GetTracks() if t.Type()==pcbnew.PCB_VIA_T and t.GetNetCode()==z.GetNetCode() and fp.Outline(i).SquaredDistance(t.GetPosition())**0.5/1e6 < 0.9)
            print('vias', vias, end=' ')
            print(z.GetNetname(), 'F' if layer==pcbnew.F_Cu else 'B', 'island', i, 'area', round(abs(fp.Outline(i).Area())/1e12,1),
                  'bbox', round(bb.GetLeft()/1e6-OX,1), round(bb.GetTop()/1e6-OY,1), round(bb.GetRight()/1e6-OX,1), round(bb.GetBottom()/1e6-OY,1), 'pads near', hit)
