"""Chamadores (bl) de um offset da secao MCU, com a funcao onde cada um esta e a tela da tabela 0xA9644.
uso: python -I tools/analise/mcu_callers.py <offset hex> ..."""
import struct, sys
b = open('extraido_v170/s0_tipo00_mcu_rt1052.bin', 'rb').read()
B = 0x80DB3AD0


def bl(i):
    h1, h2 = struct.unpack_from('<HH', b, i)
    if h1 & 0xF800 != 0xF000 or h2 & 0xD000 != 0xD000:
        return None
    s = (h1 >> 10) & 1
    v = (s << 24) | ((1 - (((h2 >> 13) & 1) ^ s)) << 23) | ((1 - (((h2 >> 11) & 1) ^ s)) << 22) | ((h1 & 0x3FF) << 12) | ((h2 & 0x7FF) << 1)
    return i + 4 + (v - (1 << 25) if s else v)


def inicio(i):
    while True:
        h1, h2 = struct.unpack_from('<HH', b, i)
        if (h1 == 0xE92D and h2 & 0x4000) or h1 & 0xFF00 == 0xB500:
            return i
        i -= 2


telas = []
for k in range(31):
    i, a, c, d = struct.unpack_from('<4I', b, 0xA9644 + 16 * k)
    telas += [(a - B - 1, i, 'cria'), (c - B - 1, i, 'sai'), (d - B - 1, i, 'atualiza')]
for arg in sys.argv[1:]:
    alvo = int(arg, 16)
    r = [(i, inicio(i)) for i in range(0x4C530, 0x100000, 2) if bl(i) == alvo]
    print('->', arg, len(r))
    for i, f in r:
        t = max((x for x in telas if x[0] <= i), default=None)
        print('   %#x  funcao %#x  (apos tela %s %s)' % (i, f, t and t[1], t and t[2]))
