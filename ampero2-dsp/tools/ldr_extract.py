"""Split a SHARC+ boot stream into one file per contiguous memory range and core.
usage: python ldr_extract.py STREAM OUTDIR"""
import struct, sys, os
d = open(sys.argv[1], 'rb').read(); out = sys.argv[2]; os.makedirs(out, exist_ok=True)
mem = {}; p = 0; blocks = 0
while p + 16 <= len(d):
    code, tgt, cnt, arg = struct.unpack_from('<4I', d, p)
    x = 0
    for b in d[p:p+16]: x ^= b
    core = {0xAC: 1, 0xAB: 2}.get(code >> 24)
    if core is None or x: sys.exit('bad header at %#x' % p)
    p += 16; blocks += 1; fill = code >> 8 & 1; ignore = code >> 12 & 1
    data = struct.pack('<I', arg) * (cnt // 4) if fill else d[p:p+cnt]
    if not fill: p += cnt
    if cnt and not ignore: mem.setdefault(core, []).append((tgt, bytes(data)))
assert p == len(d)
print(blocks, 'blocks')
for core, parts in mem.items():
    runs = []                      # later blocks win, as at boot
    for lo, hi in sorted((t, t+len(b)) for t, b in parts):
        if runs and lo <= runs[-1][1]: runs[-1][1] = max(runs[-1][1], hi)
        else: runs.append([lo, hi])
    for lo, hi in runs:
        buf = bytearray(hi-lo)
        for t, b in parts:
            if lo <= t < hi: buf[t-lo:t-lo+len(b)] = b
        n = 'core%d_%08X.bin' % (core, lo); open(os.path.join(out, n), 'wb').write(buf); print(n, hex(len(buf)))
