# RemoteButton

PC の電源ボタン・リセットボタンを Wi-Fi 経由で押せるようにする基板とファームウェアです。
Seeed Studio XIAO ESP32-C3 を使い、ケースのボタンと並列にマザーボードのパネルヘッダへつなぎます。

![3D レンダリング](remotebutton/production/render_3d.png)

## 特徴

- **電源 ON / シャットダウン / リセット / 強制 OFF** をブラウザや HTTP API から操作
- マザーボードの電源 LED を読み取って **PC の状態（ON / OFF / スリープ）を表示**
- フォトリレー（TLP225A）とフォトカプラ（PS817）で **マザーボードと電気的に分離**（GND も分けています）
- **ケースのボタンはそのまま使える**（基板上で並列接続）
- 基板上の **RGB LED** で状態表示（白い 3D プリントのケース越しに光らせる想定）
- Wi-Fi 設定はスマートフォンからアクセスポイント経由で行えます。OTA 更新にも対応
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
| [docs/specifications.md](docs/specifications.md) | ピン割り当て、電気的仕様、ファームウェアの動作、HTTP API |
| [docs/bom.md](docs/bom.md) | 部品表 |
| [remotebutton/PCB_NOTES.md](remotebutton/PCB_NOTES.md) | 基板の寸法、ケース設計用の座標、はんだ付けの順番、再生成手順 |
| [remotebutton/CIRCUIT_DRAFT.md](remotebutton/CIRCUIT_DRAFT.md) | 回路の考え方と未検証事項 |

## クイックスタート

1. [部品表](docs/bom.md) の部品を基板にはんだ付けします。
2. Arduino IDE（ボード：**XIAO_ESP32C3**、esp32 コア 3.x 以降）で `firmware/remotebutton/remotebutton.ino` を書き込みます。
3. Wi-Fi `RemoteButton-XXXX`（パスワード `remotebutton`）に接続し、設定画面で家の Wi-Fi と Web パスワードを設定します。
4. PC の電源ケーブルを抜いてから、J1〜J5 をマザーボードとケースのスイッチにつなぎ、XIAO を S5 でも給電される USB ポートにつなぎます。
5. `http://remotebutton.local/` を開いて操作します。

```sh
curl -u admin:パスワード -X POST -H 'X-Requested-With: curl' http://remotebutton.local/api/on
```

詳しくは [使用方法](docs/usage.md) を参照してください。

## リポジトリの構成

```
firmware/
  remotebutton/          Arduino スケッチ（remotebutton.ino、config.h ほか）
  platformio.ini         PlatformIO 用の設定（任意）
docs/                    使用方法・仕様・部品表
remotebutton/            KiCad 9 プロジェクト（回路図・基板）
  production/            ガーバー、STEP、DXF、部品座標、配置図
  scripts/               基板の生成・配線・出力スクリプト
  simulation/            回路の静的な計算
```

## 注意

- この基板は **まだ実機での動作確認をしていません**。初めて使うときは [仕様の「未検証の項目」](docs/specifications.md#未検証の項目) を確認し、テスターで極性を確かめてからつないでください。
- Web UI は HTTP（暗号化なし）です。インターネットに直接公開せず、外出先からは VPN 経由で使ってください。
- 取り付け作業は必ず PC の電源ケーブルを抜いてから行ってください。

## ライセンス

XIAO のフットプリントは Seeed Studio の [OPL_Kicad_Library](https://github.com/Seeed-Studio/OPL_Kicad_Library)（CC BY-SA 4.0）を元にしています。
