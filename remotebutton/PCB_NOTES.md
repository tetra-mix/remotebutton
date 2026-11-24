# RemoteButton PCB メモ（v0.2）

`remotebutton.kicad_pcb` は回路図 `remotebutton.kicad_sch` から `scripts/` のスクリプトで生成・配置し、Freerouting で自動配線したものです。
DRC：エラー 0、未配線 0、回路図との不一致 0（`production/drc_report.txt`）。

## 基板仕様

| 項目 | 値 |
|---|---|
| 外形 | **45.0 × 32.0 mm**、角 R2.0（v0.1 の 60 × 45 mm から面積で約 47% 縮小） |
| 板厚 / 層数 | 1.6 mm / 2層（JLCPCB 標準仕様でそのまま発注可） |
| 最小配線幅 / クリアランス | 0.3 mm（電源・MB側は 0.5 mm）/ 0.2 mm |
| 実装 | 全部品スルーホール（手はんだ） |
| GND | 左側が マザーボード側 `GND_MB`、右側が USB側 `GND`。両面ベタで分け、境界に幅 2 mm の銅箔なし帯（配線・ビア禁止）を設けています。両者をまたぐのはフォトリレー U2/U3 とフォトカプラ U4 だけです。表裏のベタはスティッチングビア（GND 5 個、GND_MB 19 個）でつなぎ、配線で区切られたベタの島にもそれぞれビアを入れています（`scripts/stitch.py`、確認は `scripts/check_islands.py`） |

## 小型化のための配置

- **コネクタを2か所に分割**：マザーボード / ケーススイッチ用の J1〜J5 は左側に縦一列、RGB LED 用の J6 は下辺（XIAO の下）
- **XIAO の下に背の低い部品を配置**：XIAO はピンソケット（8.5 mm）で浮いているので、その下（ソケット列の間）に横置き抵抗 8 本（R1〜R6、R9、R10）を並べています。XIAO を抜けば手が届きます
- **R7、R8、R11 は縦置き（立て実装）に変更**：回路図のフットプリントを `R_Axial_DIN0207_L6.3mm_D2.5mm_P2.54mm_Vertical` に変更しました。高さは約 10 mm で、XIAO（約 12.9 mm）より低いです

### はんだ付けの順番

XIAO の下の抵抗は、**ピンソケットより先に**はんだ付けしてください（ソケットを付けた後だとこての先が届きにくくなります）。おすすめ順：XIAO 下の抵抗 → U2〜U4、Q1/Q2 → 縦置き抵抗 → ピンヘッダ → ピンソケット。

## ケース設計（Fusion）用の寸法

座標は **基板の左下角を原点、X 右・Y 上**、単位 mm です（STEP / DXF / 位置ファイルも同じ原点で出力）。

- M3 取付穴（φ3.2、銅箔なし）：(3.5, 3.5)、(41.5, 3.5)、(3.5, 28.5)、(41.5, 28.5)
- XIAO ESP32-C3：中心 (34.5, 15.5)。USB-C は右辺（X = 45）側に向き、基板端から約 1.3 mm はみ出します
- USB-C の高さ：ピンソケット（標準 8.5 mm）使用時、基板上面から USB-C 中心まで約 11.3 mm、上端まで約 12.9 mm。ソケットの高さで変わるので、購入品で確認してください
- J1〜J5：X = 8.75 の縦一列。ピン 1 の Y 座標は J1 28.00 / J2 22.92 / J3 17.84 / J4 12.76 / J5 7.68（ピン 2 はそれぞれ 2.54 mm 下）
- J6：Y = 2.7 の横一列、ピン 1 が X = 27.0（ピン 4 が X = 34.62）
- コネクタはすべて上向き（垂直ピンヘッダ）。上にケーブルのハウジング（Dupont 等）が乗るので、上方向に余裕を見てください
- 裏面：スルーホール部品のリードが 1.5〜2 mm 出るので、スペーサーは 3 mm 以上を推奨

ファイル（`production/`）：

| ファイル | 用途 |
|---|---|
| `remotebutton.step` | 部品付き 3D（Fusion にそのまま読み込み可） |
| `remotebutton_board_only.step` | 基板のみ（外形・穴） |
| `remotebutton_outline.dxf` | 外形と穴の 2D |
| `remotebutton_gerbers_jlcpcb.zip` | JLCPCB 発注用（ガーバー + ドリル） |
| `remotebutton_assembly_top.pdf` | 部品配置図（はんだ付け時の参照用） |
| `remotebutton_positions.csv` | 部品座標（左下原点） |
| `render_3d.png` / `top.svg` / `bottom.svg` | プレビュー |

XIAO の 3D モデルは外形を簡略化した近似モデル（`remotebutton.3dshapes/XIAO_ESP32C3_simplified.step`）です。正確な形状が必要なら Seeed 公式の 3D モデルを Fusion 側で差し替えてください。

## コネクタのピン配置

| 番号 | シルク | ピン1（角パッド） | ピン2 | つなぎ先 |
|---|---|---|---|---|
| J1 | POWER / MB | S：PWRBTN# | G：GND_MB | マザーボードの電源スイッチピン |
| J2 | POWER / SW | S | G | ケースの電源スイッチ（J1 と並列） |
| J3 | RESET / MB | S：RESET# | G：GND_MB | マザーボードのリセットピン |
| J4 | RESET / SW | S | G | ケースのリセットスイッチ（J3 と並列） |
| J5 | PLED | + | − | マザーボードの PLED+ / PLED− |
| J6 | R G B K | R / G / B | K（GND） | RGB LED（コモンカソード） |

J1〜J5 は 2.54 mm ピッチで隙間なく並べています（2 ピンの Dupont ハウジングがちょうど並ぶ間隔）。このため KiCad の DRC で出るコートヤード / シルクの重なりは、`remotebutton.kicad_dru` のルールで対象外にしています。XIAO と、その下の部品のコートヤードの重なりも同様です。

## XIAO のフットプリント

Seeed Studio 公式 KiCad ライブラリ（[OPL_Kicad_Library](https://github.com/Seeed-Studio/OPL_Kicad_Library)、CC BY-SA 4.0）の `XIAO-ESP32-C3-DIP` を元に、ピンソケット用として次の変更をしています（`remotebutton.pretty/XIAO-ESP32-C3-DIP_Socket`）。

- 直付け用の castellated SMD パッドを削除
- 穴径 0.889 → 1.0 mm、パッド径 1.7 mm（ピンヘッダの角ピンが入る径）
- KiCad 10 形式から KiCad 9 形式に変換、基板端をはみ出す USB 部分のシルクを F.Fab に移動
- 3D モデル（ピンソケット 2 本 + XIAO 近似モデル）を追加

## KiCad で目視確認してほしい点

1. **TLP225A（U2/U3）と PS817（U4）のピン 1 の向き**：角型パッドがピン 1 です。U2/U3 はピン 1・2（LED 側）が右（XIAO 側）、U4 はピン 1・2（LED 側）が左（マザーボード側）です
2. **2SC1815（Q1/Q2）の向き**：フットプリントはピン 1 = E、2 = C、3 = B（回路図どおり）。購入品のピン配置（平らな面を正面にして左から E-C-B が一般的）と合っているか確認してください
3. **XIAO の下の抵抗の高さ**：横置き抵抗（本体径 2.5 mm）は基板に密着させて付けてください。浮かせると XIAO の裏に当たる可能性があります
4. **コネクタの向きとケーブルの取り回し**：J1〜J5 は左端、J6 は下端です。Fusion のケース設計と合わせて確認してください
5. **XIAO の向き**：USB-C が右辺から外に出る向きです。ケースの穴位置と合わせてください

## 再生成の手順

KiCad 9（`kicad/kicad:9.0` Docker イメージで確認）と Freerouting 1.9 を使います。

```sh
kicad-cli sch export netlist -o rb.net remotebutton.kicad_sch
python3 scripts/build_pcb.py rb.net remotebutton.kicad_pcb   # 外形・配置・ベタ・禁止帯
FREEROUTING_JAR=freerouting-1.9.0.jar scripts/route.sh        # DSN → Freerouting → SES 取り込み → スティッチングビア
KICAD9_3DMODEL_DIR=... sh scripts/export.sh                   # DRC と production/ への出力
```

Freerouting は実行ごとに結果が少し変わるため、未配線が残ったら `build_pcb.py` からやり直してください。
`build_pcb.py` は基板を作り直すため、KiCad 上で手修正した後は再実行しないでください。
