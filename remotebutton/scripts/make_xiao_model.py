import cadquery as cq
# Simplified envelope of Seeed XIAO ESP32-C3 (not the official model).
# Origin: module centre, PCB bottom at z=0, USB-C toward +X. Units mm.
pcb = cq.Workplane("XY").box(21.0, 17.8, 1.2, centered=(True, True, False)).edges("|Z").fillet(1.5)
shield = cq.Workplane("XY").box(12.6, 13.0, 2.2, centered=(True, True, False)).translate((-3.0, 0, 1.2))
usb = cq.Workplane("XY").box(7.4, 9.0, 3.2, centered=(True, True, False)).translate((10.5 + 1.3 - 3.7, 0, 1.2))
pins = None
for i in range(7):
    for y in (-7.62, 7.62):
        p = cq.Workplane("XY").box(0.64, 0.64, 6.0, centered=(True, True, False)).translate((-7.62 + 2.54 * i, y, -6.0))
        pins = p if pins is None else pins.union(p)
asm = pcb.union(shield).union(usb).union(pins)
cq.exporters.export(asm, "remotebutton.3dshapes/XIAO_ESP32C3_simplified.step")
print("ok")
