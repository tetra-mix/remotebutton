#!/usr/bin/env python3
"""Approximate static corner analysis, not a transistor-level SPICE model."""
from itertools import product
from pathlib import Path

out = []
def emit(s):
    out.append(s)
    print(s)

emit('Behavioral corner analysis — preliminary circuit; not SPICE')
emit('Assumptions: resistors ±5%, 5 V = 4.75..5.25 V; 3.3 V GPIO = 3.0..3.6 V')
emit('LED Vf = 1.0..1.3 V; saturated BJT Vce = 0.05..0.2 V; Vbe = 0.6..0.9 V')
led = [(v-f-c)/r for v,f,c,r in product((4.75,5.25),(1.0,1.3),(0.05,0.2),(240*.95,240*1.05))]
base = [max(0,(v-b)/r-b/(100000*.95)) for v,b,r in product((3.0,3.6),(0.6,0.9),(1000*.95,1000*1.05))]
emit(f'TLP225A input LED current (when driver saturated): {min(led)*1000:.2f}..{max(led)*1000:.2f} mA')
emit(f'BJT available base current approximation: {min(base)*1000:.2f}..{max(base)*1000:.2f} mA')
emit(f'Worst forced current gain required: {max(led)/min(base):.1f}')
emit('TLP225A recommended input: 12..30 mA; saturation/temperature must be validated from actual BJT datasheet.')
emit('GPIO floating or low: 100k base-emitter pull-down defaults the relay driver off; transient injection not modeled.')
emit('TLP225A output modeled as an ideal normally-open switch: ON voltage and motherboard threshold are unverified.')
emit('PLED detector: unresolved, because source voltage/current and chassis LED sharing are unknown.')
emit('RGB LED: unresolved, because common polarity, pinout and forward voltages are unknown.')
Path(__file__).with_name('results.txt').write_text('\n'.join(out)+'\n', encoding='utf-8')
