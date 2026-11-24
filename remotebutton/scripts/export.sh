#!/bin/sh
# Export fabrication + mechanical files into production/. Run inside KiCad 9 with
# KICAD9_3DMODEL_DIR pointing at the KiCad 3D model library.
set -e
rm -rf production && mkdir -p production/gerbers
kicad-cli pcb drc --schematic-parity --severity-all --exit-code-violations -o production/drc_report.txt remotebutton.kicad_pcb
kicad-cli pcb export gerbers --layers F.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts --subtract-soldermask --no-x2 --use-drill-file-origin -o production/gerbers/ remotebutton.kicad_pcb
kicad-cli pcb export drill --format excellon --excellon-separate-th --drill-origin plot --generate-map --map-format gerberx2 -o production/gerbers/ remotebutton.kicad_pcb
kicad-cli pcb export step --subst-models --include-tracks --force --drill-origin -o production/remotebutton.step remotebutton.kicad_pcb
kicad-cli pcb export step --board-only --force --drill-origin -o production/remotebutton_board_only.step remotebutton.kicad_pcb
kicad-cli pcb export dxf --layers Edge.Cuts,User.Comments --mode-single --output-units mm --use-drill-origin -o production/remotebutton_outline.dxf remotebutton.kicad_pcb
kicad-cli pcb export pdf --layers F.Cu,F.SilkS,Edge.Cuts,F.Fab --mode-single -o production/remotebutton_assembly_top.pdf remotebutton.kicad_pcb
kicad-cli pcb export pos --format csv --units mm --use-drill-file-origin -o production/remotebutton_positions.csv remotebutton.kicad_pcb
kicad-cli pcb render --side top --perspective --rotate "-45,0,30" -w 1600 -h 1100 -o production/render_3d.png remotebutton.kicad_pcb
kicad-cli pcb export svg --mode-single --layers F.Cu,F.SilkS,Edge.Cuts --fit-page-to-board --exclude-drawing-sheet -o production/top.svg remotebutton.kicad_pcb
kicad-cli pcb export svg --mode-single --layers B.Cu,Edge.Cuts --fit-page-to-board --exclude-drawing-sheet -o production/bottom.svg remotebutton.kicad_pcb
