# RemoteButton PCB メモ（v0.1）

`remotebutton.kicad_pcb` は回路図 `remotebutton.kicad_sch` から `scripts/` のスクリプトで生成・配置し、Freerouting で自動配線したものです。
DRC：エラー 0、未配線 0、回路図との不一致 0（`production/drc_report.txt`）。

## 基板仕様

| 項目 | 値 |
|---|---|
| 外形 | 60.0 × 45.0 mm、角 R2.0 |
| 板厚 / 層数 | 1.6 mm / 2層（JLCPCB 標準仕様でそのまま発注可） |
| 最小配線幅 / クリアランス | 0.3 mm（電源・MB側は 0.5 mm）/ 0.2 mm |
| 実装 | 全部品スルーホール（手はんだ） |
| GND | USB側 `GND` と マザーボード側 `GND_MB` を両面ベタで分離。境界に 2 mm の銅箔なし帯（配線・ビア禁止エリア）を設け、両者をまたぐのはフォトリレー U2/U3 とフォトカプラ U4 だけです |

当初の目安は約 50 × 40 mm でしたが、J1〜J6（計 14 ピン）を一辺に並べ、四隅の M3 ネジ頭と干渉させないために 60 × 45 mm にしています。

## ケース設計（Fusion）用の寸法

座標は **基板の左下角を原点、X 右・Y 上**、単位 mm です（STEP / DXF / 位置ファイルも同じ原点で出力）。

- M3 取付穴（φ3.2、銅箔なし）：(3.5, 3.5)、(56.5, 3.5)、(3.5, 41.5)、(56.5, 41.5)
- XIAO ESP32-C3：中心 (49.45, 25.0)。USB-C は右辺（X = 60）側に向き、基板端から約 1.3 mm はみ出します
- USB-C の高さ：ピンソケット（標準 8.5 mm）使用時、基板上面から USB-C 中心まで約 11.3 mm、上端まで約 12.9 mm。ソケットの高さで変わるので、購入品で確認してください
- コネクタ J1〜J6：下辺（Y = 3.5）に一列。ピン 1 の X 座標は J1 9.00 / J2 15.35 / J3 21.70 / J4 28.05 / J5 34.40 / J6 42.00（J6 は 4 ピン）。ピンヘッダの上にケーブルのハウジング（Dupont 等）が乗るので、上方向に余裕を見てください
- 裏面：スルーホール部品のリードが 1.5〜2 mm 出るので、スペーサーは 3 mm 以上を推奨

ファイル（`production/`）：

| ファイル | 用途 |
|---|---|
| `remotebutton.step` | 部品付き 3D（Fusion にそのまま読み込み可） |
| `remotebutton_board_only.step` | 基板のみ（外形・穴） |
| `remotebutton_outline.dxf` | 外形と穴の 2D |
| `remotebutton_gerbers_jlcpcb.zip` | JLCPCB 発注用（ガーバー + ドリル） |
| `remotebutton_assembly_top.pdf` | 部品配置図（はんだ付け時の参照用） |
| `render_3d.png` / `top.svg` / `bottom.svg` | プレビュー |

XIAO の 3D モデルは外形を簡略化した近似モデル（`remotebutton.3dshapes/XIAO_ESP32C3_simplified.step`）です。正確な形状が必要なら Seeed 公式の 3D モデルを Fusion 側で差し替えてください。

## コネクタのピン配置

| 番号 | シルク | ピン1 | ピン2 | つなぎ先 |
|---|---|---|---|---|
| J1 | MB PWR | S：PWRBTN# | G：GND_MB | マザーボードの電源スイッチピン |
| J2 | SW PWR | S | G | ケースの電源スイッチ（J1 と並列） |
| J3 | MB RST | S：RESET# | G：GND_MB | マザーボードのリセットピン |
| J4 | SW RST | S | G | ケースのリセットスイッチ（J3 と並列） |
| J5 | PLED | + | − | マザーボードの PLED+ / PLED− |
| J6 | RGB | R / G / B | K（GND） | RGB LED（コモンカソード） |

ピン 1 は角型パッドです。

## XIAO のフットプリント

Seeed Studio 公式 KiCad ライブラリ（[OPL_Kicad_Library](https://github.com/Seeed-Studio/OPL_Kicad_Library)、CC BY-SA 4.0）の `XIAO-ESP32-C3-DIP` を元に、ピンソケット用として次の変更をしています（`remotebutton.pretty/XIAO-ESP32-C3-DIP_Socket`）。

- 直付け用の castellated SMD パッドを削除
- 穴径 0.889 → 1.0 mm、パッド径 1.7 mm（ピンヘッダの角ピンが入る径）
- KiCad 10 形式から KiCad 9 形式に変換、基板端をはみ出す USB 部分のシルクを F.Fab に移動
- 3D モデル（ピンソケット 2 本 + XIAO 近似モデル）を追加

Mac で作った `XIAO_ESP32C3_THT` は置き換えたため削除しました。

## KiCad で目視確認してほしい点

1. **TLP225A（U2/U3）と PS817（U4）のピン 1 の向き**：シルクの切り欠き・角型パッドがピン 1 です。U2/U3 はピン 1・2（LED 側）が上（XIAO 側）、U4 はピン 1・2（LED 側）が下（マザーボード側）です
2. **2SC1815（Q1/Q2）の向き**：フットプリントはピン 1 = E、2 = C、3 = B（回路図どおり）。購入品のピン配置（平らな面を正面にして左から E-C-B が一般的）と合っているか確認してください
3. **コネクタの向きとケーブルの取り回し**：J1〜J6 は下辺に並べて上向き（垂直ヘッダ）。ケース内でケーブルが下辺側から出せるか、Fusion のケース設計と合わせて確認してください
4. **XIAO の向き**：USB-C が右辺から外に出る向きです。ケースの穴位置と合わせてください
5. **GND 分離帯**：GND と GND_MB の間 2 mm は銅箔がありません。どちらも PC 内部の GND なので絶縁耐圧が必要な用途ではありませんが、分離の意図どおりかを確認してください

## 再生成の手順

KiCad 9（`kicad/kicad:9.0` Docker イメージで確認）と Freerouting 1.9 を使います。

```sh
kicad-cli sch export netlist -o rb.net remotebutton.kicad_sch
python3 scripts/build_pcb.py rb.net remotebutton.kicad_pcb   # 外形・配置・ベタ・禁止帯
FREEROUTING_JAR=freerouting-1.9.0.jar scripts/route.sh        # DSN → Freerouting → SES 取り込み
KICAD9_3DMODEL_DIR=... sh scripts/export.sh                   # DRC と production/ への出力
```

`build_pcb.py` は基板を作り直すため、KiCad 上で手修正した後は再実行しないでください。
