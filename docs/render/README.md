# 製品写真のレンダリング（Blender / Cycles）

`docs/images/render_*.png` を作るスクリプトです。基板（KiCad）やケース（`case/`）を変えたら、下の手順で撮り直せます。

| ファイル | 内容 |
|---|---|
| `render_hero.png` | 組み立てた状態。LED の光が前面の光窓から透ける |
| `render_exploded.png` | 分解図（本体・基板・蓋） |
| `render_open.png` | 蓋を外して基板が収まっている様子 |
| `render_pcb.png` | 基板のアップ |

## 手順

1. 基板の STEP を書き出す（KiCad 9）

   ```sh
   KICAD9_3DMODEL_DIR=/path/to/kicad/3dmodels ./export_pcb_step.sh
   ```

2. Blender 用のモデルを用意する（`pip install cadquery`）

   ```sh
   KICAD9_3DMODEL_DIR=/path/to/kicad/3dmodels python3 prepare_models.py
   ```

   - 基板 STEP → `build/pcb.glb`。KiCad の STEP では部品の色が落ちるので、部品の 3D モデルは個別に色付きで `build/models/` に変換し、Blender 側で差し替えます
   - ケースは `case/remotebutton_case.py` から本体・蓋を組み立てた位置で `build/case_*.stl` に書き出します（蓋の STL は印刷向きなのでそのままは使わない）

3. レンダリング（Blender 4.2 以降 / 5.0 で確認）

   ```sh
   blender -b -P render_product.py -- --shots hero,exploded,open,pcb --samples 160 --res 1600x1067
   ```

   `pip install bpy`（Python 3.11）の bpy モジュールでも `python3 render_product.py -- ...` で動きます。
   試し撮りは `--samples 16 --res 800x533` が速いです。

## メモ

- 白い PLA は表面下散乱（Subsurface）で、0.6 mm の光窓や 2 mm の壁を LED の光が透けるようにしています。実物の透け具合はフィラメントによって違います
- 側面には 0.2 mm ピッチの積層痕をバンプで付けています
- LED の色は `LED_COLOR`（ファームウェアで「PC 電源 ON」の緑）
- XIAO ESP32-C3 はリポジトリ内の簡易モデル（`remotebutton.3dshapes/XIAO_ESP32C3_simplified.step`）を高さで塗り分けているだけなので、実物とは見た目が違います
