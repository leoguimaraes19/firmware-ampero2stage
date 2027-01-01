"""Procura blocos de metadados XMP dentro das figuras da secao MCU e mostra o envelope (JPEG APP1 ou PNG iTXt)."""
import re, struct
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
tot, n, tipos, maior = 0, 0, {}, []
for m in re.finditer(rb'http://ns\.adobe\.com/xap/1\.0/\x00|XML:com\.adobe\.xmp\x00', b):
    o = m.start()
    if b[o - 4:o - 2] == b'\xff\xe1':
        tipo, ini, tam = 'jpeg', o + len(m.group()), struct.unpack_from('>H', b, o - 2)[0] - 2 - len(m.group())
    elif b[o - 4:o] == b'iTXt':
        tipo, ini, tam = 'png', o + len(m.group()), struct.unpack_from('>I', b, o - 8)[0] - len(m.group())
    else:
        tipo, ini, tam = 'outro', o, 0
    tipos[tipo] = tipos.get(tipo, 0) + 1
    tot += tam; n += 1; maior.append((tam, hex(ini), tipo))
print(n, 'blocos', tipos, 'total', tot)
print(sorted(maior, reverse=True)[:12])
