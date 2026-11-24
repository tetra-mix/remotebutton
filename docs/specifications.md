# 仕様

## 概要

RemoteButton は、PC のケースの電源ボタン / リセットボタンと並列に入り、Wi-Fi 経由でボタンを「押す」ための基板です。マザーボードの電源 LED（PLED）を絶縁して読み取り、PC が ON / OFF / スリープのどれかを判定します。

- マイコン：Seeed Studio XIAO ESP32-C3（Wi-Fi 2.4GHz）
- 出力：フォトリレー TLP225A × 2（電源・リセット）。マザーボード側とは光で絶縁
- 入力：フォトカプラ PS817 × 1（PLED 検出）。マザーボード側とは光で絶縁
- 表示：RGB LED（OSTA5131A）× 1
- 電源：XIAO の USB-C（5V）。PC の電源が切れていても給電される USB ポートを使います

## 基板

| 項目 | 値 |
|---|---|
| 外形 | 45.0 × 35.0 mm、角 R2.0、M3 取付穴 × 4（φ3.2、角から 3.5mm） |
| 層数 / 板厚 | 2 層 / 1.6 mm |
| 実装 | 全部品スルーホール |
| GND | USB 側 `GND` とマザーボード側 `GND_MB` を分離。両者をまたぐのはフォトリレー U2/U3 とフォトカプラ U4 だけ |

寸法・ケース設計用の座標・ガーバーなどの詳細は [PCB_NOTES.md](../remotebutton/PCB_NOTES.md) を参照してください。

## ピン割り当て（XIAO ESP32-C3）

回路図 `remotebutton.kicad_sch` から書き出したネットリストに基づきます。ファームウェアでは `firmware/remotebutton/config.h` で定義しています。

| XIAO ピン | GPIO | ネット | 方向 | 内容 |
|---|---|---|---|---|
| D1 | GPIO3 | RGB_R | 出力（PWM） | R9 330Ω → D1 赤。HIGH で点灯 |
| D2 | GPIO4 | RGB_G | 出力（PWM） | R10 100Ω → D1 緑。HIGH で点灯 |
| D3 | GPIO5 | PWR_BTN | 出力 | R1 1kΩ → Q1 → U2。**HIGH で電源スイッチが閉じる** |
| D4 | GPIO6 | RST_BTN | 出力 | R4 1kΩ → Q2 → U3。**HIGH でリセットスイッチが閉じる** |
| D5 | GPIO7 | PLED_SENSE | 入力 | U4 のコレクタ、R8 47kΩ で 3.3V にプルアップ。**LOW = PLED 点灯** |
| D10 | GPIO10 | RGB_B | 出力（PWM） | R11 100Ω → D1 青。HIGH で点灯 |
| 5V | — | +5V | — | R3 / R6 経由で TLP225A の LED へ |
| 3V3 | — | +3V3 | — | R8 プルアップ |
| D0, D6〜D9 | GPIO2, 21, 20, 8, 9 | 未接続 | — | GPIO2 / 8 / 9 はストラッピングピンのため未使用。GPIO9 は XIAO 上の BOOT ボタン |

GPIO5 / GPIO6 は R2 / R5（100kΩ）でトランジスタのベースが GND に引かれているので、XIAO の起動中・書き込み中・電源断時にはリレーは開いたままです。

## コネクタ

| 記号 | シルク | ピン 1（角パッド） | ピン 2 | つなぎ先 |
|---|---|---|---|---|
| J1 | POWER / MB | S：PWRBTN# | G：GND_MB | マザーボードのパネルヘッダの電源スイッチピン |
| J2 | POWER / SW | S | G | ケースの電源スイッチ（J1 と並列） |
| J3 | RESET / MB | S：RESET# | G：GND_MB | マザーボードのリセットピン |
| J4 | RESET / SW | S | G | ケースのリセットスイッチ（J3 と並列） |
| J5 | PLED | + | − | マザーボードの PLED+ / PLED− |

J1 と J2、J3 と J4 は基板上でつながっているので、ケースのボタンはこれまでどおり使えます。

## 電気的な仕様

| 項目 | 値 | 備考 |
|---|---|---|
| 電源 | USB-C 5V（XIAO） | 消費電流の目安：待機時 Wi-Fi 接続で数十〜100mA 程度（ESP32-C3）、ボタン操作中はリレー LED 分 +約 15mA |
| TLP225A 入力 LED 電流 | 約 12.9〜18.4 mA | 5V ±5%、抵抗 ±5% での計算値（`remotebutton/simulation/results.txt`）。データシート推奨は 12〜30 mA |
| 2SC1815 ベース電流 | 約 2.0〜3.2 mA | 必要な強制 hFE は最悪 9.3 |
| PLED_SENSE | 3.3V、47kΩ プルアップ | PS817 は 0.5〜1 mA 程度の入力で LOW を引けます |
| RGB LED 電流 | 各色数 mA | GPIO の上限（20 mA）より十分小さい |
| 出力の極性 | TLP225A ピン 4（ドレイン）を信号側、ピン 3（ソース）を GND_MB | 片方向の MOSFET 出力なので、つなぐ前に PWRBTN# / RESET# が GND に対してプラスであることをテスターで確認してください |

### PLED 入力

R7 は 0 Ω が初期値です。マザーボードの PLED 出力は本来ケースの LED を直接光らせるためのもので、マザーボード側に電流制限抵抗が入っている前提です。心配な場合は PC の電源が入った状態（S0）で PLED+ / PLED− 間の開放電圧 Voc と短絡電流 Isc を測り、

- Isc ≤ 20 mA なら R7 = 0 Ω のまま
- それ以上なら R7 = (Voc − 1.2V) / 10mA − Voc / Isc

にしてください（[CIRCUIT_DRAFT.md](../remotebutton/CIRCUIT_DRAFT.md#pled-and-rgb)）。

この基板では **ケースの電源 LED はつながりません**。ケースの LED も光らせたい場合は PS817 の入力と **直列** に入れてください（並列にすると Vf の低い PS817 側にほとんど電流が流れます）。

## ファームウェアの仕様

### ボタン操作

| 操作 | 押す時間 | 実行条件 | 内容 |
|---|---|---|---|
| `power` | 300 ms（`?ms=` で 50〜10000 ms を指定可） | なし | 電源ボタンを短く押す |
| `on` | 300 ms | PC が ON 以外（OFF / スリープ） | 電源を入れる / スリープから復帰 |
| `off` | 300 ms | PC が ON | 電源ボタンを短く押す。OS の「電源ボタンを押したときの動作」（通常はシャットダウン）に従います |
| `force-off` | 6000 ms | なし | 電源ボタンの長押し（ATX は 4 秒以上で強制 OFF） |
| `reset` | 300 ms | なし | リセットボタンを押す |

- 同時に押せるボタンは 1 つだけです。操作中に別の操作を送るとエラー（HTTP 409）になります
- 前の操作が終わってから 1 秒間は次の操作を受け付けません
- ボタンを離すタイミングはハードウェアタイマー（esp_timer）で決めているので、Web 処理が重くても押し時間は延びません。念のため最大 10 秒で必ず離します
- 起動直後・OTA 更新開始時・再起動前には出力を必ず LOW（開）にします

時間は `config.h` の `POWER_PRESS_MS`、`RESET_PRESS_MS`、`FORCE_OFF_PRESS_MS` などで変えられます。

### PC の状態判定

PLED_SENSE を 5 ms ごとに読み、30 ms 以上安定した変化だけをエッジとして数えます。

| 状態 | 条件 |
|---|---|
| `on` | 3 秒以上変化なしで PLED 点灯 |
| `off` | 3 秒以上変化なしで PLED 消灯 |
| `sleep` | 直近 6 秒にエッジが 3 回以上（点滅） |

起動時は、その時点の PLED の状態をそのまま採用します。ON ↔ OFF が切り替わった直後の 3 秒間は前の状態のままです。マザーボードの点滅がこれより遅い / 速い場合は `config.h` の `PLED_STEADY_MS`、`PLED_BLINK_WINDOW_MS`、`PLED_BLINK_EDGES` を調整してください。

### 状態 LED（D1）

| 表示 | 意味 |
|---|---|
| 緑 点灯 | PC 電源 ON |
| 赤 点灯（暗め） | PC 電源 OFF |
| 橙 ゆっくり明滅 | PC スリープ |
| 白 点灯 | ボタンを押している最中 |
| 紫 点滅（1 秒周期） | 設定用アクセスポイントが開いている |
| 青 速い点滅 | Wi-Fi に接続中 / 切断された |
| 橙 速い点滅 → 赤 点灯 | BOOT ボタン長押し中（赤になったら離すと初期化） |

明るさは設定画面で 0〜255（0 で消灯）を選べます。初期値 128。

### ネットワーク

| 項目 | 内容 |
|---|---|
| Wi-Fi | 2.4GHz（ESP32-C3 は 5GHz 非対応） |
| 設定用 AP | SSID `RemoteButton-XXXX`（XXXX は MAC の下 4 桁）、パスワード `remotebutton`、`http://192.168.4.1/setup`（キャプティブポータル対応） |
| AP が開く条件 | Wi-Fi 未設定のとき / 保存した Wi-Fi に 30 秒つながらないとき（接続の再試行は続けます） |
| Web UI | `http://<ホスト名>.local/`（mDNS、初期ホスト名 `remotebutton`）または IP アドレス |
| 認証 | HTTP Basic 認証（ユーザー名初期値 `admin`、パスワードは初回設定で 8 文字以上を必須） |
| CSRF 対策 | 操作 API は POST + `X-Requested-With` ヘッダー必須。設定フォームは起動ごとのトークンで確認 |
| OTA 更新 | ArduinoOTA（パスワードは Web パスワードと同じ） |
| 設定の保存先 | ESP32 の NVS（Preferences、名前空間 `rb`） |

HTTP（暗号化なし）なので、**インターネットに直接公開しないでください**。外出先から使う場合は VPN（Tailscale、WireGuard など）経由にしてください。

### HTTP API

すべて Basic 認証が必要です。操作系は `POST` で、`X-Requested-With` ヘッダー（値は任意）を付けます。

| メソッド | パス | 内容 |
|---|---|---|
| GET | `/api/status` | 状態を JSON で返す |
| POST | `/api/power` | 電源ボタン短押し（`?ms=500` で押す時間を指定） |
| POST | `/api/on` | 電源 ON（ON のときは何もしないで 409） |
| POST | `/api/off` | シャットダウン（ON 以外のときは何もしないで 409） |
| POST | `/api/force-off` | 強制 OFF（6 秒長押し） |
| POST | `/api/reset` | リセット |

`/api/status` の例：

```json
{"pc":"on","pled":true,"busy":false,"pressing":"none","last_action":"on","last_action_ago":42,
 "uptime":3600,"ssid":"home-wifi","rssi":-58,"ip":"192.168.1.50","hostname":"remotebutton","version":"1.0.0"}
```

操作 API の応答は成功時 `{"ok":true,"message":"..."}`（200）、失敗時 `{"ok":false,"error":"..."}`（409 など）です。

### シリアルコンソール

USB シリアル（115200bps）で次のコマンドが使えます。`status`、`power [ms]`、`on`、`off`、`force-off`、`reset`、`factory-reset`、`reboot`、`help`。

## 未検証の項目

- 実機（ASUS PRIME X570-P）での動作確認、PLED の点滅周期の確認
- TLP225A の ON 抵抗とマザーボードの入力しきい値の確認
- 2SC1815 の飽和の実測（購入品のデータシートでの確認）
- 消費電流の実測

`remotebutton/simulation/check_design.py` は静的な計算で、実際の動作や安全性を保証するものではありません。
