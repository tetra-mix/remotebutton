# Remote button — design investigation

Status: investigation only. The KiCad schematic and PCB are not yet designed and must not be fabricated.

## Requirements

- Seeed XIAO ESP32-C3 running ESPHome, powered from a USB port that remains live in S5.
- ASUS PRIME X570-P system-panel power and reset switch contacts, retaining the chassis switches in parallel.
- Isolated sensing of the system power LED; retain the chassis indicator if practical.
- Four-lead RGB LED supplied by the user; common polarity and pinout are unconfirmed.

## Findings

- TLP4227G-2 is 2-form-B (normally closed). Do not use it for the proposed power/reset outputs: the contacts would be closed when the XIAO has no power.
- Agreed design: two TLP225A(F), one for power and one for reset, plus PS817 for PLED sensing. TLP225A is a unidirectional MOSFET output: pin 4 drain goes to PWRBTN#/RESET#, pin 3 source to motherboard GND. Verify pin polarity and voltage on the actual motherboard before connection.
- TLP225A LED pins: 1 anode and 2 cathode. The datasheet gives a maximum 5 mA trigger current at 25 C but recommends 12–30 mA LED forward current. Select driver and resistor for the recommended range over tolerances; do not assume direct ESP32 GPIO drive is adequate.
- TLP222A-2 is 2-form-A, but Akizuki lists it as discontinued.
- PS817 DIP-4 is an available candidate for isolated power-LED detection. PLED drive voltage/current and how the existing chassis LED is retained require verification before finalizing the input circuit and resistance.
- The ASUS manual identifies PWRBTN#/GND, RESET#/GND and PLED+/PLED- and states that PLED blinks in sleep. Confirm the actual pin locations from the manual diagram before connection.
- XIAO ESP32-C3 has strapping pins; check boot levels and external loads before allocating GPIOs. Design outputs to remain off throughout boot and power loss.

## Sources

- https://toshiba.semicon-storage.com/us/semiconductor/product/isolators-solid-state-relays/photorelay-mosfet-output/detail.TLP4227G-2.html
- https://toshiba.semicon-storage.com/info/TLP225A_datasheet_en_20190617.pdf?did=17044&prodName=TLP225A
- https://akizukidenshi.com/catalog/r/rphmos_snm/
- https://akizukidenshi.com/catalog/g/g111729/
- https://dlcdnets.asus.com/pub/ASUS/mb/SocketAM4/PRIME_X570-P/E17441_PRIME_X570-P_UM_v3_WEB.pdf
- https://wiki.seeedstudio.com/XIAO_ESP32C3_Getting_Started/
