# Procura pares MOVW/MOVT (Thumb-2) que carregam um endereco no codigo do MCU.
# uso: python -I movwt.py <s0.bin> <base_ram> addr_hex[-addr_hi_hex] ...
import struct, sys
img = open(sys.argv[1], 'rb').read()
def dec(o):
    h1, h2 = struct.unpack_from('<HH', img, o)
    if (h1 & 0xFB70) == 0xF240 and (h2 & 0x8000) == 0:  # MOVW
        kind = 'W'
    elif (h1 & 0xFB70) == 0xF2C0 and (h2 & 0x8000) == 0:  # MOVT
        kind = 'T'
    else:
        return None
    imm = ((h1 & 0xF) << 12) | (((h1 >> 10) & 1) << 11) | (((h2 >> 12) & 7) << 8) | (h2 & 0xFF)
    rd = (h2 >> 8) & 0xF
    return kind, rd, imm
W = {}; T = {}
for o in range(0, len(img) - 3, 2):
    r = dec(o)
    if r:
        k, rd, imm = r
        (W if k == 'W' else T).setdefault(imm, []).append((o, rd))
def f2a(o):  # offset do arquivo -> endereco de execucao
    return o - 0x1c if o < 0x4c388 else o + int(sys.argv[2], 16)
for spec in sys.argv[3:]:
    lo, _, hi = spec.partition('-'); lo = int(lo, 16); hi = int(hi, 16) if hi else lo + 1
    hits = []
    for v in range(lo, hi):
        for (ow, rw) in W.get(v & 0xFFFF, []):
            for (ot, rt) in T.get(v >> 16, []):
                if rt == rw and 0 < ot - ow <= 24:
                    hits.append((hex(f2a(ow)), hex(v), 'r%d' % rw))
    print(spec, hits[:40])
