# 使用方法

## 1. 基板を組み立てる

[部品表](bom.md) の部品をはんだ付けします。順番と注意点は [PCB_NOTES.md](../remotebutton/PCB_NOTES.md#はんだ付けの順番) を参照してください（XIAO の下の抵抗はピンソケットより先に付けます）。

組み立てたら、XIAO を差す前に次を確認します。

- U2 / U3（TLP225A）、U4（PS817）のピン 1（角パッド）の向き
- Q1 / Q2（2SC1815）の向き（E-C-B）
- D1（RGB LED）の足がシルクの G・B・K・R と合っていること
- テスターで `GND` と `GND_MB` の間が導通していないこと

## 2. ファームウェアを書き込む

### Arduino IDE の場合

1. Arduino IDE 2.x の「ファイル → 基本設定 → 追加のボードマネージャの URL」に次を追加します。
   `https://espressif.github.io/arduino-esp32/package_esp32_index.json`
2. ボードマネージャで **esp32 by Espressif Systems**（3.x 以降）をインストールします。
3. `firmware/remotebutton/remotebutton.ino` を開きます（同じフォルダの `config.h`、`types.h`、`web_pages.h` も一緒に読み込まれます）。
4. 「ツール」で次を選びます。
   - ボード：**XIAO_ESP32C3**
   - USB CDC On Boot：**Enabled**（シリアルモニタを使うため）
5. XIAO を USB でつなぎ、ポートを選んで「書き込み」を押します。

追加のライブラリは不要です（ESP32 コアに含まれるものだけを使っています）。

書き込めないときは、XIAO の **BOOT ボタンを押したまま USB を挿す**（または BOOT を押したまま RESET を押す）と書き込みモードになります。

### PlatformIO の場合

```sh
cd firmware
pio run -t upload        # 書き込み
pio device monitor       # シリアルモニタ（115200bps）
```

### 設定値の変更

ピン番号、ボタンを押す時間、PLED の判定時間、設定用 AP のパスワードなどは `firmware/remotebutton/config.h` にまとめてあります。設定用 AP のパスワード（初期値 `remotebutton`）は、必要なら書き込み前に変えてください。

## 3. Wi-Fi を設定する

1. XIAO に USB で電源を入れると、状態 LED が **紫に点滅** し、Wi-Fi のアクセスポイント `RemoteButton-XXXX` が現れます。
2. スマートフォンや PC からこの Wi-Fi に接続します（パスワード `remotebutton`）。設定画面が自動で開かない場合は `http://192.168.4.1/setup` を開きます。
3. 次を入力して「保存して再起動」を押します。
   - Wi-Fi の SSID とパスワード（**2.4GHz** のネットワーク）
   - ホスト名（初期値 `remotebutton`）
   - Web 画面のユーザー名（初期値 `admin`）とパスワード（8 文字以上、OTA 更新のパスワードも兼ねます）
   - 状態 LED の明るさ
4. 再起動して Wi-Fi につながると、LED が PC の状態の色（赤 = OFF など）になります。

設定は後から `http://remotebutton.local/setup` で変更できます。

## 4. PC に取り付ける

> **作業は PC の電源ケーブルを抜いてから行ってください。**

1. マザーボードのマニュアルで、パネルヘッダ（ASUS では `PANEL` / F_PANEL）の **PWRBTN#**、**RESET#**、**PLED+ / PLED−** と GND の位置を確認します。
2. ケースの電源スイッチ・リセットスイッチのケーブルをマザーボードから外し、それぞれ J2（POWER / SW）、J4（RESET / SW）に挿します。
3. J1（POWER / MB）をマザーボードの電源スイッチピンに、J3（RESET / MB）をリセットピンにつなぎます。**ピン 1（S）を PWRBTN# / RESET# 側、ピン 2（G）を GND 側**にします。
4. J5（PLED）をマザーボードの PLED+ / PLED− につなぎます（+ と − を逆にすると検出できません）。
5. XIAO の USB-C を、**PC の電源が切れていても給電される USB ポート**（多くはマザーボード背面の USB。BIOS の「ErP」が無効で、S5 での USB 給電が有効になっている必要があります）につなぎます。
6. ケースのスイッチで電源が入る / 切れることを確認します。

TLP225A は向きのある MOSFET 出力です。初めてつなぐ前に、PC の電源ケーブルを挿した状態（待機中）で、テスターで PWRBTN# / RESET# が GND に対してプラスの電圧になっていることを確認してください。

## 5. 操作する

ブラウザで `http://remotebutton.local/`（または IP アドレス）を開き、ユーザー名とパスワードを入力します。

| ボタン | 動作 |
|---|---|
| 電源ON | PC が OFF / スリープのときに電源ボタンを短く押します |
| シャットダウン | PC が ON のときに電源ボタンを短く押します（OS の設定に従ってシャットダウン） |
| 電源ボタン（短押し） | 状態に関係なく電源ボタンを短く押します |
| リセット | リセットボタンを押します（確認あり） |
| 強制OFF（長押し） | 電源ボタンを 6 秒押し続けます（確認あり） |

画面は 2 秒ごとに PC の状態（ON / OFF / スリープ）を更新します。

Windows で「シャットダウン」を使う場合は、「電源ボタンを押したときの動作」を「シャットダウン」にしておいてください（コントロールパネル → 電源オプション）。

### コマンドラインから使う

```sh
# 状態
curl -u admin:パスワード http://remotebutton.local/api/status

# 電源 ON
curl -u admin:パスワード -X POST -H 'X-Requested-With: curl' http://remotebutton.local/api/on

# シャットダウン / リセット / 強制 OFF
curl -u admin:パスワード -X POST -H 'X-Requested-With: curl' http://remotebutton.local/api/off
curl -u admin:パスワード -X POST -H 'X-Requested-With: curl' http://remotebutton.local/api/reset
curl -u admin:パスワード -X POST -H 'X-Requested-With: curl' http://remotebutton.local/api/force-off
```

`X-Requested-With` ヘッダーがないと 403 になります（他のサイトから勝手に操作されないための対策です）。API の詳細は [仕様](specifications.md#http-api) を参照してください。

### Home Assistant から使う（例）

```yaml
rest_command:
  pc_power_on:
    url: http://remotebutton.local/api/on
    method: POST
    username: admin
    password: !secret remotebutton_password
    headers:
      X-Requested-With: home-assistant

binary_sensor:
  - platform: rest
    name: PC Power
    resource: http://remotebutton.local/api/status
    username: admin
    password: !secret remotebutton_password
    value_template: "{{ value_json.pc == 'on' }}"
    scan_interval: 10
```

## 状態 LED の見方

| 表示 | 意味 |
|---|---|
| 緑 点灯 | PC 電源 ON |
| 赤 点灯（暗め） | PC 電源 OFF |
| 橙 ゆっくり明滅 | PC スリープ |
| 白 点灯 | ボタンを押している最中 |
| 紫 点滅 | 設定用アクセスポイントが開いている |
| 青 速い点滅 | Wi-Fi に接続中 / 切断された |

## OTA（Wi-Fi 経由）でファームウェアを更新する

Wi-Fi につながった後は、Arduino IDE の「ツール → ポート」に `remotebutton at 192.168.x.x`（ネットワークポート）が出ます。これを選んで書き込むと、Web 画面と同じパスワードを聞かれます。PlatformIO では `firmware/platformio.ini` の `[env:xiao_esp32c3]` に次を追加して `pio run -t upload` します。

```ini
upload_protocol = espota
upload_port = remotebutton.local
upload_flags = --auth=パスワード
```

## 設定を初期化する

次のどれかで Wi-Fi やパスワードの設定を消去して、設定用アクセスポイントからやり直せます。

- XIAO の **BOOT ボタンを 5 秒以上押して離す**（LED が橙の速い点滅 → 赤の点灯になったら離す）
- 設定画面の「設定を初期化」
- シリアルコンソールで `factory-reset`

## うまく動かないとき

| 症状 | 確認すること |
|---|---|
| 設定用 AP が出ない | LED が紫に点滅しているか。保存済みの Wi-Fi があるときは、つながらない状態が 30 秒続くまで AP は開きません |
| `remotebutton.local` が開けない | mDNS に対応していない環境（古い Android など）では IP アドレスで開きます。IP はシリアルモニタやルーターの管理画面で確認できます |
| PC の状態が常に OFF | J5 の + / − の向き、R7 のはんだ付け、PLED ピンの位置を確認します |
| ON とスリープを行き来する | マザーボードの PLED が PWM で減光されている可能性があります。`config.h` の `PLED_DEBOUNCE_MS` を大きくしてください |
| 電源ボタンを押しても反応しない | J1 の向き（ピン 1 が PWRBTN#）、TLP225A の向き、USB 5V が来ているかを確認します。シリアルコンソールの `power` コマンドでも試せます |
| PC の電源を切ると RemoteButton も落ちる | USB ポートが S5 で給電されていません。BIOS の ErP / USB 給電設定を確認するか、別の USB ポートや USB 充電器を使います |
