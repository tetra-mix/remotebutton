#!/bin/sh
# 基板の STEP（部品・パターン・シルク・レジスト込み）を build/pcb.step に書き出す。
# KiCad 9 の kicad-cli が必要。KICAD9_3DMODEL_DIR に KiCad の 3D モデルライブラリを指定する。
set -e
HERE=$(cd "$(dirname "$0")" && pwd)
mkdir -p "$HERE/build"
cd "$HERE/../../remotebutton"
kicad-cli pcb export step --subst-models --include-tracks --include-pads --include-zones \
  --include-silkscreen --include-soldermask --drill-origin -f \
  -o "$HERE/build/pcb.step" remotebutton.kicad_pcb
