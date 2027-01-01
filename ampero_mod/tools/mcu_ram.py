# Rebuild the RAM sections the MCU startup code initialises from compressed data (Ampero II Stage V1.7.0).
# The scatter table is at file offset 0x4C4B0; the decompressor (run address 0x80000060) is ARM's LZ77 variant.
import struct
REGIONS = [(0x812666e4, 0x4b2c14, 0x2080), (0x20200000, 0x4b42ec, 0x43ec), (0x20004000, 0x4b4378, 0x2570)]

def decompress(b, p, size):
    out = bytearray()
    while len(out) < size:
        c = b[p]; p += 1
        lit = c & 7
        if not lit: lit = b[p]; p += 1
        run = c >> 4
        if not run: run = b[p]; p += 1
        out += b[p:p + lit - 1]; p += lit - 1
        if c & 8:
            start = len(out) - b[p]; p += 1
            for i in range(run + 2): out.append(out[start + i])
        else:
            out += bytes(run)
    return bytes(out), p

def regions(b):
    return {dst: decompress(b, src, n)[0] for dst, src, n in REGIONS}
