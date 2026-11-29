# RemoteButton

PC の電源ボタン・リセットボタンを Wi-Fi 経由で押せるようにする基板とファームウェアです。
Seeed Studio XIAO ESP32-C3 を使い、ケースのボタンと並列にマザーボードのパネルヘッダへつなぎます。

![3D レンダリング](remotebutton/production/render_3d.png)

## 特徴

- **電源 ON / シャットダウン / リセット / 強制 OFF** を Home Assistant や内蔵の Web 画面から操作（ファームウェアは [ESPHome](https://esphome.io/)）
- マザーボードの電源 LED を読み取って **PC の状態（ON / OFF / スリープ）を表示**
- フォトリレー（TLP225A）とフォトカプラ（PS817）で **マザーボードと電気的に分離**（GND も分けています）
- **ケースのボタンはそのまま使える**（基板上で並列接続）
- 基板上の **RGB LED** で状態表示（白い 3D プリントのケース越しに光らせる想定）
- Home Assistant に自動で登録され、OTA（Wi-Fi 経由）でファームウェアを更新できます
- 全部品スルーホール、45 × 35 mm の 2 層基板

## 構成

```
USB 5V（S5 でも給電されるポート）
   │
 XIAO ESP32-C3 ── D3 ─ 2SC1815 ─ TLP225A ══ J1 マザーボード PWRBTN# ┬ J2 ケース電源SW
               ── D4 ─ 2SC1815 ─ TLP225A ══ J3 マザーボード RESET#  ┴ J4 ケースリセットSW
               ── D5 ─────────── PS817   ══ J5 マザーボード PLED+/−
               ── D1/D2/D10 ──── RGB LED（OSTA5131A）
                                         ══ は光で絶縁（GND / GND_MB を分離）
```

## ドキュメント

| ドキュメント | 内容 |
|---|---|
| [docs/usage.md](docs/usage.md) | 組み立て、書き込み、Wi-Fi 設定、PC への取り付け、操作方法、トラブルシューティング |
| [docs/specifications.md](docs/specifications.md) | ピン割り当て、電気的仕様、ファームウェア（ESPHome）の動作、REST API |
| [docs/bom.md](docs/bom.md) | 部品表 |
| [remotebutton/PCB_NOTES.md](remotebutton/PCB_NOTES.md) | 基板の寸法、ケース設計用の座標、はんだ付けの順番、再生成手順 |
| [remotebutton/CIRCUIT_DRAFT.md](remotebutton/CIRCUIT_DRAFT.md) | 回路の考え方と未検証事項 |

## クイックスタート

1. [部品表](docs/bom.md) の部品を基板にはんだ付けします。
2. `firmware/secrets.yaml.example` を `firmware/secrets.yaml` にコピーして Wi-Fi などを書き込み、ESPHome で書き込みます。
   ```sh
   pip install esphome
   cd firmware && esphome run remotebutton.yaml
   ```
3. Home Assistant に RemoteButton が見つかったと表示されたら追加します（Home Assistant がなくても `http://remotebutton.local/` で操作できます）。
4. PC の電源ケーブルを抜いてから、J1〜J5 をマザーボードとケースのスイッチにつなぎ、XIAO を S5 でも給電される USB ポートにつなぎます。
5. 「Power On」「Shutdown」「Reset」「Force Off」ボタンで操作します。

詳しくは [使用方法](docs/usage.md) を参照してください。

## リポジトリの構成

```
firmware/
  remotebutton.yaml      ESPHome の設定（ファームウェア）
  secrets.yaml.example   Wi-Fi・パスワードなどのひな形
docs/                    使用方法・仕様・部品表
remotebutton/            KiCad 9 プロジェクト（回路図・基板）
  production/            ガーバー、STEP、DXF、部品座標、配置図
  scripts/               基板の生成・配線・出力スクリプト
  simulation/            回路の静的な計算
```

## 注意

- この基板は **まだ実機での動作確認をしていません**。初めて使うときは [仕様の「未検証の項目」](docs/specifications.md#未検証の項目) を確認し、テスターで極性を確かめてからつないでください。
- Web 画面は HTTP（暗号化なし）です。インターネットに直接公開せず、外出先からは Home Assistant のリモートアクセスや VPN 経由で使ってください。
- 取り付け作業は必ず PC の電源ケーブルを抜いてから行ってください。

## ライセンス

このリポジトリは [MIT ライセンス](LICENSE) です。ただし次のフットプリントは元のライブラリのライセンスを引き継ぎ、**CC BY-SA 4.0** です（改変して配布する場合も CC BY-SA 4.0 にしてください）。

- `remotebutton/remotebutton.pretty/XIAO-ESP32-C3-DIP_Socket.kicad_mod`：Seeed Studio の [OPL_Kicad_Library](https://github.com/Seeed-Studio/OPL_Kicad_Library)（CC BY-SA 4.0）の `XIAO-ESP32-C3-DIP` を元にしています
- `remotebutton/remotebutton.pretty/LED_D5.0mm-4_RGB_P2.54mm.kicad_mod`：KiCad 標準ライブラリ（CC BY-SA 4.0、KiCad ライブラリ例外付き）の `LED_D5.0mm-4_RGB_Wide_Pins` を元にしています

STEP に含まれる部品の 3D モデルは KiCad 標準ライブラリのもので、[KiCad ライブラリのライセンス](https://www.kicad.org/libraries/license/) に従います。詳しくは [LICENSE](LICENSE) を見てください。
