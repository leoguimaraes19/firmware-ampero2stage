import struct
d = open('extraido_v170/s3_tipo10_dados.bin', 'rb').read()
CORES = {1: (0x2928, 0x5e5c78), 2: (0x5e5c78, 0xb14cdc)}
def walk(o, end, data=d):
    L = []
    while o < end:
        code, tgt, cnt, arg = struct.unpack_from('<4I', data, o); L.append((o, code, tgt, cnt, arg))
        o += 16 + (0 if code & 0x100 else cnt)
    return L
def sw(b): return b''.join(b[i:i+2][::-1] for i in range(0, len(b) - 1, 2))
def locate(core, s3off):
    for o, code, t, c, a in walk(*CORES[core]):
        if not code & 0x100 and o + 16 <= s3off < o + 16 + c: return t + s3off - o - 16
