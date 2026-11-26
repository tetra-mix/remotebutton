"""プレビュー画像の書き出し（VTK）。ヘッドレス環境では xvfb-run 経由で実行してください:
    xvfb-run -a python3 remotebutton_case.py --render
"""

import os

import cadquery as cq
import vtk

HERE = os.path.dirname(os.path.abspath(__file__))
IMG = os.path.join(HERE, "images")
BOARD_STEP = os.path.join(HERE, "..", "remotebutton", "production", "remotebutton.step")

WHITE = (0.96, 0.96, 0.94)
LID = (0.90, 0.90, 0.88)
PCB = (0.10, 0.42, 0.20)
PART = (0.25, 0.25, 0.28)
XIAO = (0.15, 0.25, 0.45)
LED = (0.85, 0.85, 0.95)


def actor(shape, color, opacity=1.0, offset=(0, 0, 0)):
    pd = shape.toVtkPolyData(0.05, 0.2, normals=False)
    nf = vtk.vtkPolyDataNormals()
    nf.SetInputData(pd)
    nf.SetFeatureAngle(35)
    nf.ConsistencyOn()
    nf.AutoOrientNormalsOn()
    nf.SplittingOn()
    nf.Update()
    m = vtk.vtkPolyDataMapper()
    m.SetInputData(nf.GetOutput())
    a = vtk.vtkActor()
    a.SetMapper(m)
    p = a.GetProperty()
    p.SetColor(*color)
    p.SetOpacity(opacity)
    p.SetAmbient(0.25)
    p.SetDiffuse(0.8)
    p.SetSpecular(0.15)
    p.SetSpecularPower(20)
    a.SetPosition(*offset)
    return a


def board_actors(z0, offset=(0, 0, 0)):
    if not os.path.exists(BOARD_STEP):
        return []
    acts = []
    for s in cq.importers.importStep(BOARD_STEP).solids().vals():
        bb = s.BoundingBox()
        if bb.xlen > 44 and bb.ylen > 34:
            c = PCB
        elif bb.xlen > 20 and bb.zmin > 3:
            c = XIAO
        elif 27 < bb.xmin < 29 and bb.zmax > 12:
            c = LED
        else:
            c = PART
        acts.append(actor(s.translate((0, 0, z0)), c, offset=offset))
    return acts


def shot(actors, path, cam_pos, focal, up=(0, 0, 1), size=(1400, 1000), parallel=False, scale=None):
    ren = vtk.vtkRenderer()
    ren.SetBackground(1, 1, 1)
    ren.SetBackground2(0.86, 0.89, 0.93)
    ren.GradientBackgroundOn()
    for a in actors:
        ren.AddActor(a)
    ren.LightFollowCameraOn()
    ren.TwoSidedLightingOn()
    win = vtk.vtkRenderWindow()
    win.SetOffScreenRendering(1)
    win.SetSize(*size)
    win.SetMultiSamples(8)
    win.AddRenderer(ren)
    cam = ren.GetActiveCamera()
    cam.SetPosition(*cam_pos)
    cam.SetFocalPoint(*focal)
    cam.SetViewUp(*up)
    if parallel:
        cam.ParallelProjectionOn()
    ren.ResetCamera()
    if scale:
        cam.SetParallelScale(scale)
    else:
        cam.Zoom(1.15)
    win.Render()
    w2i = vtk.vtkWindowToImageFilter()
    w2i.SetInput(win)
    w2i.Update()
    wr = vtk.vtkPNGWriter()
    wr.SetFileName(path)
    wr.SetInputConnection(w2i.GetOutputPort())
    wr.Write()
    print("wrote", os.path.relpath(path, HERE))


def render_all(base, lid, pcb_z0):
    os.makedirs(IMG, exist_ok=True)
    b, l = base.val(), lid.val()
    c = (22.5, 17.5, 15)

    # 1. 分解図（蓋を持ち上げた状態）
    acts = [actor(b, WHITE), actor(l, LID, offset=(0, 0, 22))] + board_actors(pcb_z0)
    shot(acts, os.path.join(IMG, "case_exploded.png"), (120, -110, 110), c)

    # 2. 組み立て後（右手前から：USB-C の穴と LED の窓）
    acts = [actor(b, WHITE), actor(l, LID)] + board_actors(pcb_z0)
    shot(acts, os.path.join(IMG, "case_closed_usb_side.png"), (140, -100, 70), c)

    # 3. 組み立て後（左奥から：ケーブル出口とこじり用切り欠き）
    shot(acts, os.path.join(IMG, "case_closed_cable_side.png"), (-110, 130, 80), c)

    # 4. 蓋なしで上から（基板の収まり）
    acts = [actor(b, WHITE)] + board_actors(pcb_z0)
    shot(acts, os.path.join(IMG, "case_top_open.png"), (22.5, 17.5, 200), c, up=(0, 1, 0), parallel=True, scale=24)

    # 5. 蓋の裏側（リップと LED 窓）
    shot([actor(l, LID)], os.path.join(IMG, "case_lid_underside.png"), (90, -80, -90), (22.5, 17.5, 29))

    # 6. 本体のみ（中の壁の LED 窓・ボス）
    shot([actor(b, WHITE)], os.path.join(IMG, "case_base_only.png"), (60, 120, 110), c)
