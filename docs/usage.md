# 使用方法

## 1. 基板を組み立てる

[部品表](bom.md) の部品をはんだ付けします。順番と注意点は [PCB_NOTES.md](../remotebutton/PCB_NOTES.md#はんだ付けの順番) を参照してください（XIAO の下の抵抗はピンソケットより先に付けます）。

組み立てたら、XIAO を差す前に次を確認します。

- U2 / U3（TLP225A）、U4（PS817）のピン 1（角パッド）の向き
- Q1 / Q2（2SC1815）の向き（E-C-B）
- D1（RGB LED）の足がシルクの G・B・K・R と合っていること
- テスターで `GND` と `GND_MB` の間が導通していないこと

## 2. ファームウェアを書き込む（ESPHome）

ファームウェアは ESPHome の設定ファイル `firmware/remotebutton.yaml` です。

### 秘密情報を用意する

`firmware/secrets.yaml.example` を `firmware/secrets.yaml` にコピーし、次を書き換えます（`secrets.yaml` は git に含めません）。

| キー | 内容 |
|---|---|
| `wifi_ssid` / `wifi_password` | 家の Wi-Fi（**2.4GHz**） |
| `fallback_ap_password` | Wi-Fi につながらないときに開くアクセスポイントのパスワード（8 文字以上） |
| `api_encryption_key` | Home Assistant 連携と OTA 更新の暗号化キー。`openssl rand -base64 32` で作れます |
| `web_username` / `web_password` | Web 画面のユーザー名 / パスワード |

Home Assistant の ESPHome アドオン（ESPHome Device Builder）を使う場合は、アドオンの「SECRETS」に同じキーを追加します。

### 初回の書き込み（USB）

**コマンドラインの場合**（Python 3.11 以降）

```sh
pip install esphome
cd firmware
esphome run remotebutton.yaml      # ビルド → 書き込み → ログ表示
```

XIAO を USB でつなぎ、ポートを聞かれたらシリアルポートを選びます。

**ESPHome Device Builder（Home Assistant アドオン）の場合**

1. 「NEW DEVICE」→「CONTINUE」で適当な名前のデバイスを作り、編集画面で `remotebutton.yaml` の内容に置き換えます（`name:` は `remotebutton` のままにしておくと、ホスト名が `remotebutton.local` になります）。
2. 「INSTALL」→「Plug into this computer」または「Manual download」で書き込みます（ブラウザから書き込むには Chrome / Edge が必要です）。

書き込めないときは、XIAO の **BOOT ボタンを押したまま USB を挿す**と書き込みモードになります。

### 設定値の変更

ボタンを押す時間や PLED の判定時間は、`remotebutton.yaml` 先頭の `substitutions` にまとめてあります。ピン番号は回路図どおりなので、基板を変えない限り変更は不要です。

## 3. Wi-Fi と Home Assistant につなぐ

1. 書き込んだ後、XIAO が `secrets.yaml` の Wi-Fi につながると、状態 LED が PC の状態の色（PC につなぐ前は赤 = OFF）になります。つながらない間は **青の速い点滅** です。
2. Home Assistant を使っている場合は「設定 → デバイスとサービス」に RemoteButton が見つかったと表示されるので、「設定」を押して `api_encryption_key` を入力します。
3. Home Assistant を使わない場合も、`http://remotebutton.local/` の Web 画面で操作できます。

Wi-Fi に 1 分ほどつながらないと、アクセスポイント `RemoteButton Fallback` が開きます。スマートフォンから接続（パスワードは `fallback_ap_password`）すると設定画面が開くので、別の Wi-Fi を設定できます。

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

### Home Assistant

RemoteButton デバイスに次のエンティティが出ます。

| エンティティ | 動作 |
|---|---|
| Power On | PC が OFF / スリープのときに電源ボタンを短く押します（ON のときは何もしません） |
| Shutdown | PC が ON のときに電源ボタンを短く押します（OS の設定に従ってシャットダウン） |
| Power | 状態に関係なく電源ボタンを短く押します |
| Reset | リセットボタンを押します |
| Force Off | 電源ボタンを 6 秒押し続けます |
| PC State / PC Power | PC の状態（on / off / sleep） |

自動化の例（毎朝 8 時に PC を起動）：

```yaml
automation:
  - alias: PC を朝起動
    triggers:
      - trigger: time
        at: "08:00:00"
    actions:
      - action: button.press
        target:
          entity_id: button.remotebutton_power_on
```

エンティティ ID は Home Assistant の設定によって変わることがあります。デバイスの画面で確認してください。

### Web 画面

ブラウザで `http://remotebutton.local/`（または IP アドレス）を開き、`web_username` / `web_password` でログインします。各ボタンの「PRESS」で操作でき、PC State で状態が分かります。

Windows で「Shutdown」を使う場合は、「電源ボタンを押したときの動作」を「シャットダウン」にしておいてください（コントロールパネル → 電源オプション）。

### コマンドラインから使う

Web 画面と同じ認証（Digest）で REST API が使えます。

```sh
# 状態
curl --digest -u admin:パスワード 'http://remotebutton.local/text_sensor/PC%20State'

# 電源 ON / シャットダウン / リセット / 強制 OFF
curl --digest -u admin:パスワード -X POST 'http://remotebutton.local/button/Power%20On/press'
curl --digest -u admin:パスワード -X POST 'http://remotebutton.local/button/Shutdown/press'
curl --digest -u admin:パスワード -X POST 'http://remotebutton.local/button/Reset/press'
curl --digest -u admin:パスワード -X POST 'http://remotebutton.local/button/Force%20Off/press'
```

API の一覧は [仕様](specifications.md#web-画面の-rest-api) を参照してください。

## 状態 LED の見方

| 表示 | 意味 |
|---|---|
| 緑 点灯 | PC 電源 ON |
| 赤 点灯（暗め） | PC 電源 OFF |
| 橙 ゆっくり明滅 | PC スリープ |
| 白 点灯 | ボタンを押している最中 |
| 青 速い点滅 | Wi-Fi に接続していない |

明るさは Home Assistant や Web 画面の「Status LED Brightness」で変えられます（0 で消灯）。

## ファームウェアを更新する（OTA）

一度書き込んだ後は Wi-Fi 経由で更新できます。

```sh
esphome run remotebutton.yaml --device remotebutton.local
```

ESPHome Device Builder では「INSTALL」→「Wirelessly」を選びます。OTA は `api_encryption_key` で暗号化されます。

## 設定を初期化する

次のどちらかで、Wi-Fi など保存された設定を初期化できます。

- XIAO の **BOOT ボタンを 5〜30 秒押して離す**
- Home Assistant / Web 画面の「Factory Reset RemoteButton」ボタン（初期状態では無効になっているので、Home Assistant で有効にしてから押します）

初期化後は `secrets.yaml` に書いた Wi-Fi に再接続します。

## うまく動かないとき

| 症状 | 確認すること |
|---|---|
| Wi-Fi につながらない（青の点滅が続く） | 2.4GHz の SSID か、`secrets.yaml` の値が正しいか。`esphome logs remotebutton.yaml` で USB からログを見られます |
| `remotebutton.local` が開けない | mDNS に対応していない環境では IP アドレスで開きます。IP はログやルーターの管理画面で確認できます |
| PC State が常に off | J5 の + / − の向き、R7 のはんだ付け、PLED ピンの位置を確認します。「Power LED」センサーが PC の電源 LED と連動しているかも見てください |
| on と sleep を行き来する | マザーボードの PLED が PWM で減光されている可能性があります。`substitutions` の `pled_debounce` を大きくしてください |
| ボタンを押しても反応しない | J1 の向き（ピン 1 が PWRBTN#）、TLP225A の向き、USB 5V が来ているか。続けて押した場合は 1 秒の待ち時間中で無視されている可能性があります（ログに出ます） |
| PC の電源を切ると RemoteButton も落ちる | USB ポートが S5 で給電されていません。BIOS の ErP / USB 給電設定を確認するか、別の USB ポートや USB 充電器を使います |
