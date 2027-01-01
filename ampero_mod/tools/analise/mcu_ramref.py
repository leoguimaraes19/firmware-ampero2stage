"""Procura ponteiros para textos nas secoes de RAM reconstruidas (mcu_ram.py) e usos do endereco na RAM.
uso (na raiz): python -I tools/analise/mcu_ramref.py Texto [...]"""
import re, struct, sys
g = {'__name__': 'x'}
exec(open('tools/mcu_ram.py').read().split("\nif __name__")[0], g)
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
B = 0x80DB3AD0
R = g['regions'](b)
for s in sys.argv[1:]:
    for m in re.finditer(rb'(?<=\x00)' + re.escape(s.encode()) + rb'\x00', b):
        alvo = struct.pack('<I', B + m.start())
        for dst, data in R.items():
            for x in re.finditer(re.escape(alvo), data):
                ram = dst + x.start()
                lit = [hex(y.start()) for y in re.finditer(re.escape(struct.pack('<I', ram)), b)]
                print('%-18s flash %x  ponteiro em RAM %#x  usado em %s' % (s, m.start(), ram, lit))
