# Localiza enderecos de programa (SW) do nucleo 1 do DSP dentro da secao 3 (fluxo LDR).
# Uso: python -I dsp_locate.py <s3.bin> sw:hexbytes [...]
import struct, sys
d = open(sys.argv[1], 'rb').read()
blocks = []; o = 0
while o + 16 <= len(d):
    code, tgt, cnt, arg = struct.unpack_from('<IIII', d, o)
    sig = code >> 24
    if sig not in (0xAA, 0xAB, 0xAC, 0xAD): break
    fill = bool(code & 0x100); ignore = bool(code & 0x1000); first = bool(code & 0x4000)
    if not fill and not ignore and cnt and sig == 0xAC:
        blocks.append((o, tgt, cnt, code))
    o += 16 + (0 if (fill or (ignore and first)) else cnt)
def sw2byte(sw): return 0x80A00000 + (sw - 0x800000) * 2
for a in sys.argv[2:]:
    sw, hx = a.split(':'); sw = int(sw, 16); exp = bytes.fromhex(hx)
    ba = sw2byte(sw)
    hits = [(bo, tgt) for (bo, tgt, cnt, code) in blocks if tgt <= ba < tgt + cnt]
    bo, tgt = hits[-1]
    fo = bo + 16 + (ba - tgt)
    raw = d[fo:fo+len(exp)]
    sw_be = b''.join(raw[i:i+2][::-1] for i in range(0, len(raw), 2))
    print('sw %06x byte %08x s3_off 0x%06x  blocos=%d  bytes=%s  %s' % (sw, ba, fo, len(hits), sw_be.hex(), 'OK' if sw_be == exp else 'DIFERENTE'))
