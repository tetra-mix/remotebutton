#!/bin/sh
# Route remotebutton.kicad_pcb with Freerouting 1.9 (Specctra DSN -> SES), then refill zones.
#   KICAD_PY        command that runs Python with KiCad 9's pcbnew module (default: python3)
#   FREEROUTING_JAR path to freerouting-1.9.0.jar
# Freerouting 1.9 needs a display; on a headless machine it is run under xvfb-run.
set -e
KICAD_PY=${KICAD_PY:-python3}
: "${FREEROUTING_JAR:?set FREEROUTING_JAR}"
mkdir -p out
$KICAD_PY -c 'import pcbnew; b=pcbnew.LoadBoard("remotebutton.kicad_pcb"); pcbnew.ExportSpecctraDSN(b, "out/remotebutton.dsn")'
rm -f out/remotebutton.ses
XV=""; [ -z "$DISPLAY" ] && command -v xvfb-run >/dev/null && XV="xvfb-run -a"
timeout 900 $XV java -jar "$FREEROUTING_JAR" -de out/remotebutton.dsn -do out/remotebutton.ses -mp 100 > out/freerouting.log 2>&1
$KICAD_PY -c '
import pcbnew
b = pcbnew.LoadBoard("remotebutton.kicad_pcb")
assert pcbnew.ImportSpecctraSES(b, "out/remotebutton.ses")
pcbnew.ZONE_FILLER(b).Fill(b.Zones())
pcbnew.SaveBoard("remotebutton.kicad_pcb", b)
print("tracks", len(b.GetTracks()))'
# tie the top and bottom ground pours together with stitching vias
$KICAD_PY scripts/stitch.py remotebutton.kicad_pcb
