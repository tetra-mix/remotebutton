# 部品表（BOM）

基板 v0.5（`remotebutton/remotebutton.kicad_pcb`）とケース（`case/`）から作った部品表です。全部品スルーホールで、手はんだを前提にしています。表計算ソフト用の一覧は [bom.csv](bom.csv) にあります。

販売コードは秋月電子通商のものです（2026-11-28 時点。価格は税込の参考値）。

## 基板に載せる部品

| 記号 | 数 | 値 / 型番 | フットプリント | 秋月コード | 役割・メモ |
|---|---|---|---|---|---|
| U1 | 1 | Seeed Studio XIAO ESP32-C3 | XIAO-ESP32-C3-DIP（ピンソケット用） | [117454](https://akizukidenshi.com/catalog/g/g117454/) | マイコン。ピンソケットに差して使います。付属のアンテナを付けてください |
| U2, U3 | 2 | TLP225A(F)（東芝、フォトリレー 1a） | DIP-4 | [112192](https://akizukidenshi.com/catalog/g/g112192/)（¥90） | 電源スイッチ（PWRBTN#）/ リセットスイッチ（RESET#）の開閉 |
| U4 | 1 | PS817（OptoSupply、フォトカプラ） | DIP-4 | [111729](https://akizukidenshi.com/catalog/g/g111729/)（¥15） | マザーボードの電源 LED（PLED）の点灯検出。PC817 とピン互換 |
| Q1, Q2 | 2 | 2SC1815L-GR-T92（UTC、NPN） | TO-92 | [106477](https://akizukidenshi.com/catalog/g/g106477/)（20 個 ¥100） | フォトリレーの LED 駆動。データシートでピン配置 E-C-B を確認済み |
| D1 | 1 | OSTA5131A-R/PG/B（5mm RGB LED、コモンカソード） | 5mm 4 ピン（2.54mm に広げる） | [102476](https://akizukidenshi.com/catalog/g/g102476/)（¥50） | 状態表示。足の並びは G・B・K・R |
| R1, R4 | 2 | 1 kΩ | 横置き 7.62mm | [125102](https://akizukidenshi.com/catalog/g/g125102/) | Q1 / Q2 のベース抵抗 |
| R2, R5 | 2 | 100 kΩ | 横置き 7.62mm | [125104](https://akizukidenshi.com/catalog/g/g125104/) | Q1 / Q2 のベース−エミッタ間プルダウン（起動中・電源断時にリレーを開いておく） |
| R3, R6 | 2 | 240 Ω | 横置き 7.62mm | [125241](https://akizukidenshi.com/catalog/g/g125241/) | TLP225A の LED 電流制限（5V から約 13〜18 mA） |
| R7 | 1 | 0 Ω（ジャンパ） | 縦置き 2.54mm | [125000](https://akizukidenshi.com/catalog/g/g125000/) | PLED 電流制限。マザーボード側に抵抗があれば 0 Ω のまま（[仕様](specifications.md#pled-入力) 参照） |
| R8 | 1 | 47 kΩ | 縦置き 2.54mm | [125473](https://akizukidenshi.com/catalog/g/g125473/) | PLED_SENSE のプルアップ（3.3V） |
| R9 | 1 | 330 Ω | 横置き 7.62mm | [125331](https://akizukidenshi.com/catalog/g/g125331/) | RGB LED 赤 |
| R10 | 1 | 100 Ω | 横置き 7.62mm | [125101](https://akizukidenshi.com/catalog/g/g125101/) | RGB LED 緑 |
| R11 | 1 | 100 Ω | 縦置き 2.54mm | [125101](https://akizukidenshi.com/catalog/g/g125101/) | RGB LED 青 |
| J1〜J5 | 5 | ピンヘッダ 1×2（2.54mm、ストレート） | PinHeader_1x02 | [100167](https://akizukidenshi.com/catalog/g/g100167/)（1×40 を切る） | J1 MB 電源 / J2 ケース電源SW / J3 MB リセット / J4 ケースリセットSW / J5 PLED |
| H1〜H4 | 4 | 取付穴 M3（φ3.2） | MountingHole_3.2mm_M3 | — | 部品なし。ケースのボスにネジ止め |

抵抗はすべて 1/4W（DIN0207、本体長 6.3mm・径 2.5mm）、誤差 5% 以下で十分です。秋月のカーボン抵抗は 100 本単位の販売です。

## 実装に使うもの

| 品名 | 数 | 秋月コード | メモ |
|---|---|---|---|
| ピンソケット 1×7（2.54mm） | 2 | [104285](https://akizukidenshi.com/catalog/g/g104285/) | XIAO 用。高さ 8.5mm を想定（ケースの USB 穴の高さに影響します） |
| ピンヘッダ 1×7（2.54mm） | 2 | [100167](https://akizukidenshi.com/catalog/g/g100167/)（1×40 を切る） | XIAO 側にはんだ付け（XIAO に付属している場合は不要）。J1〜J5 と同じ 1 本から取れます |
| DIP-4 IC ソケット | 3 | [114240](https://akizukidenshi.com/catalog/g/g114240/)（¥20） | 任意。U2〜U4 を差し替えられるようにする場合 |

## 機構部品・配線

| 品名 | 数 | 入手先 | メモ |
|---|---|---|---|
| PCB（45 × 35mm、2 層 1.6mm） | 1 | JLCPCB | `remotebutton/production/remotebutton_gerbers_jlcpcb.zip` で発注（最小 5 枚） |
| ケース本体 | 1 | 3D プリント | `case/output/case_base.stl`。白 PLA / PETG（LED を透かす） |
| ケース蓋（押し込み式） | 1 | 3D プリント | `case/output/case_lid.stl`。まず蓋だけ試し刷りして LED の透け具合とはまりを確認 |
| M3×6 ネジ | 4 | 秋月 [110245](https://akizukidenshi.com/catalog/g/g110245/)（なべ小ねじ）など | 基板をケースのボス（下穴 φ2.6）に上から直接ねじ込みます。タッピングネジでも可。スペーサーは不要 |
| ジャンパワイヤ（Dupont メス−メス、2 ピン） | 5 組 | — | J1〜J5 とマザーボード / ケースのスイッチをつなぐ。ケース高さはハウジング約 16.5mm を想定 |
| USB Type-C ケーブル | 1 | — | PC の **S5（シャットダウン中）も給電される** USB ポートにつなぐ |

## 入手時の注意

- **2SC1815 のピン配置**はメーカーで違うことがあります。フットプリントは 1=E、2=C、3=B（平らな面を手前にして左から E-C-B）です。上の UTC 品はデータシートで E-C-B を確認しています。別の品を買う場合はデータシートで確認してください。
- **OSTA5131A の足**はデータシートどおり 1=G、2=B、3=K（共通カソード）、4=R です。基板シルクの G B K R に合わせて差し込みます。
- **TLP225A** は出力が一方向の MOSFET です。ピン 4（ドレイン）がマザーボードの信号側（PWRBTN# / RESET#）、ピン 3（ソース）が GND 側です。
- 基板の部品座標は `remotebutton/production/remotebutton_positions.csv`、配置図は `remotebutton_assembly_top.pdf` にあります。はんだ付けの順番は [PCB_NOTES](../remotebutton/PCB_NOTES.md#はんだ付けの順番) を参照してください。
