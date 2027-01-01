import struct
img = open('extraido_v170/image.bin','rb').read(); mcu = img[:0x4b6000]; B = 0x80DB3AD0
C = [(0x80e20e38,130),(0x80e223f8,228),(0x80e2883c,776),(0x80e28bd8,222),(0x80e28d80,476),(0x80e29924,624),(0x80e29c2c,222),
     (0x80e29dd4,476),(0x80e2a138,630),(0x80e2a44c,228),(0x80e2a5fc,482),(0x80e2bae4,286),(0x80e2bd64,538),(0x80e3700c,300),
     (0x80e37ad0,136),(0x80e3b9a0,838),(0x80e3bd14,246),(0x80e2c190,134),(0x80e37908,196)]
def target(off, addr):
    h1, h2 = struct.unpack_from('<HH', mcu, off)
    if h1 & 0xf800 != 0xf000 or h2 & 0x8000 != 0x8000 or h2 & 0x5000 == 0: return None
    s = (h1 >> 10) & 1; j1, j2 = (h2 >> 13) & 1, (h2 >> 11) & 1
    imm = (s << 24) | ((1 - (j1 ^ s)) << 23) | ((1 - (j2 ^ s)) << 22) | ((h1 & 0x3ff) << 12) | ((h2 & 0x7ff) << 1)
    if s: imm -= 1 << 25
    return addr + 4 + imm
refs = {f: [] for f, n in C}
for off in range(0, len(mcu) - 4, 2):
    addr = off - 0x1c if off < 0x4c388 else off + B
    t = target(off, addr)
    v = struct.unpack_from('<I', mcu, off)[0] if off % 4 == 0 else None
    h1, h2 = struct.unpack_from('<HH', mcu, off)
    for f, n in C:
        if t is not None and f <= t < f + n and not f <= addr < f + n: refs[f].append(("bl", hex(addr), hex(t)))
        if v is not None and f <= v < f + n: refs[f].append(("ptr", hex(addr), hex(v)))
        if h1 & 0xfbf0 == 0xf240:   # movw
            imm = ((h1 & 0xf) << 12) | (((h1 >> 10) & 1) << 11) | (((h2 >> 12) & 7) << 8) | (h2 & 0xff)
            if f & 0xffff <= imm < (f & 0xffff) + n:
                for k in range(off + 4, off + 24, 2):
                    a, b = struct.unpack_from('<HH', mcu, k)
                    if a & 0xfbf0 == 0xf2c0 and (((a & 0xf) << 12) | (((a >> 10) & 1) << 11) | (((b >> 12) & 7) << 8) | (b & 0xff)) == f >> 16:
                        refs[f].append('movw')
for f, n in C:
    if not refs[f]: print('livre', hex(f), n)
for f, n in C: print(hex(f), n, refs[f])
