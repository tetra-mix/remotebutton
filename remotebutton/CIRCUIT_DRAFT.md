# RemoteButton preliminary circuit design

**DRAFT — not fabrication-ready.** This documents a candidate circuit, not a verified KiCad schematic or PCB.

## Supply

Power the XIAO ESP32-C3 through its USB-C connector from a USB port that supplies power while the PC is in S5. Use the XIAO 5 V/VBUS output as the relay LED supply and its GND for the driver. Verify the USB port's standby supply and avoid any second power supply connected to VBUS. This is USB-derived power; do not assume a full galvanic isolation barrier from the PC.

## Power and reset outputs

Two identical channels: XIAO D3/GPIO5 (power), D4/GPIO6 (reset). Each GPIO connects through 1 kΩ to the base of a 2SC1815 NPN; 100 kΩ connects base to XIAO GND. Emitter to XIAO GND. Collector to pin 2 (cathode) of a TLP225A. Its pin 1 (anode) goes through 240 Ω to USB-derived 5 V. Photorelay pin 4 (drain) to motherboard PWRBTN# or RESET#, respectively, and pin 3 (source) to motherboard GND. Confirm input polarity at the actual board, including during startup and standby, before connecting this unidirectional MOS output. Existing chassis switches connect in parallel to the corresponding motherboard contact pair via an appropriate Y cable or pass-through connector.

2SC1815 pinout and minimum gain at the relevant currents must be checked against the exact purchased part. Turn-on current, GPIO drive and parasitic behavior require verification; the corner analysis assumes saturation and is not a transistor-level simulation.

## PLED and RGB

PLED sensor: PS817 input connected to the motherboard PLED+/PLED- through R7. Its collector goes to XIAO D5/GPIO7 pulled up to 3.3 V by R8 (47 kΩ), its emitter to XIAO GND. PLED blinking represents sleep, so detection needs time-based classification.

R7 is fitted as 0 Ω by default. The ASUS manual (E17441, pp. 1-14 to 1-15) gives only the pinout and on/blink behaviour, with no voltage, current or resistance figures. Front-panel LED outputs are designed to drive a bare chassis LED, so the motherboard is expected to include its own series resistor. Confirm this in S0: measure the open-circuit voltage Voc and short-circuit current Isc between PLED+ and PLED-. If Isc ≤ 20 mA, keep 0 Ω. Otherwise use R7 = (Voc − 1.2 V) / 10 mA − Voc / Isc. The PS817 needs only about 0.5–1 mA to pull PLED_SENSE low against R8.

Chassis power LED: not retained in the current schematic. If it is retained, connect it in series with the PS817 input. A parallel connection lets the lower-Vf PS817 take nearly all the current. The PANEL header has two PLED positions (2-pin and 3-1 pin); they may share the same internal resistor, which would also act as a parallel connection, so check this before using them separately.

RGB LED: OSTA5131A common cathode, mounted on the board as D1 (lit through the white 3D-printed case), driven directly from GPIO3/GPIO4/GPIO10 through R9 (330 Ω, red), R10 (100 Ω, green) and R11 (100 Ω, blue). Expected current is a few mA per colour. Tune the values on the bench and keep each GPIO under 20 mA.

## Evaluation

Run `python3 simulation/check_design.py`. This is a static corner calculation for a single channel with an assumed saturated transistor and ideal switch. It does not include manufacturer device models, output leakage or real motherboard circuitry. It cannot demonstrate actual function or safety. KiCad ERC, board DRC, bench measurements and end-to-end tests remain outstanding.
