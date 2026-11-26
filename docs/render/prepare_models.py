"""製品写真用のモデルを docs/render/build/ に書き出す（CadQuery / OCP）。

- 基板: KiCad が書き出した STEP（部品・パターン・シルク・レジスト込み）を
  部品ごとの色を保ったまま glTF (GLB) に変換 → build/pcb.glb
- ケース: case/remotebutton_case.py の本体・蓋を「組み立てた位置」で STL に
  → build/case_base.stl, build/case_lid.stl
- 基板の高さ（PCB_Z0）などを build/params.json に

使い方（基板 STEP の作り方は README.md 参照）:
    python3 prepare_models.py build/pcb.step
"""

import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
BUILD = os.path.join(HERE, "build")


def step_to_glb(step_path, glb_path):
    from OCP.BRepMesh import BRepMesh_IncrementalMesh
    from OCP.IFSelect import IFSelect_RetDone
    from OCP.Message import Message_ProgressRange
    from OCP.RWGltf import RWGltf_CafWriter
    from OCP.RWMesh import RWMesh_CoordinateSystem_Zup
    from OCP.STEPCAFControl import STEPCAFControl_Reader
    from OCP.TCollection import TCollection_AsciiString, TCollection_ExtendedString
    from OCP.TColStd import TColStd_IndexedDataMapOfStringString
    from OCP.TDF import TDF_LabelSequence
    from OCP.TDocStd import TDocStd_Document
    from OCP.XCAFDoc import XCAFDoc_DocumentTool

    doc = TDocStd_Document(TCollection_ExtendedString("XmlOcaf"))
    rd = STEPCAFControl_Reader()
    rd.SetColorMode(True)
    rd.SetNameMode(True)
    if rd.ReadFile(step_path) != IFSelect_RetDone or not rd.Transfer(doc):
        raise SystemExit(f"STEP の読み込みに失敗: {step_path}")
    st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
    labels = TDF_LabelSequence()
    st.GetFreeShapes(labels)
    for i in range(1, labels.Length() + 1):
        BRepMesh_IncrementalMesh(st.GetShape_s(labels.Value(i)), 0.01, False, 0.25, True)
    w = RWGltf_CafWriter(TCollection_AsciiString(glb_path), True)
    conv = w.ChangeCoordinateSystemConverter()
    conv.SetInputLengthUnit(0.001)  # STEP は mm
    conv.SetInputCoordinateSystem(RWMesh_CoordinateSystem_Zup)
    w.Perform(doc, TColStd_IndexedDataMapOfStringString(), Message_ProgressRange())


def export_component_models():
    """基板 STEP では部品の色が落ちるので、部品の 3D モデルを個別に GLB にする。
    build/models/<モデル名>.glb と、リファレンス → モデル名の対応 build/refs.json"""
    pcb = open(os.path.join(ROOT, "remotebutton", "remotebutton.kicad_pcb"), encoding="utf-8").read()
    dirs = {
        "KICAD9_3DMODEL_DIR": os.environ.get("KICAD9_3DMODEL_DIR", os.path.join(BUILD, "kicad-models")),
        "KIPRJMOD": os.path.join(ROOT, "remotebutton"),
    }
    refs = {}
    os.makedirs(os.path.join(BUILD, "models"), exist_ok=True)
    for fp in pcb.split("\n\t(footprint ")[1:]:
        m = re.search(r'\(property "Reference" "([^"]+)"', fp)
        if not m:
            continue
        names = []
        for path in re.findall(r'\(model "([^"]+)"', fp):
            path = re.sub(r"\$\{(\w+)\}", lambda v: dirs[v.group(1)], path)
            name = os.path.splitext(os.path.basename(path))[0]
            glb = os.path.join(BUILD, "models", name + ".glb")
            if not os.path.exists(glb):
                step_to_glb(path, glb)
            names.append(name)
        if names:
            refs[m.group(1)] = names
    with open(os.path.join(BUILD, "refs.json"), "w") as f:
        json.dump(refs, f, indent=1)


def export_case():
    sys.path.insert(0, os.path.join(ROOT, "case"))
    import cadquery as cq
    import remotebutton_case as rc

    base = rc.make_base()
    lid = rc.make_lid()
    cq.exporters.export(base, os.path.join(BUILD, "case_base.stl"), tolerance=0.01, angularTolerance=0.08)
    cq.exporters.export(lid, os.path.join(BUILD, "case_lid.stl"), tolerance=0.01, angularTolerance=0.08)
    params = {k: getattr(rc, k) for k in ("PCB_Z0", "PCB_Z1", "BASE_H", "LID_T", "LED_X", "LED_Y", "LED_TOP_ABOVE_PCB", "PCB_W", "PCB_D")}
    with open(os.path.join(BUILD, "params.json"), "w") as f:
        json.dump(params, f, indent=2)


if __name__ == "__main__":
    os.makedirs(BUILD, exist_ok=True)
    step = sys.argv[1] if len(sys.argv) > 1 else os.path.join(BUILD, "pcb.step")
    step_to_glb(step, os.path.join(BUILD, "pcb.glb"))
    export_component_models()
    export_case()
    print("ok:", os.listdir(BUILD))
