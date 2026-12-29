"""RemoteButton 基板（v0.5, 45 x 35 mm）用ケース — CadQuery によるパラメトリックモデル

本体（箱）＋ 押し込み式の蓋（フタの内側のリップが本体の内壁に摩擦ではまる）。
座標系は基板と同じ：基板の左下角が原点、X 右・Y 上（奥）、Z 上。単位 mm。
本体の床の下面が Z = 0。

使い方:
    pip install cadquery
    python3 remotebutton_case.py            # output/ に STEP / STL を書き出す
    python3 remotebutton_case.py --render   # さらに images/ にプレビュー画像を書き出す

寸法を変えたいときは下の「パラメータ」を編集して再実行してください。
"""

import os
import sys

import cadquery as cq

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
BOARD_STEP = os.path.join(HERE, "..", "remotebutton", "production", "remotebutton.step")

# ---------------------------------------------------------------------------
# パラメータ
# ---------------------------------------------------------------------------
# 基板（remotebutton/PCB_NOTES.md）
PCB_W, PCB_D, PCB_T, PCB_R = 45.0, 35.0, 1.6, 2.0
HOLES = [(3.5, 3.5), (41.5, 3.5), (3.5, 31.5), (41.5, 31.5)]

# 基板と内壁のすき間（右側は USB-C が基板端から 1.3 mm はみ出すので広め）
GAP_L, GAP_R, GAP_F, GAP_B = 0.5, 1.5, 0.5, 0.5

WALL = 2.0          # 側壁の厚さ
FLOOR = 2.0         # 底の厚さ
STANDOFF_H = 4.0    # 底から基板下面まで（裏面のリード 1.5〜2 mm ＋余裕）
ABOVE = 25.5        # 基板上面から蓋の裏まで（Dupont ハウジング 16.5 mm ＋ケーブルの曲げ）

# ネジボス（M3 タッピングネジ M3x6 を基板の上からねじ込む想定）
BOSS_OD = 6.5
BOSS_HOLE = 2.6     # M3 タッピング用の下穴。インサートナットを使うなら 4.0 前後に
BOSS_HOLE_DEPTH = 5.0

# USB-C（XIAO ESP32-C3、右辺）
USB_Y = 18.5        # XIAO の中心 Y
USB_Z_ABOVE_PCB = 16.3   # 基板上面から USB-C 中心まで。v1 の 11.3 は実物で約 5 mm 低かったため 16.3 に（2026-12 実測ベース）
USB_W, USB_H, USB_R = 13.0, 9.0, 2.0   # 穴の大きさ（ケーブルのプラグ外装が入るサイズ）

# ケーブル出口（左側、J1〜J5 の上）。上端が開いた切り欠きで、蓋の裏面で上が閉じる
CABLE_Y0, CABLE_Y1 = 6.0, 33.0
CABLE_Z_ABOVE_PCB = 15.0  # 切り欠きの下端（基板上面から）

# RGB LED（D1）の光窓：壁・蓋を内側から薄くして光を透かす
LED_X, LED_Y = 31.31, 5.4
LED_TOP_ABOVE_PCB = 8.6
LED_SKIN = 0.6               # 窓の部分の残し厚
LED_WINDOW_TOP = True        # 蓋の LED 真上を薄くする
LED_WINDOW_TOP_D = 12.0
LED_WINDOW_FRONT = True      # 手前（下辺側）の壁の LED 横を薄くする
LED_WINDOW_FRONT_D = 8.0

# 蓋
LID_T = 2.0         # 蓋の天板の厚さ
LIP_T = 1.2         # リップ（差し込み部）の厚さ
LIP_DEPTH = 4.0     # リップの深さ
FIT = 0.35          # リップと内壁の片側すき間。きつければ増やし、ゆるければ減らす
                    # （v1 の 0.12 は KP3S Pro V2 で印刷するとはまらなかったため 0.35 に変更）
FIT_VARIANTS = [0.25, 0.35, 0.45]   # 試し刷り用に蓋だけ書き出すすき間
LIP_CHAMFER = 0.6   # リップ先端の外側の面取り（差し込みのガイド）
PRY_W, PRY_H = 8.0, 1.2   # 蓋を外すためのこじり用の切り欠き（奥の壁の上端）

# ---------------------------------------------------------------------------
# 派生寸法
# ---------------------------------------------------------------------------
IN_X0, IN_X1 = -GAP_L, PCB_W + GAP_R
IN_Y0, IN_Y1 = -GAP_F, PCB_D + GAP_B
OUT_X0, OUT_X1 = IN_X0 - WALL, IN_X1 + WALL
OUT_Y0, OUT_Y1 = IN_Y0 - WALL, IN_Y1 + WALL
IN_R = PCB_R + max(GAP_L, GAP_F)
OUT_R = IN_R + WALL

PCB_Z0 = FLOOR + STANDOFF_H            # 基板下面
PCB_Z1 = PCB_Z0 + PCB_T                # 基板上面
BASE_H = PCB_Z1 + ABOVE                # 本体の高さ（= 蓋の裏面の Z）
USB_Z = PCB_Z1 + USB_Z_ABOVE_PCB
CABLE_Z = PCB_Z1 + CABLE_Z_ABOVE_PCB


def rrect(x0, x1, y0, y1, r, h, z0=0.0):
    """角丸の長方形を z0 から高さ h で押し出した立体"""
    return (
        cq.Workplane("XY", origin=(0, 0, z0))
        .center((x0 + x1) / 2, (y0 + y1) / 2)
        .rect(x1 - x0, y1 - y0)
        .extrude(h)
        .edges("|Z")
        .fillet(r)
    )


def make_base():
    body = rrect(OUT_X0, OUT_X1, OUT_Y0, OUT_Y1, OUT_R, BASE_H)
    cavity = rrect(IN_X0, IN_X1, IN_Y0, IN_Y1, IN_R, BASE_H, z0=FLOOR)
    body = body.cut(cavity)

    # ネジボス
    for x, y in HOLES:
        boss = cq.Workplane("XY", origin=(x, y, FLOOR - 0.01)).circle(BOSS_OD / 2).extrude(STANDOFF_H + 0.01)
        body = body.union(boss)
        hole = cq.Workplane("XY", origin=(x, y, PCB_Z0 - BOSS_HOLE_DEPTH)).circle(BOSS_HOLE / 2).extrude(BOSS_HOLE_DEPTH + 1)
        body = body.cut(hole)

    # USB-C の穴（右の壁）
    usb = (
        cq.Workplane("YZ", origin=(IN_X1 - 1, 0, 0))
        .center(USB_Y, USB_Z)
        .rect(USB_W, USB_H)
        .extrude(WALL + 2)
        .edges("|X")
        .fillet(USB_R)
    )
    body = body.cut(usb)

    # ケーブル出口（左の壁、上が開いた切り欠き）
    cable = (
        cq.Workplane("XY", origin=(0, 0, CABLE_Z))
        .center(OUT_X0 + WALL / 2, (CABLE_Y0 + CABLE_Y1) / 2)
        .rect(WALL + 2, CABLE_Y1 - CABLE_Y0)
        .extrude(BASE_H)
    )
    body = body.cut(cable)
    # 切り欠きの下端の角を丸める（ケーブル保護）
    body = body.edges(
        cq.selectors.BoxSelector((OUT_X0 - 0.1, CABLE_Y0 - 0.1, CABLE_Z - 0.1), (IN_X0 + 0.1, CABLE_Y1 + 0.1, CABLE_Z + 0.1))
    ).edges("|Y").fillet(0.8)

    # LED の光窓（手前の壁を内側から薄くする）
    if LED_WINDOW_FRONT:
        led_z = PCB_Z1 + LED_TOP_ABOVE_PCB - LED_WINDOW_FRONT_D / 2
        pocket = (
            cq.Workplane("XZ", origin=(0, IN_Y0 + 0.01, 0))
            .center(LED_X, led_z)
            .circle(LED_WINDOW_FRONT_D / 2)
            .extrude(WALL - LED_SKIN + 0.01)  # XZ の法線は -Y
        )
        body = body.cut(pocket)

    # 蓋をこじるための切り欠き（奥の壁の上端、中央）
    pry = (
        cq.Workplane("XY", origin=(0, 0, BASE_H - PRY_H))
        .center((OUT_X0 + OUT_X1) / 2, OUT_Y1 - WALL / 2)
        .rect(PRY_W, WALL + 2)
        .extrude(PRY_H + 1)
    )
    body = body.cut(pry)
    return body


def make_lid(fit=None):
    """組み立て状態の位置で作る（天板の下面が Z = BASE_H）。fit で片側すき間を指定"""
    fit = FIT if fit is None else fit
    plate = rrect(OUT_X0, OUT_X1, OUT_Y0, OUT_Y1, OUT_R, LID_T, z0=BASE_H)
    plate = plate.edges(">Z").fillet(0.8)

    lo = (IN_X0 + fit, IN_X1 - fit, IN_Y0 + fit, IN_Y1 - fit)
    li = (lo[0] + LIP_T, lo[1] - LIP_T, lo[2] + LIP_T, lo[3] - LIP_T)
    lip = rrect(*lo, IN_R - fit, LIP_DEPTH + 0.01, z0=BASE_H - LIP_DEPTH)
    lip = lip.faces("<Z").edges().chamfer(LIP_CHAMFER)
    lip = lip.cut(rrect(*li, max(IN_R - fit - LIP_T, 0.5), LIP_DEPTH + 1, z0=BASE_H - LIP_DEPTH - 0.5))
    # ケーブル出口の部分はリップを切り取る
    lip = lip.cut(
        cq.Workplane("XY", origin=(0, 0, BASE_H - LIP_DEPTH - 1))
        .center(IN_X0 + 3, (CABLE_Y0 + CABLE_Y1) / 2)
        .rect(8, CABLE_Y1 - CABLE_Y0 + 1.0)
        .extrude(LIP_DEPTH + 1)
    )
    lid = plate.union(lip)

    if LED_WINDOW_TOP:
        pocket = (
            cq.Workplane("XY", origin=(0, 0, BASE_H - 0.01))
            .center(LED_X, LED_Y)
            .circle(LED_WINDOW_TOP_D / 2)
            .extrude(LID_T - LED_SKIN + 0.01)
        )
        lid = lid.cut(pocket)
    return lid


def lid_print_orientation(lid):
    """印刷向き：天板を下に（上下反転して Z = 0 に置く）"""
    return lid.rotate((0, 0, 0), (1, 0, 0), 180).translate((0, OUT_Y1 + OUT_Y0, BASE_H + LID_T))


def main():
    os.makedirs(OUT, exist_ok=True)
    base = make_base()
    lid = make_lid()

    cq.exporters.export(base, os.path.join(OUT, "case_base.step"))
    cq.exporters.export(base, os.path.join(OUT, "case_base.stl"), tolerance=0.02, angularTolerance=0.1)
    cq.exporters.export(lid, os.path.join(OUT, "case_lid.step"))
    lid_p = lid_print_orientation(lid)
    cq.exporters.export(lid_p, os.path.join(OUT, "case_lid.stl"), tolerance=0.02, angularTolerance=0.1)
    # すき間違いの蓋（試し刷り用）
    for f in FIT_VARIANTS:
        v = lid_print_orientation(make_lid(f))
        cq.exporters.export(v, os.path.join(OUT, f"case_lid_fit{f:.2f}.stl"), tolerance=0.02, angularTolerance=0.1)

    asm = cq.Assembly(name="remotebutton_case")
    asm.add(base, name="base", color=cq.Color(0.95, 0.95, 0.95))
    asm.add(lid, name="lid", color=cq.Color(0.9, 0.9, 0.9, 0.6))
    if os.path.exists(BOARD_STEP):
        board = cq.importers.importStep(BOARD_STEP).translate((0, 0, PCB_Z0))
        asm.add(board, name="pcb", color=cq.Color(0.1, 0.45, 0.2))
    asm.export(os.path.join(OUT, "case_assembly.step"))

    bb = base.val().BoundingBox()
    print(f"外形: {bb.xlen:.1f} x {bb.ylen:.1f} x {bb.zlen + LID_T:.1f} mm（蓋込み）")
    print(f"基板上面 Z = {PCB_Z1:.2f}, USB-C 中心 Z = {USB_Z:.2f}, 蓋の裏 Z = {BASE_H:.2f}")

    if "--render" in sys.argv:
        from render import render_all
        render_all(base, lid, PCB_Z0)


if __name__ == "__main__":
    main()
