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

回路図 `remotebutton.kicad_sch` から書き出したネットリストに基づきます。ファームウェアでは `firmware/remotebutton.yaml` で使っています。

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

ファームウェアは [ESPHome](https://esphome.io/) の設定ファイル `firmware/remotebutton.yaml` です（ESPHome 2026.11 以降、フレームワークは ESP-IDF）。Home Assistant にはネイティブ API で自動登録され、内蔵の Web 画面からも操作できます。

### エンティティ

| 種類 | 名前 | 内容 |
|---|---|---|
| ボタン | Power | 電源ボタンを短く押す（300 ms）。状態に関係なく押します |
| ボタン | Power On | PC が ON 以外（OFF / スリープ / 不明）のときだけ短押し。電源 ON / スリープ復帰 |
| ボタン | Shutdown | PC が ON のときだけ短押し。OS の「電源ボタンを押したときの動作」（通常はシャットダウン）に従います |
| ボタン | Force Off | 電源ボタンを 6 秒押し続ける（ATX は 4 秒以上で強制 OFF） |
| ボタン | Reset | リセットボタンを押す（300 ms） |
| テキストセンサー | PC State | `on` / `off` / `sleep` / `unknown` |
| バイナリセンサー | PC Power | PC State が `on` のとき ON |
| バイナリセンサー | Power LED | PLED の点灯そのもの（診断用） |
| 数値 | Status LED Brightness | 状態 LED の明るさ 0〜100 %（0 で消灯、初期値 50 %、再起動後も保持） |
| センサー | Wi-Fi Signal / Uptime | 電波強度 / 稼働時間 |
| ボタン | Restart RemoteButton | ESP32 の再起動 |
| ボタン | Factory Reset RemoteButton | 設定（Wi-Fi など）の初期化。初期状態では無効 |

### ボタン操作の安全策

- リレー出力（GPIO5 / GPIO6）は Home Assistant に公開しない内部スイッチで、`restore_mode: ALWAYS_OFF`。起動時は最優先（priority 800）で OFF にします
- 押す処理は 1 つのスクリプト（`mode: single`）にまとめているので、押している最中と押した後 1 秒間は次の操作を受け付けません（ログに警告が出て無視されます）
- 電源とリセットのリレーは `interlock` で同時に閉じないようにしています
- スクリプトが動いていないのにリレーが閉じていたら 0.5 秒ごとの監視で開きます。OTA 更新の開始時もリレーを開きます

押す時間などは YAML 先頭の `substitutions`（`power_press_ms`、`reset_press_ms`、`force_off_press_ms`、`press_cooldown`）で変えられます。

### PC の状態判定

PLED_SENSE（GPIO7、反転入力）に 30 ms のデバウンス（`delayed_on_off`）をかけ、変化した時刻を直近 3 回分記録します。100 ms ごとに次のように判定します。

| 状態 | 条件 |
|---|---|
| `on` | 3 秒以上変化なしで PLED 点灯 |
| `off` | 3 秒以上変化なしで PLED 消灯 |
| `sleep` | 直近 3 回の変化が 6 秒以内に収まっている（点滅） |

起動時は、その時点の PLED の状態をそのまま採用します。ON ↔ OFF が切り替わった直後の 3 秒間は前の状態のままです。マザーボードの点滅がこれより遅い / 速い場合は `substitutions` の `pled_steady_ms`、`pled_blink_window_ms`、`pled_debounce` を調整してください。

### 状態 LED（D1）

| 表示 | 意味 |
|---|---|
| 緑 点灯 | PC 電源 ON |
| 赤 点灯（暗め） | PC 電源 OFF |
| 橙 ゆっくり明滅 | PC スリープ |
| 白 点灯 | ボタンを押している最中 |
| 青 速い点滅 | Wi-Fi に接続していない（接続中 / 切断 / フォールバック AP 動作中） |
| 薄い白 | PC の状態がまだ分からない |

明るさは「Status LED Brightness」で変えられます。点滅・明滅の効果は ESPHome の light effect（strobe / pulse）を使っているため、効果中は明るさの設定が効きにくいことがあります。

### ネットワーク

| 項目 | 内容 |
|---|---|
| Wi-Fi | 2.4GHz（ESP32-C3 は 5GHz 非対応）。SSID / パスワードは `secrets.yaml` で設定 |
| フォールバック AP | 設定した Wi-Fi につながらないとき `RemoteButton Fallback` が開きます（パスワードは `fallback_ap_password`）。接続するとキャプティブポータルで Wi-Fi を設定し直せます |
| Home Assistant | ESPHome ネイティブ API（ポート 6053、`api_encryption_key` で暗号化） |
| Web 画面 | `http://remotebutton.local/`（ESPHome web_server v3）。Digest 認証（`web_username` / `web_password`） |
| OTA 更新 | ESPHome OTA（API と同じキーで暗号化）。Web 画面からのファームウェア更新は無効にしています |
| 初期化 | XIAO の BOOT ボタンを 5〜30 秒押して離す、または「Factory Reset RemoteButton」ボタン |

Web 画面は HTTP（暗号化なし）なので、**インターネットに直接公開しないでください**。外出先からは Home Assistant のリモートアクセスや VPN（Tailscale、WireGuard など）経由で使ってください。

### Web 画面の REST API

ESPHome の web_server はエンティティ名で URL を作ります（スペースは `%20`）。Digest 認証が必要です。

| メソッド | パス | 内容 |
|---|---|---|
| GET | `/text_sensor/PC%20State` | PC の状態（`{"id":...,"value":"on","state":"on"}` のような JSON） |
| GET | `/binary_sensor/PC%20Power` | PC が ON か |
| POST | `/button/Power/press` | 電源ボタン短押し |
| POST | `/button/Power%20On/press` | 電源 ON（ON のときは何もしません） |
| POST | `/button/Shutdown/press` | シャットダウン（ON のときだけ） |
| POST | `/button/Force%20Off/press` | 強制 OFF（6 秒長押し） |
| POST | `/button/Reset/press` | リセット |

`/events` に接続すると状態の変化を Server-Sent Events で受け取れます。

## 未検証の項目

- 実機（ASUS PRIME X570-P）での動作確認、PLED の点滅周期の確認
- TLP225A の ON 抵抗とマザーボードの入力しきい値の確認
- 2SC1815 の飽和の実測（購入品のデータシートでの確認）
- 消費電流の実測

`remotebutton/simulation/check_design.py` は静的な計算で、実際の動作や安全性を保証するものではありません。
