"""Lista instrucoes .w das telas que acessam um deslocamento de estrutura (ex.: estado+0x35c).
uso (na raiz): python -I tools/analise/mcu_campo.py <deslocamento_decimal> [...]"""
import struct, sys
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
ops = {0xF890: 'ldrb', 0xF880: 'strb', 0xF8B0: 'ldrh', 0xF8A0: 'strh', 0xF9B0: 'ldrsh', 0xF990: 'ldrsb', 0xF8D0: 'ldr', 0xF8C0: 'str'}
for n in map(int, sys.argv[1:]):
    r = {}
    for o in range(0x4c530, 0x100000, 2):
        h1, h2 = struct.unpack_from('<HH', b, o)
        if h1 & 0xFFF0 in ops and h1 & 15 != 15 and h2 & 0xFFF == n:
            r.setdefault(ops[h1 & 0xFFF0], []).append(hex(o))
    print(n, r)
